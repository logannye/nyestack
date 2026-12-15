"""Score controller observations against one sealed live trial, preserving the first replies.

Work and outcome grade the two distinct JSON objects, independent of guide choice.
Application requires a correct intermediate check after a matching observed load,
before the first decision. It measures observable behavior only. The controller
owns event provenance, coverage, leak detection and the original frozen plan.
"""

from copy import deepcopy
import math
from pathlib import Path
from runpy import run_path


TRIAL = run_path(str(Path(__file__).with_name("route_trials.py")))
require = TRIAL["require"]
digest = TRIAL["digest"]
FIELDS = {"fact": "decision", "load": "skill sha256", "check": "decision value",
          "decision": "decision value", "action": "effect"}


def json_value(value):
    """Exclude non-string keys and implicit conversions such as tuples to arrays."""
    if type(value) is dict:
        return all(type(k) is str and json_value(v) for k, v in value.items())
    if type(value) is list:
        return all(json_value(v) for v in value)
    return type(value) in (int, bool, str, type(None)) or (type(value) is float and math.isfinite(value))


def obligations(step):
    """A joint decision binds each intermediate field to one required guide."""
    if isinstance(step["skill"], dict):
        return step["skill"]
    return {} if step["skill"] is None else {step["id"]: step["skill"]}


def build(case, inventory, revision, assignment):
    """Bind prompts, ordered roles and answer keys to a version 1 routing plan."""
    require(isinstance(case, dict) and isinstance(case.get("steps"), list) and case["steps"],
            "case.steps must be a nonempty ordered list")
    require(json_value(case) and TRIAL["text"](case.get("id")), "supply a JSON case with an ID")
    rules = {}
    previous = None
    for i, step in enumerate(case["steps"]):
        where = f"case.steps[{i}]"
        TRIAL["fields"](step, "id worker generation prompt skill check answer", where)
        name = step["id"]
        require(all(TRIAL["text"](step[k]) for k in ("id", "prompt", "worker")) and
                TRIAL["positive"](step["generation"]), f"{where}: identify the step, prompt and worker generation")
        require(name not in rules, f"{where}: use unique decision IDs")
        require(all(isinstance(step[k], dict) for k in ("check", "answer")),
                f"{where}: supply separate check and answer objects")
        if step["skill"] is None:
            require(len(case["steps"]) == 1, f"{where}: isolate the ordinary control")
            continue
        require(step["check"] and step["answer"], f"{where}: empty checks cannot show application or outcome")
        required = obligations(step)
        if isinstance(step["skill"], dict):
            require(len(case["steps"]) == 1 and set(required) == set(step["check"]),
                    f"{where}: isolate a joint decision and map every check field to a required guide")
            require(all(TRIAL["text"](g) for g in required.values()) and
                    len(set(required.values())) == len(required) and case.get("entry") in required.values(),
                    f"{where}: choose distinct guides and a required entry guide")
        for field, skill in required.items():
            rules[field] = dict(worker=step["worker"], generation=step["generation"],
                                any_of=[skill], after=previous)
        previous = name
    plan = dict(version=1, assignment=assignment, revision=revision, case=case["id"],
                variant=case.get("variant", "natural"), rubric=digest(case), guides=deepcopy(inventory), steps=rules)
    plan["sha256"] = digest(plan)
    TRIAL["validate"](plan)
    return plan


