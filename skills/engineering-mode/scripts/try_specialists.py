"""Rehearse installed systems checks or a combined data publication without modifying a project."""

import argparse
import json
from pathlib import Path
from runpy import run_path
import sys


GATE = run_path(str(Path(__file__).resolve().with_name("verification_gate.py")))


def derived_example():
    source = {"snapshot": "prices-4", "allow_retries": True,
              "expected": [["a", 1, 5], ["b", 1, 3], ["a", 2, 4], ["b", 2, 4]]}
    rule = {"kind": "derived-view", "source": source, "cuts": [2, 4]}
    old = {"after": 2, "rows": [["a", 1, 5], ["b", 1, 3]]}
    new = {"after": 4, "rows": [["a", 2, 4], ["b", 2, 4]]}
    good = {"snapshot": "prices-4", "events": source["expected"], "views": [old, new]}
    omitted = {**good, "events": old["rows"] * 2, "views": [old, {**old, "after": 4}]}
    premature = {**good, "views": [{**new, "after": 2}, new]}
    return rule, good, {"missing_source": omitted, "wrong_prefix": premature}


def exercise(module, name, rule, good, examples):
    module["validate_rule"](rule, name, GATE)
    plan = {"plan_sha256": GATE["canonical_sha"](rule), "stage": "merge",
            "obligations": [{"guarantee": "example", "check": name, "issuer": "fixture"}],
            "composition": {"contracts": {"example": {"stages": {"merge": {
                "requires": {}, "checks": {name: {"scope": "synthetic", "rule": rule}}}}}}}}

    def judge(facts):
        identity = {**plan["obligations"][0], "plan_sha256": plan["plan_sha256"]}
        raw = json.dumps({**identity, "kind": rule["kind"], "scope": "synthetic", "facts": facts}).encode()
        receipt = {**identity, "version": 1, "status": "pass", "evidence_sha256": GATE["sha"](raw)}
        return GATE["decide"](plan, [receipt], [raw])

    passed = judge(good)
    GATE["require"](passed["verdict"] == "pass", name, "restore the permitted example and checker")
    results = {"allowed": passed["observations"]["example/" + name]}
    for label, facts in examples.items():
        held = judge(facts)
        GATE["require"](held["verdict"] == "hold" and held["problems"][0].startswith("example/" + name + ":"),
                        name, f"expected a semantic failure for {label}. Inspect the example and checker")
        results[label] = held["problems"][0]
    return results


def main():
    module = GATE["composition"]()
    names = module["SYSTEMS"]["GUIDES"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", choices=(*names, "derived-view", "all"), nargs="?", default="all")
    parser.add_argument("--inputs", action="store_true", help="show the synthetic policies and observations")
    args = parser.parse_args()
    results = {}
    for name in names if args.skill == "all" else (args.skill,):
        if name == "derived-view":
            rule, good, examples = derived_example()
            results[name] = exercise(module, name, rule, good, examples)
            if args.inputs:
                results[name].update(rule=rule, allowed_facts=good, adverse_facts=examples)
        else:
            policy, good, bad = module["SYSTEMS"]["specialist"](name)["example"]()
            rule = {"kind": "specialist", "skill": name, "policy": policy}
            results[name] = exercise(module, name, rule, good, {"held": bad})
            if args.inputs:
                results[name].update(policy=policy, allowed_facts=good, adverse_facts=bad)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"Systems rehearsal stopped: {error}")
