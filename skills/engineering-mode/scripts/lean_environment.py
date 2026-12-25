"""Check the reviewed Lean release and its bundled libraries without installing dependencies."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import stat
import sys

LOCK = Path(__file__).resolve().parents[1] / "references/lean-environment.json"
LOCK_SHA256 = "0348f2f839f938887f184d782f6186946bd43d403e8f09a3ec38bfa58a4c9786"
PLATFORMS = {("Darwin", "arm64"): "darwin_aarch64", ("Linux", "x86_64"): "linux"}
BINARIES = ("lean", "leanchecker", "lake")
SUFFIXES = (".olean", ".olean.private", ".olean.server", ".ir", ".so", ".dylib")


def require(ok, at, action):
    if not ok:
        raise ValueError(f"{at}: NYE-LEAN-01 incompatible proof environment. {action} "
                         "Rerun lean_environment.py check with the approved bin/lean.")


def load(path=LOCK):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == LOCK_SHA256, path, "Restore the protected dependency lock.")
    return json.loads(raw)


POLICY = load()
COMMIT = POLICY["commit"]
VERSION = POLICY["version"]


def fingerprint(path):
    require(stat.S_ISREG(path.lstat().st_mode), path, "Use a regular file from the verified release.")
    digest = sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            digest.update(part)
    return digest.hexdigest()


def members(root, tools):
    """Bind the exact set of bundled proof objects and runtime libraries as well as their bytes."""
    lib = root / "lib/lean"
    require(lib.resolve(strict=True) == lib, lib, "Restore the local distribution layout.")
    files = {"bin/" + name: value for name, value in tools.items()}
    for path in lib.rglob("*"):
        require(not path.is_symlink(), path, "Restore the original library tree without redirects.")
        if not path.is_dir() and path.name.endswith(SUFFIXES):
            files[path.relative_to(root).as_posix()] = fingerprint(path)
    raw = json.dumps(files, separators=(",", ":"), sort_keys=True).encode()
    return len(files), sha256(raw).hexdigest()


def verify(lean, *, full=True):
    """The active profile has no external packages. Callers must isolate search paths and build inputs."""
    host = (platform.system(), platform.machine())
    require(host in PLATFORMS, host, "Qualify a distribution for this platform first.")
    label = PLATFORMS[host]
    spec = POLICY["platforms"][label]
    lean = Path(lean)
    require(lean.is_absolute() and lean.name == "lean" and lean.parent.name == "bin"
            and lean.resolve(strict=True) == lean, lean, "Use the absolute, resolved path to the release binary.")
    observed = {}
    for name in BINARIES:
        tool = lean.with_name(name)
        observed[name] = fingerprint(tool)
        require(observed[name] == spec["tools"][name], tool, f"Restore {name} from {spec['archive']}.")
    result = dict(lock=LOCK_SHA256, platform=label, commit=COMMIT, toolchain=POLICY["toolchain"], tools=observed)
    if full:
        count, runtime = members(lean.parents[1], observed)
        require((count, runtime) == (spec["members"], spec["runtime"]), lean.parents[1] / "lib/lean",
                f"Restore all {spec['members']} reviewed members from {spec['archive']}.")
        result.update(runtime=runtime, members=count)
    return result


def project(root):
    """Check the copies needed before the repository controller can run."""
    marker = root / "lean-toolchain"
    require(marker.read_bytes() == (POLICY["toolchain"] + "\n").encode(), marker,
            "Use " + POLICY["toolchain"] + " with a single newline.")
    source = root / "skills/engineering-mode/references"
    load(source / LOCK.name)
    targets = source / "formal-targets.json"
    require(json.loads(targets.read_bytes())["lean"] == COMMIT, targets, "Restore the protected compiler commit.")
    spec = POLICY["platforms"]["linux"]
    for name in ("target-replay", "formal-examples"):
        path = root / ".github/workflows" / (name + ".yml")
        text = path.read_text(encoding="utf-8")
        for item in (spec["archive"], spec["sha256"] + "  lean.tar.zst", f"/lean-{VERSION}-linux/bin/lean"):
            require(text.count(item) == 1, path, f"Use the single reviewed workflow input {item}.")
    return {"lock": LOCK_SHA256, "commit": COMMIT, "external": POLICY["external"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("describe", allow_abbrev=False)
    check = actions.add_parser("check", allow_abbrev=False)
    check.add_argument("--lean", type=Path, required=True)
    check.add_argument("--root", type=Path)
    args = parser.parse_args()
    if args.action == "describe":
        result = {"lock": LOCK_SHA256, "policy": POLICY}
    else:
        result = verify(args.lean)
        if args.root:
            result["project"] = project(args.root)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
