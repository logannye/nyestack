"""Inspect or replay the separate, local Mathlib clients. No downloads or activation."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))

import formal
import lean_environment as release
import proof_shapes
from engine_io import MIB, decode, encode, key, sha, tools
from proof_catalog import Library, REF, fields

POLICY = "advanced-clients.json"
RESERVED = {"Lean", "Init", "Std", "Lake", "Combined", "Probe", "Observe"}
SUFFIXES = (*release.SUFFIXES, ".ir.sig")
SCOPE = ("Optional local examples under explicit assumptions. No change to the core, "
         "authorization for project use, or empirical validation.")
SCHEMA = "nyestack.optional-clients/1"


def require(ok, where, repair):
    if not ok:
        raise ValueError(f"{where}: NYE-OPTION-01 optional result held. {repair} "
                         "Recheck with proof_optional.py describe and replay.")


def unpack(data, spec, name):
    """Exactly one reviewed Lean block. Never interpret prose, includes or user queries."""
    fence = b"\x60\x60\x60"
    parts = data.split(fence)
    require(len(parts) == 3 and parts[1].startswith(b"lean\n") and parts[1].endswith(b"\n"),
            name, "Keep exactly one complete Lean block.")
    body = parts[1][5:]
    require(sha(body) == spec["sha256"], name, "Restore the approved source and review profile changes separately.")
    imports = re.findall(r"^import ([.\w]+)$", body.decode(), re.MULTILINE)
    require(imports == spec["imports"] and all(x.startswith("Mathlib.") or x in spec["core"]
                                                or x in spec.get("clients", {}) for x in imports),
            name, "Declare each Mathlib, core or client import in order.")
    return body


def digest(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value)


def distinct(items, limit):
    return (type(items) is list and len(items) <= limit
            and all(type(v) is str and v for v in items) and len(set(items)) == len(items))


def core_imports(lib, name, row):
    refs = row["core"]
    require(type(refs) is dict and len(refs) <= 128 and distinct(row["imports"], 128), name,
            "Supply an ordered import list and complete native closure.")
    needed = {n for n in row["imports"] if not n.startswith("Mathlib.") and n not in row.get("clients", {})}
    for label, ref in refs.items():
        fields(ref, "path sha256", name + "/" + label)
        require(re.fullmatch("[A-Z][A-Za-z0-9_]*", label) and type(ref["path"]) is str and
                ref["path"].endswith("/" + label + ".lean") and sha(lib.source(ref["path"])) == ref["sha256"],
                name, "Recheck the native import and refresh the typed application.")
    pending = list(needed)
    while pending:
        n = pending.pop()
        require(n in refs, name, "Pin every non-Mathlib import.")
        for k, ref in lib.modules[refs[n]["path"]]["imports"].items():
            require(refs.get(k) == ref, name, "Pin the exact transitive imports.")
            if k not in needed:
                needed.add(k)
                pending.append(k)
    require(needed == refs.keys(), name, "Remove unrelated native providers from the profile.")


def clients(row, name, known, seen):
    roots = row["targets"]
    require(type(roots) is dict and 1 <= len(roots) <= 128 and digest(row["declarations"])
            and type(row["boundary"]) is str and row["boundary"].strip()
            and type(row["cases"]) is list and 1 <= len(row["cases"]) <= len(roots), name,
            "Register every named proof, its application or control, and the unresolved boundary.")
    for root, contract in roots.items():
        fields(contract, "kind shape axioms", root)
        require(re.fullmatch(r"NyeStack(?:\.[A-Za-z][A-Za-z0-9_]*){2,}", root)
                and root not in seen and contract["kind"] == "theorem" and digest(contract["shape"])
                and distinct(contract["axioms"], 3) and set(contract["axioms"]) <= formal.CORE, root,
                "Use a distinct theorem within the axiom limit.")
        seen.add(root)
    used = set()
    for i, case in enumerate(row["cases"]):
        where = f"{name}.cases[{i}]"
        fields(case, "questions role theorem requires excludes scope", where)
        target = case["theorem"]
        require(case["role"] in ("law", "challenge", "application")
                and distinct(case["questions"], 64) and case["questions"] and set(case["questions"]) <= known.keys()
                and type(target) is str and target in roots and target not in used
                and type(case["scope"]) is str and case["scope"].strip()
                and distinct(case["requires"], 64) and distinct(case["excludes"], 64)
                and not set(case["requires"]).intersection(case["excludes"]) and target not in case["requires"],
                where, "Identify a distinct theorem, questions, disjoint dependence tests and precise scope.")
        used.add(target)


def import_order(modules):
    """Compile only a closed acyclic graph of explicitly pinned client imports."""
    sources = {}
    for name, row in modules.items():
        direct = [n for n in row["imports"] if n in modules]
        pins = row.get("clients", {})
        require(type(pins) is dict and pins.keys() == set(direct)
                and all(pins[n] == modules[n]["sha256"] for n in direct), name,
                "Bind exactly the direct client imports to their source hashes.")
        sources[name] = "".join(f"import {n}\n" for n in direct).encode()
    root = "".join(f"import {n}\n" for n in modules).encode()
    return formal.import_order(root, sources, POLICY)


def profile(lib):
    data = lib.table(POLICY)
    fields(data, "schema lock licenses modules", POLICY)
    require(data["schema"] == SCHEMA and data["lock"] == release.LOCK_SHA256, POLICY,
            "Retain the protected lock and separate optional profile.")
    names = set(release.POLICY["optional"]["mathlib"]["packages"]) | {"Mathlib"}
    require(type(data["licenses"]) is dict and data["licenses"].keys() == names and
            all(map(digest, data["licenses"].values())), POLICY, "Restore every dependency license pin.")
    modules = data["modules"]
    require(type(modules) is dict and 1 <= len(modules) <= 64, POLICY, "Supply one to 64 modules.")
    expected = {REF + "advanced-" + name.lower() + ".md" for name in modules}
    present = {p for p in lib.resources if p.startswith(REF + "advanced-") and p.endswith(".md")}
    require(expected == present and len(expected) == len(modules), POLICY,
            "Reconcile every client source with exactly one entry.")
    known = lib.table("research-questions.json")["questions"]
    seen = set()
    reserved = {Path(p).stem for p in lib.modules} | RESERVED | {"Mathlib"}
    for name, row in modules.items():
        fields(row, "sha256 imports core declarations targets cases boundary" + (" clients" if "clients" in row else ""), name)
        require(type(row.get("clients", {})) is dict, name, "Supply a map of imported clients to source hashes.")
        require(re.fullmatch("[A-Z][A-Za-z0-9]{0,47}", name) and name not in reserved,
                name, "Use an unambiguous optional module name.")
        core_imports(lib, name, row)
        unpack(lib.asset(REF + "advanced-" + name.lower() + ".md"), row, name)
        clients(row, name, known, seen)
    import_order(modules)
    return data


def load_signatures(lib, policy):
    prefix = "advanced-shapes"
    available = {p.removeprefix(REF) for p in lib.resources
                 if p.startswith(REF + prefix) and p.endswith(".json")}
    parts = [prefix + (f"-{i}" if i > 1 else "") + ".json" for i in range(1, len(available) + 1)]
    require(set(parts) == available and 1 <= len(parts) <= 32, prefix,
            "Register consecutive signature parts starting with advanced-shapes.json.")
    index = {}
    for path in parts:
        rows = lib.table(path)
        require(type(rows) is dict and rows and index.keys().isdisjoint(rows), path,
                "Give each observed type a single position in the generated index.")
        index.update(rows)
    names = {n for row in policy["modules"].values() for n in row["targets"]}
    require(type(index) is dict and index.keys() == names, "advanced-shapes.json",
            "Regenerate the telescope of every optional target.")
    for name in index:
        proof_shapes.validate(index[name], name, name)
    return index


def suppliers(lib, policy, root=None, *, observe=None):
    """Look up imported interfaces separately. Source citations never activate a dependency."""
    imports = lib.table("advanced-imports.json")
    sources = {n.replace(".", "/") + ".lean" for m in policy["modules"].values() for n in m["imports"]
               if n.startswith("Mathlib.")}
    native = {ref["path"] for m in policy["modules"].values() for ref in m["core"].values()}
    require(type(imports) is dict and imports.keys() <= sources | native, "advanced-imports.json",
            "Choose an unambiguous, pinned import of an optional client.")
    result = {}
    for path, spec in imports.items():
        fields(spec, "sha256 signatures", path)
        expected = spec["sha256"]
        require(digest(expected) and type(spec["signatures"]) is dict and 1 <= len(spec["signatures"]) <= 128,
                path, "Pin the source and its selected declarations.")
        if path in native:
            require(sha(lib.source(path)) == expected, path, "Restore the native provider.")
            require(spec["signatures"].keys() <= lib.modules[path]["exports"].keys(), path,
                    "Record each native signature under the module exporting it.")
        elif root is not None:
            require((root / path).resolve(strict=True) == root / path and release.fingerprint(root / path) == expected,
                    path, "Restore the source file from the pinned Mathlib checkout.")
            if observe is not None:
                module = path.removesuffix(".lean").replace("/", ".")
                _, exports, _ = observation(module, observe(module))
                require(spec["signatures"].keys() <= exports.keys(), path,
                        "Record each imported signature under its compiled source module.")
        for name, row in spec["signatures"].items():
            require(name not in result and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.]*", name), path,
                    "Use distinct qualified declaration names.")
            proof_shapes.validate(row, name, name)
            result[name] = dict(signature=row, source=expected)
    return result


def git(root, *args):
    argv = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args]
    env = {"PATH": os.defpath, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    try:
        return subprocess.check_output(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, timeout=90).decode().strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"{root}: NYE-OPTION-02 source unresolved. Restore the locked Git checkout and retry inspect.") from exc


def environment(root, policy):
    require(root.is_absolute() and root.resolve(strict=True) == root and os.pathsep not in str(root), root,
            "Use the absolute physical path to the trusted Mathlib checkout.")
    lock = release.POLICY["optional"]["mathlib"]
    require(release.fingerprint(root / "lake-manifest.json") == lock["manifest"] and
            release.fingerprint(root / "lean-toolchain") == sha((release.POLICY["toolchain"] + "\n").encode()),
            root, "Restore the exact Lake manifest and toolchain.")
    packages = decode((root / "lake-manifest.json").read_bytes(), "manifest")["packages"]
    listed = {p["name"]: dict(rev=p["rev"], url=p["url"]) for p in packages}
    require(listed == lock["packages"] and len(packages) == len(listed), root, "Restore all manifest dependencies.")
    listed["Mathlib"] = dict(rev=lock["commit"], url=lock["repo"])
    require(listed.keys() == policy["licenses"].keys(), POLICY, "Pin the original license for each dependency.")
    paths, files = [], {}
    reserved = RESERVED | policy["modules"].keys() | {n for row in policy["modules"].values() for n in row["core"]}
    for name in [p["name"] for p in reversed(packages)] + ["Mathlib"]:
        base = root if name == "Mathlib" else root / ".lake/packages" / name
        require(base.resolve(strict=True) == base and git(base, "rev-parse", "--show-toplevel") == str(base)
                and git(base, "rev-parse", "HEAD") == listed[name]["rev"]
                and git(base, "remote", "get-url", "origin").removesuffix(".git") == listed[name]["url"].removesuffix(".git")
                and not git(base, "status", "--porcelain", "--untracked-files=normal", "--ignore-submodules=none")
                and release.fingerprint(base / "LICENSE") == policy["licenses"][name], name,
                "Restore the pinned, clean source checkout and its license.")
        lib = base / ".lake/build/lib/lean"
        require(lib.resolve() == lib, name, "Remove redirects from the immutable object tree.")
        if not lib.exists():
            continue
        require(lib.is_dir(), name, "Supply a directory of built Lean objects.")
        paths.append(str(lib))
        for p in lib.rglob("*"):
            require(not p.is_symlink(), p, "Use physical immutable dependency objects.")
            if p.name.endswith(SUFFIXES):
                rel = p.relative_to(lib).as_posix()
                namespace = rel.split("/")[0].split(".")[0]
                require(rel not in files and namespace not in reserved and (namespace != "Mathlib" or name == "Mathlib"),
                        rel, "Remove shadowed modules and keep Mathlib objects in the Mathlib build.")
                files[rel] = [name, release.fingerprint(p)]
    imports = set(x for row in policy["modules"].values() for x in row["imports"] if x.startswith("Mathlib."))
    missing = sorted(x for x in imports if x.replace(".", "/") + ".olean" not in files)
    require(not missing, "Mathlib", f"Build the locked dependencies including {missing}.")
    return paths, dict(lock=policy["lock"], packages=listed, licenses=policy["licenses"],
                       members=len(files), objects=key(files))


def dependencies(edges, root):
    reached, pending = set(), [root]
    while pending:
        n = pending.pop()
        if n not in reached:
            reached.add(n)
            pending.extend(edges.get(n, ()))
    return reached


def observation(name, raw):
    header, separator, body = raw.partition(b"\n")
    require(separator and body, name, "Restore the observer header and declaration rows.")
    imports = decode(header, name)
    require(type(imports) is list and all(type(n) is str and n for n in imports),
            name, "Restore the observer's ordered list of imports.")
    return [n for n in imports if n != "Init"], *formal.declarations(body, name)


def compare(name, row, raw, external):
    """Join only the observed dependency graphs in this client's import closure."""
    imports, exports, edges = observation(name, raw)
    require(imports == row["imports"], name, "Reconcile direct imports with the observer.")
    for module, graph in external.items():
        for n, requirements in graph.items():
            require(edges.setdefault(n, requirements) == requirements, module,
                    f"Resolve the conflicting proof dependency for {n}.")
    require(key(exports) == row["declarations"], name, "Restore all reviewed signatures, definitions and axiom sets.")
    for target, rule in row["targets"].items():
        require(exports.get(target) == rule, target, "Restore the reviewed type and dependencies.")
    checks = {}
    for test in row["cases"]:
        n = test["theorem"]
        used = dependencies(edges, n)
        require(set(test["excludes"]) <= row["targets"].keys() | {
            n for n in edges if n.startswith("NyeStack.")
        }, n, "Name observed optional or native declarations in negative checks.")
        missing = set(test["requires"]) - used
        leaked = set(test["excludes"]) & used
        require(not missing and not leaked, n,
                f"Restore required proof dependencies {sorted(missing)} and remove forbidden ones {sorted(leaked)}.")
        checks[n] = key(sorted(used))
    return dict(interfaces=key(exports), dependencies=key(edges), cases=checks, targets=row["targets"]), edges


