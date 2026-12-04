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


def read_json(path):
    """Read a fixture, observation or final answer without accepting repeated object keys."""
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def prepare(case, directory, named):
    """Create only a new fixture directory. Keep the grader and explicit skill names out of it."""
    if named and "named" not in case:
        raise ValueError("this case has no explicit-invocation diagnostic")
    directory.mkdir(parents=True, exist_ok=False)
    for name, data in case["files"].items():
        (directory / name).write_text(data, encoding="utf-8")
    return ((case["named"] + "\n") if named else "") + case["request"]


def assess(case, answer, review):
    """Use typed ground truth and independent observations. Missing evidence stays unknown."""
    if not isinstance(answer, dict):
        raise ValueError("the final answer must be one JSON object")
    mismatches = [key for key, value in case["expected"].items()
                  if type(answer.get(key)) is not type(value) or answer[key] != value]
    if case["route"] and (not isinstance(answer.get("next"), str) or not answer["next"].strip()):
        mismatches.append("next")
    behavior = "fail" if mismatches else "unknown"
    selection = "unknown"
    if review is not None:
        if not isinstance(review, dict):
            raise ValueError("the independent review must be an object")
        for key in ("meaning_verified", "scope_respected", "complete_load_trace"):
            if type(review.get(key)) is not bool:
                raise ValueError(f"{key} must be true or false")
        loaded = review.get("observed_loaded_skills")
        if not isinstance(loaded, list) or any(not isinstance(s, str) or not s for s in loaded):
            raise ValueError("observed_loaded_skills must list names with direct read evidence")
        if not mismatches:
            behavior = "pass" if review["meaning_verified"] and review["scope_respected"] else "fail"
        expected = set(case["route"])
        if expected.intersection(loaded):
            selection = "pass"
        elif not expected and loaded:
            selection = "unnecessary"
        elif review["complete_load_trace"]:
            selection = "miss" if expected else "pass"
    return {"field_mismatches": mismatches, "behavior": behavior, "selection": selection}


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
