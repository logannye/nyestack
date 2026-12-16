"""Reconstruct an authorized paired loss diagnostic and compare the exact controlled exhibit."""

from fractions import Fraction
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parents[1] / "audit-paper-claims/scripts/check_research.py"
S = run_path(str(HERE / "knowledge_store.py"))
need, fields, short = S["need"], S["fields"], S["short"]
parse, sha, encode = S["parse"], S["sha"], S["encode"]
NAMES = ("study", "data", "protocol", "custody")


def timeline(meta, spec, record, project, audience):
    fields(meta, "version permission window unit population excluded split looks attempts uncertainty inference history clock",
           "custody")
    need(type(meta["version"]) is int and meta["version"] == 1, "custody", "select version 1")
    permission = meta["permission"]
    fields(permission, "project basis purpose audience", "permission")
    need((permission["project"], permission["audience"], permission["purpose"]) == (project, audience, "diagnostic"),
         "permission", "obtain approval for this project, purpose and audience before use")
    for label in ("unit", "clock"):
        short(meta[label], label)
    short(permission["basis"], "permission.basis")
    need(meta["inference"] == "descriptive only"
         and meta["uncertainty"] == "paired differences, delete one case and equal group weighting",
         "inference", "use the registered sensitivity analysis without an inferential promotion")
    interval = meta["window"]
    need(type(interval) is list and len(interval) == 2 and all(type(i) is int for i in interval)
         and 0 < interval[0] < interval[1], "window", "supply ordered positive measurement ticks")
    start, end = interval
    population = meta["population"]
    need(type(population) is list and 2 <= len(population) <= 4096, "population", "declare 2 to 4096 units")
    roster, last = {}, 0
    for i, row in enumerate(population):
        where = f"population[{i}]"
        fields(row, "id source group available", where)
        unit = short(row["id"], where)
        need(unit not in roster and last < S["integer"](row["available"], where) <= start, where,
             "supply distinct units in availability order before measurement")
        last = row["available"]
        roster[unit] = {k: short(row[k], where) for k in ("group", "source")}
    fields(meta["split"], "development evaluation", "split")
    train, test = meta["split"]["development"], meta["split"]["evaluation"]
    dropped = meta["excluded"]
    need(type(train) is list and type(test) is list and len(test) >= 2 and type(dropped) is dict
         and all(short(reason, "excluded") for reason in dropped.values()), "split",
         "list ordered development, evaluation and explained exclusions")
    need([k for k in roster if k not in dropped] == train + test and set(dropped) <= roster.keys()
         and {k: roster[k] for k in test} == spec["cases"], "split",
         "reconcile the entire source roster and the paired evaluation split in order")
    seen = {roster[k]["source"] for k in train}
    need(type(meta["looks"]) is list, "looks", "preserve ordered feedback and selection history")
    last = 0
    for i, row in enumerate(meta["looks"]):
        fields(row, "tick source recipient information", f"looks[{i}]")
        tick = S["integer"](row["tick"], "look")
        need(last < tick <= end, f"looks[{i}]", "order feedback within the recorded history")
        last = tick
        for name in ("source", "recipient", "information"):
            short(row[name], name)
        seen.add(row["source"])
    need(record["exposure"]["coverage"] == meta["history"] and seen == set(record["exposure"]["seen_sources"]),
         "exposure", "disclose all development and feedback sources and the actual coverage")
    need(type(meta["attempts"]) is list and len(meta["attempts"]) == len(record["attempts"]), "attempts",
         "account for every assignment including interrupted attempts")
    last = start - 1
    for i, (planned, actual) in enumerate(zip(meta["attempts"], record["attempts"])):
        where = f"attempts[{i}]"
        fields(planned, "tick arm number", where)
        need(last < S["integer"](planned["tick"], where) <= end and type(planned["number"]) is int
             and all(planned[k] == actual[k] for k in ("arm", "number")), where,
             "restore the complete in-window order, including attempts with no result")
        last = planned["tick"]
    return test


