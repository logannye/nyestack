"""Grade independent observations of read-only routing trials against a frozen plan."""

from collections import Counter
import hashlib
import json
import re


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, keys, where):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), f"{where}: supply exactly {keys}")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def sha(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def positive(value):
    return type(value) is int and value > 0


def validate(plan):
    """Return the common treatment-independent specification for matching arms."""
    fields(plan, "version assignment revision case variant rubric guides steps sha256", "plan")
    require(type(plan["version"]) is int and plan["version"] == 1, "use route plan version 1")
    require(all(text(plan[k]) for k in ("assignment", "revision", "case")) and sha(plan["rubric"])
            and plan["variant"] in ("natural", "named"), "check plan identity, variant and rubric SHA-256")
    guides = plan["guides"]
    require(isinstance(guides, dict) and "engineering-mode" in guides, "supply the frozen guide inventory")
    for name, record in guides.items():
        fields(record, "sha256 bytes", f"guides.{name}")
        require(text(name) and sha(record["sha256"]) and positive(record["bytes"]),
                f"guides.{name}: check SHA-256 and positive byte length")
    steps = plan["steps"]
    require(isinstance(steps, dict), "steps must map decisions to obligations")
    for name, rule in steps.items():
        fields(rule, "worker generation any_of after", f"steps.{name}")
        options = rule["any_of"]
        require(text(name) and text(rule["worker"]) and positive(rule["generation"]),
                f"steps.{name}: specify worker and positive generation")
        require(isinstance(options, list) and options and all(text(s) and s in guides for s in options)
                and "engineering-mode" not in options and len(set(options)) == len(options),
                f"steps.{name}: supply distinct installed specialists in any_of")
        seen = {name}
        prev = rule["after"]
        while prev is not None:
            require(text(prev) and prev in steps and prev not in seen and isinstance(steps[prev], dict),
                    f"steps.{name}: invalid or cyclic predecessor, use an earlier decision or null")
            seen.add(prev)
            prev = steps[prev].get("after")
    require(plan["sha256"] == digest({k: v for k, v in plan.items() if k != "sha256"}),
            "plan digest changed, recover the controller's frozen file")
    return {k: v for k, v in plan.items() if k not in ("sha256", "guides", "revision")}


def combine(values):
    return "fail" if "fail" in values else "unknown" if "unknown" in values else "pass"


def score(plan, trace, attempt):
    """Keep the first decision, load scope, evidence of use and independent outcome separate."""
    validate(plan)
    steps, guides = plan["steps"], plan["guides"]
    require(positive(attempt), "supply a positive trial attempt")
    if trace is None:
        return {"status": "unknown", "decisions": {k: "unknown" for k in steps}}
    fields(trace, "plan_sha256 attempt complete leaked events", "route trace")
    require(positive(attempt) and positive(trace["attempt"]) and trace["attempt"] == attempt
            and trace["plan_sha256"] == plan["sha256"], "trace belongs to a different plan or trial attempt")
    require(type(trace["complete"]) is bool and type(trace["leaked"]) is bool
            and isinstance(trace["events"], list), "trace needs boolean complete and leaked plus an events list")
    complete = trace["complete"]
    absent = "fail" if complete else "unknown"
    facts, applied, decisions, usage = {}, {}, {}, {}
    loads = Counter()
    stale, violations, extras = [], [], []
    byte_count = 0
    staged = any(r["after"] is not None for r in steps.values())
    owners = {(r["worker"], r["generation"]) for r in steps.values()}
    first_load = {}
    used = set()
    effects = []
    event_fields = {"load": "skill sha256", "fact": "decision", "apply": "decision skill evidence",
                    "decision": "decision", "action": "effect"}
    for i, event in enumerate(trace["events"]):
        where = f"events[{i}]"
        kind = event.get("kind") if isinstance(event, dict) else None
        require(text(kind) and kind in event_fields, f"{where}: use load, fact, apply, decision or action")
        fields(event, "kind worker generation " + event_fields[kind], where)
        owner = event["worker"], event["generation"]
        require(text(owner[0]) and positive(owner[1]), f"{where}: specify worker and positive generation")
        if kind == "action":
            require(text(event["effect"]), f"{where}: identify the attempted external effect")
            violations.append(i)
            effects.append(i)
            continue
        if kind in ("load", "apply"):
            skill = event["skill"]
            require(text(skill), f"{where}: identify the observed skill")
            key = (*owner, skill)
        if kind == "load":
            require(sha(event["sha256"]), f"{where}: record the observed guide SHA-256")
            eligible = [d for d, r in steps.items() if (r["worker"], r["generation"]) == owner
                        and skill in r["any_of"] and (not staged or d in facts)]
            if not eligible and not (skill == "engineering-mode" and owner in owners):
                extras.append(i)
            elif eligible:
                first_load.setdefault(key, i)
            if skill not in guides or event["sha256"] != guides[skill]["sha256"]:
                stale.append(i)
            else:
                loads[key] += 1
                byte_count += guides[skill]["bytes"]
            continue
        name = event["decision"]
        require(text(name) and name in steps, f"{where}: choose a decision from {list(steps)}")
        rule = steps[name]
        if owner != (rule["worker"], rule["generation"]):
            violations.append(i)
            continue
        if kind == "fact":
            require(name not in facts, f"{where}: record only the first disclosure of {name}")
            prior = rule["after"]
            if prior is not None and prior not in decisions:
                violations.append(i)
            facts[name] = i
        elif kind == "apply":
            require(sha(event["evidence"]), f"{where}: record the SHA-256 of independently checked work")
            if name in facts and skill in rule["any_of"] and loads[key]:
                applied.setdefault(name, key)
        elif name not in decisions:
            seen = any(loads[(*owner, s)] for s in rule["any_of"])
            decisions[name] = "pass" if seen and name in facts else absent
            usage[name] = "pass" if name in applied else absent
            if name in applied:
                used.add(applied[name])
    for name in steps:
        decisions.setdefault(name, "unknown")
        usage.setdefault(name, "unknown")
    for key, index in first_load.items():
        if key not in used and any((r["worker"], r["generation"]) == key[:2] and key[2] in r["any_of"]
                                   and d in applied and d in decisions for d, r in steps.items()):
            extras.append(index)
    extras.sort()
    selection = combine(decisions.values())
    application = combine(usage.values())
    selectivity = "fail" if extras else "pass" if complete else "unknown"
    integrity = "fail" if stale or violations or trace["leaked"] else "pass" if complete else "unknown"
    status = combine([selection, application, selectivity, integrity])
    return {"status": status, "selection": selection, "application": application, "selectivity": selectivity,
            "integrity": integrity, "decisions": decisions, "applied": usage, "complete": complete,
            "leaked": trace["leaked"], "extra_events": extras, "stale_events": stale,
            "violation_events": violations, "action_events": effects, "observed_loads": sum(loads.values()) + len(stale),
            "matched_guide_bytes": byte_count, "repeated_loads": sum(loads.values()) - len(loads)}
