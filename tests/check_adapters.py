"""Check exact, isolated upstream proof closures on a fresh runner."""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from graphlib import TopologicalSorter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_intake_host import checkout, lean_environment, replay, run

BEGIN = time.monotonic()


def prepare(base, lock, data):
    math = base / "mathlib"
    checkout(math, lock["repo"], lock["commit"])
    replay.match(math / "lake-manifest.json", lock["manifest"])
    todo = [(math / ".lake/packages" / k, d["url"], d["rev"]) for k, d in lock["packages"].items()]
    for k, (slug, rev, _) in data["providers"].items():
        todo.append((base / k, "https://github.com/" + slug, rev))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda row: checkout(*row), todo))
    paths = {"local": HERE / "test-receivers"}
    for k, (_, _, license_pin) in data["providers"].items():
        upstream = base / k
        replay.match(upstream / ("LICENSE.md" if k == "aeneas" else "LICENSE"), license_pin)
        paths[k] = upstream / "backends/lean" if k == "aeneas" else upstream
    return paths


def imports(b):
    text = b.decode()
    while True:
        updated = re.sub(r"(?s)/-(?:(?!/-|-/).)*?-/", " ", text)
        if text == updated:
            return re.findall(r"(?m)^\s*(?:(?:private|public|meta|all)\s+)*import\s+(?:all\s+)?([\w.]+)", text)
        text = updated


def compile_all(dest, out, compiler, env, graph, sources):
    tracker = TopologicalSorter(graph)
    tracker.prepare()
    failures, blocked = [], []
    seen = {}

    def compile_one(m):
        path = replay.lean_file(m)
        flags = ["-DwarningAsError=true"] if sources[m][0] == "local" else []
        args = [compiler, "-j1", *flags, "-o", path[:-5] + ".olean", path]
        p = subprocess.run(args, cwd=dest, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=780)
        (out / (m + ".log")).write_bytes(p.stdout + p.stderr)
        if p.returncode:
            print("FAIL", m, (p.stdout + p.stderr).decode(errors="replace")[:1300], flush=True)
        return p.returncode

    pending = {}
    ready = []
    with ThreadPoolExecutor(4) as pool:
        while tracker.is_active():
            ready.extend(tracker.get_ready())
            while ready and len(pending) < 4:
                m = ready.pop(0)
                if any(k not in seen for k in graph[m]):
                    blocked.append(m)
                    tracker.done(m)
                else:
                    pending[pool.submit(compile_one, m)] = m
            if not pending:
                continue
            for f in wait(pending, return_when=FIRST_COMPLETED)[0]:
                m = pending.pop(f)
                if f.result() == 0:
                    seen[m] = sources[m][1]
                    if len(seen) % 50 == 0:
                        print("compiled", len(seen), m, int(time.monotonic() - BEGIN), flush=True)
                else:
                    failures.append(m)
                tracker.done(m)
    counts = {"passed": seen, "failed": failures, "blocked": blocked}
    (out / "summary.json").write_text(json.dumps(counts, sort_keys=True))
    replay.require(not failures and len(seen) == len(sources), failures, "Repair the failed modules and rebuild.")


def main(kind):
    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted" or kind not in {"rs", "nn"}:
        sys.exit("Use an isolated GitHub-hosted runner.")
    base = Path(os.environ["RUNNER_TEMP"])
    compiler = base / "lean-4.37.1-linux/bin/lean"
    lean_environment.verify(compiler)
    lock = lean_environment.POLICY["optional"]["mathlib"]
    data = json.loads((HERE / (kind + "-source.json")).read_bytes())
    sources = data["modules"]
    if kind == "rs":
        sources["Relax"] = ["local", "ae27284e3c2a817475d3783637f9c1f4a171a1d77614a388fbad6ed39ae02d64"]
        data["roots"].append("Relax")
    dest, out = base / "proof", base / "audit"
    dest.mkdir()
    out.mkdir()
    roots = prepare(base, lock, data)
    graph = {}
    needed = set()
    for m, (name, pin) in sources.items():
        src = replay.lean_file(m)
        raw = replay.match(roots[name] / (src + ".txt" if name == "local" else src), pin)
        (dest / src).parent.mkdir(exist_ok=True, parents=True)
        (dest / src).write_bytes(raw)
        deps = imports(raw)
        graph[m] = [n for n in deps if n in sources]
        needed.update(n for n in deps if n.startswith(("Mathlib.", "Batteries.", "Aesop")))
    math = base / "mathlib"
    run(compiler.with_name("lake"), "exe", "cache", "get", *sorted(needed), cwd=math)
    extras = sorted(m for m in needed if m.startswith(("Batteries.", "Aesop")))
    if extras:
        run(compiler.with_name("lake"), "build", *extras, cwd=math)
    run("df", "-h", ".", cwd=dest)
    paths = [math, *(math / ".lake/packages" / k for k in sorted(lock["packages"]))]
    env = {"LEAN_PATH": os.pathsep.join([str(dest), *(str(p / ".lake/build/lib/lean") for p in paths)]),
           "LEAN_NUM_THREADS": "1", "HOME": str(dest), "LANG": "C.UTF-8", "TMPDIR": str(dest),
           "PATH": str(compiler.parent) + os.pathsep + os.defpath}
    compile_all(dest, out, compiler, env, graph, sources)
    focus = "IntakeNeural" if kind == "nn" else "IntakeRelax"
    statements = ["NyeStack.Intake.neuralBellman", "NyeStack.Intake.reluBellman"] if kind == "nn" else ["NyeStack.Intake.Relaxation.rustRelaxRefines", "NyeStack.Intake.Relaxation.rustRelaxOverflow"]
    probe = "import " + focus + "\n" + "".join("#print axioms " + n + "\n" for n in statements)
    (dest / "Confirm.lean").write_text(probe)
    for args in ([compiler, "-j1", "Confirm.lean"], [compiler.with_name("leanchecker"), "-v", "--fresh", focus]):
        raw = subprocess.check_output(args, cwd=dest, env=env, timeout=1300)
        (out / (args[0].name + ".txt")).write_bytes(raw)
        print(sha256(raw).hexdigest(), raw[:1500], flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
