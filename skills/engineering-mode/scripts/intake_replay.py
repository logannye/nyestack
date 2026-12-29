"""Replay only reviewed Lean clients in an isolated, already prepared profile."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import formal
import intake_probe
import lean_environment
import proof_optional
from engine_io import MIB, decode, encode, key, sha
from gate_arguments import GateParser

REF = HERE.parent / "references"
INTAKE = REF / "intake"
MODULE = re.compile(r"[A-Za-z][A-Za-z_0-9]*(?:\.[A-Za-z][A-Za-z_0-9]*)*")


def require(test, location, repair):
    if not test:
        raise ValueError(f"{location}: NYE-INTAKE-02 replay held. {repair} "
                         "Rerun intake_replay.py with a fresh directory.")


def match(file, digest):
    require(file.is_file() and file.resolve() == file and lean_environment.fingerprint(file) == digest,
            file, "Restore the exact reviewed bytes at a physical path.")
    return file.read_bytes()


def imports(raw):
    return re.findall(r"^(?:public |meta |private |protected )*import (?:all )?([^\s,;/]+)",
                      raw.decode(), re.MULTILINE)


def catalog():
    return decode((INTAKE / "catalog.json").read_bytes(), "catalog.json")


def tables():
    def table(name):
        return decode((INTAKE / name).read_bytes(), name)
    return table("sources.json"), table("clients.json")


def lean_file(module):
    require(type(module) is str and MODULE.fullmatch(module), module, "Use a qualified module name.")
    return module.replace(".", "/") + ".lean"


def sources(root, policy):
    result = {}
    for name, provider in policy["providers"].items():
        require(re.fullmatch("[a-z]+", name), name, "Use a registered provider.")
        base = root / name
        match(base / "LICENSE", provider["license_sha256"])
        manifest = decode(match(base / "lake-manifest.json", provider["manifest"]), name)
        require([x["rev"] for x in manifest["packages"] if x["name"] == "mathlib"] == [provider["mathlib"]]
                and (base / "lean-toolchain").read_text().strip() == "leanprover/lean4:v" + provider["lean"],
                name, "Restore the provider version and declare any port separately.")
        for module, expected in provider["references"].items():
            match(base / lean_file(module), expected)
    for module, row in policy["modules"].items():
        owner, digest, deps = row[:3]
        file = root / owner / lean_file(module)
        raw = match(file, digest)
        require(imports(raw) == deps, file, "Check every original direct dependency in source order.")
        for old, new in policy["ports"].get(module, {}).items():
            line = f"import {old}\n".encode()
            require(raw.count(line) == 1, file, "Recheck the renamed import.")
            raw = raw.replace(line, f"import {new}\n".encode())
        require(sha(raw) == (row[3] if len(row) == 4 else digest), file, "Check the resulting source pin.")
        result[module] = raw
    return result


def client_sources(clients):
    sources = {}
    pending = list(clients)
    while pending:
        name = pending.pop()
        if name in sources:
            continue
        require(MODULE.fullmatch(name) and "." not in name, name, "Use a distinct local module name.")
        if name in clients:
            text = (INTAKE / (name + ".md")).read_bytes().split(b"\x60\x60\x60")
            require(len(text) == 3 and text[1].startswith(b"lean\n") and text[1].endswith(b"\n"),
                    name, "Restore one complete fenced Lean source.")
            raw = text[1][5:]
            require(sha(raw) == clients[name]["sha256"] and imports(raw) == clients[name]["imports"],
                    name, "Review client code and register imports and source hash together.")
        else:
            raw = (REF / lean_file(name)).read_bytes()
        sources[name] = raw
        pending.extend(n for n in imports(raw) if "." not in n and n not in {"Lean", "Init", "Std"})
    return sources


def compact(raw, name):
    """Commit both complete fields independently before the 1 MiB declaration parser."""
    require(len(raw) <= 64 * MIB, name, "Split the module into smaller independently checked units.")
    header, _, body = raw.partition(b"\n")
    records = [header]
    proofs = {}
    for line in body.splitlines():
        row = decode(line, name)
        references = row.pop("valueRefs")
        require(type(references) is list and set(references) <= set(row["requires"]),
                row["name"], "Reconcile references in the value with the complete dependency set.")
        proofs[row["name"]] = sorted(references)
        for k in ("signature", "body"):
            require(type(row[k]) is str, name, "Use the existing observer's full elaborated expressions.")
            row[k] = "sha256:" + sha(row[k].encode())
        records.append(encode(row))
    return b"\n".join(records) + b"\n", proofs


def dependency_graph(files):
    return {k: [m for m in imports(v) if m in files] for k, v in files.items()}


def build(root, lean, dest, policy, clients, jobs=2):
    """Rebuild the locked external slice and check local uses in a clean combined import."""
    lean_environment.verify(lean)
    pinned = catalog()
    foreign = sources(root, policy)
    local = client_sources(clients)
    require(not local.keys() & foreign.keys(), "modules", "Remove any use of a reserved provider name.")
    raw = foreign | local
    raw["Combined"] = "".join(f"import {name}\n" for name in sorted(clients)).encode()
    math = root / "mathlib"
    modules = {"modules": {"Intake": {"imports": sorted({m for data in raw.values()
                                                          for m in imports(data) if m.startswith("Mathlib.")} |
                                        {r[0] for r in pinned.values() if r[0].startswith("Mathlib.")}),
                                       "core": dict.fromkeys([*raw, "SourceIndex"])}},
               "licenses": decode((REF / "advanced-clients.json").read_bytes(), "licenses")["licenses"],
               "lock": lean_environment.LOCK_SHA256}
    paths, objects = proof_optional.environment(math, modules)
    dest.mkdir(mode=0o700, exist_ok=False)
    for name, data in raw.items():
        source = dest / lean_file(name)
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(data)
    observer = HERE.parents[2] / formal.OBSERVER
    # Keep the original canonical expression printer and transitive axiom walk.
    marker = '("signature", toJson'
    template = observer.read_text()
    require(template.count(marker) == 1, observer, "Reconcile the value projection with the reviewed observer.")
    projection = '("valueRefs", toJson ((c.value? true).toList.flatMap fun v => v.getUsedConstantsAsSet.toList.map toString)),'
    (dest / "Observe.lean").write_text(template.replace(marker, projection + marker))
    env = dict(LEAN_NUM_THREADS="1", HOME=str(dest), TMPDIR=str(dest), LANG="C.UTF-8",
               PATH=str(lean.parent) + os.pathsep + os.defpath, LEAN_PATH=os.pathsep.join([str(dest), *paths]))

    def command(*args):
        run = subprocess.run(args, cwd=dest, env=env, timeout=600, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        require(run.returncode == 0, args[-1], run.stdout[:12000].decode(errors="replace"))
        return run.stdout

    def compile_one(name):
        source = lean_file(name)
        flags = [] if name in foreign else ["-DwarningAsError=true"]
        result = command(lean, "-j1", *flags, "-o", source[:-5] + ".olean", source)
        if result:
            print(name, result[:1200].decode(errors="replace"), flush=True)
        actual = command(lean.with_name("leanchecker"), "-v", name)
        require(actual.strip() == f"replaying {name}".encode(), name, "Check the kernel replay transcript.")
        record = dict(sha256=sha(raw[name]), kernel=sha(actual))
        if name in clients:
            observation = command(lean, "-j1", "--run", "Observe.lean", name)
            observation, proofs = compact(observation, name)
            direct, exports, edges = proof_optional.observation(name, observation)
            require(direct == imports(raw[name]), name, "Match actual imports to the reviewed header.")
            record.update(exports=exports, edges=edges, proofs=proofs)
            (dest / (name + ".jsonl")).write_bytes(observation)
            (dest / (name + ".values.jsonl")).write_bytes(encode(proofs))
        return record

    graph = dependency_graph(raw)
    outcomes, errors = {}, {}
    pending = set(raw)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        while pending:
            batch = sorted(m for m in pending if set(graph[m]) <= outcomes.keys())
            if not batch:
                break
            tasks = {pool.submit(compile_one, m): m for m in batch}
            for task in as_completed(tasks):
                name = tasks[task]
                try:
                    outcomes[name] = task.result()
                    print("Replayed", name, flush=True)
                except (ValueError, OSError, subprocess.SubprocessError) as exc:
                    errors[name] = str(exc)
                    print(name, str(exc), flush=True)
                pending.remove(name)
    indexed = intake_probe.observe(lean, math, pinned, dest, command)
    print("Observed source declarations", len(indexed), flush=True)
    if pending or errors:
        controls(dest, lean, env, available=outcomes.keys())
    require(not pending and not errors, "modules",
            f"Repair failed sources {sorted(errors)} and blocked imports {sorted(pending)}.")
    reader = proof_optional.Reader(dest, lean)
    reader.env = env
    names = sorted(n for m in clients for n, r in outcomes[m]["exports"].items()
                   if r["kind"] == "theorem" and n.startswith(("NyeStack.", "IntakeTarget."))
                   and not re.search(r"\.eq_[0-9]+$", n))
    signatures = reader.signatures(names)
    (dest / "signatures.jsonl").write_bytes(b"\n".join(encode(sig) for sig in signatures.values()))
    rejections = controls(dest, lean, env)
    return {"schema": "nyestack.lean-replay/1", "signatures": signatures, "index": indexed, "catalog": key(pinned),
            "rejections": rejections, "profile": key(policy), "clients": key(clients),
            "objects": objects, "modules": outcomes, "imports": graph,
            "scope": "Exact applications in this profile only. No independent permission or core admission."}


def controls(dest, lean, env, *, available=None):
    challenges = decode((INTAKE / "rejections.json").read_bytes(), "rejections.json")
    results = {}
    for name, source in challenges.items():
        require(re.fullmatch(r"[A-Z][a-z]+", name) and type(source) is str, name,
                "Use one named rejected strengthening.")
        if available is not None and not set(imports(source.encode())) <= available:
            continue
        path = dest / f"Reject{name}.lean"
        path.write_text(source)
        run = subprocess.run([lean, "-j1", path.name], cwd=dest, env=env, timeout=300,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = run.stdout.decode(errors="replace")
        errors = [line for line in output.splitlines() if ": error" in line]
        require(run.returncode == 1 and len(errors) == 1 and errors[0].startswith(path.name + ":")
                and "type mismatch" in errors[0].lower(),
                path.name, f"Require exactly one type mismatch at the intended application, got {output[:800]}.")
        results[name] = dict(source=sha(source.encode()), diagnostic=sha(run.stdout))
    return results
