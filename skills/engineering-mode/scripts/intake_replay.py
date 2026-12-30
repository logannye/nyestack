"""Replay only reviewed Lean clients in an isolated, already prepared profile."""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from graphlib import TopologicalSorter
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import formal
import intake_probe
import intake_records as records
from intake_records import import_lines as imports
from proof_catalog import Library
import lean_environment
import proof_optional
from engine_io import MIB, decode, encode, key, sha
from gate_arguments import GateParser

MODULE = re.compile(r"[A-Za-z][A-Za-z_0-9]*(?:\.[A-Za-z][A-Za-z_0-9]*)*")


def require(test, location, repair):
    if not test:
        raise ValueError(f"{location}: NYE-INTAKE-02 replay held. {repair} "
                         "Rerun intake_replay.py with a fresh directory.")


def match(file, digest):
    require(file.is_file() and file.resolve(strict=True) == file and file.stat().st_size <= 8 * MIB,
            file, "Restore the exact reviewed bytes at a physical path.")
    data = file.read_bytes()
    require(sha(data) == digest, file, "Restore the reviewed source and digest.")
    return data


def lean_file(module):
    require(type(module) is str and MODULE.fullmatch(module), module, "Use a qualified module name.")
    return module.replace(".", "/") + ".lean"


def sources(root, policy):
    records.validate_sources(policy)
    result = {}
    for name, provider in policy["providers"].items():
        require(re.fullmatch("[a-z]+", name), name, "Use a registered provider.")
        base = root / name
        require(base.is_absolute() and base.resolve(strict=True) == base and
                proof_optional.git(base, "rev-parse", "--show-toplevel") == str(base) and
                proof_optional.git(base, "rev-parse", "HEAD") == provider["rev"] and
                proof_optional.git(base, "remote", "get-url", "origin").removesuffix(".git")
                == "https://github.com/" + provider["repo"] and
                not proof_optional.git(base, "status", "--porcelain", "--ignore-submodules=none"),
                base, "Use the clean, pinned checkout from the named upstream.")
        match(base / "LICENSE", provider["license_sha256"])
        for title, pin in provider["notices"].items():
            match(base / title, pin)
        project = base / "lean" if name == "formalgen" else base
        manifest = decode(match(project / "lake-manifest.json", provider["manifest"]), name)
        rows = manifest["packages"]
        expected = [] if provider["mathlib"] is None else [provider["mathlib"]]
        require([x["rev"] for x in rows if x["name"] == "mathlib"] == expected
                and (project / "lean-toolchain").read_text().strip() == "leanprover/lean4:v" + provider["lean"],
                name, "Restore the provider version and declare any port separately.")
        for dep in rows:
            if dep["name"].lower() in policy["providers"]:
                target = policy["providers"][dep["name"].lower()]
                require(dep["rev"] == target["rev"] and
                        dep["url"].removesuffix(".git") == "https://github.com/" + target["repo"], name,
                        "Reconcile the exact revision of each shared provider before compiling.")
        for module, expected in provider["references"].items():
            match(project / lean_file(module), expected)
    for module, row in policy["modules"].items():
        owner, digest, deps = row[:3]
        base = root / owner
        file = (base / "lean" if owner == "formalgen" else base) / lean_file(module)
        raw = records.migrate(match(file, digest), module, policy["ports"].get(module))
        require(imports(raw) == deps, file, "Check every migrated direct dependency in source order.")
        require(sha(raw) == (row[3] if len(row) == 4 else digest), file, "Check the resulting source pin.")
        result[module] = raw
    return result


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


def prepare(lib, root, lean, policy, clients):
    release = lean_environment.verify(lean)
    require(root.is_absolute() and root.resolve(strict=True) == root and os.pathsep not in str(root),
            root, "Use a physical absolute path to the reviewed environment.")
    digests, graph = records.verify_files(lib, policy, clients)
    pinned = records.table(lib, "catalog")
    foreign = sources(root, policy)
    advanced = proof_optional.profile(lib)["modules"]
    raw = dict(foreign)
    for m in digests.keys() - foreign.keys() - {"Combined"}:
        if m in clients:
            raw[m] = records.client_text(m, clients[m], lib.asset(records.PREFIX + m + ".md"))
        else:
            raw[m] = records.native_text(lib, m, advanced)
    raw["Combined"] = "".join(f"import {name}\n" for name in sorted(clients)).encode()
    require({m: sha(b) for m, b in raw.items()} == digests, root, "Reconcile every reconstructed source.")
    math = root / "mathlib"
    intake_probe.source_files(lean, math, pinned)
    needed = {m for data in raw.values() for m in imports(data) if m.startswith("Mathlib.")}
    needed.update(row[0] for row in pinned.values() if row[0].startswith("Mathlib."))
    reserved = set(raw) | {n.split(".")[0] for n in raw} | {"SourceIndex", "Intake"}
    config = {"modules": {"Intake": {"imports": sorted(needed), "core": dict.fromkeys(reserved)}},
              "licenses": lib.table("advanced-clients.json")["licenses"], "lock": lean_environment.LOCK_SHA256}
    paths, objects = proof_optional.environment(math, config)
    return release, paths, objects, raw, graph, pinned


