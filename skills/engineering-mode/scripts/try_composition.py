"""Rehearse all eight ways to combine three startup edits in a disposable Git repository."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


GATE = Path(__file__).resolve().with_name("verification_gate.py")
WAITS = {"A": "C", "B": "A", "C": "B"}
# Earliest rounds for A, B and C when all enabled services start together.
ROUNDS = {"": (0, 0, 0), "A": (1, 0, 0), "B": (0, 1, 0), "C": (0, 0, 1),
          "AB": (1, 2, 0), "AC": (2, 0, 1), "BC": (0, 1, 2), "ABC": None}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def exercise(tmp):
    repo = tmp / "repo"
    policy = repo / ".nyestack"
    policy.mkdir(parents=True)
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp), "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "Fixture", "GIT_COMMITTER_NAME": "Fixture",
           "GIT_AUTHOR_EMAIL": "demo@example.invalid", "GIT_COMMITTER_EMAIL": "demo@example.invalid"}

    def run(args, code=0):
        result = subprocess.run(args, cwd=repo, env=env, capture_output=True, text=True, timeout=30)
        check(result.returncode == code, f"{args[0]} returned {result.returncode}, expected {code}.\n"
                                         f"{result.stdout}{result.stderr}")
        return result.stdout.strip()

    def git(*args):
        return run(["git", "-c", f"core.hooksPath={os.devnull}", *args])

    obligation = {"guarantee": "boot", "check": "rank", "issuer": "config-reader"}
    guarantee = {"id": "boot", "paths": ["services/*"], "skills": ["compose-guarantees"],
                 "stages": {"merge": [{"id": "rank", "issuer": "config-reader"}]}}
    rule = {"scope": "cold start", "rule": {"kind": "startup", "services": list(WAITS)}}
    contract = {"owner": "platform", "promise": "All services start.",
                "assumptions": ["No fallback. Enabled services eventually respond and stay ready."],
                "stages": {"merge": {"requires": {}, "checks": {"rank": rule}}}}
    (policy / "guarantees.json").write_text(json.dumps({"version": 1, "guarantees": [guarantee]}))
    (policy / "contracts.json").write_text(json.dumps({
        "version": 1, "coverage": {"merge": ["services/*"]}, "contracts": {"boot": contract}}))
    git("init", "-q")
    git("add", ".nyestack")
    git("commit", "-qm", "Enroll the joint startup check")
    base = git("rev-parse", "HEAD")
    context, evidence, receipt = tmp / "context.json", tmp / "evidence.json", tmp / "receipt.json"
    context.write_text(json.dumps({"target": "demo/startup:main", "generation": 1,
                                   "config_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}))
    (repo / "services").mkdir()
    results = {}
    for changes, expected in ROUNDS.items():
        for name, other in WAITS.items():
            (repo / "services" / name).write_text(json.dumps([other] if name in changes else []))
        git("add", "services")
        tree = git("write-tree")
        head = git("commit-tree", tree, "-p", base, "-m", "Startup edits " + (changes or "none"))
        candidate = git("commit-tree", tree, "-p", base, "-p", head, "-m", "Combined deployment")
        controls = ["--repo", repo, "--base", base, "--head", head, "--candidate", candidate,
                    "--stage", "merge", "--context", context]

        def cli(action, *args, code=0):
            return json.loads(run([sys.executable, "-IB", GATE, action, *controls, *args], code))

        plan = cli("plan")
        check(plan["obligations"] == [obligation] and plan["subject"]["tree"] == tree, "Unexpected startup plan")
        if changes == "A":
            stale = cli("verify", "--receipt", receipt, "--evidence", evidence, code=1)
            check(stale["verdict"] == "hold" and "boot/rank: stale" in stale["problems"][0],
                  "The previous candidate's observation must expire when the startup edits change")
        needs = {name: json.loads(git("cat-file", "blob", f"{candidate}:services/{name}")) for name in WAITS}
        identity = {**obligation, "plan_sha256": plan["plan_sha256"]}
        evidence.write_text(json.dumps({**identity, "scope": "cold start", "kind": "startup", "facts": {"needs": needs}}))
        receipt.write_text(json.dumps({**identity, "version": 1, "status": "pass",
                                       "evidence_sha256": hashlib.sha256(evidence.read_bytes()).hexdigest()}))
        if not changes:
            missing = cli("verify", "--receipt", receipt, code=1)
            check(missing["verdict"] == "hold" and "boot/rank: missing evidence" in missing["problems"][0],
                  "A receipt alone must leave the startup check unresolved")
        result = cli("verify", "--receipt", receipt, "--evidence", evidence, code=int(expected is None))
        witness = result["observations"]["boot/rank"]
        if expected is None:
            check(result["verdict"] == "hold" and witness is None and "blocked startup cycle" in result["problems"][0],
                  f"Expected a blocked startup cycle for {needs}, got {result}")
            results[changes] = {"hold": result["problems"][0]}
        else:
            ranks = dict(zip("ABC", expected))
            check(result["verdict"] == "pass" and witness == {"rank": ranks},
                  f"Expected startup rounds {ranks} for {needs}, got {result}")
            results[changes or "none"] = {"pass": witness["rank"]}
    return {"waits": WAITS, "subsets": results, "missing_evidence": missing["verdict"],
            "stale_receipt": stale["verdict"]}


if __name__ == "__main__":
    try:
        with tempfile.TemporaryDirectory(prefix="nyestack-startup-") as folder:
            print(json.dumps(exercise(Path(folder)), indent=2))
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Startup rehearsal stopped: {error}")
