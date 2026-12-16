"""Compare immutable Git inputs, released packages and managed instructions without applying changes."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORMAL = (".lean", ".tla", ".cfg")
FORMATS = {".py": "program", ".lean": "theorem", ".tla": "model", ".cfg": "model-settings",
           ".json": "data", ".yaml": "settings", ".csv": "data", ".sha256": "digest",
           ".txt": "text", ".md": "reference"}
MAX_BYTES = 2**21


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_tree(repo, revision, *roots):
    """Return inert blobs from a full object name. Never extract files or follow links."""
    def git(*args, data=None):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args],
                                       input=data, timeout=60)

    if revision == "HEAD":
        revision = git("rev-parse", "--verify", "HEAD").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", revision):
        raise ValueError("supply HEAD or a full Git object name from git rev-parse")
    tree = git("rev-parse", "--verify", revision + "^{tree}").decode().strip()
    entries = git("ls-tree", "-rlz", "--full-tree", tree, "--", *roots).split(b"\0")
    paths = {}
    total = 0
    for entry in entries[:-1]:
        meta, raw = entry.split(b"\t", 1)
        mode, kind, oid, size = meta.split()
        name = raw.decode("utf-8")
        if (mode not in (b"100644", b"100755") or kind != b"blob" or not name.isprintable()
                or "\\" in name or ".." in PurePosixPath(name).parts or name in paths):
            raise ValueError(f"{name!r}: use one regular file with an unambiguous path and repeat inventory")
        total += int(size)
        if int(size) > MAX_BYTES or total > 64 * 2**20 or len(paths) >= 8192:
            raise ValueError(f"{name!r}: inventory exceeds review limits. Split inputs and repeat inventory.")
        paths[name] = oid, int(size)
    payload = git("cat-file", "--batch", data=b"".join(oid + b"\n" for oid, _ in paths.values()))
    result = {}
    pos = 0
    for name, (oid, size) in paths.items():
        end = payload.index(b"\n", pos)
        if payload[pos:end].split() != [oid, b"blob", str(size).encode()]:
            raise ValueError(f"{name}: unexpected Git object. Restore the exact tree and retry.")
        pos = end + size + 2
        result[name] = payload[end + 1:pos - 1]
    if pos != len(payload):
        raise ValueError("incomplete inventory. Check Git and retry.")
    return tree, result


def classify(name):
    """Advisory classification only. A suffix cannot grant authority to a program."""
    path = PurePosixPath(name)
    area = path.parts[0]
    owner = path.parts[1] if area == "skills" else {
        "examples": "examples", ".github": "release", ".nyestack": "policy", "tests": "verification",
    }.get(area, "documentation")
    if area == "tests":
        role = "control"
    elif area in (".github", ".nyestack"):
        role = "policy"
    elif path.name == "SKILL.md":
        role = "guide"
    elif path.name in ("skill-routes.json", "capability-index.json"):
        role = "generated"
    elif path.name == "example.py":
        role = "worked-example"
    else:
        role = FORMATS.get(path.suffix, "unclassified")
    return owner, role


def differences(expected, actual):
    return {name: "missing" if name not in actual else "added" if name not in expected else "modified"
            for name in sorted(expected.keys() | actual.keys()) if actual.get(name) != expected.get(name)}


def installed(expected, directory):
    """Check every resource of known packages. Other vendors' packages are outside this inventory."""
    actual = {}
    for package in sorted({name.split("/")[1] for name in expected if name.startswith("skills/")}):
        root = directory / package
        for path in sorted(root.rglob("*")):
            name = f"skills/{package}/{path.relative_to(root).as_posix()}"
            if path.is_symlink() or (not path.is_dir() and not path.is_file()):
                actual[name] = "nonregular"
            elif path.is_file():
                actual[name] = digest(path.read_bytes()) if path.stat().st_size <= MAX_BYTES else "oversize"
    return differences({k: v for k, v in expected.items() if k.startswith("skills/")}, actual)


def inspect(args):
    tree, files = read_tree(args.repo, args.revision)
    hashes = {name: digest(data) for name, data in files.items()}
    records = {name: {"owner": owner, "role": role, "sha256": hashes[name]}
               for name in files for owner, role in [classify(name)]}
    report = {"schema": 1, "tree": tree, "paths": len(records),
              "packages": sum(row["role"] == "guide" for row in records.values()),
              "formal": sorted(name for name in files if name.endswith(FORMAL)),
              "unclassified": sorted(k for k, v in records.items() if v["role"] == "unclassified"),
              "missing_tools": sorted({tool for tool in args.tool if not shutil.which(tool)})}
    if args.details:
        report["resources"] = records
    if args.compare:
        report["source_delta"] = differences(json.loads(args.compare.read_bytes()), hashes)
    if args.installed:
        report["package_delta"] = installed(hashes, args.installed)
    if args.personal or args.project:
        adopt = run_path(str(HERE / "adopt.py"))
        report["instruction_delta"] = [str(c.path) for c in
                                       adopt["plan"](args.project, args.personal, False, args.codex_only)]
    report["matched"] = not any(report.get(k) for k in ("missing_tools", "source_delta", "package_delta",
                                                         "instruction_delta", "unclassified"))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--compare", type=Path, help="path to a frozen path to SHA-256 map")
    parser.add_argument("--installed", type=Path, help="client's skills directory")
    parser.add_argument("--tool", action="append", default=[], help="required executable on PATH (repeatable)")
    location = parser.add_mutually_exclusive_group()
    location.add_argument("--personal", action="store_true")
    location.add_argument("--project", type=Path)
    parser.add_argument("--codex-only", action="store_true")
    args = parser.parse_args()
    result = inspect(args)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["matched"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"NYE-INVENTORY-01: {exc}. Preserve local changes and rerun inventory.py.")
