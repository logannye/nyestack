"""Qualify registered output boundaries on a complete installation. These public cases are teaching controls."""

import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def require(ok, name, message):
    if not ok:
        raise ValueError(f"{name}: NYE-PROFILE-01 {message}. Repair the profile and rerun check_output_profiles.py.")


def held(test, match, name):
    try:
        test()
    except ValueError as exc:
        require(match in str(exc), name, f"expected a hold for {match!r}, got {exc}")
        return
    require(False, name, f"missing refusal for {match}")


def tool_input(root, name):
    ex = root / name / "examples"
    if name == "develop-mathematical-theory":
        return b'{"a":["a","b"],"b":[]}'
    if name == "prove-complexity-bounds":
        return b'{"mapped_yes":3,"mapped_no":1,"required_yes":2,"required_no":1}'
    if name == "search-formal-proofs":
        return (root / "formalize-mathematics/examples/problem.json").read_bytes()
    if name in ("evaluate-reasoning-agents", "discover-conjectures"):
        a, b = ("plan", "runs") if name == "evaluate-reasoning-agents" else ("development", "challenge")
        return json.dumps({"first": (ex / (a + ".json")).read_text(),
                           "second": (ex / (b + ".json")).read_text()}).encode()
    return (ex / "example.json").read_bytes()


def control_tools(root, scripts, c):
    s = c["S"]
    engine = run_path(str(root / "compose-guarantees/scripts/systems.py"))
    for name in engine["GUIDES"]:
        contract, positive, negative = engine["specialist"](name)["example"]()

        def attempt(value):
            return c["compute"]("system", name, {"contract": s["encode"](contract), "facts": s["encode"](value)})

        require(attempt(positive)["skill"] == name, name, "lost the original specialist")
        held(lambda: attempt(negative), "", name)
    science = run_path(str(scripts / "science.py"))
    for name in science["KINDS"]:
        ex = root / name / "examples"
        problem = s["parse"]((ex / "problem.json").read_bytes())
        evidence = s["parse"]((ex / "evidence.json").read_bytes())
        plan = s["encode"]({"version": 1, "checks": [{"id": "s", "skill": name, "problem": problem}]})
        witness = s["encode"]({"s": evidence})

        def compute(subject):
            question = s["encode"]({"version": 1, "mode": "bundle", "relations": [],
                                    "checks": {"s": {"skill": name, "problem_sha256": subject}}})
            return c["science"]({"subject_sha256": s["sha"](question)},
                                {"params": {"mode": "bundle"}, "pins": {"goal": s["sha"](question),
                                 "plan": s["sha"](plan)}}, {"goal": question, "plan": plan, "witness": witness})

        require(compute(science["system_digest"](problem))["strength"] == "bounded", name, "missing finite scope")
        held(lambda: compute("f" * 64), "problem or checker differs", name)
    readers = run_path(str(scripts / "tool_replay.py"))
    outcomes = {}
    for name in readers["SPECIALISTS"]:
        data = tool_input(root, name)
        actual, _ = readers["compute"](name, data)
        files = {"problem": data, "report": s["encode"](actual)}
        result = c["compute"]("specialist", name, files)
        require(result["outcome"] == actual and result["strength"] == "reproduced tool output", name,
                "lost the original observation")
        held(lambda: c["compute"]("specialist", name, {**files, "report": b'{"result":"pass"}'}),
             "differs from independent replay", name)
        outcomes[name] = s["sha"](files["report"])
    for name, label in (("prove-uniform-bounds", "inconclusive"), ("check-field-reconstruction", "violated"),
                        ("test-emergent-geometry", "ambiguous")):
        result, _ = readers["compute"](name, tool_input(root, name))
        require(result["result"] == label, name, "a negative or unresolved control changed its meaning")
    return {"systems": len(engine["GUIDES"]), "science": len(science["KINDS"]), "reports": len(outcomes),
            "examples": run_path(str(scripts / "instance_checks.py"))["qualify"]()}


def exercise(root):
    scripts = root / "engineering-mode/scripts"
    out = run_path(str(scripts / "outputs.py"))
    c, s = out["C"], out["S"]
    book = s["parse"]((scripts.parent / "references/capability-index.json").read_bytes())["skills"]
    check = out["inventory"](root)
    for field in ("legacy", "missing", "changed", "unregistered"):
        require(not check[field], field, f"restore every installed skill in {check[field]}")
    results = control_tools(root, scripts, c)
    checked, profiles = 0, Counter()
    with tempfile.TemporaryDirectory() as folder:
        # A disposable signer exercises attribution without asserting that a person approved real work.
        secret = Path(folder) / "fixture"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-C", "fixture", "-N", "", "-f", secret],
                       timeout=15, check=True)
        public = secret.with_suffix(".pub").read_text().split()[1]
        for name, item in book.items():
            profiles[item["profile"]] += 1
            payload = s["encode"]({"example": name, "question": item["subject"], "revision": 1})
            claim = {"kind": "review", "discipline": name, "statement": item["subject"],
                     "scope": item["consumer"], "subject_sha256": s["sha"](payload),
                     "context_sha256": item["closure_sha256"], "variables": [], "units": "review",
                     "assumptions": [item["assumptions"]]}
            rule = {"method": "review", "params": {"purpose": "internal"}, "pins": {},
                    "issuer": "reviewer", "needs": {}}
            spec = {"claim": claim, "routes": {"signed": rule}}
            policy = {"version": 1, "project": "fixture", "reviewers": {"reviewer": public},
                      "goals": {"record": spec}, "conflicts": []}
            digest = c["validate"](policy)["record"]
            binding = {"version": 1, "skill": name, "output": item["output"], "closure_sha256": item["closure_sha256"],
                       "goal": "record", "claim": digest, "method": "review", "purpose": "review"}
            out["validate"](binding, policy, root)
            held(lambda: out["validate"]({**binding, "purpose": "premise"}, policy, root), "authorized use", name)
            held(lambda: out["validate"]({**binding, "closure_sha256": "e" * 64}, policy, root), "dependencies", name)
            now = int(time.time())
            review = {"type": "nyestack-judgment-v1", "claim": digest, "reviewer": "reviewer", "purpose": "internal",
                      "subject": s["sha"](payload), "decision": "Recorded for the exercise", "dissent": ["Unresolved"],
                      "limitations": item["invalidate_on"], "expires": now + 300, "basis": item["subject"]}
            signature = subprocess.run(["ssh-keygen", "-Y", "sign", "-f", secret, "-n", "nyestack-review-v1"],
                                       input=s["encode"](review) + b"\n", timeout=15, capture_output=True, check=True)
            files = {"subject": payload, "review": s["encode"](review), "signature": signature.stdout}
            obs = c["signed_review"](policy, claim, rule, files, now)
            row = {"goal": "record", "claim": digest, "method": "review", "result": obs,
                   "files": {"subject": s["sha"](payload)}}
            out["match"](row, binding, payload, "internal")
            held(lambda: out["match"](row, binding, payload + b" ", "internal"), "exact bytes", name)
            checked += 1
    require(checked == len(book) and set(profiles) == set(out["PROFILES"]), "profiles",
            "cover all installed outputs and registered profiles")
    return {"classified": checked, "signed_boundaries": checked, "changed_bytes_held": checked,
            "wrong_purpose_held": checked, "stale_contracts_held": checked, "profiles": dict(profiles), **results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "skills")
    print(json.dumps(exercise(parser.parse_args().root.resolve()), sort_keys=True))
