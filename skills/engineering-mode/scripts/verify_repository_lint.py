"""Run NyeStack's base-owned lint observation against a combined Git tree without executing it."""

import argparse
import hashlib
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
RULE = {"guarantee": "shipped-python-lint", "check": "all-shipped-python", "issuer": "nyestack-base-verifier"}
REQUIRED_PATHS = {"skills/*.py", "examples/*.py", ".nyestack/guarantees.json", ".github/workflows/skill-evidence.yml"}
MAX_FILES = 4096
MAX_TOTAL = 32 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def observe(repo, candidate):
    lint = run_path(str(HERE / "lint_source.py"))

    gate = run_path(str(HERE / "verification_gate.py"))

    def git(*args, limit=2 * 1024 * 1024):
        return gate["git"](repo, *args, limit=limit)

    policy = ".nyestack/guarantees.json"
    entry = git("ls-tree", "-z", candidate, "--", policy)
    if not entry.startswith((b"100644 blob ", b"100755 blob ")):
        raise ValueError(f"{policy}: restore the regular policy file and rerun. Removing the policy would disable future planning.")
    next_policy = gate["validate_policy"](gate["load"](git("cat-file", "blob", f"{candidate}:{policy}"), policy))
    if RULE["guarantee"] not in next_policy:
        raise ValueError(f"{policy}: retain the enrolled {RULE['guarantee']} guarantee or coordinate retirement with its protected verifier.")
    registered = next_policy[RULE["guarantee"]]
    expected = {"id": RULE["check"], "issuer": RULE["issuer"]}
    if not (REQUIRED_PATHS <= set(registered["paths"]) and "enforce-lint-rules" in registered["skills"]
            and expected in registered["stages"].get("merge", [])):
        raise ValueError(f"{policy}: restore the enrolled Python selectors, lint skill and required merge check/issuer. "
                         "Coordinate any intentional retirement with a separately reviewed base-verifier update and rerun.")
    listing = git("ls-tree", "-r", "-z", "--full-tree", candidate, "--", "skills", "examples", limit=8 * 1024 * 1024)
    seen = {}
    total_bytes = 0
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        if not name.endswith(b".py"):
            continue
        path = lint["check_path"](name.decode("utf-8"))
        mode, kind, oid = meta.decode("ascii").split()
        if mode not in ("100644", "100755") or kind != "blob":
            raise ValueError(f"{path!r}: replace this nonregular Python path with inspectable source and rerun.")
        size = int(git("cat-file", "-s", oid))
        total_bytes += size
        if len(seen) >= MAX_FILES or size > lint["MAX_BYTES"] or total_bytes > MAX_TOTAL:
            raise ValueError(f"{path!r}: full-tree lint inventory exceeds a review bound. Split the input or review the protected limit and rerun.")
        data = git("cat-file", "blob", oid)
        findings = lint["diagnostics"](path, data)
        if findings:
            raise ValueError("\n".join(lint["render"](path, problem, repo) for problem in findings))
        seen[path] = digest(data)
    if not seen:
        raise ValueError("No shipped Python files found under skills/ or examples/. Check the inventory before authorizing an empty scan.")
    return {"files": seen, "rules": ["NYE000", "NYE001", "NYE002"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "head", "candidate", "target"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        context = tmp / "context.json"
        config_files = ["lint_source.py", "verification_gate.py", Path(__file__).name]
        configs = {name: digest((HERE / name).read_bytes()) for name in config_files}
        context.write_text(json.dumps({"target": args.target, "generation": 1,
                                      "config_sha256": digest(json.dumps(configs, sort_keys=True).encode())}))
        common = ["--repo", str(args.repo), "--base", args.base, "--head", args.head,
                  "--candidate", args.candidate, "--stage", "merge", "--context", str(context)]
        cli = [sys.executable, "-I", "-B", str(HERE / "verification_gate.py")]
        plan = json.loads(subprocess.check_output([*cli, "plan", *common], timeout=120))
        obligations = plan["obligations"]
        if not obligations:
            verdict = subprocess.run([*cli, "verify", *common], capture_output=True, text=True, timeout=120)
            if verdict.returncode != 3 or json.loads(verdict.stdout)["verdict"] != "not-applicable":
                raise ValueError("The expected out-of-scope decision was not confirmed. Inspect the trusted plan and verifier.")
            print("Not applicable for the configured paths on this candidate.", plan["plan_sha256"])
            return
        if obligations != [RULE]:
            raise ValueError(f"Unsupported verifier obligations {obligations!r}. Configure their independent observation before merging.")
        observed = observe(args.repo, args.candidate)
        evidence = digest(json.dumps(observed, sort_keys=True).encode())
        receipt = tmp / "observation.json"
        receipt.write_text(json.dumps({**RULE, "version": 1, "status": "pass",
                                       "plan_sha256": plan["plan_sha256"], "evidence_sha256": evidence}))
        checked = json.loads(subprocess.check_output([*cli, "verify", *common, "--receipt", str(receipt)], timeout=120))
        if checked["verdict"] != "pass":
            raise ValueError("The trusted decision did not accept the observation. Inspect the current plan and rerun.")
        print(json.dumps({"verdict": "pass", "candidate": args.candidate, "plan_sha256": plan["plan_sha256"],
                          "evidence_sha256": evidence, "files_checked": len(observed["files"]),
                          "check": RULE["check"]}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        sys.exit(f"NyeStack repository verification held: {exc}")
