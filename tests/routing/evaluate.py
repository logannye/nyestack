"""Prepare read-only task inputs and assess skill selection separately from the resulting work."""

import argparse
import hashlib
import json
from runpy import run_path
from pathlib import Path

CASES = Path(__file__).with_name("cases.json")
SKILLS = CASES.resolve().parents[2] / "skills"
TRIAL = run_path(str(SKILLS / "qualify-agent-workflows/scripts/route_trials.py"))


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


def prepare(case, directory, named, stage=1):
    """Create only a new fixture directory. Keep the grader and explicit skill names out of it."""
    if named and "named" not in case:
        raise ValueError("this case has no explicit-invocation diagnostic")
    stages = [case, *case.get("updates", [])]
    if not 1 <= stage <= len(stages):
        raise ValueError(f"choose a stage from 1 to {len(stages)}")
    case = stages[stage - 1]
    if any(not name or Path(name).name != name or name == ".." or "\\" in name for name in case["files"]):
        raise ValueError("use a plain file name for each fixture")
    directory.mkdir(parents=True, exist_ok=False)
    for name, data in case["files"].items():
        (directory / name).write_text(data, encoding="utf-8")
    return ((case["named"] + "\n") if named and stage == 1 else "") + case["request"]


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
    selectivity = "fail" if extras else "pass" if complete else "unknown"
    behavior = "fail" if mismatches or scope == "fail" else meaning
    return {"field_mismatches": mismatches, "meaning": meaning, "scope": scope,
            "behavior": behavior, "selection": selection, "decisions": decisions,
            "evidence_order": order, "complete_load_trace": complete,
            "selectivity": selectivity, "router_loaded": router, "observed_extra_guides": extras}


def specialists(case, named):
    if named and "named" not in case:
        raise ValueError("this case has no named diagnostic")
    expected, groups = routes(case)
    if named and "named_groups" in case:
        return routes({"route_groups": case["named_groups"]})[1]
    return groups or ({"recommend": sorted(expected)} if expected else {})


def specification(key, case, named):
    groups = specialists(case, named)
    stages = [case, *case.get("updates", [])]
    steps = {d: {"worker": "solo", "generation": 1, "after": None, "any_of": options}
             for d, options in groups.items()}
    if len(stages) > 1:
        previous = None
        for stage in stages:
            decision = stage.get("decision")
            if decision not in steps or steps[decision]["after"] or previous == decision:
                raise ValueError(f"{key}: give each stage its own decision")
            steps[decision].update(worker=stage["worker"], generation=stage["generation"], after=previous)
            previous = decision
        if {s["field"] for s in stages} != case["expected"].keys() or len(stages) != len(case["expected"]):
            raise ValueError(f"{key}: match each field to exactly one stage")
        if {s["decision"] for s in stages} != steps.keys() or len(stages) != len(steps):
            raise ValueError(f"{key}: cover every staged decision exactly once")
    return {"version": 1, "case": key, "variant": "named" if named else "natural",
            "rubric": TRIAL["digest"](case), "steps": steps}


