"""Exercise a trusted NyeStack installation on a temporary settings CLI. No network or account required."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


PACKAGE = Path("engineering-mode/scripts/verification_gate.py")
PROGRAM = """import json, sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps({"theme": sys.argv[2]}))
print("saved")
"""
VALUE = "dark"


def gate_path(override):
    if override is not None:
        choices = [override.expanduser()]
    else:
        here = Path(__file__).resolve().parent
        home = Path.home()
        choices = [here / "verification_gate.py", here.parent.parent / "skills" / PACKAGE,
                   home / ".agents/skills" / PACKAGE,
                   Path(os.environ.get("CODEX_HOME", home / ".codex")) / "skills" / PACKAGE,
                   Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude")) / "skills" / PACKAGE]
    for path in choices:
        if path.is_file():
            return path.resolve()
    raise ValueError("No verification gate found. Install the current engineering-mode skill or pass --gate /path/to/verification_gate.py.")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def exercise(gate, tmp):
    repo = tmp / "repo"
    repo.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp), "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_AUTHOR_NAME": "Fixture", "GIT_COMMITTER_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "sample@example.invalid",
           "GIT_COMMITTER_EMAIL": "sample@example.invalid", "GIT_AUTHOR_DATE": "2000-01-01T00:00:00Z",
           "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z"}

    def run(args, code=0):
        result = subprocess.run(args, cwd=repo, env=env, capture_output=True, timeout=30)
        if result.returncode != code:
            raise ValueError(f"{Path(args[0]).name} returned {result.returncode}, expected {code}.\n"
                             + (result.stdout + result.stderr).decode("utf-8", errors="replace"))
        return result.stdout

    def git(*args):
        return run(["git", "-c", f"core.hooksPath={os.devnull}", "-c", "commit.gpgsign=false", *args]).decode().strip()

    def guarantee(name, path, check_id):
        return {"id": name, "paths": [path], "skills": ["verify-journey"], "stages": {
                "merge": [{"id": check_id, "issuer": "quickstart-observer"}]}}

    policy = repo / ".nyestack/guarantees.json"
    policy.parent.mkdir()
    policy.write_bytes(encode({"version": 1, "guarantees": [
        guarantee("saved-setting", "app/*", "read-setting"), guarantee("backup", "backup/*", "restore-setting")]}))
    git("init", "-q", "--object-format=sha1", "-b", "main")
    git("add", "--", ".nyestack")
    git("commit", "-qm", "Enroll settings verification")
    base = git("rev-parse", "HEAD")
    source = repo / "app/save.py"
    source.parent.mkdir()
    source.write_bytes(PROGRAM.encode())
    git("add", "--", "app")
    git("commit", "-qm", "Save a theme")
    head = git("rev-parse", "HEAD")
    candidate = git("commit-tree", head + "^{tree}", "-p", base, "-p", head, "-m", "Combined settings candidate")
    tree = git("rev-parse", candidate + "^{tree}")
    context = tmp / "context.json"
    config = {"target": "demo/settings:main", "generation": 1,
              "config_sha256": digest(Path(__file__).read_bytes())}
    context.write_bytes(encode(config))
    controls = ["--repo", str(repo), "--base", base, "--head", head, "--candidate", candidate,
                "--stage", "merge", "--context", str(context)]

    def cli(command, *extra, code=0):
        return json.loads(run([sys.executable, "-I", "-B", str(gate), command, *controls, *extra], code))

    plan = cli("plan")
    obligation = {"guarantee": "saved-setting", "check": "read-setting", "issuer": "quickstart-observer"}
    check(plan["obligations"] == [obligation] and plan["subject"]["tree"] == tree, "unexpected first plan")
    missing = cli("verify", code=1)
    check(missing["verdict"] == "hold" and any("missing" in p for p in missing["problems"]), "missing result should hold")
    app = tmp / "candidate-save.py"
    app.write_bytes(run(["git", "cat-file", "blob", candidate + ":app/save.py"]))
    check(app.read_bytes() == PROGRAM.encode(), "refuse to execute bytes outside the generated fixture")
    state = tmp / "settings.json"

    def observed(script):
        if state.exists():
            state.unlink()
        reply = run([sys.executable, "-I", "-B", str(script), str(state), VALUE]).strip()
        data = state.read_bytes() if state.is_file() else b""
        if reply != b"saved" or not data or json.loads(data) != {"theme": VALUE}:
            return None
        return {"candidate": candidate, "blob_sha256": digest(script.read_bytes()), "theme": VALUE,
                "readback_sha256": digest(data)}

    noop = tmp / "no-op.py"
    noop.write_text('print("saved")\n')
    check(observed(noop) is None, "the readback observer accepted an empty success")
    observation = observed(app)
    check(observation is not None, "the independent settings-file readback failed")
    evidence = tmp / "observation.json"
    evidence.write_bytes(encode(observation))
    receipt = tmp / "receipt.json"
    receipt.write_bytes(encode({**obligation, "version": 1, "status": "pass", "plan_sha256": plan["plan_sha256"],
                                "evidence_sha256": digest(evidence.read_bytes())}))
    passed = cli("verify", "--receipt", str(receipt))
    check(passed == {"verdict": "pass", "plan_sha256": plan["plan_sha256"], "problems": []}, "valid readback did not pass")
    config["generation"] = 2
    context.write_bytes(encode(config))
    added = ["--require-guarantee", "backup"]
    stronger = cli("plan", *added)
    check(stronger["subject"] == plan["subject"] and stronger["plan_sha256"] != plan["plan_sha256"]
          and {r["check"] for r in stronger["obligations"]} == {"read-setting", "restore-setting"},
          "expected a stronger plan on identical code")
    stale = cli("verify", *added, "--receipt", str(receipt), code=1)
    check(stale["verdict"] == "hold" and any("stale" in p for p in stale["problems"])
          and any("missing" in p and "restore-setting" in p for p in stale["problems"]), "stronger assignment accepted old evidence")
    return {"initially": missing["verdict"], "no_op_success_rejected": True, "observed_theme": VALUE,
            "with_readback": passed["verdict"], "stronger_plan_on_same_candidate": stale["verdict"],
            "candidate": candidate, "gate_sha256": digest(gate.read_bytes()),
            "plan_sha256": [plan["plan_sha256"], stronger["plan_sha256"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", type=Path, help="trusted verification_gate.py from an installation or checkout")
    gate = gate_path(parser.parse_args().gate)
    with tempfile.TemporaryDirectory(prefix="nyestack-quickstart-") as folder:
        print(json.dumps(exercise(gate, Path(folder)), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Verification quickstart stopped: {error}")
