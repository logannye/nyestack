"""Run preinstalled, pinned tools, inspect the actual counterexamples, and emit a compact receipt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
JAR = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
LEAN_COMMIT = "f72c35b3f637c8c6571d353742168ab66cc22c00"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(command, cwd, code):
    env = {k: v for k, v in os.environ.items()
           if k not in {"LEAN_PATH", "LEAN_SRC_PATH", "LEAN_SYSROOT", "CLASSPATH", "JAVA_TOOL_OPTIONS",
                        "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS"}}
    result = subprocess.run(command, cwd=cwd, env=env, text=True, encoding="utf-8", stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=60)
    require(result.returncode == code, f"expected {code}, observed {result.returncode}\n{result.stdout}")
    return result.stdout


def check_lean(lean, wd):
    source = (HERE / "Acceptance.lean").read_text()
    version = run([lean, "--version"], wd, 0)
    require("version 4.29.1," in version and LEAN_COMMIT in version, version)
    require(not re.search(r"\b(?:axiom|sorry|admit|unsafe|native_decide)\b", source), "unreviewed proof escape")
    (wd / "Acceptance.lean").write_text(source)
    out = run([lean, "Acceptance.lean"], wd, 0)
    require(out.strip() == "'NyeStack.permits_exact' depends on axioms: [propext, Quot.sound]", out)
    mutations = {
        "drop_generation": ("(p.generation == r.generation)", "generation := 1, digest := 22, passed := [1, 2]"),
        "drop_digest": ("(p.digest == r.digest)", "generation := 2, digest := 11, passed := [1, 2]"),
        "drop_coverage": ("p.required.all (fun check => r.passed.contains check)", "generation := 2, digest := 22, passed := [1]"),
    }
    for name, (clause, example) in mutations.items():
        require(source.count(clause) == 1, f"ambiguous mutation at {clause}")
        file = wd / f"{name}.lean"
        file.write_text(source.replace(clause, "true"))
        out = run([lean, file.name], wd, 1)
        require("error: unsolved goals" in out and "Tactic `decide` proved that the proposition" in out
                and example in out and "is false" in out, out)
    return {"version": "4.29.1", "commit": LEAN_COMMIT, "theorem": "NyeStack.permits_exact",
            "axioms": ["propext", "Quot.sound"], "concrete_examples_passed": 4,
            "controls_rejected_with_concrete_counterexample": list(mutations)}


def check_tlc(java, jar, wd):
    require(hashlib.sha256(jar.read_bytes()).hexdigest() == JAR, "TLC jar digest differs")
    jvm = run([java, "-version"], wd, 0)
    require(re.search(r'version "21(?:\.|")', jvm), jvm)
    shutil.copyfile(HERE / "Plan.tla", wd / "Plan.tla")
    base = (HERE / "Plan.cfg").read_text()
    checks = [("reference", None, None, []),
              ("stale_publication", "CheckPublish", "CurrentAtPublish", ["source |-> 1, at |-> 2"]),
              ("stale_green", "CheckView", "ViewOnlyCurrent", ["source |-> 1, at |-> 1", "epoch = 2"]),
              ("partial_coverage", "CheckCoverage", "CoversDeclaredPlan",
               ['source |-> 2, at |-> 2, seen |-> {"baseline"}']),
              ("positive_reachability", None, "NotBothEarned",
               ["source |-> 1, at |-> 1", "source |-> 2, at |-> 2", '{"adapter", "baseline"}'])]
    rows = {}
    for name, option, invariant, expected in checks:
        cfg = base
        if option:
            require(base.count(option + " = TRUE") == 1, f"ambiguous configuration flag {option}")
            cfg = base.replace(option + " = TRUE", option + " = FALSE")
        elif invariant:
            cfg += "INVARIANT " + invariant + "\n"
        f = wd / (name + ".cfg")
        f.write_text(cfg)
        out = run([java, "-XX:+UseParallelGC", "-Xmx128m", "-cp", jar, "tlc2.TLC", "-workers", "1",
                   "-seed", "1", "-fp", "0", "-config", f.name, "Plan.tla"], wd, 12 if invariant else 0)
        require("TLC2 Version 2.19" in out, out)
        if invariant:
            last = out.rsplit("State ", 1)[-1].replace('{"baseline", "adapter"}', '{"adapter", "baseline"}')
            require(f"Error: Invariant {invariant} is violated." in out and all(e in last for e in expected), out)
            trace = re.findall(r"^State \d+: <([a-zA-Z]+)", out, re.M)
            rows[name] = {"false_invariant": invariant, "trace": trace, "final_state_contains": expected}
        else:
            require("Model checking completed. No error has been found." in out and
                    "74 states generated, 18 distinct states found, 0 states left on queue." in out, out)
            rows[name] = {"generated": 74, "distinct": 18, "queue_remaining": 0, "violations": 0}
    return {"release": "1.7.4", "tlc_banner": "2.19", "jar_sha256": JAR, "java_major": 21, "runs": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean", type=Path, required=True, help="installed Lean executable (not an installer or shim)")
    p.add_argument("--tla-jar", type=Path, required=True, help="release tla2tools.jar v1.7.4")
    p.add_argument("--java", type=Path, required=True, help="installed Java 21 executable")
    args = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="nyestack-proof-") as tmp:
        wd = Path(tmp)
        good = check_lean(args.lean.resolve(strict=True), wd)
        model = check_tlc(args.java.resolve(strict=True), args.tla_jar.resolve(strict=True), wd)
    files = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
             for name in ("Acceptance.lean", "Plan.tla", "Plan.cfg", "replay.py")}
    print(json.dumps({"source_sha256": files, "lean": good, "tlc": model}, indent=2))


if __name__ == "__main__":
    main()
