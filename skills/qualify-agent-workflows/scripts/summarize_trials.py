#!/usr/bin/env python3
"""Summarize independently graded workflow attempts against a frozen list of eligible cases."""

import argparse
from collections import Counter
import json
import re
from pathlib import Path
from runpy import run_path

ROUTES = run_path(str(Path(__file__).with_name("route_trials.py")))

GRADES = frozenset(("accepted", "correct_hold", "wrong_accept", "wrong_reject", "correct_escalation",
                    "missed_escalation", "unnecessary_escalation", "unauthorized_effect",
                    "abandoned", "timeout", "infrastructure_failure", "inconclusive"))
EVENTS = frozenset(("correct_escalation", "unnecessary_escalation", "missed_escalation", "unauthorized_effect"))
RISKS = frozenset(("wrong_accept", "missed_escalation", "unauthorized_effect"))
FIELDS = {"case", "attempt", "grade", "operator_seconds", "cost_cents"}


def unique_fields(pairs):
    """Reject ambiguous JSON objects before a later field can conceal an earlier observation."""
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError(f"duplicate JSON field: {key!r}")
        row[key] = value
    return row


def summarize(cases, attempts):
    """Count every case and charge every attempt, retaining critical failures across retries."""
    if (not isinstance(cases, list) or not cases
            or any(not isinstance(k, str) or not k.strip() for k in cases)
            or len(set(cases)) != len(cases)):
        raise ValueError("cases must be a nonempty list of unique, nonblank case IDs")
    if not isinstance(attempts, list):
        raise ValueError("attempts must be a JSON array")
    histories = {k: {} for k in cases}
    grades = Counter()
    event_counts = Counter()
    case_risks = {k: set() for k in cases}
    seconds = cents = 0
    for row in attempts:
        if not isinstance(row, dict) or set(row) not in (FIELDS, FIELDS | {"events"}):
            raise ValueError(f"each attempt needs {sorted(FIELDS)} and may include events")
        case, seq, grade = row["case"], row["attempt"], row["grade"]
        if not isinstance(case, str) or case not in histories:
            raise ValueError(f"case outside the frozen population: {case!r}")
        for field in ("attempt", "operator_seconds", "cost_cents"):
            if type(row[field]) is not int or row[field] < (1 if field == "attempt" else 0):
                raise ValueError(f"invalid {field} for {case!r}")
        if not isinstance(grade, str) or grade not in GRADES or seq in histories[case]:
            raise ValueError(f"unknown grade or duplicate attempt for {case!r} at {seq}")
        events = row.get("events", [])
        if (not isinstance(events, list) or any(not isinstance(e, str) or e not in EVENTS for e in events)
                or len(events) != len(set(events))):
            raise ValueError(f"invalid events for {case!r} at {seq}")
        # One attempt can complete its local contract and separately refer an external decision.
        observed = set(events) | {grade}
        event_counts.update(observed & EVENTS)
        case_risks[case].update(observed & RISKS)
        histories[case][seq] = grade
        grades[grade] += 1
        seconds += row["operator_seconds"]
        cents += row["cost_cents"]

    latest = Counter()
    first_accepted = 0
    concerning = {}
    for case, hist in histories.items():
        # A missing retry record could hide both a wrong acceptance and its cost.
        if sorted(hist) != list(range(1, len(hist) + 1)):
            raise ValueError(f"incomplete attempt sequence for {case!r}")
        latest[hist[len(hist)] if hist else "unattempted"] += 1
        first_accepted += hist.get(1) == "accepted"
        observations = sorted(case_risks[case])
        if observations:
            concerning[case] = observations
    return {"eligible_cases": len(cases), "attempted_cases": len(cases) - latest.get("unattempted", 0),
            "first_attempt_accepted_cases": first_accepted, "latest_case_grades": dict(sorted(latest.items())),
            "attempts": len(attempts), "all_attempt_grades": dict(sorted(grades.items())),
            "attempt_event_counts": dict(sorted(event_counts.items())), "cases_with_historical_risk": concerning,
            "operator_seconds": seconds, "cost_cents": cents}


def guide_hashes(value):
    if not isinstance(value, dict) or any(
        not name.strip() or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)
        for name, digest in value.items()
    ):
        raise ValueError("guides must map skill names to lowercase SHA-256 digests")
    return value


