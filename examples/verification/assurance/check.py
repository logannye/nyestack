"""Rebuild the public assurance examples and optionally check a local Phase 0 release."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CAT = run_path(str(ROOT / "skills/engineering-mode/scripts/assurance.py"))
TRIAL = run_path(str(HERE / "trial.py"))
OBSERVER = run_path(str(HERE / "observe.py"))
ENGINE = run_path(str(HERE / "engine.py"))
PROFILES = run_path(str(HERE / "profiles.py"))
CONTINUITY = run_path(str(HERE / "continuity.py"))
ENVIRONMENT = CAT["ENVIRONMENT"]
VERSIONS = {ENVIRONMENT["VERSION"]: CAT["LEAN"]}
SECTION = "86827e0ac31d643a4193e53f16b6220dce262477ead470610e61d66cc8fc9145"


def need(ok, at, fix):
    if not ok:
        raise ValueError(f"{at}: NYE-A2-07 replay incomplete. {fix} Rerun check.py.")


def digest(raw):
    return sha256(raw).hexdigest()


def command(folder, env, *args, rejected=False):
    run = subprocess.run(args, cwd=folder, env=env, timeout=1000, text=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    need(run.returncode == int(rejected), args[-1], f"Check tool and input diagnostics.\n{run.stdout[-2000:]}")
    return run.stdout


class Tools:
    def __init__(self, root, version, lean):
        env = {k: os.environ[k] for k in ("HOME", "PATH", "ELAN_HOME") if k in os.environ}
        self.version = version
        self.env = dict(env, ELAN_TOOLCHAIN="leanprover/lean4:v" + version, LEAN_NUM_THREADS="1",
                        LEAN_PATH=".", TMPDIR=str(root))
        if lean is None:
            lean = Path(command(root, self.env, "elan", "which", "lean").strip())
        self.lean = lean.resolve(strict=True)
        ENVIRONMENT["verify"](self.lean)
        self.env["HOME"] = str(root)
        self.info = command(root, self.env, self.lean, "--version").strip()
        need("version " + version + "," in self.info and "commit " + VERSIONS[version] + "," in self.info,
             self.lean, "Supply the exact Lean " + version + " release.")
        # leanchecker runs "lean" by name to locate its libraries, even with an explicit --lean.
        self.env["PATH"] = os.pathsep.join([str(self.lean.parent), env.get("PATH") or os.defpath])
        self.checker = self.lean.with_name("leanchecker")

    def invoke(self, root, *args, rejected=False):
        return command(root, self.env, self.lean, "-j1", "-DwarningAsError=true", *args, rejected=rejected)

    def build(self, root, name, raw):
        src = name + ".lean"
        with (root / src).open("xb") as f:
            f.write(raw)
        print("Replaying", name, file=sys.stderr, flush=True)
        log = self.invoke(root, "-o", name + ".olean", src)
        trace = command(root, self.env, self.checker, "-v", name)
        need("replaying " + name in trace.splitlines(), src, "Confirm an actual kernel replay.")
        return log

    def emit(self, root, name, program):
        source = name + ".lean"
        (root / source).write_text(program)
        return [json.loads(s) for s in self.invoke(root, "--run", source).splitlines()]


def certificate(data, provider):
    """Convert the Python impact report into auditable paths and a closed complement."""
    modules = data["modules"]
    ids = {name: i for i, name in enumerate(sorted(modules))}
    report = CAT["impact"](data, [provider])
    paths, other = report["paths"], report["outside"]
    need(sorted([*paths, *other]) == sorted(ids), provider, "Account for every module once.")
    need(all(path and path[0] == k and path[-1] == provider for k, path in paths.items()),
         provider, "Show a complete trace from the consumer to the input.")
    code = [f"namespace Check{provider}", "open NyeStack.Support", "def edges : Nat → List Nat"]
    for k, row in modules.items():
        if row["imports"]:
            code.append(f"  | {ids[k]} => {[ids[j] for j in row['imports']]}")
    code.extend(["  | _ => []", f"def g : Graph Nat := ⟨edges, (· == {ids[provider]})⟩",
                 f"def region : List Nat := {[ids[j] for j in other]}",
                 "theorem closed : Barrier g (· ∈ region) := (closedRegion_iff g region).mp (by decide +kernel)"])
    for consumer, path in paths.items():
        xs = [ids[j] for j in path[1:]]
        code.extend([f"theorem route{consumer} : shortest g {ids[consumer]} {xs} = true := by decide +kernel",
                     f"example : Path g {ids[consumer]} {len(xs)} := (shortest_sound g route{consumer}).1"])
    code.append(f"end Check{provider}")
    return "\n".join(code), report


def joint(tools, root, data, modules):
    declarations = data["declarations"]
    src = [f"import {n}" for n in modules]
    src.extend(PROFILES["display"](declarations))
    src += ["open NyeStack",
            "example : CNF.Unsat CNF.Triangle.formula := CNF.Resolution.contradiction",
            "example : CNF.Unsat CNF.Triangle.formula := Cube.Trial.contradiction",
            "example : ∀ x, ¬ CNF.Triangle.legal x := TriangleRules.consumer .resolution",
            "example : ∀ x, ¬ CNF.Triangle.legal x := TriangleRules.consumer .enumeration"]
    changes = {}
    for name in ("Resolution", "BooleanProblem"):
        code, changes[name] = certificate(data, name)
        src.append(code)
    need(set(changes["Resolution"]["paths"]) == {"TriangleRules", "Resolution"}
         and {"TriangleRules", "Resolution", "PrefixCover", "FreshConsumer"}
         <= changes["BooleanProblem"]["paths"].keys(), "provider drift",
         "Separate the providers and preserve their shared dependencies.")
    raw = ("\n".join(src) + "\n").encode()
    log = tools.build(root, "Combined", raw)
    report = PROFILES["inspect"](tools, root, log, declarations)
    return dict(source=digest(raw), observations=digest(log.encode()), **report,
                impact={k: v["paths"] for k, v in changes.items()})


def drift(tools, root, sources):
    """Rebuild in a second module path with no access to the good provider objects."""
    fresh = root / "change"
    fresh.mkdir()
    for name in ("BooleanProblem", "Capability"):
        tools.build(fresh, name, sources[name])
    text = sources["Resolution"].decode()
    pivot = "⟨1,4,pos 2⟩"
    need(text.count(pivot) == 1, "Resolution.lean", "Locate the first resolution step.")
    changed = text.replace(pivot, "⟨1,4,pos 1⟩")
    line = changed[:changed.index("theorem accepted")].count("\n") + 1
    (fresh / "Resolution.lean").write_text(changed)
    log = tools.invoke(fresh, "Resolution.lean", rejected=True)
    need(f"Resolution.lean:{line}:" in log and "replay formula five" in log,
         "Resolution.accepted", f"Require rejection of the exact broken step.\n{log[:600]}")
    tools.build(fresh, "PrefixCover", sources["PrefixCover"])
    control = """import PrefixCover