class Reader:
    """Run one private sequential verifier with explicit search paths and a shared deadline."""

    def __init__(self, path, lean):
        self.path = path
        self.lean = lean
        self.env = dict(HOME=str(path), TMPDIR=str(path), LEAN_NUM_THREADS="1", LANG="C.UTF-8",
                        PATH=str(lean.parent) + os.pathsep + os.defpath, LEAN_PATH=str(path))
        self.until = time.monotonic() + 2400

    def invoke(self, name, *args, expected=None):
        budget = self.until - time.monotonic()
        require(budget > 0, name, "Retry with all reviewed objects ready and sufficient time.")
        try:
            with (self.path / "log").open("w+b") as log:
                run = subprocess.run(args, cwd=self.path, env=self.env, stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=subprocess.STDOUT, timeout=budget)
                log.seek(0)
                data = log.read(64 * MIB + 1)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValueError(f"{name}: NYE-OPTION-03 replay incomplete. Check local tools and repeat replay.") from exc
        require(run.returncode == 0 and len(data) <= 64 * MIB and (expected is None or data == expected),
                name, "Repair the failed or noisy verification step and replay the complete profile. "
                + data[:400].decode(errors="replace"))
        return data

    def module(self, name, body):
        source = self.path / (name + ".lean")
        require(not source.exists(), name, "Choose noncolliding native and optional module names.")
        source.write_bytes(body)
        self.invoke(name, self.lean, "-j1", "-DwarningAsError=true", "-o", name + ".olean", source.name, expected=b"")
        self.invoke(name, self.lean.with_name("leanchecker"), "-v", name, expected=f"replaying {name}\n".encode())

    def observe(self, name):
        return self.invoke(name, self.lean, "-j1", "-DwarningAsError=true", "--run", "Observe.lean", name)

    def signatures(self, names):
        text = "import Lean\nimport Combined\n" + proof_shapes.PROBE.replace("@NAMES@", encode(names).decode())
        (self.path / "Probe.lean").write_text(text)
        raw = self.invoke("signatures", self.lean, "-j1", "-DwarningAsError=true", "Probe.lean")
        rows = [decode(line, "signatures") for line in raw.splitlines()]
        require(len(rows) == len(names), "signatures", "Regenerate every ordered telescope.")
        for name, row in zip(names, rows):
            proof_shapes.validate(row, name, name)
        return dict(zip(names, rows))


