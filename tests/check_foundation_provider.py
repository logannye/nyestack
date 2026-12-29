"""Check discovery and optional Lean replay through an explicit, trusted local client installation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
INDEX = Path("engineering-mode/references/capability-index.json")
SCRIPTS = Path("engineering-mode/scripts")
MANDATORY = ("route", "session", "knowledge", "outputs", "adopt", "frontier", "engine_methods",
             "engine_read", "engine_use", "proof_library", "proof_explore", "proof_schedule")
LAW = "invariant-transfer"


def digest(raw):
    return sha256(raw).hexdigest()


def key(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def require(ok, where, repair):
    if not ok:
        raise ValueError(f"{where}: NYE-PROVIDER-01 {repair} Rerun tests/check_foundation_provider.py --skills DIR.")


def call(path, *args):
    answer = subprocess.run([sys.executable, "-IB", path, *args], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=420)
    require(answer.returncode == 0 and not answer.stderr, path,
            f"Check {args[0]} and restore all reviewed inputs. {answer.stderr[:300]!r}")
    return json.loads(answer.stdout)


def inspect(skills):
    """Use the checkout reader to inspect the selected package as data before invoking it."""
    package = (skills / "engineering-mode").resolve(strict=True)
    pin = digest((ROOT / "skills" / INDEX).read_bytes())
    report = call(ROOT / "skills" / SCRIPTS / "engine_read.py", "describe", "--skills", skills)
    require(report["location"] == digest(os.fsencode(package)), skills, "Resolve the selected package consistently.")
    missing = sorted(name for name in MANDATORY if not (package / "scripts" / (name + ".py")).is_file())
    return dict(location=report["location"], provider=report["provider"], expected=pin,
                changed=report["changed"], missing=missing, state=report["state"])


def exercise(skills, lean):
    status = inspect(skills)
    require(status["state"] == "available" and status["provider"] == status["expected"]
            and not status["missing"] and not status["changed"], skills,
            f"Restore the matching release and its checkers. {status}")
    scripts = skills / SCRIPTS
    actual = call(scripts / "engine_read.py", "describe")
    require(actual["state"] == "available" and actual["location"] == status["location"]
            and actual["provider"] == status["provider"], scripts, "Use the same reader for inspection and work.")
    args = ("plan", "--json", "--query", "B21", "--require", "verify-computational-models")
    base = call(scripts / "route.py", *args)
    plan = call(scripts / "route.py", *args, "--proofs")
    require(plan["required"] == base["required"] and plan["gate_args"] == base["gate_args"]
            and "verify-computational-models" in plan["required"], scripts, "Preserve the assigned routing duties.")
    search = plan["proofs"]
    require(search["status"] == "open" and search["provider"] == status["provider"]
            and "B21" in search["questions"] and LAW in search["laws"], scripts, "Recover the B21 proof lead.")
    lead = search["laws"][LAW]
    library = scripts / "proof_library.py"
    shown = call(library, "show", LAW)
    entry = shown["entries"][LAW]
    require(shown["provider"] == status["provider"] and shown["state"] == "inventory"
            and lead["status"] == "requires-replay-and-application" and {"B21", "C22"} <= set(lead["waiting"])
            and entry["law"] == lead["law"] and entry["law"]["theorem"] == "NyeStack.InvariantTransfer.transport",
            library, "Restore both typed recipients and keep the search result provisional.")
    result = dict(status, state="lookup", operations=list(MANDATORY), required=plan["required"],
                  lead=LAW, entry=key(entry), modules=shown["modules"])
    if lean:
        tools = {name: digest(lean.with_name(name).read_bytes()) for name in ("lean", "leanchecker")}
        proof = call(library, "replay", LAW, "--pin", status["provider"], "--lean", lean,
                     "--tool-pin", key(tools), "--trusted-local", "--signatures")
        receipt = proof.pop("receipt")
        references = [entry[k] for k in ("law", "application", "challenge")] + entry["related"]
        require(receipt == key(proof) and proof["provider"] == status["provider"] and proof["tools"] == tools
                and proof["state"] == "replayed" and proof["entries"] == {LAW: key(entry)}
                and proof["modules"] == shown["modules"] and not proof["axioms"]
                and proof["roots"] == [ref["theorem"] for ref in references]
                and proof["signatures"][LAW] == lead["signature"], library,
                "Replay the exact declared law, application and challenge under the reviewed toolchain.")
        result.update(state="replayed", receipt=receipt, roots=proof["roots"], lean=proof["lean"])
    require(inspect(skills) == status, skills, "Freeze the selected installation through the check.")
    return result


def missing_checker(skills):
    """Omit one indexed checker in a disposable copy and observe the selected path through its link."""
    dropped = "engineering-mode/scripts/engine_use.py"
    index = json.loads((ROOT / "skills" / INDEX).read_bytes())
    with TemporaryDirectory() as temp:
        copy = Path(temp).resolve() / "provider"
        client = copy.parent / "client"
        for name in [str(INDEX), *(p[7:] for p in index["resources"] if p.startswith("skills/engineering-mode/"))]:
            if name != dropped:
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(skills / name, copy / name)
        client.mkdir()
        (client / "engineering-mode").symlink_to(copy / "engineering-mode", target_is_directory=True)
        held = inspect(client)
        require(held["state"] == "unavailable" and held["missing"] == ["engine_use"]
                and held["changed"] == [dropped], dropped, "Reject an incomplete selected provider without fallback.")
        return dropped


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--skills", type=Path, required=True)
    parser.add_argument("--lean", type=Path, help="Also replay with the reviewed Lean installation.")
    args = parser.parse_args()
    try:
        skills = args.skills.resolve(strict=True)
        result = exercise(skills, args.lean.resolve(strict=True) if args.lean else None)
        result["refused_missing"] = missing_checker(skills)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{args.skills}: provider check incomplete. {exc}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