def reconstruct(files, project, audience):
    audit = run_path(str(AUDIT))
    study, record, meta = (parse(files[k]) for k in ("study", "data", "custody"))
    audit["validate"](study)
    need(study["version"] == 2 and set(study["comparisons"]) == {"loss"}
         and set(study["artifacts"]) == {"design"}, "study", "supply one paired decimal loss comparison")
    spec = study["comparisons"]["loss"]
    metric = spec["metric"]
    need(spec["protocol"] == "design" and spec["weight"] == "case" and metric["direction"] == "lower"
         and metric["scale"] == "relative" and metric["guard_groups"] and metric["purpose"] == "diagnostic",
         "metric", "use bounded case-weighted relative loss with subgroup guards and diagnostic purpose")
    protocol = audit["digest"](["artifact", study["artifacts"]["design"], sha(files["protocol"])])
    plan = audit["plan_hash"](study, "loss", spec, {"design": protocol})
    result = audit["compare"](spec, record, plan, "loss")
    cases = timeline(meta, spec, record, project, audience)
    # Independently recompute from individual score pairs and reconcile the original research checker.
    values = {e["arm"]: (i, e["outcome"]) for i, e in enumerate(record["attempts"]) if e["outcome"] != "interrupted"}
    b, c = values[spec["baseline"]], values[spec["candidate"]]
    rows, effects, groups = [], [], {}
    for case in cases:
        ref, new = Fraction(b[1][case]), Fraction(c[1][case])
        need(min(ref, new) >= 0, case, "reconcile negative losses")
        delta = new - ref
        group = spec["cases"][case]["group"]
        groups.setdefault(group, []).append(delta)
        effects.append(delta)
        rows.append({"case": case, "group": group, "baseline": str(ref), "candidate": str(new),
                     "delta": str(delta), "source": spec["cases"][case]["source"],
                     "cells": [f"/attempts/{i}/outcome/{case}" for i in (b[0], c[0])]})
    total = sum(effects)
    n = len(rows)
    baseline = sum(Fraction(r["baseline"]) for r in rows) / n
    means = {k: sum(v) / len(v) for k, v in groups.items()}
    adverse = sorted(k for k, v in means.items() if v > 0)
    gain = -total / n / baseline
    met = gain >= Fraction(metric["margin"]) and not adverse
    balanced = sum(means.values()) / len(means)
    expected = {"case": str(total / n), "group": str(balanced), "baseline": str(baseline),
                "candidate": str(baseline + total / n), "regressions": adverse,
                "criterion": "met" if met else "missed", "by_group": {k: str(v) for k, v in means.items()}}
    need(all(v == result[k] for k, v in expected.items()), "loss", "resolve disagreement between the two calculations")
    verb = "fell" if gain >= 0 else "rose"
    statement = f"Mean loss {verb} {abs(gain * 100)}%"
    if adverse:
        statement += " but " + ("family " if len(adverse) == 1 else "families ") + ", ".join(adverse) + " regressed"
    wording = {"table": {"text": statement + ".", "uses": ["design", "loss"]},
               "decision": {"text": f"The revision {result['criterion']} its diagnostic criterion.", "uses": ["table"]}}
    need(study["claims"] == wording, "claims", f"restore only the supported descriptive wording {wording}")
    leave_out = {case: str((total - d) / (n - 1)) for case, d in zip(cases, effects)}
    return {"strength": "descriptive", "inputs": {k: sha(files[k]) for k in NAMES}, "row_count": n, "rows": rows,
            "analysis": result, "relative_gain": str(gain), "group_sizes": {k: len(v) for k, v in groups.items()},
            "uncertainty": {"delete_one_case_delta": leave_out, "equal_group_delta": str(balanced),
                            "population_interval": None, "reason": "Sensitivity on the observed roster only."},
            "attempts": meta["attempts"], "looks": meta["looks"], "window": meta["window"],
            "exclusions": meta["excluded"], "wording": wording, "audience": audience,
            "unresolved": ["independent confirmation", "causal effect", "adoption", "generalization"]}


def check(files, project, audience):
    fields(files, "study data protocol custody exhibit", "study.files")
    verified = reconstruct(files, project, audience)
    need(encode(parse(files["exhibit"])) == encode(verified), "exhibit",
         "rebuild the table, uncertainty and wording from the pinned ordered observations")
    return verified


def main():
    p = run_path(str(HERE / "gate_arguments.py"))["GateParser"](description=__doc__, allow_abbrev=False)
    for name in NAMES:
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--exhibit", type=Path, help="compare with a proposed exhibit, otherwise print a reconstruction")
    p.add_argument("--project", required=True)
    p.add_argument("--audience", required=True)
    a = p.parse_args()
    try:
        files = {k: S["read"](getattr(a, k)) for k in NAMES}
        if a.exhibit:
            result = check({**files, "exhibit": S["read"](a.exhibit)}, a.project, a.audience)
        else:
            result = reconstruct(files, a.project, a.audience)
        print(encode(result).decode("ascii"))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.error(f"NYE-STUDY-01 {exc}. Hold this claim and repeat the study check.")


if __name__ == "__main__":
    main()