def kernel_line(name, actual, modules):
    """Lean also replays already built children of a namespace. Require the target exactly once."""
    expected = f"replaying {name}\n".encode()
    lines = actual.splitlines(keepends=True)
    allowed = {f"replaying {n}\n".encode() for n in modules if n == name or n.startswith(name + ".")}
    require(lines.count(expected) == 1 and len(lines) == len(set(lines)) and set(lines) <= allowed,
            name, "Reconcile the target and every nested module in the kernel transcript.")
    return sha(expected)


def write_observer(lib, dest):
    observer = formal.OBSERVER
    # Keep the original canonical expression printer and transitive axiom walk.
    marker = '("signature", toJson'
    template = lib.asset(observer).decode()
    require(template.count(marker) == 1, observer, "Reconcile the value projection with the reviewed observer.")
    projection = '("valueRefs", toJson ((c.value? true).toList.flatMap fun v => v.getUsedConstantsAsSet.toList.map toString)),'
    (dest / "Observe.lean").write_text(template.replace(marker, projection + marker))


def run_graph(graph, jobs, compile_one):
    """Submit only ready modules. Keep failed imports and their blocked consumers distinct."""
    outcomes, errors = {}, {}
    schedule = TopologicalSorter(graph)
    schedule.prepare()
    ready, tasks = [], {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        while True:
            ready.extend(sorted(schedule.get_ready()))
            while ready and len(tasks) < jobs:
                name = ready.pop(0)
                tasks[pool.submit(compile_one, name)] = name
            if not tasks:
                break
            for task in wait(tasks, return_when=FIRST_COMPLETED).done:
                name = tasks.pop(task)
                try:
                    outcomes[name] = task.result()
                    schedule.done(name)
                    print("Replayed", name, flush=True, file=sys.stderr)
                except (ValueError, OSError, subprocess.SubprocessError) as exc:
                    errors[name] = str(exc)
                    print(name, str(exc), flush=True, file=sys.stderr)
    pending = graph.keys() - outcomes.keys() - errors.keys()
    return outcomes, errors, pending


def build(lib, root, lean, dest, prepared, jobs=1):
    """Check the whole candidate against one immutable set of independently reviewed inputs."""
    policy, clients = records.table(lib, "sources"), records.table(lib, "clients")
    release, paths, objects, raw, graph, pinned = prepared
    foreign = policy["modules"]
    math = root / "mathlib"
    require(dest.is_absolute() and dest.resolve() == dest and os.pathsep not in str(dest),
            dest, "Choose an empty physical scratch location.")
    dest.mkdir(mode=0o700, exist_ok=False)
    for name, data in raw.items():
        source = dest / lean_file(name)
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(data)
    write_observer(lib, dest)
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
            print(name, result[:1200].decode(errors="replace"), flush=True, file=sys.stderr)
        actual = command(lean.with_name("leanchecker"), "-v", name)
        record = dict(sha256=sha(raw[name]), kernel=kernel_line(name, actual, raw))
        if name in clients:
            observation = command(lean, "-j1", "--run", "Observe.lean", name)
            observation, proofs = compact(observation, name)
            direct, exports, edges = proof_optional.observation(name, observation)
            require(direct == imports(raw[name]), name, "Match actual imports to the reviewed header.")
            record.update(exports=exports, edges=edges, proofs=proofs)
            (dest / (name + ".jsonl")).write_bytes(observation)
            (dest / (name + ".values.jsonl")).write_bytes(encode(proofs))
        return record

    outcomes, errors, pending = run_graph(graph, jobs, compile_one)
    indexed = intake_probe.observe(lean, math, pinned, dest, command)
    print("Observed source declarations", len(indexed), flush=True, file=sys.stderr)
    if pending or errors:
        controls(lib, dest, lean, env, available=outcomes.keys())
    require(not pending and not errors, "modules",
            f"Repair failed sources {sorted(errors)} and blocked imports {sorted(pending)}.")
    reader = proof_optional.Reader(dest, lean)
    reader.env = env
    names = sorted(n for m in clients for n, r in outcomes[m]["exports"].items()
                   if r["kind"] == "theorem" and n.startswith(("NyeStack.", "IntakeTarget."))
                   and not re.search(r"\.eq_[0-9]+$", n))
    signatures = reader.signatures(names)
    (dest / "signatures.jsonl").write_bytes(b"\n".join(encode(sig) for sig in signatures.values()))
    rejections = controls(lib, dest, lean, env)
    require(prepare(lib, root, lean, policy, clients) == prepared, root,
            "The verifier, source or dependency objects changed. Start from immutable inputs.")
    lib.recheck()
    return {"schema": "nyestack.lean-replay/1", "release": release, "signatures": signatures, "index": indexed, "catalog": key(pinned),
            "rejections": rejections, "profile": key(policy), "clients": key(clients),
            "objects": objects, "modules": outcomes, "imports": graph,
            "scope": "Exact applications in this profile only. No independent permission or core admission."}


def rejection(filename, source, code, raw):
    output = raw.decode(errors="replace")
    errors = [line for line in output.splitlines() if ": error" in line]
    last = len(source.rstrip().splitlines())
    require(code == 1 and len(errors) == 1 and errors[0].startswith(f"{filename}:{last}:")
            and "type mismatch" in errors[0].lower(), filename,
            f"Expect exactly one type mismatch at the final application on line {last}. Got {output[:800]}.")
    return dict(source=sha(source.encode()), diagnostic=sha(raw), location=errors[0].split(": error")[0])


def controls(lib, dest, lean, env, *, available=None):
    return check_controls(records.table(lib, "rejections"), dest, lean, env, available=available)


def check_controls(challenges, dest, lean, env, *, available=None):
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
        results[name] = rejection(path.name, source, run.returncode, run.stdout)
    return results


def check_objects(objects, expected):
    actual = key(objects)
    require(actual == expected, "objects",
            f"Inventory {actual} differs from the approved pin. Check the Mathlib package and object set independently.")


def run(lib, args):
    require(args.trusted_local and args.pin == lib.release, "provider",
            "Review the installation, source checkouts, toolchain and build objects, then supply the approved pin.")
    index = records.Index(lib)
    prepared = prepare(lib, args.root, args.lean, index.policy, index.clients)
    release, _, objects = prepared[:3]
    result = dict(schema="nyestack.intake-check/1", provider=lib.release, authority="none",
                  state="inventory", release=release, objects=objects, objects_pin=key(objects),
                  expected=index.receipt, scope=records.SCOPE)
    if args.action == "replay":
        check_objects(objects, args.objects_pin)
        scratch = args.scratch
        require(scratch.is_absolute() and scratch.resolve(strict=True) == scratch and scratch.is_dir()
                and os.pathsep not in str(scratch) and not scratch.is_relative_to(args.root)
                and not scratch.is_relative_to(HERE.parents[1]), scratch,
                "Use private physical scratch outside the immutable installation and reviewed source trees.")
        with TemporaryDirectory(dir=scratch, prefix="intake-") as tmp:
            report = build(lib, args.root, args.lean, Path(tmp) / "fresh", prepared)
            result.update(state="replayed", observations=records.compare(lib, report),
                          receipt=key(report), modules=len(report["modules"]), clients=len(index.clients),
                          rejected=report["rejections"])
    lib.recheck()
    return dict(result, digest=key(result))


def main():
    cli = GateParser(description=__doc__, allow_abbrev=False)
    commands = cli.add_subparsers(dest="action", required=True)
    for name in ("inspect", "replay"):
        sub = commands.add_parser(name, allow_abbrev=False)
        sub.add_argument("--trusted-local", action="store_true", required=True)
        sub.add_argument("--pin", required=True, help="Approved provider digest from the installed release")
        sub.add_argument("--root", type=Path, required=True, help="Physical directory containing prepared sources")
        sub.add_argument("--lean", type=Path, required=True, help="Approved absolute bin/lean")
        if name == "replay":
            sub.add_argument("--objects-pin", required=True)
            sub.add_argument("--scratch", type=Path, required=True)
    args = cli.parse_args()
    try:
        print(encode(run(Library(), args)).decode())
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        cli.exit(2, f"intake_replay.py: {exc}\n")


if __name__ == "__main__":
    main()
