"""Extract one Rust step on hosted Linux and check its exact inputs on replay.

The receipt ties two jobs of the same run together. Its origin depends on the
workflow's artifact transfer. The separate Lean job checks the model theorem.
The compiler, translators and their correspondence to Rust remain assumptions.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LOCK = HERE.parents[1] / "skills/engineering-mode/references/lean-environment.json"
PINS_SHA256 = "d3c2cf1b28e7200c1bf2edfd1c6b6198182948975fe4b72bcbbc2d132ef72c1a"


def require(condition, location, reason):
    if not condition:
        raise ValueError(
            f"NYE-RELAX-01 {location}: {reason}. Cannot use this extraction. "
            "Restore the reviewed inputs and rerun the hosted extraction. "
            "Recheck with python3 -IB tests/relax/verify.py verify STAGE."
        )


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(path):
    require(path.is_file() and path.resolve() == path.absolute(), path.name, "expected a regular file without links")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_files(root, expected):
    for name, wanted in expected.items():
        actual = digest(root / name)
        require(actual == wanted, name, f"SHA-256 {actual} differs from {wanted}")


def pins():
    check_files(HERE, {"pins.json": PINS_SHA256})
    return json.loads((HERE / "pins.json").read_bytes())


def inputs():
    policy = pins()
    check_files(HERE, policy["sources"])
    check_files(LOCK.parent, {LOCK.name: policy["backend"]["lean_lock"]})
    return policy


def verify_backend(root: Path) -> dict:
    """Check the original Aeneas checkout before any port or build."""
    policy = inputs()
    backend = policy["backend"]
    require((root / ".git").exists(), "aeneas", "expected a Git checkout")
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "HEAD"], cwd=root, timeout=15,
        env={"PATH": os.defpath, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
    ).decode().strip()
    require(revision == backend["revision"], "aeneas/HEAD", "wrong backend revision")
    check_files(root, backend["files"])
    charon = (root / "charon-pin").read_text().splitlines()[-1]
    locked = json.loads((root / "flake.lock").read_bytes())["nodes"]["charon"]["locked"]["rev"]
    require(charon == locked == backend["charon"] == policy["translator"]["charon"],
            "charon-pin", "backend and translator disagree")
    lean = root / "backends/lean"
    require((lean / "lean-toolchain").read_text().strip() == backend["lean"],
            "lean-toolchain", "wrong backend toolchain")
    tree = {}
    for path in lean.rglob("*"):
        require(not path.is_symlink(), path.name, "linked backend input")
        if not path.is_dir():
            tree[path.relative_to(lean).as_posix()] = digest(path)
    require(hashlib.sha256(encode(tree)).hexdigest() == backend["lean_tree_sha256"],
            "backends/lean", "backend tree changed or contains build output")
    return backend


def run_identity(env):
    identity = {}
    for key, pattern in (("GITHUB_REPOSITORY", r"[\w.-]+/[\w.-]+"),
                         ("GITHUB_SHA", "[a-f0-9]{40}"),
                         ("GITHUB_RUN_ID", "[1-9][0-9]*"), ("GITHUB_RUN_ATTEMPT", "[1-9][0-9]*")):
        value = env.get(key)
        require(isinstance(value, str) and re.fullmatch(pattern, value), key, "missing or invalid run identity")
        identity[key] = value
    return identity


def replay_identity(raw):
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return run_identity(os.environ)
    try:
        identity = json.loads(raw)["run"]
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError("NYE-RELAX-01 receipt.json: unreadable run. Restore the original extraction.") from exc
    require(isinstance(identity, dict), "receipt.json", "invalid run record")
    return run_identity(identity)


def receipt(policy, identity):
    return {
        "version": 1, "run": identity, "pins_sha256": PINS_SHA256,
        "verifier_sha256": digest(HERE / "verify.py"),
        "sources": policy["sources"], "rust": policy["rust"], "translator": policy["translator"],
        "binaries": policy["binaries"], "artifacts": policy["artifacts"],
        "required_backend": policy["backend"]["revision"],
        "test": {"name": "compare_widened", "passed": True, "cases": 2 * 7**3},
    }


def check_llbc(path, policy):
    check_files(path.parent, {path.name: policy["artifacts"]["relax.llbc"]})
    doc = json.loads(path.read_bytes())
    translated = doc["translated"]
    local = [f for f in translated["files"] if f["crate_name"] == "relax"]
    require(doc["charon_version"] == policy["translator"]["charon_version"]
            and translated["crate_name"] == "relax" and translated["preset"] == "Aeneas"
            and [t["key"] for t in translated["target_information"]] == [policy["rust"]["target"]]
            and translated["runtime_checks"]["overflow_checks"] is True,
            "relax.llbc", "wrong Charon, crate, preset, target or overflow mode")
    require(len(local) == 1 and local[0]["name"] == {"Local": "src/lib.rs"}
            and local[0]["contents"].encode() == (HERE / "src/lib.rs").read_bytes(),
            "relax.llbc", "embedded source differs from src/lib.rs")


def verify(stage: Path) -> dict:
    """Recompute the receipt from the receiver's pins and the transferred bytes."""
    policy = inputs()
    require(stage.is_dir() and not stage.is_symlink()
            and {p.name for p in stage.iterdir()} == {"relax.llbc", "Relax.lean", "receipt.json"},
            "stage", "expected exactly relax.llbc, Relax.lean and receipt.json")
    check_llbc(stage / "relax.llbc", policy)
    check_files(stage, {"Relax.lean": policy["artifacts"]["Relax.lean"]})
    path = stage / "receipt.json"
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16384,
            path.name, "expected a small regular receipt")
    raw = path.read_bytes()
    expected = receipt(policy, replay_identity(raw))
    require(raw == encode(expected), path.name, "wrong run, inputs, tools, test or output record")
    return expected