def native_contract(module, expected):
    """The core observer names the file Spec. Only the private name prefix changes on import."""
    prefix = "_private.Spec."
    relocated = {(f"_private.{module}." + n[len(prefix):] if n.startswith(prefix) else n): rule
                 for n, rule in expected.items()}
    require(len(relocated) == len(expected), module,
            "Resolve colliding private declaration names before checking the imported module.")
    return relocated


def replay(lib, policy, args, paths):
    modules = policy["modules"]
    native, sources = {}, {}
    for row in modules.values():
        for name, ref in row["core"].items():
            source = lib.source(ref["path"])
            require(native.setdefault(name, source) == source and sources.setdefault(name, ref["path"]) == ref["path"],
                    name, "Resolve colliding import names.")
    selected = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        reader = Reader(root, args.lean)
        (root / "Observe.lean").write_bytes(lib.asset(formal.OBSERVER))
        graphs = {}
        for name in formal.import_order(b"".join(f"import {n}\n".encode() for n in native), native, POLICY):
            reader.module(name, native[name])
            imports, exports, graphs[name] = observation(name, reader.observe(name))
            declared = re.findall(r"(?m)^\s*(?:public\s+)?import\s+(\w+)", native[name].decode())
            require(set(imports) == set(declared) - {"Init"}, name,
                    "Reconcile actual native imports with the reviewed source.")
            contract = native_contract(name, lib.modules[sources[name]]["exports"])
            formal.compare(sources[name], contract, exports)
        reader.env["LEAN_PATH"] = os.pathsep.join([str(root), *paths])
        for name in import_order(modules):
            row = modules[name]
            body = unpack(lib.asset(REF + "advanced-" + name.lower() + ".md"), row, name)
            reader.module(name, body)
            external = {n: graphs[n] for n in [*row["core"], *row.get("clients", {})]}
            selected[name], graphs[name] = compare(name, row, reader.observe(name), external)
        source = "".join(f"import {n}\n" for n in modules)
        reader.module("Combined", source.encode())
        names = [name for entry in selected.values() for name in entry["targets"]]
        imported = suppliers(lib, policy, args.root, observe=reader.observe)
        require(imported.keys().isdisjoint(names), "imports", "Avoid shadowing imported names.")
        signatures = reader.signatures(names + sorted(imported))
        for name, row in imported.items():
            require(signatures.pop(name) == row["signature"], name, "Restore the imported telescope and source.")
        recorded = load_signatures(lib, policy)
        for name in names:
            require(recorded[name] == signatures[name], name,
                    "Reconcile recorded arguments and conclusion with a fresh joint replay.")
        reader.invoke("Combined", args.lean.with_name("leanchecker"), "-v", "--fresh", "Combined",
                      expected=b"replaying Combined with --fresh\n")
    result = dict(state="replayed", modules=selected, native={n: sha(data) for n, data in native.items()},
                  combined=sha(source.encode()), imported=key(imported), signatures=key(signatures),
                  observer=lib.resources[formal.OBSERVER])
    if args.signatures:
        result["telescopes"] = signatures
    return result


