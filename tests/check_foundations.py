"""Exercise the public proof library with only installed skills and pinned Lean binaries."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS.resolve()))

from engine_io import Inputs, Refusal, Replay, key, sha, tools  # noqa: E402
import proof_catalog as catalog  # noqa: E402
from proof_shapes import load_projection  # noqa: E402
import proof_library as library  # noqa: E402

NAMES = ("products interpretations fixed-points semantics compilation abstract-interpretation linear-error "
         "measure weighted tangent synthesis sufficiency extension ordered-ports").split()
CAPABILITY = "examples/verification/capability/Capability.lean"


def check(ok, where):
    if not ok:
        raise ValueError(f"{where}: foundation evidence is incomplete. Restore the pins and rerun check_foundations.py.")


def call(*args, denied=None, exit_code=1):
    p = subprocess.run([sys.executable, "-IB", SCRIPTS / "proof_library.py", *args],
                       capture_output=True, timeout=410)
    if denied:
        check(p.returncode == exit_code and denied.encode() in p.stderr and not p.stdout,
              f"expected exit {exit_code} and {denied!r}, got {p.returncode} and {p.stderr[-240:]!r}")
        return None
    check(p.returncode == 0 and not p.stderr, p.stderr[:450])
    return json.loads(p.stdout)


def refused(field, fn, *args):
    try:
        fn(*args)
    except ValueError as e:
        check(field in str(e), e)
        return
    raise ValueError(f"{field}: reject the mutation before giving any receipt.")


def exercise_data(lib):
    row = lib.entries["semantics"]
    for name, wrong in [("law", row["application"]), ("limit", ""), ("requires", ["x", "x"]),
                        ("guides", ["missing-guide"]), ("direction", "install"),
                        ("authority", True), ("related", [{}])]:
        mutated = dict(row, **{name: wrong})
        refused("mutation", catalog.validate, mutated, "mutation", lib.modules, lib.resources)
    for name in ["NyeStack.Semantics.eval", "NyeStack.Extraction.order", "NyeStack.Semantics.total\n#eval 1"]:
        bad = dict(row, law=dict(row["law"], theorem=name))
        refused("mutation", catalog.validate, bad, "mutation", lib.modules, lib.resources)
    changed = deepcopy(lib.modules)
    changed[row["law"]["path"]]["exports"][row["law"]["theorem"]]["axioms"] = ["propext"]
    refused("mutation", catalog.validate, row, "mutation", changed, lib.resources)
    original = lib.modules
    try:
        lib.modules = changed
        changed[row["application"]["path"]]["imports"]["Semantics"]["sha256"] = "0" * 64
        refused("Semantics", lib.inventory, {"semantics": row})
    finally:
        lib.modules = original
    refused("module", lib.source, "../../external.lean")
    return 13


def independence(lean, lib):
    """A different valid theorem in the right namespace cannot substitute for a dependency."""
    entries = deepcopy(lib.select(["products"]))
    entry = entries["products"]
    entry["law"] = dict(entry["law"], theorem="NyeStack.Universal.twoChannels")
    catalog.validate(entry, "test", lib.modules, lib.resources)
    modules, _ = lib.inventory(entries)
    source, output, _ = library.review(entries, modules)
    with TemporaryDirectory() as tmp:
        kernel = Replay(Path(tmp).resolve(), lean)
        for name, data in modules.items():
            kernel.check(name, data, b"")
        try:
            kernel.check("ProofReview", source, output)
        except Refusal:
            check(b"receiving declaration does not depend on its law" in (kernel.root / "diagnostic").read_bytes(),
                  "independence")
            return
    raise ValueError("Dependency mismatch accepted. Trace the actual Lean constants and rerun the replay.")


def verify(lean, checkout):
    if checkout:
        subprocess.run([sys.executable, "-IB", SCRIPTS / "proof_pack.py", "--check"], check=True)
    lib = catalog.Library()
    provider = sha((SCRIPTS.parent / "references/capability-index.json").read_bytes())
    tools_pin = key(tools(lean, Inputs()))
    inventory = call("describe", "--lean", lean)
    check(inventory["provider"] == provider and inventory["tool_pin"] == tools_pin and
          inventory["state"] == "inventory" and set(NAMES) <= set(inventory["entries"]), "provider")
    found = call("find", "--guide", "design-verified-core", "--direction", "construct",
                 "--query", "grammar", "--have", "ordered-grammar")["matches"]
    check(found["synthesis"]["missing"] == ["proof-producing-judge"], "unmet premises")
    check(call("find", "--query", "unregistered-evidence")["matches"] == {}, "scope")
    pack = call("show", *NAMES, "--sources")
    check(pack["state"] == "inventory" and "receipt" not in pack and
          pack["modules"][CAPABILITY] == "f6b14898a13df17fbeddb503e815e6619d055af645bae2628f82ba6b73ed4020",
          "A1 source")
    for path, digest in pack["modules"].items():
        check(sha(pack["sources"][Path(path).name].encode()) == digest == lib.resources[path], path)
        if checkout:
            check(sha((ROOT / path).read_bytes()) == digest, path)
    check(len(pack["sources"]) == len(pack["modules"]) == 24, "closure")
    call("show", "unknown", denied="entries")
    call("show", NAMES[0], NAMES[0], denied="entries")
    replay = ["replay", *NAMES, "--lean", lean]
    args = [*replay, "--pin", provider, "--tool-pin", tools_pin]
    call(*args, denied="trust")
    call(*replay, "--trusted-local", "--pin", "0" * 64, "--tool-pin", tools_pin, denied="provider")
    call(*replay, "--trusted-local", "--pin", provider, "--tool-pin", "0" * 64, denied="tools")
    for flag in ("--pin", "--tool-pin"):
        call(*args, "--trusted-local", flag, "0" * 64, denied=f"NYE-INPUT-001 repeated {flag}", exit_code=2)
    result = call(*args, "--trusted-local", "--signatures")
    index, declarations, dependencies = load_projection(lib)
    check(result["signatures"] == {k: index[k] for k in NAMES}, "ordered binders")
    check(result["declarations"] == {n: declarations[n] for n in result["roots"]},
          "ordered declaration signatures")
    check(result["dependencies"] == {n: dependencies[n] for n in result["roots"]},
          "direct core references")
    digest = result.pop("receipt")
    check(key(result) == digest and result["provider"] == provider and result["state"] == "replayed"
          and result["modules"] == pack["modules"] and key(result["tools"]) == tools_pin and not result["axioms"]
          and result["entries"] == {k: key(v) for k, v in pack["entries"].items()}, "receipt")
    names = {item["theorem"] for row in pack["entries"].values() for item in catalog.references(row)}
    check(len(result["roots"]) == len(names) == 89 and set(result["roots"]) == names, "roots")
    independence(lean, lib)
    mutations = exercise_data(lib)
    lib.recheck()
    print(json.dumps(dict(entries=len(NAMES), modules=len(pack["sources"]), lean=result["lean"],
                          roots=len(names), refused=mutations + 8, receipt=digest)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lean", type=Path, required=True)
    cli.add_argument("--checkout", action="store_true")
    args = cli.parse_args()
    verify(args.lean, args.checkout)
