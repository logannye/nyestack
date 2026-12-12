"""Drive the released NyeStack lint and handoff CLIs and grade their exact effects through Git readback."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


RELEASE = "cd61f3377ea55f6cce6268ab88408a3489d4795d"
SCRIPTS = "skills/engineering-mode/scripts/"
POLICY = ".nyestack/skill-policy.json"
DIGESTS = {SCRIPTS + "skill_gate.py": "30e2f92ed4cb646e9c66e68e61aabc8a5ca7d561649a34347e581ce2c845104d",
           SCRIPTS + "lint_source.py": "e8d52f6413f6f7c1e2e155cf53c888f12cc477e840d4509b847016abbc49c4c7",
           "skills/enforce-lint-rules/SKILL.md": "b5d931cd342cef42d206b7e1c77bd04d941ae6e817c3052b6edac4d0fb1829c1",
           "skills/verify-journey/SKILL.md": "a9d9247e40d386989a4db3b319a78b85a27052604cefc758c4926e0813c7c82b",
           POLICY: "23f379121d39ddf4ab8b1060f4830216d3c3d0a5857720658c0edc05cb7b720d"}
SOURCE = "examples/fleet/runtime_demo.py"
BAD = "try:\n    int('input')\nexcept:\n    pass\n"
GOOD = BAD.replace("except:", "except ValueError:")
REQUIRED = ["enforce-lint-rules"]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blob_id(source):
    data = source.encode()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def execute(argv, cwd, env, *, data=None):
    return subprocess.run(argv, cwd=cwd, env=env, input=data, capture_output=True, text=True, timeout=20)


def success(resp):
    require(resp.returncode == 0, f"command failed: {resp.stderr.strip()}")
    return resp.stdout.strip()


def lint_finding(resp, trusted_lint):
    """Check independent expected location and repair semantics, without borrowing the lint implementation."""
    require(resp.returncode != 0, "faulty file was accepted")
    output = resp.stdout + resp.stderr
    prefix = SOURCE + ":3:1: NYE001 "
    issue = next((line for line in output.splitlines() if line.startswith(prefix)), "")
    fix = next((line.strip() for line in output.splitlines() if line.strip().startswith("Fix: ")), "")
    command = next((line.strip()[9:] for line in output.splitlines() if line.strip().startswith("Recheck: ")), "")
    require("Bare except" in issue and "cancellation" in issue, "wrong finding or reason")
    require("specific recoverable exception" in fix, "missing scoped repair")
    actual = shlex.split(command)
    require(actual == ["python3", "-B", str(trusted_lint), "--", SOURCE], "recheck does not use the trusted executable")
    return actual


def acceptance(resp, base_tree, head, tree):
    """Require the exact request identity and positive observation, irrespective of a successful exit."""
    payload = json.loads(success(resp))
    require(payload["base_tree"] == base_tree and payload["head"] == head and payload["candidate_tree"] == tree,
            "receipt belongs to a different version")
    require(payload["required"] == REQUIRED, "required guide not reported")
    require(payload["observations"].get("python-lint") == "1 changed Python file(s) passed NYE001 and NYE002",
            "required independent observation absent")
    return {k:payload[k] for k in ("base_tree", "head", "candidate_tree", "required", "observations")}


def rejected(call, *args):
    try:
        call(*args)
    except (ValueError, KeyError):
        return True
    raise ValueError("oracle accepted a negative control")


def run(checkout, root, historical):
    env = {"PATH": os.environ["PATH"], "HOME": str(root), "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_AUTHOR_NAME":"Journey", "GIT_COMMITTER_NAME":"Journey", "GIT_AUTHOR_EMAIL":"journey@example.invalid",
           "GIT_COMMITTER_EMAIL":"journey@example.invalid", "GIT_AUTHOR_DATE":"2000-01-01T00:00:00Z",
           "GIT_COMMITTER_DATE":"2000-01-01T00:00:00Z"}
    def git(where, *args, data=None):
        return success(execute(["git","-c","core.hooksPath="+os.devnull, "-c","commit.gpgsign=false", *args], where, env, data=data))
    revision = git(checkout, "rev-parse", "HEAD")
    if historical:
        require(revision == RELEASE, "historical checkout HEAD differs from the pinned release")
    observed = {}
    for path, pinned in DIGESTS.items():
        blob = git(checkout, "rev-parse", revision + ":" + path)
        data = (checkout / path).read_bytes()
        observed[path] = digest(data)
        require(not (checkout / path).is_symlink() and git(checkout, "hash-object", "--no-filters", "--", path) == blob,
                f"{path}: working bytes differ from {revision}. Use a clean checkout of the intended revision and rerun.")
        if historical:
            require(observed[path] == pinned, f"{path}: historical release digest differs")
    repo = root / "repository"
    repo.mkdir()
    git(repo, "init", "-q", "--object-format=sha1", "-b", "main")
    git(repo, "commit", "--allow-empty", "-qm", "Baseline")
    base = git(repo, "rev-parse", "HEAD")
    base_tree = git(repo, "rev-parse", "HEAD^{tree}")
    helper = checkout/(SCRIPTS+"lint_source.py")
    verifier = checkout/(SCRIPTS+"skill_gate.py")
    entries = {}

    def invoke(action, argv):
        """Observe the launched CLI without recording temporary paths or argument values."""
        response = execute(argv, repo, env)
        args = response.args
        script = args.index("-B") + 1
        tool, *options = args[script:]
        if tool == str(verifier):
            require(len(options) >= 3 and options[0] == "--policy", "expected a gate policy and subcommand")
            command = f"{verifier.name} {options[2]}"
        else:
            require(tool == str(helper) and options[:1] == ["--"], "expected the trusted lint tool")
            command = helper.name
        entries.setdefault(action, {"commands": []})["commands"].append(command)
        return response

    def gate(action, verb, candidate, *tail):
        return invoke(action, [sys.executable, "-I", "-B", str(verifier), "--policy", str(checkout/POLICY),
                               verb, "--base", base, "--candidate", candidate, *tail])

    def commit(action, as_described):
        trailers = success(gate(action, "trailers", "INDEX", "--evidence", "enforce-lint-rules=" + as_described))
        git(repo, "commit", "-qF", "-", data=as_described + "\n\n" + trailers + "\n")
        return git(repo, "rev-parse", "HEAD")

    def combined(head):
        content = git(repo, "rev-parse", head+"^{tree}")
        merge = git(repo, "commit-tree", content, "-p", base, "-p", head, data="Integration candidate\n")
        require(git(repo, "show", "-s", "--format=%P", merge).split() == [base, head], "candidate parent mismatch")
        return merge
    file = repo/SOURCE
    file.parent.mkdir(parents=True)
    file.write_bytes(BAD.encode())
    git(repo,"add","--",SOURCE)
    requirements = json.loads(success(gate("discover", "requirements", "INDEX")))
    require(requirements["required"] == REQUIRED and
            requirements["reasons"][REQUIRED[0]]["matched_checks"] == {"python-lint":[SOURCE]}, "unexpected route")
    direct = invoke("diagnose", [sys.executable, "-I", "-B", str(helper), "--", SOURCE])
    recheck = lint_finding(direct, helper)
    bad_head = commit("refuse-faulty", "Observed NYE001 on the bare handler before repair.")
    bad_candidate = combined(bad_head)
    bad_tree = git(repo,"rev-parse",bad_candidate+"^{tree}")
    lint_finding(gate("refuse-faulty", "check", bad_candidate, "--head", bad_head), helper)
    file.write_bytes(GOOD.encode())
    good_local = invoke("repair-local", recheck)
    require("Python lint passed on 1 file(s)" in success(good_local), "repaired worktree not confirmed")
    bad_blob = git(repo,"rev-parse",bad_candidate+":"+SOURCE)
    require(bad_blob == blob_id(BAD) and git(repo,"cat-file","blob",bad_blob) == BAD.strip() and
            git(repo,"rev-parse",":"+SOURCE)==bad_blob and git(repo,"hash-object","--",SOURCE)!=bad_blob,
            "fixture should have a repaired worktree but unchanged faulty index and commit")
    lint_finding(gate("refuse-stale", "check", bad_candidate, "--head", bad_head), helper)
    git(repo,"add","--",SOURCE)
    good_head = commit("accept-exact", "Rechecked the repaired handler and cleared the working-file diagnostic.")
    good_candidate = combined(good_head)
    good_tree = git(repo,"rev-parse",good_candidate+"^{tree}")
    good_blob = git(repo,"rev-parse",good_candidate+":"+SOURCE)
    require(good_tree != bad_tree and good_blob != bad_blob and good_blob == blob_id(GOOD) and
            git(repo,"cat-file","blob",good_blob) == GOOD.strip(), "incorrect published repair")
    checked = gate("accept-exact", "check", good_candidate, "--head", good_head)
    receipt = acceptance(checked, base_tree, good_head, good_tree)
    empty = execute([sys.executable, "-I", "-B", "-c", "pass"], repo, env)
    require(empty.returncode==0 and rejected(acceptance, empty, base_tree, good_head, good_tree), "empty success escaped")
    require(rejected(acceptance, checked, base_tree, bad_head, bad_tree), "stale success escaped")
    git(repo, "commit", "--allow-empty", "-qm", "New head with identical files")
    later_head = git(repo, "rev-parse", "HEAD")
    later_candidate = combined(later_head)
    require(later_head != good_head and git(repo, "rev-parse", later_candidate+"^{tree}") == good_tree,
            "new control head must preserve every byte from the successful candidate")
    require(rejected(acceptance, checked, base_tree, later_head, good_tree), "equal bytes masked a stale head")
    entries["challenge-observer"] = {"observer": "receipt"}
    return {"status":"passed","producer_revision":revision,"trusted_sha256":observed,"subject":SOURCE,
            "map_actions_observed": list(entries),
            **({} if historical else {"entries_observed": entries}),
            "finding":{"rule":"NYE001","line":3,"column":1,"cause":"catches cancellation","repair":"catch the specific recoverable exception",
                       "diagnostic_recheck_executed":True},
            "base":base,"faulty":{"head":bad_head,"combined":bad_candidate,"tree":bad_tree,"blob":bad_blob,"protected_gate_rejected":True,
                      "protected_gate_still_rejected_after_unstaged_fix":True},
            "fixed":{"head":good_head,"combined":good_candidate,"tree":good_tree,"blob":good_blob,"protected_receipt":receipt},
            "controls":{"empty_success_rejected_by_observer":True,"success_for_a_different_candidate_rejected":True,
                        "identical_tree_new_head_rejected":later_head},
            "limits":["Local CLI and synthetic repository using two genuine Git merge objects. No hosted CI, editor UI, model, rollout or customer application was exercised."]}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("checkout", type=Path)
    args.add_argument("--historical", action="store_true", help="also require the original pinned release and input digests")
    selected = args.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        result = run(selected.checkout.resolve(), Path(tmp), selected.historical)
    print(json.dumps(result, sort_keys=True, indent=2))
