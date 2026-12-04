#!/usr/bin/env python3
"""Summarize independently graded workflow attempts against a frozen list of eligible cases."""

import argparse
from collections import Counter
import json
from pathlib import Path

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


def main():
    """Read one trial arm from two explicit files. Invalid accounting yields no report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path, help="Frozen JSON array of eligible case IDs")
    parser.add_argument("attempts", type=Path, help="JSON array of independently graded attempt records")
    args = parser.parse_args()
    try:
        cases, attempts = (json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique_fields) for p in (args.cases, args.attempts))
        result = summarize(cases, attempts)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Invalid trial record: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