def command(cwd, env, executable, *args):
    return subprocess.check_output(
        [executable, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL, timeout=180,
    )


def check_tools(tools, sysroot, env, policy):
    rust, translator = policy["rust"], policy["translator"]
    check_files(tools, translator["files"])
    check_files(sysroot, rust["files"])
    for name, expected in rust["versions"].items():
        report = command(tools, env, sysroot / "bin" / name, "-Vv")
        require(hashlib.sha256(report).hexdigest() == expected, name, "unexpected verbose version")
        fields = dict(line.split(": ", 1) for line in report.decode().splitlines() if ": " in line)
        require(fields["commit-hash"] == rust[name] and fields["host"] == rust["target"]
                and fields["release"] == rust["version"], name, "wrong compiler or Cargo identity")
    charon = tools / "charon"
    version = f"{translator['charon_version']} ({translator['charon']})"
    observed = command(tools, env, charon, "version").decode().strip()
    require(observed == version, "charon", f"version {observed!r} differs from {version!r}")
    require(command(tools, env, charon, "toolchain-version").decode().strip() == rust["toolchain"]
            and Path(command(tools, env, charon, "toolchain-path").decode().strip()) == sysroot,
            "charon", "compiler selection differs from the checked sysroot")
    require(command(tools, env, tools / "aeneas", "-version").decode().strip() == "aeneas " + translator["tag"],
            "aeneas", "unexpected translator version")


def extract(tools: Path, stage: Path) -> dict:
    policy = inputs()
    rust = policy["rust"]
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and os.environ.get("RUNNER_OS") == "Linux" and os.environ.get("RUNNER_ARCH") == "X64"
            and os.environ.get("RUSTUP_TOOLCHAIN") == rust["toolchain"],
            "extract", "use the pinned toolchain on hosted Linux x64")
    identity = run_identity(os.environ)
    temp = Path(os.environ["RUNNER_TEMP"])
    require(HERE == Path(os.environ["GITHUB_WORKSPACE"]) / "tests/relax",
            "tests/relax", "compile the checked source at its original workspace path")
    require(tools.parent == temp and stage.parent == temp and tools != stage,
            "extract", "use separate directories under RUNNER_TEMP")
    stage.mkdir(exist_ok=True)
    require(not stage.is_symlink() and not any(stage.iterdir()), "stage", "use an empty output directory")
    home = Path.home()
    rustup = Path(os.environ.get("RUSTUP_HOME", home / ".rustup"))
    sysroot = rustup / "toolchains" / (rust["toolchain"] + "-" + rust["target"])
    env = {
        "PATH": os.pathsep.join([str(sysroot / "bin"), str(home / ".cargo/bin"), os.defpath]),
        "HOME": str(home), "RUSTUP_HOME": str(rustup), "RUSTUP_TOOLCHAIN": rust["toolchain"],
        "CARGO_NET_OFFLINE": "true", "CARGO_BUILD_JOBS": "1",
    }
    check_tools(tools, sysroot, env, policy)
    # The reference binary pins depend on the build paths. Isolate only Cargo.
    rustc = sysroot / "bin/rustc"
    lib, test = temp / "librelax.rlib", temp / "test"
    require(not any(os.path.lexists(p) for p in (lib, test)),
            "RUNNER_TEMP", "expected fresh librelax.rlib and test output paths")
    command(HERE, env, rustc, "--edition", "2021", "--crate-name", "relax", "--crate-type", "lib",
            "-D", "warnings", "src/lib.rs", "-o", lib)
    check_files(temp, {lib.name: policy["binaries"][lib.name]})
    command(HERE, env, rustc, "--edition", "2021", "--test", "-D", "warnings",
            "--extern", f"relax={lib}", "check.rs", "-o", test)
    check_files(temp, policy["binaries"])
    report = command(HERE, env, test, "--exact", "compare_widened", "--test-threads=1")
    require(b"test compare_widened ... ok" in report and b"1 passed; 0 failed; 0 ignored" in report,
            "check.rs", "the widened comparison did not run and pass")
    check_files(HERE, policy["sources"])
    with tempfile.TemporaryDirectory(dir=temp) as directory:
        work = Path(directory)
        (work / "src").mkdir()
        for name in policy["sources"]:
            (work / name).write_bytes((HERE / name).read_bytes())
        check_files(work, policy["sources"])
        command(work, env, tools / "charon", "cargo", "--preset=aeneas")
        check_llbc(work / "relax.llbc", policy)
        (stage / "relax.llbc").write_bytes((work / "relax.llbc").read_bytes())
    command(stage, env, tools / "aeneas", "-backend", "lean", "relax.llbc")
    check_files(stage, policy["artifacts"])
    (stage / "receipt.json").write_bytes(encode(receipt(policy, identity)))
    return verify(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    hosted = modes.add_parser("extract")
    hosted.add_argument("tools", type=Path)
    hosted.add_argument("stage", type=Path)
    modes.add_parser("verify").add_argument("stage", type=Path)
    args = parser.parse_args()
    try:
        result = extract(args.tools, args.stage) if args.mode == "extract" else verify(args.stage)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"tests/relax/verify.py: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
