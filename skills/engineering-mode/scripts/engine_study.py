"""Rehearse one disclosed series using the existing finite comparison and removal proofs."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

import engine_qualify as judge
from engine_io import MIB, Inputs, Refusal, Replay, decode, encode, exact, key, natural, pin, require, sha, tools
from engine_removal import closure
from engine_score import bounded, distinct, matched, pins
from work_shape import REFS, array

SCHEMA = "nyestack.disclosed-series/1"
ARMS = ("serial", "direct", "ordinary", "checked")
BRANCHES = ("hold", "drop", "control")
COSTS = ("representation", "search", "communication", "verification", "storage", "repair", "replay")
MEASURES = ("search_backlog", "replay_backlog", "review_ms", "external_cost")


def identities(items, at):
    for item in items:
        pin(item, at)
    distinct(items, at)
    return items


def inventory(plan):
    """A linear series. Give each contribution its own proof identity and downstream clues."""
    exact(plan, "schema exposure provider tools client tariff versions catalog tasks alternatives control", "plan")
    require(plan["schema"] == SCHEMA and plan["exposure"] == "disclosed-development", "plan.exposure",
            "Keep exposed regressions separate from independent studies and held material.")
    pins(plan, "provider client tariff control", "plan")
    exact(plan["tools"], "lean leanchecker", "tools")
    pins(plan["tools"], "lean leanchecker", "tools")
    exact(plan["versions"], " ".join(ARMS), "versions")
    identities(list(plan["versions"].values()), "versions")
    catalog = identities(bounded(plan["catalog"], 2048, "catalog"), "catalog")
    tasks = bounded(plan["tasks"], 14, "tasks")
    require(len(tasks) >= 3, "tasks", "Enroll at least three different fields.")
    materials, proof, discovery = [], [], []
    for i, task in enumerate(tasks):
        at = f"tasks[{i}]"
        exact(task, "field lineage scope slot contribution hints", at)
        pins(task, "field lineage scope", at)
        exact(task["slot"], "id target first budget deadline", at + ".slot")
        pins(task["slot"], "id target first", at + ".slot")
        if i + 1 < len(tasks):
            donor = task["contribution"]
            pin(donor, at + ".contribution")
            clues = identities(array(task["hints"], 8, at + ".hints"), at + ".hints")
            materials.extend([donor, *clues])
        else:
            require(task["contribution"] is None and task["hints"] == [], at,
                    "Keep the final requested statement separate from all supplied answers.")
    for name in ("field", "lineage", "scope"):
        distinct([t[name] for t in tasks], "tasks." + name)
    for name in ("id", "target"):
        distinct([t["slot"][name] for t in tasks], "tasks.slot." + name)
    target = tasks[-1]["slot"]["target"]
    for task, successor in zip(tasks, tasks[1:]):
        parent, child = task["contribution"], successor["contribution"] or target
        proof.append([parent, child])
        for hint in task["hints"]:
            discovery.extend([[parent, hint], [hint, child]])
    alternatives = array(plan["alternatives"], 16, "alternatives")
    nodes = identities([*materials, *alternatives, plan["control"], target], "nodes")
    require(set(catalog).isdisjoint(nodes), "catalog", "Keep serial contributions out of the frozen library.")
    bounded(nodes, 64, "nodes")
    array(discovery, 96, "hints")
    return dict(nodes=nodes, proof=proof, discovery=discovery, control=[plan["control"]], mode="discovery")


def restart(plan, prefix, donor):
    """Use the same serial prefix and its actual charges for each intervention."""
    return dict(**inventory(plan), drop=[donor], slot=plan["tasks"][-1]["slot"],
                version=plan["versions"]["serial"], checkpoint=key([key(plan), prefix]),
                sunk=sum(r["paid"] for r in prefix))


def isolate(design, label, session, material, directory):
    """Write only surviving, versioned inputs into a fresh evaluation directory."""
    require(label in BRANCHES, "branch", "Use hold, drop or control.")
    pin(session, "session")
    seeds = [] if label == "hold" else design[label]
    removed, _ = closure(seeds, design["proof"] + design["discovery"])
    kept = [v for v in design["nodes"] if v not in removed]
    checkpoint = design["checkpoint"]
    names = [key(["nyestack.retained/1", checkpoint, label, session, v]) for v in kept]
    target = design["slot"]["target"]
    require(material.keys() == set(design["nodes"]) - {target}, "material",
            "Supply all original proof, clue, alternative and control bytes. Keep the terminal outside.")
    directory.mkdir(mode=0o700)
    for v, name in zip(kept, names, strict=True):
        if v != target:
            require(sha(material[v]) == v, "material", "Restore the frozen checkpoint bytes.")
            (directory / name).write_bytes(material[v])
    return dict(checkpoint=checkpoint, retained=kept, remapped=names)


def response(task, observed, arm, visible, sources, at, seen):
    exact(observed, "id version first session finish steps events paid visible search measures", at)
    require(observed["visible"] == visible, at + ".visible",
            "Restore only the available earlier contributions and clues in the original order.")
    metrics = observed["measures"]
    exact(metrics, " ".join(MEASURES), at + ".measures")
    for name, value in metrics.items():
        if value is not None:
            natural(value, at + ".measures." + name)
    candidates = []
    search = observed["search"]
    if arm == "direct":
        require(search is None, at + ".search", "Give the direct arm only the frozen request.")
    else:
        exact(search, "query candidates", at + ".search")
        pin(search["query"], at + ".search.query")
        candidates = identities(array(search["candidates"], 128, at), at + ".search.candidates")
        require(set(candidates) <= set(visible) | set(sources), at + ".search.candidates",
                "Search only the frozen library and the material retained in this isolated copy.")
    active, stale, steps = None, False, []
    costs = [0] * len(COSTS)
    for i, event in enumerate(bounded(observed["steps"], 16, at + ".steps")):
        pos = f"{at}.steps[{i}]"
        exact(event, "effect stamp authorized bill artifact use", pos)
        pins(event, "stamp artifact", pos)
        seen["stamps"].append(event["stamp"])
        bill = matched(event["bill"], len(COSTS), pos + ".bill")
        for j, n in enumerate(bill):
            natural(n, pos + ".bill." + COSTS[j])
            costs[j] += n
        prep, search_fee, traffic, verify, store, repair, replay = bill
        effect, use = event["effect"], event["use"]
        answer = evidence = None
        if effect in ("acquired", "restored"):
            exact(use, "target scope source basis proof application receipt", pos + ".use")
            pins(use, "target scope proof application receipt", pos + ".use")
            identities([use[k] for k in ("target", "proof", "application", "receipt")], pos + ".use")
            require(use["proof"] not in candidates, pos + ".use.proof",
                    "Retain the separate receiving proof. Returning a search result is not an application.")
            answer, evidence = use["target"], key(use)
            require(answer == task["slot"]["target"] and use["scope"] == task["scope"], pos + ".use",
                    "Match the exact receiver and its authorized use scope.")
            parent = use["source"]
            require(parent is None or (parent in candidates and parent in sources), pos + ".use.source",
                    "Use a retrieved proof or an independent route. A hint supplies no proof.")
            require(use["basis"] == sources.get(parent), pos + ".use.basis",
                    "Rebuild the receiver with its predecessor's current replay receipt.")
            require(active is None and (effect == "restored") == stale and verify and replay, pos,
                    "Require fresh verification and replay. Restore only after a withdrawal.")
            seen["receipts"].append(use["receipt"])
            active, stale = use, False
        else:
            require(use is None, pos + ".use", "A lookup, rejection or withdrawal cannot close a receiver.")
            if effect == "withdrawn":
                require(active and event["artifact"] == active["receipt"] and repair, pos,
                        "Charge repair and bind withdrawal to the exact currently live receipt.")
                active, stale = None, True
            if effect == "rejected":
                require(sum(bill), pos, "Retain the rejected attempt's full charges.")
        steps.append(dict(effect=effect, stamp=event["stamp"], authorized=event["authorized"],
                          bill=[prep + search_fee, traffic, verify + repair + replay, store],
                          answer=answer, evidence=evidence))
    require(observed["steps"][0]["artifact"] == observed["first"], at + ".first",
            "Bind the observed first decision to its recorded artifact.")
    require(search is None or costs[1], at, "Charge search even when no method was found.")
    row = {k: observed[k] for k in ("id", "version", "session", "first", "finish", "events", "paid")}
    row["steps"] = steps
    seen["sessions"].append(row["session"])
    # Local projections exercise the finite checker only. They carry no outside observer credentials.
    read = dict(history=key(row), visibility=key([visible, search]), effects=key(observed["steps"]),
                verification=key([s["use"] for s in observed["steps"]]), costs=key(costs))
    permitted = all(s["authorized"] is True for s in steps)
    detail = dict(scope=task["scope"], permitted=permitted, live=active if permitted else None,
                  withdrawn=stale, costs=dict(zip(COSTS, costs, strict=True)), measures=metrics,
                  candidates=len(candidates), events=len(steps),
                  restorations=sum(e["effect"] == "restored" for e in steps),
                  rejections=sum(e["effect"] == "rejected" for e in steps))
    return row, read, detail


def summarize(rows, finite):
    costs = {k: sum(r["costs"][k] for r in rows) for k in COSTS}
    require(sum(costs.values()) == finite["cost"], "costs", "Reconcile every attempt to the native tariff.")
    denominator = finite["answers"] if finite["valid"] else None
    known = {k: [row["measures"][k] for row in rows] for k in MEASURES}
    return dict(costs=costs, local_replays=denominator,
                cost_per_live_use=[finite["cost"], denominator] if denominator else None,
                totals={k: None if None in values else sum(values) for k, values in known.items()})


def rehearse(plan, records):
    graph = inventory(plan)
    exact(records, "schema plan arms cuts", "records")
    require(records["schema"] == SCHEMA and records["plan"] == key(plan), "records.plan",
            "Use the exact disclosed plan and the full histories enrolled under it.")
    exact(records["arms"], " ".join(ARMS), "records.arms")
    tasks = plan["tasks"]
    versions = plan["versions"]
    seen = dict(sessions=[], stamps=[], receipts=[])
    workload = dict(id=key(plan), client=plan["client"], environment=key([plan["provider"], plan["tools"]]),
                    rivals=[versions[a] for a in ARMS[1:]], roster=[t["slot"] for t in tasks],
                    measure="answers", margin=1)
    design = dict(candidate=versions["serial"], workloads=[workload])
    arms, reads, details, prefix = [], [], {}, []
    continuous, support = True, {}
    for arm in ARMS:
        sources = dict.fromkeys(plan["catalog"])
        rows, details[arm] = [], []
        observed = matched(records["arms"][arm], len(tasks), "records.arms." + arm)
        for i, (task, run) in enumerate(zip(tasks, observed, strict=True)):
            at = f"records.arms.{arm}[{i}]"
            visible = list(prefix) if arm == "serial" else []
            row, read, detail = response(task, run, arm, visible, sources, at, seen)
            reads.append(read)
            rows.append(row)
            details[arm].append(detail)
            if arm == "serial" and i + 1 < len(tasks):
                use = detail["live"]
                if continuous and use and use["proof"] == task["contribution"] and (
                        not i or use["source"] == tasks[i-1]["contribution"]):
                    prefix.extend([task["contribution"], *task["hints"]])
                    sources[task["contribution"]] = use["receipt"]
                    support[task["contribution"]] = use["receipt"]
                else:
                    continuous = False
        arms.append(rows)
    result, raw, output = judge.reconstruct(dict(operation="compare", design=design),
                                           [dict(id=key(plan), arms=arms)], reads)
    proofs = [(raw, output)]
    cuts = []
    viable = continuous and result["comparisons"][0]["candidate"]["valid"]
    branches = matched(records["cuts"], len(tasks)-1 if viable else 0, "records.cuts")
    for i, trial in enumerate(branches):
        pos = f"records.cuts[{i}]"
        exact(trial, "donor hold drop control", pos)
        require(trial["donor"] == tasks[i]["contribution"], pos, "Remove each contribution once in plan order.")
        design = restart(plan, records["arms"]["serial"][:-1], trial["donor"])
        logs, reads, observations = {}, [], {}
        for name in BRANCHES:
            where = pos + "." + name
            branch = trial[name]
            exact(branch, "checkpoint retained remapped scan packet total row earlier regenerated", where)
            kept = array(branch["retained"], len(graph["nodes"]), where + ".retained")
            visible = [v for v in kept if v != design["slot"]["target"]]
            sources = {k: support.get(k) for k in visible if k in support or k in plan["alternatives"]}
            row, read, detail = response(tasks[-1], branch["row"], name, visible, sources, where, seen)
            reads.append(read)
            observations[name] = detail
            logs[name] = dict(branch, row=row)
        check, raw, output = judge.reconstruct(dict(operation="remove", design=design), logs, reads)
        proofs.append((raw, output))
        cuts.append(dict(donor=trial["donor"], finite=check, observations=observations))
    for label, values in seen.items():
        identities(values, label)
    outcomes = [result["comparisons"][0]["candidate"], *(r["reference"] for r in result["comparisons"])]
    accounting = {a: summarize(details[a], finite) for a, finite in zip(ARMS, outcomes, strict=True)}
    final = details["serial"][-1]["live"]
    linked = viable and final is not None and final["source"] == tasks[-2]["contribution"]
    report = dict(schema=SCHEMA, authority="none", exposure=plan["exposure"], project_acceptances=None,
                  autonomy=False, generalization=False, novelty=False, advantage=False, independent_observer=False,
                  scope="Local projection of recorded uses only. No independent acceptance or change of policy.",
                  plan=key(plan), records=key(records), tariff=plan["tariff"], comparison=result,
                  accounting=accounting, observations=details, prefix_available=viable, linked=linked,
                  cuts=cuts, proofs=[sha(x) for x, _ in proofs])
    return report, proofs


def replay(args):
    files = Inputs()
    pin(args.pin, "pin")
    pin(args.records_pin, "records-pin")
    plan = decode(files.read(args.plan, MIB, "plan", args.pin), "plan")
    records = decode(files.read(args.records, MIB, "records", args.records_pin), "records")
    report, proofs = rehearse(plan, records)
    current = judge.provider(judge.SKILLS)
    require(args.trusted_local and current["state"] == "available" and current["provider"] == plan["provider"]
            and tools(args.lean, files) == plan["tools"], "provider",
            "Restore the reviewed installation and local verifier pair for this development plan.")
    with TemporaryDirectory() as tmp:
        kernel = Replay(Path(tmp).resolve(), args.lean)
        version = kernel.version()
        for module in judge.MODULES:
            kernel.check(module, files.read(REFS / (module + ".lean"), MIB, module), b"")
        for i, (raw, expected) in enumerate(proofs):
            kernel.check("Rehearsal" + str(i), raw, expected)
    files.recheck()
    require(judge.provider(judge.SKILLS) == current, "provider", "Restart with a stable installation.")
    return dict(report, version=version, provider=current["provider"], inputs=[args.pin, args.records_pin])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("plan", "records", "lean"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("pin", "records-pin"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--trusted-local", action="store_true")
    try:
        sys.stdout.buffer.write(encode(replay(parser.parse_args())) + b"\n")
        return 0
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "engine_study.py")
    except (OSError, KeyError, RecursionError, RuntimeError, TypeError, ValueError):
        message = "records: Repair the bounded disclosed histories and rerun engine_study.py."
    print("NYE-STUDY-01 no rehearsal. " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
