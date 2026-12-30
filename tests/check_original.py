"""Isolated comparison with the same selected sources on their published pins."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_adapters import compile_all
from check_intake_host import checkout, replay, run


def prepare(root, data):
    projects = data["projects"]
    todo = [(root / k, "https://github.com/" + row["repo"], row["rev"]) for k, row in projects.items()]
    math = root / "mathlib"
    if data["mathlib"]:
        todo.append((math, "https://github.com/leanprover-community/mathlib4", data["mathlib"]))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda row: checkout(*row), todo))
    folders = {}
    for k, row in projects.items():
        base = root / k
        replay.match(base / "LICENSE", row["license_sha256"])
        for file, pin in row["notices"].items():
            replay.match(base / file, pin)
        folder = base / "lean" if k == "formalgen" else base
        manifest = json.loads(replay.match(folder / "lake-manifest.json", row["manifest"]))
        replay.require((folder / "lean-toolchain").read_text().strip() == "leanprover/lean4:v" + data["compiler"],
                       k, "Restore the original compiler pin.")
        for dep in manifest["packages"]:
            name = dep["name"].lower()
            if name in projects:
                replay.require(projects[name]["rev"] == dep["rev"], dep["name"], "Reconcile original sources.")
            elif name == "mathlib":
                replay.require(data["mathlib"] == dep["rev"], k, "Reconcile original Mathlib.")
        folders[k] = folder
    return folders


def packages(root, lean, deps):
    math = root / "mathlib"
    if not math.exists():
        return []
    manifest = json.loads((math / "lake-manifest.json").read_bytes())
    todo = [(math / ".lake/packages" / p["name"], p["url"].removesuffix(".git"), p["rev"])
            for p in manifest["packages"]]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda row: checkout(*row), todo))
    if root.joinpath("lean-4.29.0-rc6-linux/bin/lean") == lean:
        widgets = math / ".lake/packages/proofwidgets"
        run("git", "fetch", "--depth=1", "origin", "tag", "v0.0.92", cwd=widgets)
        tagged = subprocess.check_output(["git", "rev-parse", "v0.0.92^{commit}"], cwd=widgets)
        replay.require(tagged.strip() == b"2e58165a9dcdca9837b666528f974299ee1a51cc",
                       widgets.name, "Resolve the official tag at the pinned source.")
    targets = sorted(m.replace(".", "/") + ".lean" for m in deps if m.startswith("Mathlib."))
    extras = sorted(m for m in deps if m.startswith(("Aesop", "Batteries.")))
    run(lean.with_name("lake"), "exe", "cache", "get", *targets, cwd=math)
    if extras:
        run(lean.with_name("lake"), "build", *extras, cwd=math)
    return [str(p / ".lake/build/lib" / tail) for p in [math, *(r[0] for r in todo)]
            for tail in ("lean", "") if (p / ".lake/build/lib" / tail).is_dir()
            and (bool(tail) or not (p / ".lake/build/lib/lean").exists())]


def main(kind):
    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted" or not re.fullmatch("[a-z]+", kind):
        sys.exit("Use a fresh hosted runner with an original release name.")
    data = json.loads((HERE / "originals" / (kind + ".json")).read_bytes())
    root = Path(os.environ["RUNNER_TEMP"])
    lean = root / ("lean-" + data["compiler"] + "-linux/bin/lean")
    version = subprocess.check_output([lean, "--version"]).decode()
    print(version)
    dest, out = root / "original", root / "audit"
    dest.mkdir()
    out.mkdir()
    folders = prepare(root, data)
    graph, deps = {}, set()
    sources = data["modules"]
    for m, (k, pin) in sources.items():
        path = replay.lean_file(m)
        raw = replay.match(folders[k] / path, pin)
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        (dest / path).write_bytes(raw)
        names = replay.imports(raw)
        graph[m] = [n for n in names if n in sources]
        deps.update(n for n in names if n not in sources)
    paths = packages(root, lean, deps)
    env = {"LEAN_PATH": os.pathsep.join([str(dest), *paths]), "LEAN_NUM_THREADS": "1",
           "HOME": str(dest), "LANG": "C.UTF-8", "TMPDIR": str(dest),
           "PATH": str(lean.parent) + os.pathsep + os.defpath}
    compile_all(dest, out, lean, env, graph, sources)
    roots = sorted(set(sources) - {n for row in graph.values() for n in row})
    source = "".join("import " + m + "\n" for m in roots)
    (dest / "Together.lean").write_text(source)
    commands = [[lean, "-j1", "-o", "Together.olean", "Together.lean"]]
    if kind == "statlib":
        exported = dest / "clock.export"
        with exported.open("xb") as output:
            subprocess.run([lean.with_name("leanexport"), *roots, "--",
                            "ProbabilityTheory.klDiv_trim_stoppingTime"], check=True, stdout=output,
                           cwd=dest, env=env, timeout=1200)
        replay.require(exported.stat().st_size > 100, kind, "Export the theorem and its dependencies.")
        commands.append([lean.with_name("leanchecker"), "--from-export", exported.name])
    elif lean.with_name("leanchecker").exists():
        commands.extend([lean.with_name("leanchecker"), "-v", name] for name in roots)
    outputs = []
    for cmd in commands:
        observed = subprocess.check_output(cmd, cwd=dest, env=env, timeout=900)
        outputs.append(observed.decode())
    record = dict(compiler=version, original=replay.key(data), imports=graph, roots=roots, observations=outputs)
    (out / "original.json").write_bytes(replay.encode(record))
    print("Original", kind, len(sources), len(roots), len(commands), replay.key(record))


if __name__ == "__main__":
    main(sys.argv[1])