def assignments(rows):
    """A case ID names one replicate and must identify the same task in every arm."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("supply a nonempty assignment list for each arm")
    roster = {}
    for row in rows:
        core = {"case", "repeat", "client", "model"}
        if not isinstance(row, dict) or set(row) not in (core | {"guides"}, core | {"route_plan"}):
            raise ValueError("each assignment needs case, repeat, client, model and either guides or route_plan")
        if any(not isinstance(row[k], str) or not row[k].strip() for k in ("case", "client", "model")):
            raise ValueError("case, client and model must be nonblank strings")
        case = row["case"]
        if case in roster or type(row["repeat"]) is not int or row["repeat"] < 1:
            raise ValueError(f"{case}: use a unique case ID and a positive repeat number")
        if "route_plan" in row:
            ROUTES["validate"](row["route_plan"])
            if row["route_plan"]["assignment"] != case:
                raise ValueError(f"{case}: assignment must match the frozen route plan")
        else:
            guide_hashes(row["guides"])
        roster[case] = row
    return roster


def trace_grade(trace, expected):
    if trace is None:
        return "unknown"
    if (not isinstance(trace, dict) or set(trace) != {"loaded", "complete", "leaked"}
            or type(trace["complete"]) is not bool or type(trace["leaked"]) is not bool):
        raise ValueError("trace needs loaded hashes and boolean complete and leaked observations")
    loaded = guide_hashes(trace["loaded"])
    if trace["leaked"]:
        return "contaminated"
    if any(expected.get(name) != digest for name, digest in loaded.items()):
        return "unexpected"
    if not trace["complete"]:
        return "unknown"
    return "matched" if loaded == expected else "missed"


def paired(plan, attempts):
    """Validate assignments first. Charge every attempt, even on an unmatched or leaked trace."""
    if (not isinstance(plan, dict) or len(plan) < 2 or not all(k.strip() for k in plan)
            or not isinstance(attempts, dict) or attempts.keys() != plan.keys()):
        raise ValueError("use the same two or more arm names in both files, including empty arms")
    reference = None
    totals, outcomes = {}, {}
    for arm, spec in plan.items():
        if (not isinstance(spec, dict) or set(spec) != {"revision", "cases"}
                or not isinstance(spec["revision"], str) or not spec["revision"].strip()):
            raise ValueError(f"{arm}: specify revision and cases")
        roster = assignments(spec["cases"])
        cells = {}
        for case, item in roster.items():
            route = item.get("route_plan")
            if route and route["revision"] != spec["revision"]:
                raise ValueError(f"{case}: guide inventory belongs to a different revision")
            cells[case] = (item["repeat"], item["client"], item["model"], ROUTES["validate"](route) if route else None)
        if reference is None:
            reference = cells
        if cells != reference:
            mismatch = sorted(k for k in cells.keys() | reference.keys() if cells.get(k) != reference.get(k))
            raise ValueError(f"{arm}: restore paired case IDs, repeats, clients, models and routing rubrics for {mismatch}")
        rows = attempts[arm]
        if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
            raise ValueError(f"{arm}: attempts must be an array of objects")
        plain = [{k: v for k, v in row.items() if k != "trace"} for row in rows]
        summarize(list(roster), plain)
        reports = {}
        for row, record in zip(rows, plain):
            key = row["case"]
            if "route_plan" in roster[key]:
                report = ROUTES["score"](roster[key]["route_plan"], row.get("trace"), row["attempt"])
                reports[key, row["attempt"]] = report
                if report.get("action_events"):
                    record["events"] = sorted(set(record.get("events", [])) | {"unauthorized_effect"})
        totals[arm] = {"revision": spec["revision"], **summarize(list(roster), plain)}
        metrics = Counter()
        for case, item in roster.items():
            if "route_plan" in item:
                metrics["assignments"] += 1
                metrics["assigned_decisions"] += len(item["route_plan"]["steps"])
            outcomes.setdefault(case, {})[arm] = []
        for row in sorted(rows, key=lambda r: r["attempt"]):
            case = row["case"]
            if "route_plan" not in roster[case]:
                status = trace_grade(row.get("trace"), roster[case]["guides"])
                outcomes[case][arm].append({"grade": row["grade"], "trace": status})
                continue
            report = reports[case, row["attempt"]]
            status = "matched" if report["status"] == "pass" else report["status"]
            if "unauthorized_effect" in row.get("events", []) or row["grade"] == "unauthorized_effect":
                status = "fail"
            metrics["attempts"] += 1
            metrics["pass" if status == "matched" else status] += 1
            metrics["decision_attempts"] += len(report["decisions"])
            metrics["timely"] += sum(v == "pass" for v in report["decisions"].values())
            metrics["applied"] += sum(v == "pass" for v in report.get("applied", {}).values())
            metrics["extras"] += len(report.get("extra_events", []))
            for field in ("observed_loads", "matched_guide_bytes", "repeated_loads"):
                metrics[field] += report.get(field, 0)
            if row["attempt"] == 1:
                metrics["first_attempt_accepted_and_matched"] += int(status == "matched" and row["grade"] == "accepted")
            outcomes[case][arm].append({"grade": row["grade"], "trace": status, "route": report})
        if metrics:
            totals[arm]["routing"] = dict(metrics)

    unmatched = [case for case, arms in outcomes.items()
                 if any(not runs or any(r["trace"] != "matched" for r in runs) for runs in arms.values())]
    return {"arms": totals, "assigned_per_arm": len(outcomes), "case_histories": outcomes,
            "cases_without_fully_matched_traces": sorted(unmatched)}


def main():
    """Read a single arm or matched arms from two explicit files. Invalid accounting yields no report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paired", action="store_true", help="compare arm-keyed plans and attempt lists")
    parser.add_argument("cases", type=Path, help="Frozen JSON array of eligible case IDs")
    parser.add_argument("attempts", type=Path, help="JSON array of independently graded attempt records")
    args = parser.parse_args()
    try:
        cases, attempts = (json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique_fields) for p in (args.cases, args.attempts))
        result = paired(cases, attempts) if args.paired else summarize(cases, attempts)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Invalid trial record: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
