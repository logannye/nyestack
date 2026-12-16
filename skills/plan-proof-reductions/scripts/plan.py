"""Compute the next proof obligations from a frozen plan and controller-reviewed records."""

import argparse
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


NAME = re.compile(r"[a-z][a-z0-9-]{0,63}")
HASH = re.compile(r"[0-9a-f]{64}")


def require(condition, location, message):
    if not condition:
        raise ValueError(f"{location}: {message}")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, key, "duplicate field hides data, keep one definition")
        result[key] = value
    return result


def read(path):
    with path.open("rb") as file:
        raw = file.read(16 * 1024 * 1024 + 1)
    require(len(raw) <= 16 * 1024 * 1024, path, "exceeds 16 MiB, split the campaign")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fields(obj, keys, loc):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), loc, f"expected exactly {keys}")


def label(value, loc, pattern=NAME):
    require(isinstance(value, str) and pattern.fullmatch(value), loc, f"expected {pattern.pattern}")


def check_plan(plan):
    fields(plan, "version target context nodes", "plan")
    require(type(plan["version"]) is int and plan["version"] == 1, "version", "use integer 1")
    label(plan["context"], "context", HASH)
    label(plan["target"], "target")
    nodes = plan["nodes"]
    require(isinstance(nodes, dict) and 1 <= len(nodes) <= 10000, "nodes", "provide 1 to 10000 goals")
    require(plan["target"] in nodes, "target", "define the target node")
    edges = {}
    references = 0
    for key, node in nodes.items():
        label(key, "node ID")
        fields(node, "statement skill via", key)
        label(node["skill"], key + ".skill")
        statement = node["statement"]
        require(isinstance(statement, str) and statement.strip() and len(statement) <= 4096,
                key, "supply a nonblank statement of at most 4096 characters")
        statement.encode("utf-8")
        via = node["via"]
        require(isinstance(via, list), key, "use [] for a leaf or a list of nonempty premise lists")
        seen = set()
        edges[key] = set()
        for index, route in enumerate(via):
            loc = f"{key}.via[{index}]"
            require(isinstance(route, list) and route, loc, "empty alternative bypasses the premises")
            references += len(route)
            require(references <= 100000, loc, "more than 100000 premise references, split the plan")
            for name in route:
                label(name, loc)
                require(name in nodes, loc, f"define missing premise {name}")
            group = frozenset(route)
            require(len(group) == len(route) and group not in seen, loc, "remove repeated premise or route")
            seen.add(group)
            edges[key].update(group)
    try:
        order = list(TopologicalSorter(edges).static_order())
    except CycleError as exc:
        raise ValueError(f"circular dependence {exc.args[1]}, isolate induction in a proved lemma") from exc
    unused = nodes.keys() - {plan["target"]} - set().union(*edges.values())
    require(not unused, "nodes", f"connect or remove unused goals {sorted(unused)}")
    return order


def index_records(records, nodes):
    require(isinstance(records, list), "records", "supply an array of reviewed outcomes")
    require(len(records) <= 100000, "records", "split snapshots over 100000 records")
    index = {}
    for i, row in enumerate(records):
        loc = f"records[{i}]"
        fields(row, "node using ticket disposition evidence", loc)
        name = row["node"]
        label(name, loc)
        require(name in nodes, loc, f"unknown node {name}, reconcile the plan")
        label(row["ticket"], loc + ".ticket", HASH)
        label(row["evidence"], loc + ".evidence", HASH)
        require(row["disposition"] in ("candidate", "blocked"), loc + ".disposition", "expected candidate or blocked")
        require(isinstance(row["using"], list), loc, "copy the job's using list")
        for parent in row["using"]:
            label(parent, loc)
        key = (name, tuple(row["using"]))
        require(key not in index, loc, f"conflicting returns for {name}, reconcile before resuming")
        index[key] = row
    return index


def frontier(plan, records, lanes=1):
    """A ready reduction still needs its own proof. No scheduling state means 'theorem proved'."""
    require(type(lanes) is int and 1 <= lanes <= 10000, "lanes", "use an integer from 1 to 10000")
    order = check_plan(plan)
    nodes, target = plan["nodes"], plan["target"]
    index = index_records(records, nodes)
    candidates, waiting, blocked = {}, defaultdict(list), []
    pending, fingerprints = {}, {}
    viable = set()
    for name in order:
        node = nodes[name]
        for route in sorted(sorted(r) for r in (node["via"] or [[]])):
            if any(dep not in candidates for dep in route):
                if all(dep in viable for dep in route):
                    waiting[name].append(route)
                continue
            record = index.pop((name, tuple(route)), None)
            if record is None and (name in pending or name in candidates):
                continue
            # Include the selected earlier records, transitively, without hashing unrelated branches.
            inputs = {dep: fingerprints[dep] for dep in route}
            ticket = digest([plan["version"], plan["context"], target, name,
                             node["statement"], node["skill"], inputs])
            if record is None:
                pending[name] = {
                    "node": name, "using": route, "ticket": ticket,
                    "statement": node["statement"], "skill": node["skill"],
                    "premises": {dep: candidates[dep]["evidence"] for dep in route},
                }
                continue
            require(record["ticket"] == ticket, name, "stale ticket or changed evidence, recheck this route")
            if record["disposition"] == "blocked":
                blocked.append(record)
            else:
                require(name not in candidates, name, "choose one candidate and archive competing proofs")
                candidates[name] = record
                fingerprints[name] = digest(record)
        if name in candidates or name in waiting or name in pending:
            viable.add(name)
    if index:
        name, route = next(iter(index))
        raise ValueError(f"{name}: unavailable premises or unknown route {route}, reconcile records")
    # Try a ready join before expanding more alternatives. A blocked join reopens the rest.
    needed = {target}
    for name in reversed(order):
        if name in needed and name not in candidates and name not in pending:
            for route in waiting[name]:
                needed.update(route)
    # Stable slot per node across successive returns in one plan, at most one join at a time.
    jobs = [dict(pending[name], lane=i % lanes) for i, name in enumerate(sorted(nodes))
            if name in needed and name in pending and name not in candidates]
    state = "review" if target in candidates else "work" if jobs else "stalled"
    return {"state": state, "plan_sha256": digest(plan), "target": target, "jobs": jobs,
            "candidates": candidates, "blocked": sorted(blocked, key=lambda r: r["ticket"])}


