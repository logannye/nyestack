"""Rank shared obligations, inspect typed chains and test recurring application patterns locally."""

from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import frontier
import frontier_plan
import method_work
import proof_structures
from gate_arguments import GateParser
from engine_io import Inputs, decode, encode, key, pin
from work_shape import fill, match, parse

SCHEMA = "nyestack.investigation/1"
SCOPE = ("Planning only. Counts refer to external request IDs. Prove each correspondence, "
         "replay the selected method and check current permission in the recipient.")


def check(ok, field, repair):
    if not ok:
        raise ValueError(f"{field}: NYE-WORK-01 suggestion held. {repair} "
                         "Recheck the pinned input with investigate.py queue.")


def example(provider, later):
    """Disclosed inputs with shared premises, two historical uses and a different later target."""
    doc = frontier.example(provider)
    now = doc["view"]["current"]
    source = now["evidence"][0]
    for number in (0, 1):
        first = key("first") if not number else key("second")
        if number:
            now["evidence"].append(dict(reader=source["reader"], body=dict(
                source["body"], version=first, goal=[2, [1]], origin=key("source2"), answer=key("answer2"))))
        now["evidence"].append(dict(reader=source["reader"], body=dict(
            source["body"], version=key(["case", number]), origin=key(["observed", number]),
            answer=key(["derived", number]), goal=[4, [number], [number]], earlier=[first, first])))
    if later:
        now.update(epoch=2, at=2, head=key("cut2"), acquisition=key("available2"))
        for name, goal in (("probe", [4, [3, [1]], [3, [1]]]), ("neighbor", [4, [0], [1]]),
                           ("premise", [2, [3, [1]]])):
            ext = key(name)
            now["clients"].append(dict(now["clients"][0], external=ext, goal=goal, choices=[]))
            doc["questions"][ext] = dict(doc["questions"][key("words")], domains=[name])
    return doc


def page(items, offset, limit):
    check(1 <= limit <= 12 and 0 <= offset < max(1, len(items)), "page",
          "Use --limit 1..12 and a returned --offset, starting at zero.")
    end = offset + limit
    return dict(total=len(items), items=items[offset:end], next_offset=end if end < len(items) else None)


def queue(plan):
    """Count a request once per gap. Keep repeated slots and independent alternatives for inspection."""
    result = []
    for group, row in plan["groups"].items():
        ready = {u["external"] for u in row["uses"] if u["schedulable"]}
        waiting = {u["external"] for u in row["uses"]}
        direct = {u["external"] for u in row["uses"] if u["method"] is None}
        result.append(dict(group=group, eligible=len(ready), requests=len(waiting), slots=len(row["uses"]),
                           direct=len(direct), goal=key(row["goal"])))
    return sorted(result, key=lambda r: (-r["eligible"], -r["requests"], r["group"]))


def group_details(plan, group, offset, limit):
    check(group in plan["groups"], "group", "Use a group from this cut's queue.")
    row = plan["groups"][group]
    return dict(group=group, **{k: v for k, v in row.items() if k != "uses"},
                **page(row["uses"], offset, limit))


def chain(plan, client, method):
    """Follow one typed hyperedge. A matching request can suggest work but cannot supply evidence."""
    clients = plan["projection"]["clients"]
    check(client in clients, "client", "Select a visible external request from group details.")
    options = clients[client]["offers"]
    if method is None:
        return dict(client=client, goal=clients[client]["goal"],
                    routes=[dict(method=o["method"], reason=o["reason"],
                                 required=o.get("required", [])) for o in options])
    option = next((row for row in options if row["method"] == method), None)
    check(option is not None, "method", "Select a method offered to this request.")
    result = deepcopy(option)
    if "ports" in result:
        for group, row in plan["groups"].items():
            direct = [v["external"] for v in row["uses"] if v["method"] is None and v["external"] != client]
            for use in row["uses"]:
                if (use["external"], use["method"]) == (client, method):
                    port = result["ports"][use["position"]]
                    check(port["goal"] == row["goal"] and not port["live"], "ports",
                          "Rebuild the ordered unresolved positions.")
                    port.update(group=group, matching_requests=direct, eligible=use["schedulable"])
    return dict(client=client, goal=clients[client]["goal"], route=result)


def live_rows(doc):
    view = doc["view"]
    reader = key([view[n] for n in ("run", "consumer", "purpose", "theory")])
    return method_work.current_rows(view["current"], reader, view["signature"])[1]


