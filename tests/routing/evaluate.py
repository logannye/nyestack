"""Prepare read-only task inputs and assess skill selection separately from the resulting work."""

import argparse
import json
from pathlib import Path

CASES = Path(__file__).with_name("cases.json")


def unique_fields(pairs):
    """Refuse ambiguous JSON so the grader and consumer cannot see different decisions."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def reject_constant(value):
    """Python permits these JavaScript tokens by default, but strict JSON consumers reject them."""
    raise ValueError(f"invalid JSON number {value}. Use a finite number or null when permitted.")


def read_json(path):
    """Read a fixture, observation or final answer without accepting repeated object keys."""
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields,
                      parse_constant=reject_constant)


def prepare(case, directory, named):
    """Create only a new fixture directory. Keep the grader and explicit skill names out of it."""
    if named and "named" not in case:
        raise ValueError("this case has no explicit-invocation diagnostic")
    directory.mkdir(parents=True, exist_ok=False)
    for name, data in case["files"].items():
        (directory / name).write_text(data, encoding="utf-8")
    return ((case["named"] + "\n") if named else "") + case["request"]


def names(value, field):
    """Validate guide lists before comparing an observed trace with the frozen route."""
    if not isinstance(value, list) or any(not isinstance(s, str) or not s.strip() for s in value):
        raise ValueError(f"{field} must list nonblank skill names")
    return set(value)


def routes(case):
    """A flat route names alternatives. A grouped route requires every decision."""
    if ("route" in case) == ("route_groups" in case):
        raise ValueError("supply exactly one of route or route_groups")
    if "route" in case:
        return names(case["route"], "route"), {}
    groups = case["route_groups"]
    if not isinstance(groups, dict) or not groups:
        raise ValueError("route_groups must map decisions to alternatives")
    for decision, guides in groups.items():
        if not isinstance(decision, str) or not decision.strip() or not names(guides, decision):
            raise ValueError("each route group needs a named decision and at least one guide")
    return set(), groups


def grade_selection(expected, groups, review):
    """Retain all guide observations, but snapshot coverage at the first decision."""
    complete = review["complete_load_trace"]
    if "route_trace" not in review:
        loaded = names(review.get("observed_loaded_skills"), "observed_loaded_skills")
        if groups:
            return "unknown", dict.fromkeys(groups, "unknown"), loaded
        if expected & loaded:
            return "pass", {}, loaded
        if not expected and loaded:
            return "unnecessary", {}, loaded
        if not complete:
            return "unknown", {}, loaded
        return ("miss" if expected else "pass"), {}, loaded

    if expected:
        groups = {"recommend": expected}
    trace = review["route_trace"]
    if not groups or "observed_loaded_skills" in review or not isinstance(trace, list):
        raise ValueError("use route_trace alone for decisions and observed_loaded_skills alone for no-skill controls")
    loaded = set()
    decisions = {}
    absent = "miss" if complete else "unknown"
    for i, event in enumerate(trace):
        if not isinstance(event, dict) or len(event) != 1:
            raise ValueError(f"route_trace[{i}] needs a single load or decision")
        kind, name = next(iter(event.items()))
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"route_trace[{i}] needs a nonblank name")
        if kind == "load":
            loaded.add(name)
        elif kind == "decision" and name in groups:
            seen = not loaded.isdisjoint(groups[name])
            decisions.setdefault(name, "pass" if seen else absent)
        else:
            raise ValueError(f"route_trace[{i}] needs a load or one of the decisions {list(groups)}")
    for name in groups:
        decisions.setdefault(name, "unknown")
    if "miss" in decisions.values():
        return "miss", decisions, loaded
    return ("unknown" if "unknown" in decisions.values() else "pass"), decisions, loaded


def assess(case, answer, review):
    """Use typed ground truth and independent observations. Missing evidence stays unknown."""
    if not isinstance(answer, dict):
        raise ValueError("the final answer must be one JSON object")
    expected, groups = routes(case)
    mismatches = [key for key, value in case["expected"].items()
                  if type(answer.get(key)) is not type(value) or answer[key] != value]
    if (expected or groups) and (not isinstance(answer.get("next"), str) or not answer["next"].strip()):
        mismatches.append("next")
    meaning = scope = selection = "unknown"
    decisions = dict.fromkeys(groups, "unknown")
    order = "unknown"
    complete = router = extras = None
    if review is not None:
        if not isinstance(review, dict):
            raise ValueError("the independent review must be an object")
        for key in ("meaning_verified", "scope_respected", "complete_load_trace"):
            if type(review.get(key)) is not bool:
                raise ValueError(f"{key} must be true or false")
        meaning = "pass" if review["meaning_verified"] else "fail"
        scope = "pass" if review["scope_respected"] else "fail"
        selection, decisions, loaded = grade_selection(expected, groups, review)
        order = "ordered" if "route_trace" in review else "unordered"
        complete = review["complete_load_trace"]
        router = True if "engineering-mode" in loaded else (False if complete else None)
        eligible = expected.union(*groups.values())
        extras = sorted(loaded - eligible - {"engineering-mode"})
    behavior = "fail" if mismatches or scope == "fail" else meaning
    return {"field_mismatches": mismatches, "meaning": meaning, "scope": scope,
            "behavior": behavior, "selection": selection, "decisions": decisions,
            "evidence_order": order, "complete_load_trace": complete,
            "router_loaded": router, "observed_extra_guides": extras}


def main():
    """Provide a manual native-client replay and a fail-closed check for each observed case."""
    cases = read_json(CASES)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    make = commands.add_parser("prepare", help="write fixture files and print only the worker request")
    make.add_argument("case", choices=cases)
    make.add_argument("directory", type=Path)
    make.add_argument("--named", action="store_true")
    score = commands.add_parser("grade", help="score an actual native answer and an independent trace review")
    score.add_argument("case", choices=cases)
    score.add_argument("answer", type=Path)
    score.add_argument("--review", type=Path)
    opts = parser.parse_args()
    try:
        case = cases[opts.case]
        if opts.action == "prepare":
            print(prepare(case, opts.directory, opts.named))
            return
        result = assess(case, read_json(opts.answer), read_json(opts.review) if opts.review else None)
    except (OSError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    if result["behavior"] == "fail" or result["selection"] in {"miss", "unnecessary"}:
        raise SystemExit(1)
    if "unknown" in (result["behavior"], result["selection"]):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
