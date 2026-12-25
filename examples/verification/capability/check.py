"""Replay the capability library in isolation, optionally including pinned external clients."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ENVIRONMENT = run_path(str(ROOT / "skills/engineering-mode/scripts/lean_environment.py"))
PINS = {ENVIRONMENT["VERSION"]: ENVIRONMENT["COMMIT"]}
EXTERNAL = {
    "PhaseFour": "7628cf4e7c24b290e5cc1ee05dc03be8b5ae0b796e15d7e694ca243cb4cdd540",
    "Trees": "7b7873250557a3d22453b8c814f0b23dd0414b2ce165c0a006c7ececebe8a127",
    "Compose": "ee99b13b9738157769a8a41d59d682769b3f0f4049e5941bfcf20f04e8cdee93",
    "EngineClient": "2e46cd5189e5b855d3da1ca3bb06a9e85c26b15675bba2f3143e34eba738b5f0",
    "TransferClient": "fdb8a005f281941fd65fba0717ae363960ba89126d0d8a0427ca646812b6c00a",
    "JointClient": "01fd3a39ac0c4821835f51a3d89755cb9b197c2993034315b2af6da81a2a5483",
}
CLIENTS = {
    "EngineClient": ["Engine.imported", "Engine.combined", "Engine.wrongGoal", "Engine.reflected"],
    "TransferClient": ["Transfer.interpret", "Transfer.via", "Transfer.coherent"],
    "JointClient": ["Joint.roundTrip"],
}
LIBRARY = ("Capability", "Receiver", "Binding", "Applications", "Controls", "Pilot", "Reservation")


def require(ok, location, remedy):
    if not ok:
        raise ValueError(f"{location}: NYE-A1-01 replay incomplete. {remedy} Run check.py again.")


def inputs(engine, transfer):
    paths = [
        ROOT / "skills/verify-contracts/references/lean/Reserve.lean",
        ROOT / "examples/verification/formal/Batch.lean",
        ROOT / "skills/verify-incremental-computation/references/Replay.lean",
        ROOT / "skills/verify-coarse-graining/references/Projection.lean",
        ROOT / "skills/validate-kinetic-closures/references/Kinetic.lean",
        *(HERE / (name + ".lean") for name in LIBRARY),
    ]
    sources = {p.stem: p.read_bytes() for p in paths}
    if engine:
        sources["PhaseFour"] = engine.read_bytes()
    if transfer:
        for name in ("Trees", "Compose"):
            sources[name] = (transfer / (name + ".lean")).read_bytes()
    notes = (HERE / "Interop.md").read_text(encoding="utf-8")
    for name, needed in zip(CLIENTS, (engine, transfer, engine and transfer), strict=True):
        blocks = re.findall(r"^### " + name + r"\n\n\x60{3}lean\n(.*?)^\x60{3}$", notes, re.M | re.S)
        require(len(blocks) == 1, "Interop.md#" + name, "Restore exactly one named Lean block.")
        raw = blocks[0].encode()
        require(sha256(raw).hexdigest() == EXTERNAL[name], "Interop.md#" + name,
                "The client changed. Restore it or review the new client and update its pin.")
        if needed:
            sources[name] = raw
    for name, raw in sources.items():
        if name in EXTERNAL:
            require(sha256(raw).hexdigest() == EXTERNAL[name], name + ".lean",
                    "Provider digest mismatch. Supply the reviewed snapshot or qualify a new adapter.")
    return sources


def invoke(folder, env, *args):
    proc = subprocess.run(args, cwd=folder, env=env, timeout=300, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    require(proc.returncode == 0, args[-1], f"Repair this tool or proof error.\n{proc.stdout[-1800:]}")
    return proc.stdout


def audit(name, log):
    result = {}
    for item in CLIENTS.get(name, ()):
        label = "'NyeStack." + item + "' "
        lines = [s[len(label):] for s in log.splitlines() if s.startswith(label)]
        allowed = {"does not depend on any axioms"}
        if item in {"Engine.imported", "Engine.combined", "Engine.wrongGoal"}:
            allowed.add("depends on axioms: [propext, Classical.choice]")
        require(len(lines) == 1 and lines[0] in allowed, item,
                "Axiom inventory missing or changed. Review the proof dependencies.")
        result[item] = lines[0]
    return result


def replay(engine, transfer):
    sources = inputs(engine, transfer)
    version = ENVIRONMENT["VERSION"]
    env = {k: os.environ[k] for k in ("HOME", "PATH", "ELAN_HOME") if k in os.environ}
    env.update(ELAN_TOOLCHAIN="leanprover/lean4:v" + version, LEAN_PATH=".")
    with TemporaryDirectory(prefix="capability-") as directory:
        root = Path(directory)
        lean = Path(invoke(root, env, "elan", "which", "lean").strip()).resolve(strict=True)
        ENVIRONMENT["verify"](lean)
        env.update(HOME=str(root), PATH=str(lean.parent) + os.pathsep + os.defpath, TMPDIR=str(root))
        info = invoke(root, env, lean, "--version").strip()
        require("version " + version + "," in info and "commit " + PINS[version] + "," in info,
                lean, "Install the exact Lean " + version + " toolchain.")
        result = {"lean": info, "modules": {}, "clients": {}}
        for name, raw in sources.items():
            src = name + ".lean"
            (root / src).write_bytes(raw)
            print(f"Checking {src}", file=sys.stderr, flush=True)
            log = invoke(root, env, lean, "-j1", "-DwarningAsError=true", "-o", name + ".olean", src)
            result["clients"].update(audit(name, log))
            checked = invoke(root, env, lean.with_name("leanchecker"), "-v", name)
            require("replaying " + name in checked.splitlines(), src, "Check the kernel replay log.")
            result["modules"][name] = sha256(raw).hexdigest()
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--engine", type=Path, help="Reviewed PhaseFour.lean file")
    parser.add_argument("--transfer", type=Path, help="Reviewed directory containing Trees.lean and Compose.lean")
    args = parser.parse_args()
    try:
        print(json.dumps(replay(args.engine, args.transfer), sort_keys=True))
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"{exc}\nNo compatibility receipt issued. Check the pins and rerun the same command.")
