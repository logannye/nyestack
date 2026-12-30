"""Prepare the public optional Lean profile on an empty, unprivileged CI runner."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MODE = ROOT / "skills/engineering-mode"
sys.path.insert(0, str(MODE / "scripts"))
import lean_environment
import intake_replay as replay

LINUX_OBJECTS = "PENDING"


def run(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, stdin=subprocess.DEVNULL, timeout=1200)


def checkout(directory, url, rev):
    replay.require(re.fullmatch(r"https://github\.com/[-a-zA-Z0-9_.]+/[-a-zA-Z0-9_.]+", url)
                   and re.fullmatch("[0-9a-f]{40}", rev), directory, "Use a pinned GitHub commit.")
    directory.mkdir(parents=True, exist_ok=False)
    run("git", "init", "-q", cwd=directory)
    run("git", "remote", "add", "origin", url, cwd=directory)
    folders = {"pool": "LeanPool/LeanInfoTheory", "formalgen": "lean"}
    flags = []
    if directory.name in folders:
        run("git", "config", "remote.origin.promisor", "true", cwd=directory)
        run("git", "config", "remote.origin.partialclonefilter", "blob:none", cwd=directory)
        run("git", "sparse-checkout", "set", "--cone", folders[directory.name], cwd=directory)
        flags.append("--filter=blob:none")
    run("git", "fetch", "-q", "--depth=1", "--no-tags", *flags, "origin", rev, cwd=directory)
    run("git", "checkout", "--detach", "-q", rev, cwd=directory)
    replay.require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=directory).decode().strip() == rev,
                   directory, "Restore the exact input.")


def prepare(lib, root, lean, policy, clients, catalog):
    lock = lean_environment.POLICY["optional"]["mathlib"]
    project = root / "mathlib"
    checkout(project, lock["repo"], lock["commit"])
    replay.match(project / "lake-manifest.json", lock["manifest"])
    jobs = [(project / ".lake/packages" / name, row["url"], row["rev"])
            for name, row in lock["packages"].items()]
    jobs.extend((root / name, "https://github.com/" + row["repo"], row["rev"])
                for name, row in policy["providers"].items())
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda a: checkout(*a), jobs))
    assets = replay.sources(root, policy)
    deps = {imp for raw in assets.values() for imp in replay.imports(raw)}
    deps.update(imp for row in clients.values() for imp in row["imports"])
    digests, _ = replay.records.verify_files(lib, policy, clients)
    advanced = replay.proof_optional.profile(lib)["modules"]
    for name in digests.keys() - assets.keys() - clients.keys() - {"Combined"}:
        deps.update(replay.imports(replay.records.native_text(lib, name, advanced)))
    deps.update(row[0] for row in catalog.values())
    paths = sorted(imp.replace(".", "/") + ".lean" for imp in deps if imp.startswith("Mathlib."))
    for path in paths:
        replay.require((project / path).is_file(), path, "Resolve the port against the pinned Mathlib tree.")
    print("Mathlib direct inputs", len(paths), flush=True)
    extras = sorted(m for m in deps if m.startswith("Batteries."))
    run(lean.with_name("lake"), "exe", "cache", "get", *paths, *extras, cwd=project)
    if extras:
        run(lean.with_name("lake"), "build", *extras, cwd=project)


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        sys.exit("Use a fresh hosted runner. Use intake_replay.py with reviewed local inputs for offline replay.")
    root = Path(os.environ["RUNNER_TEMP"]) / "intake"
    root.mkdir()
    lean = Path(os.environ["RUNNER_TEMP"]) / "lean-4.37.1-linux/bin/lean"
    lean_environment.verify(lean)
    lib = replay.Library()
    # This branch measures the hosted object inventory. It cannot attest acceptance.
    policy, clients, catalog = [replay.records.table(lib, k) for k in ("sources", "clients", "catalog")]
    prepare(lib, root, lean, policy, clients, catalog)
    prepared = replay.prepare(lib, root, lean, policy, clients)
    print("Hosted inventory", replay.key(prepared[2]), flush=True)
    results = replay.build(lib, root, lean, root / "fresh", prepared, jobs=4)
    (root / "report.json").write_bytes(replay.encode(results))
    lib.recheck()
    print("Observed", len(results["modules"]), len(results["index"]), len(results["rejections"]))


if __name__ == "__main__":
    main()
