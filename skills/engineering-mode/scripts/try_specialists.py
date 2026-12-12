"""Rehearse one installed systems check or the complete set without modifying a project."""

import argparse
import json
from pathlib import Path
from runpy import run_path
import sys


GATE = run_path(str(Path(__file__).resolve().with_name("verification_gate.py")))


def exercise(module, name):
    policy, good, bad = module["SYSTEMS"]["specialist"](name)["example"]()
    rule = {"kind": "specialist", "skill": name, "policy": policy}
    module["validate_rule"](rule, name, GATE)
    plan = {"plan_sha256": GATE["canonical_sha"](rule), "stage": "merge",
            "obligations": [{"guarantee": "example", "check": name, "issuer": "fixture"}],
            "composition": {"contracts": {"example": {"stages": {"merge": {
                "checks": {name: {"scope": "synthetic", "rule": rule}}}}}}}}

    def judge(facts):
        identity = {**plan["obligations"][0], "plan_sha256": plan["plan_sha256"]}
        raw = json.dumps({**identity, "kind": "specialist", "scope": "synthetic", "facts": facts}).encode()
        receipt = {**identity, "version": 1, "status": "pass", "evidence_sha256": GATE["sha"](raw)}
        return GATE["decide"](plan, [receipt], [raw])

    passed, held = judge(good), judge(bad)
    GATE["require"](passed["verdict"] == "pass" and held["verdict"] == "hold" and
                    held["problems"][0].startswith("example/" + name + ":"), name,
                    "expected acceptance and an identified semantic failure. Inspect the example and checker")
    return {"allowed": passed["observations"]["example/" + name], "held": held["problems"][0]}


def main():
    module = GATE["composition"]()
    names = module["SYSTEMS"]["GUIDES"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", choices=(*names, "all"), nargs="?", default="all")
    parser.add_argument("--inputs", action="store_true", help="show the synthetic policies and observations")
    args = parser.parse_args()
    results = {}
    for name in names if args.skill == "all" else (args.skill,):
        results[name] = exercise(module, name)
        if args.inputs:
            policy, good, bad = module["SYSTEMS"]["specialist"](name)["example"]()
            results[name].update(policy=policy, allowed_facts=good, adverse_facts=bad)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"Systems rehearsal stopped: {error}")