def observations(doc):
    """Group by typed heads and exact profile. Keep the full ordered prerequisite vector."""
    live = live_rows(doc)
    buckets = defaultdict(list)
    skipped = defaultdict(int)
    for version, row in sorted(live.items()):
        if not row["earlier"]:
            continue
        sources = [live[k] for k in row["earlier"]]
        if len(sources) > 16 or any(s["profile"] != row["profile"] for s in sources):
            skipped["port-count-or-profile"] += 1
            continue
        ports = [s["goal"] for s in sources]
        signature = key([row["profile"], row["goal"][0], [p[0] for p in ports]])
        buckets[signature].append(dict(reference=version, profile=row["profile"], goal=row["goal"], ports=ports))
    return buckets, skipped


def discover(doc):
    """One hypothesis per comparable group. No cherry-picking subgroups after seeing a probe."""
    buckets, skipped = observations(doc)
    view = doc["view"]
    candidates = {}
    cut = key(doc)
    for rows in buckets.values():
        if len({key(r["goal"]) for r in rows}) < 2:
            skipped["single-goal"] += len(rows)
            continue
        if len(rows) > 32:
            skipped["over-32-examples"] += len(rows)
            continue
        task = dict(schema=proof_structures.SCHEMA, provider=view["provider"],
                    signature=view["signature"], examples=rows, probes=[])
        result = proof_structures.propose(task, view["provider"])
        if result["reason"] != "requires-proof":
            skipped[result["reason"]] += len(rows)
            continue
        identity = key([SCHEMA, cut, result["source"], result["pattern"]])
        candidates[identity] = (rows, result)
    return candidates, dict(skipped)


def catalog(doc, offset, limit):
    candidates, skipped = discover(doc)
    rows = [dict(pattern=name, examples=len(records), ports=len(result["pattern"]["ports"]),
                 symbols=result["symbols"]) for name, (records, result) in sorted(candidates.items())]
    return dict(skipped_rows=skipped, **page(rows, offset, limit))


def recover(old, pattern):
    """Reconstruct each entire example with the same bindings across all slots."""
    candidates, _ = discover(old)
    check(pattern in candidates, "pattern", "Choose an ID from discover on the earlier input.")
    rows, proposal = candidates[pattern]
    sig = old["view"]["signature"]
    rule = proposal["pattern"]
    # Recheck every observed argument with the same shared environment, including repeats.
    for row in rows:
        env = {}
        check(match(sig, rule["conclusion"], row["goal"], env)
              and [fill(term, env) for term in rule["ports"]] == row["ports"],
              "recovery", "Require exact reconstruction of every original application.")
    return rows, proposal


def reuse(old, doc, plan, pattern, client):
    """Recover the candidate from the earlier cut before matching the later question."""
    rows, proposal = recover(old, pattern)
    rule = proposal["pattern"]
    live = live_rows(doc)
    check(all(r["reference"] in live for r in rows), "examples",
          "Recover withdrawn or dependent inputs under fresh versions, then rediscover.")
    clients = plan["projection"]["clients"]
    check(client in clients, "client", "Use a visible receiving request at the later cut.")
    target = clients[client]
    sig = doc["view"]["signature"]
    answer = dict(pattern=pattern, client=client, recovery_count=len(rows),
                  already_requested=client in old["questions"],
                  repeats_goal=any(r["goal"] == target["goal"] for r in rows))
    if target["profile"] != rows[0]["profile"]:
        return dict(answer, reason="different-receiver-contract")
    env = {}
    if not match(sig, rule["conclusion"], target["goal"], env):
        return dict(answer, reason="shape-or-shared-witness")
    ports = [fill(term, env) for term in rule["ports"]]
    for i, port in enumerate(ports):
        parse(sig, port, f"ports[{i}]")
    # An existing, independently supplied method can have exactly this particular application.
    # Match the full ordered list, not a subset, and keep its original replay reason.
    offers = [dict(method=o["method"], reason=o["reason"], required=o["required"]) for o in target["offers"]
              if "ports" in o and [p["goal"] for p in o["ports"]] == ports]
    return dict(answer, reason="requires-proof", proposed_ports=ports, bindings=[
        dict(variable=k, value=v) for k, v in sorted(env.items())], matching_instances=offers)


def comparable(offer):
    # A method's port order and selection matter. Independent alternatives within
    # a position can arrive in any topological order.
    record = {k: v for k, v in offer.items() if k not in ("at", "scope")}
    if "ports" in record:
        record["ports"] = [dict(p, alternatives=sorted(p["alternatives"])) for p in record["ports"]]
    return record