def compatible_proofs(plan, order, state, proposed):
    """Prefer the actual dependency closure of a checked root over whichever lemma arrived first."""
    preferred = {row["node"]: row["evidence"] for row in proposed.values()}
    eligible = {}
    for node in order:
        spec = state.goals.get(node, {}).get("claim")
        task = plan["nodes"][node]
        if spec and (spec["context_sha256"], spec["statement"], spec["kind"]) == (
                plan["context"], task["statement"], "theorem"):
            eligible[node] = dict.fromkeys(state.eligible(node))
    for node in reversed(order):
        for ref in eligible.get(node, {}):
            pending = [(node, ref)]
            group = {}
            while pending:
                name, proof = pending.pop()
                if proof not in eligible.get(name, {}) or preferred.get(name, proof) != proof:
                    break
                if name in group:
                    if group[name] != proof:
                        break
                    continue
                deps = state.log.evidence[proof]["using"]
                if sorted(deps) not in [sorted(k) for k in plan["nodes"][name]["via"] or [[]]]:
                    break
                group[name] = proof
                pending.extend(deps.items())
            else:
                preferred.update(group)
                break
    return preferred


def resolve_store(plan, records, directory, expected):
    """Select compatible checked premises for scheduling. Each consequential use still replays at its destination."""
    from runpy import run_path
    path = Path(__file__).resolve().parents[2] / "engineering-mode/scripts/knowledge.py"
    api = run_path(str(path))
    ledger = api["Ledger"](directory)
    require(ledger.policy_id == expected, "policy", "pin the current protected project policy")
    state = api["State"](ledger)
    order = check_plan(plan)
    selected = {}
    missing = {}
    proposed = index_records(records, plan["nodes"])
    preferred = compatible_proofs(plan, order, state, proposed)
    for node in order:
        goal = plan["nodes"][node]
        spec = state.goals.get(node, {}).get("claim")
        if not spec or (spec["context_sha256"], spec["statement"], spec["kind"]) != (
                plan["context"], goal["statement"], "theorem"):
            missing[node] = "Match the exact theorem, statement and context in the controller policy."
            continue
        choices = []
        for name in state.eligible(node):
            row = ledger.evidence[name]
            deps = sorted(row["using"])
            if deps not in [sorted(r) for r in goal["via"] or [[]]]:
                continue
            if any(k not in selected or selected[k]["evidence"] != v for k, v in row["using"].items()):
                continue
            inputs = {k: digest(selected[k]) for k in deps}
            ticket = digest([plan["version"], plan["context"], plan["target"], node,
                             goal["statement"], goal["skill"], inputs])
            choices.append({"node": node, "using": deps, "ticket": ticket, "evidence": name, "disposition": "candidate"})
        requested = [v for (k, _), v in proposed.items() if k == node]
        if requested:
            require(len(requested) == 1 and requested[0] in choices, node,
                    "unresolved evidence, stale ticket or unsupported disposition. Review the original proof")
            selected[node] = requested[0]
        elif choices:
            selected[node] = next((r for r in choices if r["evidence"] == preferred.get(node)), choices[0])
        else:
            missing[node] = "Resolve this theorem and its exact route in the evidence store."
    require(all(selected.get(r["node"]) == r for r in records), "records", "resolve all evidence IDs under this goal")
    return list(selected.values()), {"policy": ledger.policy_id, "token": ledger.token, "open": missing,
                                     "authority": "scheduling only, replay on use"}


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"duplicate {option_string}, provide one value per snapshot")
        setattr(namespace, self.dest, values)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--records", type=Path, action=Once, help="controller's reviewed JSON array")
    parser.add_argument("--lanes", type=int, action=Once, help="partition this snapshot into numbered lanes")
    parser.add_argument("--store", type=Path, action=Once, help="private project evidence directory")
    parser.add_argument("--expect-policy", type=str, action=Once, help="required domain-separated identity of the store policy")
    args = parser.parse_args()
    if (args.store is None) != (args.expect_policy is None):
        parser.error("supply --store and --expect-policy together")
    if args.lanes is None:
        args.lanes = 1
    try:
        plan, records = read(args.plan), read(args.records) if args.records else []
        if args.store:
            records, verified = resolve_store(plan, records, args.store, args.expect_policy)
        report = frontier(plan, records, args.lanes)
        if args.store:
            report["store"] = verified
    except (OSError, ValueError, RecursionError) as exc:
        print(f"NYE-MATH-001 {args.plan} {args.records or ''}: {exc}. "
              "No work issued. Repair the input and rerun plan.py.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
