"""Replay each large optional receiver in its own fresh unprivileged job."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_intake_host import checkout, lean_environment, replay, run
from relax import verify as extraction
import intake_models as models


def prepare(base, data):
    lock = lean_environment.POLICY["optional"]["mathlib"]
    math = base / "mathlib"
    checkout(math, lock["repo"], lock["commit"])
    replay.match(math / "lake-manifest.json", lock["manifest"])
    jobs = [(math / ".lake/packages" / k, d["url"], d["rev"]) for k, d in lock["packages"].items()]
    providers = data["providers"]
    jobs.extend((base / name, "https://github.com/" + info["repo"], info["rev"])
                for name, info in providers.items())
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda row: checkout(*row), jobs))
    paths = {}
    for name, spec in providers.items():
        root = base / name
        replay.match(root / ("LICENSE.md" if name == "aeneas" else "LICENSE"), spec["license_sha256"])
        for doc, pin in spec["notices"].items():
            replay.match(root / doc, pin)
        folder = root / "backends/lean" if name == "aeneas" else root
        manifest = json.loads(replay.match(folder / "lake-manifest.json", spec["manifest"]))
        rows = manifest["packages"]
        replay.require((folder / "lean-toolchain").read_text().strip() == spec["toolchain"] and
                       [p["rev"] for p in rows if p["name"] == "mathlib"] == [spec["mathlib"]], name,
                       "Restore original package pins before porting the selected modules.")
        for row in rows:
            dep = providers.get(row["name"].lower())
            if dep:
                replay.require(dep["rev"] == row["rev"] and
                               row["url"].removesuffix(".git") == "https://github.com/" + dep["repo"], name,
                               "Reconcile shared packages before replay.")
        paths[name] = folder
    if data["name"] == "relax":
        result = extraction.verify(base / "result")
        backend = extraction.verify_backend(base / "aeneas")
        replay.require(result["pins_sha256"] == data["extraction"]
                       and backend["revision"] == providers["aeneas"]["rev"],
                       "relax", "Use the matching verified artifact and exact backend.")
        paths["extracted"] = base / "result"
    return paths


def inventory(lib, root, data):
    modules = data["modules"]
    reserved = set(modules) | {m.split(".")[0] for m in modules} | {"Observe"}
    direct = {dep for _, _, deps in modules.values() for dep in deps
              if dep.startswith(("Mathlib.", "Batteries.", "Aesop"))}
    config = {"modules": {"Model": {"imports": sorted(direct), "core": dict.fromkeys(reserved)}},
              "licenses": lib.table("advanced-clients.json")["licenses"], "lock": data["lock"]}
    paths, objects = replay.proof_optional.environment(root, config)
    for name in direct:
        rel = name.replace(".", "/") + ".olean"
        replay.require(sum((Path(p) / rel).is_file() for p in paths) == 1,
                       name, "Build exactly one copy of this declared dependency.")
    return paths, replay.key(objects)


def inputs(lib, roots, data):
    result = {}
    for m, (owner, pin, deps) in data["modules"].items():
        if owner == "local":
            raw = models.local(lib, data, m)
        else:
            raw = replay.match(roots[owner] / replay.lean_file(m), pin)
        replay.require(replay.imports(raw) == deps, m, "Review all direct imports in order.")
        result[m] = raw
    return result


def replay_model(lib, compiler, base, data, graph, approved_objects):
    dest, out = base / "model", base / "audit"
    dest.mkdir()
    out.mkdir()
    roots = prepare(base, data)
    raw = inputs(lib, roots, data)
    for m, src in raw.items():
        path = dest / replay.lean_file(m)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(src)
    focus = data["focus"]
    math = base / "mathlib"
    needed = {n for _, _, deps in data["modules"].values() for n in deps
              if n.startswith(("Mathlib.", "Batteries.", "Aesop"))}
    run(compiler.with_name("lake"), "exe", "cache", "get", *sorted(needed), cwd=math)
    extras = sorted(m for m in needed if m.startswith(("Batteries.", "Aesop")))
    if extras:
        run(compiler.with_name("lake"), "build", *extras, cwd=math)
    paths, objects = inventory(lib, math, data)
    replay.require(objects == approved_objects, focus, "Review the new object inventory before compilation.")
    print("Object inventory", objects, flush=True)
    replay.write_observer(lib, dest)
    env = {"LEAN_PATH": os.pathsep.join([str(dest), *paths]),
           "LEAN_NUM_THREADS": "1", "HOME": str(dest), "LANG": "C.UTF-8", "TMPDIR": str(dest),
           "PATH": str(compiler.parent) + os.pathsep + os.defpath}

    def invoke(label, *args):
        p = subprocess.run(args, cwd=dest, env=env, timeout=1800, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            (out / (label + ".failure.log")).write_bytes(p.stdout)
        replay.require(p.returncode == 0, label, p.stdout[:2400].decode(errors="replace"))
        return p.stdout

    def compile_one(name):
        path = replay.lean_file(name)
        flags = ["-DwarningAsError=true"] if data["modules"][name][0] == "local" else []
        invoke(name, compiler, "-j1", *flags, "-o", path[:-5] + ".olean", path)
        return replay.sha(raw[name])

    built, errors, pending = replay.run_graph(graph, 4, compile_one)
    (out / "compiled.json").write_bytes(replay.encode(built))
    replay.require(not pending and not errors and built.keys() == raw.keys(), focus,
                   f"Repair failures {sorted(errors)} and {len(pending)} blocked imports.")
    checker = compiler.with_name("leanchecker")
    kernel = replay.kernel_line(focus, invoke("module", checker, "-v", focus), raw)
    observed = invoke("observe", compiler, "-j1", "--run", "Observe.lean", focus)
    frame, refs = replay.compact(observed, focus)
    direct, exports, edges = replay.proof_optional.observation(focus, frame)
    replay.require(direct == replay.imports(raw[focus]), focus, "Reconcile actual and pinned imports.")
    record = dict(sha256=replay.sha(raw[focus]), kernel=kernel, exports=exports, edges=edges, proofs=refs)
    (out / "receiver.json").write_bytes(replay.encode(record))
    rejects = replay.check_controls(data["rejections"], dest, compiler, env)
    fresh = invoke("fresh", checker, "-v", "--fresh", focus)
    result = dict(inputs=replay.key(data), objects=objects, fresh=replay.sha(fresh),
                  receiver=record, rejections=rejects)
    (out / "record.json").write_bytes(replay.encode(result))
    replay.require(inventory(lib, math, data) == (paths, objects) and inputs(lib, roots, data) == raw
                   and all((dest / replay.lean_file(m)).read_bytes() == raw[m] for m in built),
                   focus, "Inputs changed during replay. Discard this run and rebuild.")
    return result


def main(kind):
    if (os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted" or
            os.environ.get("GITHUB_ACTIONS") != "true" or kind not in models.MODELS):
        sys.exit("Use a fresh hosted runner and a registered model.")
    base = Path(os.environ["RUNNER_TEMP"])
    lean = base / "lean-4.37.1-linux/bin/lean"
    lean_environment.verify(lean)
    lib = replay.Library()
    data, graph = models.policy(lib, kind)
    expected = models.table(lib, "model-" + kind + "-receipt")
    models.verify(data, expected)
    result = replay_model(lib, lean, base, data, graph, expected["objects"])
    stamp = models.verify(data, result)
    replay.require(result == expected, kind, "Review the new inventory, observer and controls before adoption.")
    lib.recheck()
    print("Checked", kind, len(graph), "modules", stamp)


if __name__ == "__main__":
    main(sys.argv[1])