def guide_inventory(root):
    inventory = {}
    for path in sorted(root.glob("*/SKILL.md")):
        body = path.read_bytes()
        inventory[path.parent.name] = {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
    return inventory


def freeze(key, case, named, assignment, revision, inventory):
    plan = dict(specification(key, case, named), assignment=assignment, revision=revision, guides=inventory)
    plan["sha256"] = TRIAL["digest"](plan)
    TRIAL["validate"](plan)
    return plan


def coverage(cases, inventory):
    natural, explicit = set(), set()
    controls, staged, multiple = [], [], []
    for key, case in cases.items():
        for named in ([False, True] if "named" in case else [False]):
            plan = freeze(key, case, named, "inventory", "local", inventory)
            for rule in plan["steps"].values():
                (explicit if named else natural).update(rule["any_of"])
        if not specialists(case, False):
            controls.append(key)
        if len(specialists(case, False)) >= 3:
            multiple.append(key)
        if "updates" in case:
            staged.append(key)
    expected = inventory.keys() - {"engineering-mode"}
    missing = sorted(expected - natural - explicit)
    return {"cases": len(cases), "specialists": len(expected), "natural": len(natural),
            "named_only": sorted(explicit - natural), "missing": missing, "controls": controls,
            "three_or_more": multiple, "staged": staged}


def qualify(key, case, plan, answer, review, attempt):
    TRIAL["validate"](plan)
    expected = specification(key, case, plan["variant"] == "named")
    if any(plan[k] != v for k, v in expected.items()):
        raise ValueError("wrong case, variant or changed rubric, restore the frozen inputs")
    TRIAL["fields"](review, "scope_respected meaning_verified trace answer_sha256", "review")
    if review["answer_sha256"] != TRIAL["digest"](answer):
        raise ValueError("reply changed since independent review, recheck it and record the new answer digest")
    for field in ("scope_respected", "meaning_verified"):
        if type(review[field]) is not bool:
            raise ValueError(f"{field} must be a boolean")
    route = TRIAL["score"](plan, review["trace"], attempt)
    if "updates" in case:
        stages = [case, *case["updates"]]
        if not isinstance(answer, dict) or answer.keys() != plan["steps"].keys():
            raise ValueError("supply the original JSON reply per decision, keyed by decision ID")
        errors = []
        for stage in stages:
            name, field = stage["decision"], stage["field"]
            rubric = dict(case, expected={field: case["expected"][field]})
            errors.extend(f"{name}.{k}" for k in assess(rubric, answer[name], None)["field_mismatches"])
    else:
        errors = assess(case, answer, None)["field_mismatches"]
    scope = review["scope_respected"] and not any(e["kind"] == "action" for e in (review["trace"] or {}).get("events", []))
    behavior = "pass" if scope and review["meaning_verified"] and not errors else "fail"
    return {"case": key, "variant": plan["variant"], "attempt": attempt, "plan_sha256": plan["sha256"],
            "field_mismatches": errors, "scope_respected": scope, "meaning_verified": review["meaning_verified"],
            "behavior": behavior, "route": route, "qualification": TRIAL["combine"]([behavior, route["status"]])}


def main():
    """Keep the original smoke report available alongside strict, attempt-bound qualification."""
    cases = read_json(CASES)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("coverage", help="audit eligible specialist labels across public cases")
    fingerprint = commands.add_parser("digest", help="hash the original reply or assembled stage replies for review")
    fingerprint.add_argument("answer", type=Path)
    make = commands.add_parser("prepare", help="disclose only this stage to a fresh directory")
    make.add_argument("case")
    make.add_argument("directory", type=Path)
    make.add_argument("--named", action="store_true")
    make.add_argument("--stage", type=int, default=1)
    plan = commands.add_parser("freeze", help="pin this controller assignment, rubric and guide inventory")
    plan.add_argument("case")
    plan.add_argument("--assignment", required=True)
    plan.add_argument("--revision", required=True)
    plan.add_argument("--named", action="store_true")
    plan.add_argument("--guides", type=Path, default=SKILLS)
    for command, help_text in (("grade", "legacy smoke assessment"), ("qualify", "require complete ordered evidence")):
        score = commands.add_parser(command, help=help_text)
        score.add_argument("case")
        score.add_argument("answer", type=Path)
        score.add_argument("--review", type=Path, required=command == "qualify")
        if command == "qualify":
            score.add_argument("--plan", type=Path, required=True)
            score.add_argument("--attempt", type=int, required=True)
    opts = parser.parse_args()
    try:
        if opts.action == "digest":
            print(TRIAL["digest"](read_json(opts.answer)))
            return 0
        if opts.action == "coverage":
            result = coverage(cases, guide_inventory(SKILLS))
            print(json.dumps(result, indent=2))
            return int(bool(result["missing"]))
        if opts.case not in cases:
            raise ValueError(f"unknown case {opts.case!r}, choose an ID in {CASES.name}")
        case = cases[opts.case]
        if opts.action == "prepare":
            print(prepare(case, opts.directory, opts.named, opts.stage))
            return 0
        if opts.action == "freeze":
            print(json.dumps(freeze(opts.case, case, opts.named, opts.assignment, opts.revision,
                                    guide_inventory(opts.guides)), indent=2))
            return 0
        answer = read_json(opts.answer)
        review = read_json(opts.review) if opts.review else None
        if opts.action == "qualify":
            result = qualify(opts.case, case, read_json(opts.plan), answer, review, opts.attempt)
            status = result["qualification"]
        else:
            if "updates" in case:
                raise ValueError("use freeze and qualify for staged cases to preserve decision order")
            result = assess(case, answer, review)
            selection = result["selection"]
            status = TRIAL["combine"]([result["behavior"], "fail" if selection in ("miss", "unnecessary") else selection])
    except (OSError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    return {"pass": 0, "fail": 1, "unknown": 2}[status]


if __name__ == "__main__":
    raise SystemExit(main())