def run(args):
    lib = Library()
    policy = profile(lib)
    load_signatures(lib, policy)
    imported = suppliers(lib, policy)
    output = dict(schema=SCHEMA, provider=lib.release, policy=key(policy), imported=key(imported),
                  state="inventory", scope=SCOPE)
    if args.action == "describe":
        output["clients"] = policy["modules"]
        output["suppliers"] = sorted(imported)
    else:
        require(args.trusted_local, "permission", "Review this local provider, source and tools before --trusted-local.")
        require(args.pin == lib.release, "provider", "Use the approved provider digest.")
        release_info = release.verify(args.lean)
        tool_pin = key(tools(args.lean, lib.files))
        require(args.tool_pin == tool_pin, "tools", "Check both trusted binaries against proof_library.py describe.")
        paths, objects = environment(args.root, policy)
        suppliers(lib, policy, args.root)
        output.update(environment=objects, objects_pin=key(objects), release=release_info, tool_pin=tool_pin)
        if args.action == "replay":
            require(args.objects_pin == key(objects), "objects", "Verify the dependency objects against an independent pin.")
            output.update(replay(lib, policy, args, paths))
            require((paths, objects) == environment(args.root, policy) and release_info == release.verify(args.lean)
                    and imported == suppliers(lib, policy, args.root),
                    "environment", "The provider changed. Restore an immutable checkout and verifier.")
    lib.recheck()
    return dict(output, receipt=key(output))


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("describe")
    for verb in ("inspect", "replay"):
        cmd = sub.add_parser(verb, allow_abbrev=False)
        cmd.add_argument("--lean", type=Path, required=True)
        cmd.add_argument("--root", type=Path, required=True)
        cmd.add_argument("--pin", required=True)
        cmd.add_argument("--tool-pin", required=True)
        cmd.add_argument("--trusted-local", action="store_true")
        if verb == "replay":
            cmd.add_argument("--objects-pin", required=True)
            cmd.add_argument("--signatures", action="store_true")
    sys.stdout.buffer.write(encode(run(cli.parse_args())) + b"\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        sys.exit(f"Optional proof replay unavailable. {exc}")
