"""Observe named Lean declarations and bounded TLC results against an independent target list."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
INV = run_path(str(HERE / "inventory.py"))
GATE = run_path(str(HERE / "verification_gate.py"))
TARGETS = "skills/engineering-mode/references/formal-targets.json"
OBSERVER = "skills/verify-contracts/references/lean/Observer.lean"
LEAN = "f72c35b3f637c8c6571d353742168ab66cc22c00"
PORT = "6be762c4573d467cf3159beda61a8e74cc269a36"
PARENT_REGISTRY = "65d81bb91a0d0c5f1b71664467aa8b6c4acb18169ec42c3ff106a6511b3c0f4d"
PORT_REGISTRY = "da0f4126a967f90c31629c4732d3f103f4e5413ca3eff4554d5b20f3cac52699"
PARENT_SOURCES = "c80df023aa535238a711627cfd5be35577902ade660cf0405ea89fe6ee12d584"
PORT_SOURCES = "bba3d0cf74d52537bee2b239ebffd906712c3e44997484d9b6afed13af9f66ef"
PARENT_PARTS = "fde5c3086438cb9f128cf6313259e1eb02e76f83c1383201d4b4925dfcaf1fc0"
PORT_PARTS = "8f76fe9308c381f61b15baf1a8f9bfa9113956b9b0255400483cfdc13b85fef0"
PARENT_OBSERVER = "e9e91f1feafa5cc22e44b16806806fbe8ca82b11ec6c2358e44cf3b8004dc1df"
PORT_OBSERVER = "27cf56b25ada986a89ffa43b108c5a0be96ad6ada32ed8ce95df100875634a70"
JAR = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
CORE = frozenset(("propext", "Classical.choice", "Quot.sound"))
FORMAL = (".lean", ".cfg", ".tla")
RECHECK = "Rerun formal.py with the trusted target registry and pinned tools."


def check(condition, where, repair):
    if not condition:
        raise ValueError(f"{where}: NYE-TARGET-01 {repair}. {RECHECK}")


def digest(data):
    return sha256(data).hexdigest()


def identity(record):
    return GATE["canonical_sha"](record)


PART_PREFIX = str(PurePosixPath(TARGETS).with_name("formal-part-"))
PART = re.compile(re.escape(PART_PREFIX) + r"[a-z][a-z0-9-]{0,63}\.json")
PART_LIMIT = 16
COLUMNS = ("version", "lean", "tlc", "observer", "modules", "runs")


def registry(read, paths):
    """Resolve bounded data only. Return the logical obligations and the exact physical commitments."""
    raw = read(TARGETS)
    check(type(raw) is bytes, TARGETS, "restore the reviewed target index")
    root = GATE["load"](raw, TARGETS)
    version = root.get("version") if type(root) is dict else None
    check(type(version) is int and version in (1, 2), TARGETS, "use schema 1 or 2")
    GATE["fields"](root, COLUMNS if version == 1 else (*COLUMNS, "parts"), TARGETS)
    check(type(root["modules"]) is dict and type(root["runs"]) is dict, TARGETS,
          "supply the reviewed module and run maps")
    parts = root.get("parts", {})
    check(version == 1 or type(parts) is dict and 1 <= len(parts) <= PART_LIMIT, TARGETS,
          f"list between one and {PART_LIMIT} nonempty parts for schema 2")
    pins = {TARGETS: digest(raw)}
    for path, value in parts.items():
        check(PART.fullmatch(path) and type(value) is str and GATE["DIGEST"].fullmatch(value), path,
              "use a lowercase formal-part-<name>.json path under engineering-mode references and its SHA-256")
    observed = {p for p in paths if p.startswith(PART_PREFIX) and p.endswith(".json")}
    check(observed == set(parts), TARGETS,
          f"reconcile missing or unlisted parts {sorted(observed ^ set(parts))}")
    modules = dict(root["modules"])
    for path, expected in sorted(parts.items()):
        data = read(path)
        check(type(data) is bytes and digest(data) == expected, path,
              "restore the exact reviewed part or seek approval for an updated index")
        part = GATE["load"](data, path)
        GATE["fields"](part, ("version", "modules"), path)
        rows = part["modules"]
        check(type(part["version"]) is int and part["version"] == 1 and type(rows) is dict and rows, path,
              "supply a nonempty version 1 module part")
        duplicate = rows.keys() & modules.keys()
        check(not duplicate, path, f"give each module one owner, including {sorted(duplicate)}")
        modules.update(rows)
        pins[path] = expected
    logical = {k: root[k] for k in COLUMNS}
    logical.update(version=1, modules=dict(sorted(modules.items())))
    return logical, pins


def tree_registry(files):
    return registry(files.get, files)


def disk_registry(directory=HERE.parent / "references"):
    """Read only flat, regular, bounded registry files in the selected trusted directory."""
    def read(path):
        local = directory / PurePosixPath(path).name
        check(local.is_file() and not local.is_symlink(), path, "restore a regular registry file")
        with local.open("rb") as stream:
            return stream.read(GATE["LIMIT"] + 1)

    names = (str(PurePosixPath(TARGETS).with_name(f.name)) for f in directory.glob("formal-part-*.json"))
    return registry(read, names)


def select_registry(repo, files, parent):
    """Changing even the physical partition needs the prior, independently protected transition."""
    trusted, pins = disk_registry()
    candidate, proposed = tree_registry(files)
    if pins == proposed:
        check(trusted == candidate, TARGETS, "recheck parsing of matching registry bytes")
        return trusted
    check(parent, TARGETS, "supply the protected parent to authorize changed registry files")
    transition = run_path(str(HERE / "successor.py"))
    _, before = INV["read_tree"](repo, parent)
    check(tree_registry(before) == (trusted, pins), TARGETS, "use the entire protected base registry")
    check(transition["authorize"](before, files), TARGETS, "obtain prior approval for new formal inputs")
    transition["obligations"](before, files)
    return candidate


def declarations(raw, path):
    """Keep elaborated statements, definitions and axiom sets separate from replaceable proofs."""
    rows = {}
    dependencies = {}
    for line in raw.splitlines():
        row = GATE["load"](line, path)
        GATE["fields"](row, ("name", "kind", "internal", "axioms", "requires", "signature", "body"), path)
        name = row["name"]
        site = f"{path}#{name}"
        check(name and name not in dependencies, site, "resolve ambiguous declaration names")
        unexpected = set(row["axioms"]) - CORE
        check(not unexpected and row["kind"] != "axiom", site,
              f"remove the unsupported axiom or placeholder {sorted(unexpected)}")
        dependencies[name] = sorted(row["requires"])
        if row["internal"] and row["kind"] == "theorem":
            continue
        rows[name] = {"kind": row["kind"], "shape": identity([row["signature"], row["body"]]),
                      "axioms": sorted(row["axioms"])}
    check(rows, path, "no declarations observed, restore the intended exports")
    return dict(sorted(rows.items())), dependencies


def compare(path, expected, actual):
    # Lean materializes reserved equation lemmas on demand when a proof uses simp.
    # Their parent definitions remain mandatory. Only reviewed, generated auxiliaries may be absent.
    optional = {name for name in expected if re.search(r"\.eq_[0-9]+$", name)
                and expected[name]["kind"] == "theorem"
                and expected.get(name.rsplit(".", 1)[0], {}).get("kind") == "definition"}
    changed = (expected.keys() ^ actual.keys()) - optional
    check(not changed, path, f"reconcile added or missing exports {sorted(changed)}")
    for name, rule in expected.items():
        if name in optional and name not in actual:
            continue
        entry = actual[name]
        site = f"{path}#{name}"
        check(entry["kind"] == rule["kind"] and entry["shape"] == rule["shape"], site,
              "restore the protected statement and its definitions or request a new target")
        check(set(entry["axioms"]) <= set(rule["axioms"]), site, "remove additional trust assumptions")


def lean_sources(files):
    return identity({p: digest(data) for p, data in files.items() if p.endswith(".lean")})


def inspection_program(source, commit):
    """Use only protected bytes. The Lean 4.37 collector runs in CoreM."""
    if commit == LEAN:
        return source
    check(commit == PORT and digest(source) == PARENT_OBSERVER, OBSERVER,
          "restore the reviewed parent collector before adapting it")
    adapted = source.replace(
        b'let (_, assumptions) := ((CollectAxioms.collect n).run env).run {}',
        'let (assumptions, _) ← (collectAxioms n : CoreM (Array Name)).toIO '
        '{fileName := "Observe", fileMap := default} {env}'.encode(),
    ).replace(b'assumptions.axioms.map toString', b'assumptions.map toString')
    check(digest(adapted) == PORT_OBSERVER, OBSERVER, "restore the exact port of the inspection program")
    return adapted


def inventory(files, targets):
    """Every formal input belongs to one observer, export group, reachable import or finite run."""
    GATE["fields"](targets, COLUMNS, TARGETS)
    if targets["lean"] == PORT:
        check(identity(targets) == PORT_REGISTRY and lean_sources(files) == PORT_SOURCES, TARGETS,
              "restore the complete reviewed Lean 4.37.1 registry and sources before changing compilers")
    check(type(targets["version"]) is int and targets["version"] == 1
          and targets["lean"] in (LEAN, PORT) and targets["tlc"] == JAR, TARGETS, "restore the reviewed trust policy")
    check(OBSERVER in files and digest(files[OBSERVER]) == targets["observer"], OBSERVER,
          "restore the reviewed inspection program")
    actual = {key for key in files if key.endswith(FORMAL)}
    registered = {OBSERVER}
    helpers = []
    for path, entry in targets["modules"].items():
        GATE["fields"](entry, ("exports", "imports"), path)
        check(path.endswith(".lean") and path != OBSERVER and entry["exports"], path, "register named exports")
        registered.add(path)
        for name, ref in entry["imports"].items():
            GATE["fields"](ref, ("path", "sha256"), path)
            check(re.fullmatch("[A-Z][A-Za-z0-9_]*", name) and name not in ("Spec", "Init", "Lean", "Std")
                  and ref["path"].endswith("/" + name + ".lean"), path, f"resolve the imported helper {name} at {ref['path']}")
            helpers.append((path, ref))
            registered.add(ref["path"])
        for name, rule in entry["exports"].items():
            GATE["fields"](rule, ("kind", "shape", "axioms"), name)
            check(set(rule["axioms"]) <= CORE and GATE["DIGEST"].fullmatch(rule["shape"]), name,
                  "supply the elaborated target and approved axioms")
    for cfg, entry in targets["runs"].items():
        GATE["fields"](entry, ("model", "model_sha256", "config_sha256", "properties", "outcome"), cfg)
        model = entry["model"]
        check(cfg.endswith(".cfg") and model.endswith(".tla") and cfg in files and model in files
              and digest(files[model]) == entry["model_sha256"] and digest(files[cfg]) == entry["config_sha256"],
              cfg, f"restore the reviewed model {model} and configuration")
        check(re.findall(r"(?m)^INVARIANT\s+(\w+)", files[cfg].decode()) == entry["properties"]
              and entry["properties"], cfg, "restore every reviewed invariant")
        outcome = entry["outcome"]
        check((type(outcome) is int and outcome > 0) or outcome == "stale-lease", cfg,
              "supply the expected state count or registered counterexample")
        registered.update((cfg, model))
    check(not (registered ^ actual), TARGETS, f"classify every missing or extra input {sorted(registered ^ actual)}")
    for path, ref in helpers:
        check(digest(files[ref["path"]]) == ref["sha256"], ref["path"],
              f"restore the reviewed import used by {path} or review a new dependency")
    return sorted(registered)


def plan(files, targets, tree, run):
    inventory(files, targets)
    observations = {}
    for path, entry in targets["modules"].items():
        observations[path] = {"kind": "kernel", "source": digest(files[path]), "expected": entry["exports"],
                              "imports": entry["imports"]}
    for path, entry in targets["runs"].items():
        observations[path] = {"kind": "bounded", "source": digest(files[path]), "expected": entry}
    observations["control/false"] = {"kind": "control", "expected": "refuted-false"}
    observations["control/true"] = {"kind": "control", "expected": "accepted-true"}
    return {"tree": tree, "run": run, "trust": identity(targets), "checker": digest(Path(__file__).read_bytes()),
            "obligations": observations}


def reconcile(expected, observations):
    """Called by the controller on its own subprocess results, never on PR-supplied verdicts."""
    pinned = identity(expected)
    seen = set()
    for row in observations:
        GATE["fields"](row, ("plan", "target", "kind", "result", "detail"), "observation")
        path = row["target"]
        check(row["plan"] == pinned, path, "use this tree, checker, policy and run")
        check(path in expected["obligations"] and path not in seen, path, "remove duplicate or unsolicited evidence")
        seen.add(path)
        spec = expected["obligations"][path]
        check(spec["kind"] == row["kind"], path, "run the assigned checker")
        if spec["kind"] == "kernel":
            compare(path, spec["expected"], row["result"])
        else:
            check(row["result"] == spec["expected"], path, "restore the expected outcome and its scope")
    missing = expected["obligations"].keys() - seen
    check(not missing, TARGETS, f"replay missing targets {sorted(missing)}")
    return {"plan_sha256": pinned, "tree": expected["tree"], "run": expected["run"], "count": len(seen),
            "trust_sha256": expected["trust"], "observations": observations}


class Runner:
    """Run only the fixed checker commands. Use a separate, unprivileged OS user in CI."""

    def __init__(self, lean, jar=None, isolated=False, commit=LEAN):
        self.lean = Path(lean).resolve(strict=True)
        self.checker = self.lean.with_name("leanchecker")
        self.java = Path(shutil.which("java") or "/nonexistent").resolve()
        self.jar = Path(jar).resolve(strict=True) if jar else None
        self.isolated = isolated
        self.observer = HERE.parents[2] / OBSERVER
        self.program = inspection_program(self.observer.read_bytes(), commit)
        release = "4.29.1" if commit == LEAN else "4.37.1"
        version = subprocess.check_output([self.lean, "--version"], text=True, timeout=15)
        check(f"commit {commit}," in version and f"version {release}," in version, lean,
              f"install Lean {release} for the selected registry")
        if self.jar:
            check(digest(self.jar.read_bytes()) == JAR, self.jar, "install the pinned TLC 1.7.4 archive")
            java = subprocess.check_output([self.java, "-version"], stderr=subprocess.STDOUT, text=True, timeout=15)
            check(re.search(r'version "21[."]', java), self.java, "use Java 21")

    def execute(self, folder, args, expect=0):
        env = {"PATH": f"{self.lean.parent}:{self.java.parent}:/usr/bin:/bin", "HOME": str(folder),
               "LEAN_PATH": str(folder), "LANG": "C.UTF-8", "TMPDIR": str(folder)}
        command = list(map(str, args))
        if self.isolated:
            command = ["sudo", "-n", "-u", "nobody", "--", "/usr/bin/env", "-i",
                       *(f"{k}={v}" for k, v in env.items()), *command]
        with tempfile.TemporaryFile() as log:
            result = subprocess.run(command, cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, timeout=90)
            log.seek(0)
            raw = log.read(16 * 2**20 + 1)
        check(len(raw) <= 16 * 2**20 and result.returncode == expect, args[0],
              f"unexpected outcome {result.returncode} or oversized log. Inspect {raw[-1100:]!r}")
        return raw

    def workspace(self):
        return tempfile.TemporaryDirectory(dir="/tmp" if self.isolated else None)

    def prepare(self, root):
        if self.isolated:
            # The caller owns the directory. The sandbox user may create outputs, never replace inputs.
            root.chmod(0o1777)

    def module(self, data, imports, path):
        with self.workspace() as temp:
            root = Path(temp)
            (root / "Spec.lean").write_bytes(data)
            (root / "Observe.lean").write_bytes(self.program)
            for name, raw in imports.items():
                check(re.fullmatch("[A-Z][A-Za-z0-9_]*", name) and name not in ("Spec", "Observe"), path,
                      "use a simple, unique helper module name")
                (root / (name + ".lean")).write_bytes(raw)
            for source in root.glob("*.lean"):
                source.chmod(0o444)
            self.prepare(root)
            order = import_order(data, imports, path)
            for name in [*order, "Spec"]:
                self.execute(root, [self.lean, "-DwarningAsError=true", "-o", name + ".olean", name + ".lean"])
                log = self.execute(root, [self.checker, "-v", name])
                check(("replaying " + name).encode() in log.splitlines(), path, "complete kernel replay")
                raw = self.execute(root, [self.lean, "-DwarningAsError=true", "--run", "Observe.lean", name])
                header, _, output = raw.partition(b"\n")
                declared = imports.get(name, data)
                allowed = {"Init", *re.findall(r"(?m)^\s*(?:public\s+)?import\s+(\w+)", declared.decode())}
                check(set(GATE["load"](header, path)) == allowed, path,
                      f"reconcile actual imports for {name} with the reviewed dependency graph")
                result = declarations(output, path + "/" + name)
            return result

    def control(self, prop):
        with self.workspace() as temp:
            root = Path(temp)
            (root / "Test.lean").write_text(f"theorem witness : {prop} := by decide\n")
            self.prepare(root)
            log = self.execute(root, [self.lean, "-DwarningAsError=true", "Test.lean"], int(prop == "False"))
            if prop == "False":
                check(re.search(rb"proved that the proposition\s+False\s+is false", log), prop,
                      "reject the false proposition for the intended reason")
                return "refuted-false"
            return "accepted-true"

    def model(self, path, entry, files):
        with self.workspace() as temp:
            root = Path(temp)
            for source in (path, entry["model"]):
                (root / PurePosixPath(source).name).write_bytes(files[source])
            self.prepare(root)
            outcome = entry["outcome"]
            raw = self.execute(root, [self.java, "-Xmx256m", "-XX:+UseParallelGC", "-jar", self.jar, "-workers", "1",
                                      "-fp", "0", "-config", PurePosixPath(path).name, PurePosixPath(entry["model"]).name],
                               12 if outcome == "stale-lease" else 0)
            if outcome == "stale-lease":
                trace = re.split(rb"(?m)^State (\d+):[^\n]*\n", raw)
                observed = []
                for number, body in zip(trace[1::2], trace[2::2]):
                    grants = re.findall(rb"\bcurrent = (\d+)", body)
                    writes = re.findall(rb"write = \[token \|-> (\d+), grantAtCommit \|-> (\d+)\]", body)
                    check(len(grants) == len(writes) == 1, path, "supply each grant and committed token once")
                    observed.append((number, grants[0], *writes[0]))
                check(b"Invariant FreshAtCommit is violated." in raw and observed == [
                    (b"1", b"1", b"0", b"0"), (b"2", b"2", b"0", b"0"), (b"3", b"2", b"1", b"2")],
                      path, "restore the contested lease trace")
            else:
                check(b"Model checking completed. No error has been found." in raw and
                      re.search(fr"\b{outcome} distinct states found, 0 states left on queue\.".encode(), raw), path,
                      "complete the intended bounded search")
            return digest(raw)


def import_order(data, imports, path):
    """Support simple, acyclic imports only, from the pinned distribution or declared helper blobs."""
    order, active = [], set()

    def walk(source):
        for line in source.decode().splitlines():
            if not re.match(r"^\s*(?:public\s+)?import\b", line):
                continue
            name = line.split("import", 1)[1].strip()
            if name in ("Std", "Init"):
                continue
            check(name in imports and name not in active, path, f"resolve missing or cyclic import {name!r}")
            if name not in order:
                active.add(name)
                walk(imports[name])
                active.remove(name)
                order.append(name)

    walk(data)
    check(set(order) == imports.keys(), path, "remove unreachable imported helpers")
    return order


def replay(files, expected, runner):
    outputs = []
    for path, spec in expected["obligations"].items():
        detail = {}
        print(f"Checking {path}", file=sys.stderr, flush=True)
        if spec["kind"] == "control":
            result = runner.control(path.split("/")[-1].capitalize())
        elif spec["kind"] == "kernel":
            blobs = {name: files[row["path"]] for name, row in spec["imports"].items()}
            result, detail = runner.module(files[path], blobs, path)
        else:
            result = spec["expected"]
            detail = {"log_sha256": runner.model(path, result, files)}
        outputs.append({"target": path, "kind": spec["kind"], "result": result, "plan": identity(expected),
                        "detail": detail})
    return reconcile(expected, outputs)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--run", required=True)
    parser.add_argument("--base", help="protected Git parent for independently authorized additions")
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--jar", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--isolated", action="store_true", help="Linux CI with separate nobody account and public tool paths")
    mode.add_argument("--trusted-local", action="store_true", help="only for source already trusted to execute locally")
    args = parser.parse_args()
    tree, files = INV["read_tree"](args.repo, args.revision)
    parent = args.base or (os.environ.get("TRUSTED_PARENT") if args.isolated else None)
    targets = select_registry(args.repo, files, parent)
    expected = plan(files, targets, tree, args.run)
    runner = Runner(args.lean, args.jar, args.isolated, targets["lean"])
    check(digest(runner.program) == targets["observer"], OBSERVER, "restore the controller inspection tool")
    report = replay(files, expected, runner)
    if args.report:
        with args.report.open("x", encoding="utf-8") as out:
            json.dump(report, out, indent=2, sort_keys=True)
    print(json.dumps({k: v for k, v in report.items() if k != "observations"}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        sys.exit(f"Formal verification held. {exc}")