open NyeStack
example : CNF.Unsat CNF.Triangle.formula := Cube.Trial.contradiction
example : ∀ x, ¬ CNF.Triangle.legal x := Cube.Trial.independentSet
""".encode()
    tools.build(fresh, "Remaining", control)
    return dict(before=digest(sources["Resolution"]), changed=digest(changed.encode()),
                rejected_at=line, diagnostic=digest(log.encode()), retained=digest(control))


def replay(args, root):
    data = CAT["catalog"]()
    sources = CAT["verify"](data, ROOT)
    TRIAL["frozen"]()
    version = args.version or ENVIRONMENT["VERSION"]
    if args.engine:
        provider, fixtures = ENGINE["package"](args.engine)
        sources["PhaseZeroComplete"] = provider
        sources["FiberSelector"] = CAT["source"](
            ROOT, "skills/verify-relative-consistency/references/Section.lean", SECTION)
        clients = ENGINE["clients"]()
        sources.update(clients)
    tools = Tools(root, version, args.lean)
    result = {"lean": tools.info, "modules": {}, "engine": None}
    audited = {}
    for name, raw in sources.items():
        log = tools.build(root, name, raw)
        result["modules"][name] = digest(raw)
        if args.engine and name in clients:
            audited[name] = ENGINE["audit"](name, log)
    result["joint"] = joint(tools, root, data, sources)
    result["continuity"] = CONTINUITY["verify"](tools, root)
    result["control"] = drift(tools, root, sources)
    result["recipient"] = OBSERVER["compare"](tools.emit(root, "Events", OBSERVER["EMIT"]))
    result["transfer"] = TRIAL["compare"](root, tools.emit(root, "Profiles", TRIAL["EMIT"]))
    if args.engine:
        result["engine"] = dict(archive=ENGINE["ARCHIVE"], clients=audited,
                                **ENGINE["reproduce"](root, fixtures, tools.invoke))
        if args.permit is not None:
            result["engine"]["received"] = ENGINE["read_one"](
                root, tools.invoke, args.history, args.request, args.fragment, args.permit, args.result)
    return result


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, help="Path to the pinned Lean binary, with leanchecker beside it")
    parser.add_argument("--version", choices=VERSIONS, help="Use the shared Lean release")
    parser.add_argument("--engine", type=Path, help="Pinned Phase 0 release ZIP")
    for name in ("history", "request", "fragment", "result"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--permit", type=int, nargs=3, metavar=("VERSION", "GENERATION", "KEY"))
    values = sys.argv[1:] if argv is None else argv
    flags = [s.split("=", 1)[0] for s in values if s.startswith("--")]
    if len(flags) != len(set(flags)):
        parser.error("supply exactly one value per option, including a single receiving permit")
    args = parser.parse_args(values)
    flags = (args.history, args.request, args.fragment, args.permit, args.result)
    if any(flags) and not (args.engine and all(flags)):
        parser.error("supply --engine, --history, --request, --fragment, --permit V G K and a new --result path")
    if args.permit is not None and (min(args.permit) < 0 or args.result.exists()):
        parser.error("supply a nonnegative permit and a new result path")
    return args


if __name__ == "__main__":
    try:
        selected = options()
        with TemporaryDirectory(prefix="assurance-") as scratch:
            print(json.dumps(replay(selected, Path(scratch)), sort_keys=True))
    except (ValueError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"{exc}\nReplay failed. Keep this use pending until the inputs and checks agree.")