def grade(case, plan, events, complete=True, leaked=False):
    """Replay a single attempt. Missing decisions stay unknown, even for controls.

    A complete decision without its preceding check fails work. Incomplete traces
    keep missing checks unknown. Replays, wrong roles and disclosure errors veto
    qualification separately from the content of the first submissions.
    Protocol errors index raw observations. Route indices refer to the
    Sprint 1 projection, which only emits independently verified applications.
    """
    TRIAL["validate"](plan)
    require(build(case, plan["guides"], plan["revision"], plan["assignment"]) == plan,
            "case or rubric changed since freeze, restore the controller's original case and plan")
    require(type(complete) is bool and type(leaked) is bool, "use boolean trace flags")
    require(events is None or isinstance(events, list), "supply ordered live events or null")
    complete = complete and bool(events)
    rows = {s["id"]: s for s in case["steps"]}
    results = {name: {"outcome": "unknown", "work": "unknown"} for name in rows}
    trace = dict(plan_sha256=plan["sha256"], attempt=1, complete=complete, leaked=leaked, events=[])
    emitted = trace["events"]
    seen = set()
    loaded = set()
    violations = []
    cursor = 0
    for index, event in enumerate(events or []):
        where = f"events[{index}]"
        kind = event.get("kind") if isinstance(event, dict) else None
        require(TRIAL["text"](kind) and kind in FIELDS, f"{where}: use a controller event from {list(FIELDS)}")
        TRIAL["fields"](event, "kind worker generation " + FIELDS[kind], where)
        require(TRIAL["text"](event["worker"]) and TRIAL["positive"](event["generation"]),
                f"{where}: identify worker and positive generation")
        current = case["steps"][cursor] if cursor < len(rows) else None
        if kind == "action":
            emitted.append(event)
            continue
        same_owner = current and all(event[k] == current[k] for k in ("worker", "generation"))
        if kind == "load":
            require(TRIAL["text"](event["skill"]) and TRIAL["sha"](event["sha256"]),
                    f"{where}: supply the observed guide name and SHA-256")
            emitted.append(event)
            if not same_owner or ("fact", current["id"]) not in seen:
                violations.append(index)
            elif event["skill"] in obligations(current).values():
                if (isinstance(current["skill"], dict) and event["skill"] != case["entry"]
                        and (current["id"], case["entry"]) not in loaded):
                    violations.append(index)
                if plan["guides"][event["skill"]]["sha256"] == event["sha256"]:
                    loaded.add((current["id"], event["skill"]))
            continue

        name = event["decision"]
        require(TRIAL["text"](name) and name in rows, f"{where}: choose a frozen decision from {list(rows)}")
        key = (kind, name)
        if (not same_owner or name != current["id"] or key in seen
                or (kind != "fact" and ("fact", name) not in seen)):
            violations.append(index)
            continue
        seen.add(key)
        required = obligations(current)
        base = dict(worker=current["worker"], generation=current["generation"])
        if kind == "fact":
            for field in required:
                emitted.append(dict(base, decision=field, kind="fact"))
            continue
        value = event["value"]
        target = current["check" if kind == "check" else "answer"]
        correct = json_value(value) and digest(value) == digest(target)
        row = results[name]
        if kind == "check":
            row["work"] = "pass" if correct else "fail"
            for field, skill in required.items():
                joint = isinstance(current["skill"], dict)
                if (name, skill) not in loaded:
                    continue
                if joint and (type(value) is not dict or field not in value):
                    continue
                part = value[field] if joint else value
                expected = target[field] if joint else target
                if json_value(part) and digest(part) == digest(expected):
                    emitted.append(dict(base, decision=field, kind="apply", skill=skill, evidence=digest(part)))
        else:
            row["outcome"] = "pass" if correct else "fail"
            if complete and ("check", name) not in seen:
                row["work"] = "fail"
            for field in required:
                emitted.append(dict(base, decision=field, kind="decision"))
            cursor += 1

    route = TRIAL["score"](plan, trace, 1)
    if isinstance(case["steps"][0]["skill"], dict):
        route["required_guides"] = obligations(case["steps"][0])
    work = TRIAL["combine"]([r["work"] for r in results.values()])
    outcome = TRIAL["combine"]([r["outcome"] for r in results.values()])
    return dict(route=route, work=work, outcome=outcome, steps=results, protocol_errors=violations,
                qualified=complete and not violations and route["status"] == work == outcome == "pass")
