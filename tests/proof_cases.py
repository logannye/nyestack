"""Check a proof table through the public reader, then test specific receiving programs."""

import argparse
import json
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS.resolve()))

from engine_io import Inputs, Refusal, Replay, key, sha, tools  # noqa: E402
from proof_shapes import load_projection  # noqa: E402
from proof_catalog import Library, references  # noqa: E402


def check(ok, where):
    if not ok:
        raise ValueError(f"{where}: proof or case mismatch. Restore the reviewed inputs and rerun {Path(sys.argv[0]).name}.")


def call(*args):
    p = subprocess.run([sys.executable, "-IB", SCRIPTS / "proof_library.py", *args],
                       capture_output=True, timeout=460)
    check(p.returncode == 0 and not p.stderr, (args[0], p.stderr[-480:], p.stdout[-300:]))
    return json.loads(p.stdout)


def compare(lean, pack, imports, goals, control, *, extra=(), opening="open NyeStack", at_statement=False):
    """Trusted fixture expressions only. A reversed observation must fail for the expected reason."""
    with TemporaryDirectory() as scratch:
        engine = Replay(Path(scratch).resolve(), lean)
        lines = []
        for name in imports:
            lines.append("import " + name)
            engine.check(name, pack["sources"][name + ".lean"].encode(), b"")
        for name, source, expected in extra:
            lines.append("import " + name)
            engine.check(name, source, expected)
        lines.append(opening)
        output = []
        for i, goal in enumerate(goals):
            name = f"Receiver.check{i}"
            text, proof = (goal, "rfl") if type(goal) is str else goal
            lines.extend([f"theorem {name} : {text} := {proof}", f"#print axioms {name}"])
            output.append(f"'{name}' does not depend on any axioms\n")
        body = ("\n".join(lines) + "\n").encode()
        out = "".join(output).encode()
        check(len(goals) > 0, "empty comparison")
        try:
            engine.check("Receiver", body, out)
        except Refusal as error:
            log = (engine.root / "diagnostic").read_text()
            match = re.search(r"(?m)^Receiver\.lean:(\d+):\d+: (?:error|warning)", log)
            at = match.start() if match else 0
            row = int(match[1]) if match else 0
            unexpected = re.search(r"(?m)^'Receiver\.check(\d+)' depends on axioms", log)
            if not match and unexpected:
                at = unexpected.start()
                row = len(lines) - 2 * (len(goals) - int(unexpected[1])) + 1
            source = lines[row-1][:400] if 0 < row <= len(lines) else "Receiver.lean"
            raise ValueError(f"{source}: receiving proof failed. Compare the program output with the "
                             f"formal inputs and rerun {Path(sys.argv[0]).name}.\n{log[at:at+1200]}") from error
        for i, (good, bad) in enumerate(control):
            check(good != bad and body.count(good.encode()) == 1, ("control", i, good))
            altered = body.replace(good.encode(), bad.encode())
            try:
                engine.check(f"Changed{i}", altered, out)
            except Refusal:
                diagnostic = (engine.root / "diagnostic").read_bytes()
                if at_statement:
                    # Elaborated expressions can print with qualified names or extra whitespace.
                    # Require the error on the changed theorem itself, with the original proof.
                    line = body[:body.index(good.encode())].count(b"\n") + 1
                    pattern = rf"(?m)^Changed{i}\.lean:{line}:[0-9]+: error: (?:Type mismatch|type mismatch)"
                    check(re.search(pattern, diagnostic.decode()), ("control", i, line, [
                        text for text in diagnostic.splitlines() if b"error" in text][:3]))
                else:
                    check(bad.encode() in diagnostic and b"error" in diagnostic, ("control", i, diagnostic[:480]))
            else:
                check(False, ("accepted reversed observation", i))
    return dict(checked=len(goals), source=sha(body), rejected=len(control))


def run(owners, expected, cases, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--checkout", action="store_true")
    args = parser.parse_args()
    lean = args.lean
    index = SCRIPTS.parent / "references/capability-index.json"
    provider = sha(index.read_bytes())
    pin = key(tools(lean, Inputs()))
    pack = call("show", *owners, "--sources")
    check(pack["state"] == "inventory" and pack["provider"] == provider, "provider")
    check({k: v["guides"] for k, v in pack["entries"].items()} == owners, "owners")
    roots = set()
    for row in pack["entries"].values():
        for ref in references(row):
            check(ref["path"] in pack["modules"], ref)
            roots.add(ref["theorem"])
    check((len(roots), len(pack["sources"])) == expected and len(pack["modules"]) == expected[1], "roster")
    for path, digest in pack["modules"].items():
        check(sha(pack["sources"][Path(path).name].encode()) == digest, path)
        if args.checkout:
            check(sha((ROOT / path).read_bytes()) == digest, path)
    observed = cases(lean, pack)
    result = call("replay", *owners, "--trusted-local", "--signatures", "--pin", provider, "--tool-pin", pin, "--lean", lean)
    lib = Library()
    expected_shapes, declarations, dependencies = load_projection(lib)
    check(lib.release == provider and result["signatures"] == {k: expected_shapes[k] for k in owners}, "ordered binders")
    check(result["declarations"] == {n: declarations[n] for n in result["roots"]},
          "ordered declaration signatures")
    check(result["dependencies"] == {n: dependencies[n] for n in result["roots"]},
          "direct core references")
    lib.recheck()
    digest = result.pop("receipt")
    check(digest == key(result) and result["provider"] == provider == sha(index.read_bytes()), "receipt")
    check(result["state"] == "replayed" and key(result["tools"]) == pin and not result["axioms"]
          and result["modules"] == pack["modules"] and result["entries"] == {k: key(v) for k, v in pack["entries"].items()}
          and set(result["roots"]) == roots and len(result["roots"]) == len(roots), "replay")
    print(json.dumps(dict(entries=len(owners), modules=len(pack["modules"]), roots=len(roots),
                          lean=result["lean"], receipt=digest, program=observed)))