def difference(old, current, alerts):
    """Compare complete offers, accounting separately for expiry and version changes."""
    changed = []
    for alert in alerts:
        client = alert["client"]
        left = old["projection"]["clients"].get(client, {})
        right = current["projection"]["clients"][client]
        before = {v["method"]: v for v in left.get("offers", [])}
        after = {v["method"]: v for v in right["offers"]}
        for method in sorted(before.keys() | after.keys()):
            a, b = before.get(method, {}), after.get(method, {})
            older, newer = comparable(a), comparable(b)
            if older != newer:
                fields = sorted(k for k in older.keys() | newer.keys() if older.get(k) != newer.get(k))
                changed.append(dict(client=client, method=method, before=a.get("reason"),
                                    after=b.get("reason"), fields=fields))
    return dict(recheck=sorted(current["projection"]["clients"]), changed=changed)


def load(inputs, path, digest, released):
    pin(digest, "pin")
    raw = inputs.read(path, frontier_plan.MAX_INPUT, "input", digest)
    doc = decode(raw, "input")
    plan, identities, _ = frontier_plan.prepare(doc, released)
    return doc, plan, identities


def run(args, released, inputs):
    if args.action == "example":
        return example(released, args.later)
    doc, plan, identities = load(inputs, args.input, args.pin, released)
    result = dict(schema=SCHEMA, provider=released, input=args.pin, state="proposal", scope=SCOPE,
                  authority="none", required=plan["projection"]["required"])
    if args.action == "queue":
        return dict(result, **page(queue(plan), args.offset, args.limit))
    if args.action == "group":
        return dict(result, **group_details(plan, args.group, args.offset, args.limit))
    if args.action == "chain":
        return dict(result, **chain(plan, args.client, args.method))
    if args.action == "discover":
        return dict(result, **catalog(doc, args.offset, args.limit))
    if args.action == "pattern":
        rows, proposal = recover(doc, args.pattern)
        return dict(result, pattern=args.pattern, rule=proposal["pattern"], profile=rows[0]["profile"],
                    recovery=proposal["recovery"], signatures=key(doc["view"]["signature"]),
                    reason="requires-proof")
    old, previous, prior = load(inputs, args.prior, args.prior_pin, released)
    alerts = frontier_plan.advance(old, doc)
    for name in prior.keys() & identities.keys():
        old_id, state = prior[name]
        new_id, current = identities[name]
        check(old_id == new_id and (state != "withdrawn" or current == "withdrawn"), "version",
              "Assign a fresh version to changed or reinstated material.")
    result["prior"] = args.prior_pin
    if args.action == "changes":
        return dict(result, **difference(previous, plan, alerts))
    return dict(result, **reuse(old, doc, plan, args.pattern, args.client))


def main():
    cli = GateParser(description=__doc__, allow_abbrev=False)
    cmds = cli.add_subparsers(dest="action", required=True)
    cmds.add_parser("example", allow_abbrev=False).add_argument("--later", action="store_true")
    for name in ("queue", "group", "chain", "discover", "pattern", "reuse", "changes"):
        p = cmds.add_parser(name, allow_abbrev=False)
        p.add_argument("--input", required=True, type=Path, help="Reviewed local frontier manifest")
        p.add_argument("--pin", required=True, help="SHA-256 of the exact input bytes")
        if name in ("queue", "group", "discover"):
            p.add_argument("--offset", type=int, default=0)
            p.add_argument("--limit", type=int, default=5)
        if name == "group":
            p.add_argument("--group", required=True)
        if name in ("reuse", "chain"):
            p.add_argument("--client", required=True)
        if name == "chain":
            p.add_argument("--method")
        if name in ("changes", "reuse"):
            p.add_argument("--prior", required=True, type=Path)
            p.add_argument("--prior-pin", required=True)
        if name in ("pattern", "reuse"):
            p.add_argument("--pattern", required=True)
    args = cli.parse_args()
    inputs = Inputs()
    try:
        release = frontier.installed()
        data = run(args, release, inputs)
        inputs.recheck()
        check(frontier.installed() == release, "provider", "Restart on one immutable installation.")
        print(encode(data).decode())
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError) as error:
        reason = str(error).removesuffix(" Rerun engine_read.py read.")
        cli.exit(2, f"investigate.py {args.action}: {reason}\n")


if __name__ == "__main__":
    main()
