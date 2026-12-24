"""Find, export or replay named capability laws from this reviewed installation."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import Refusal, Replay, TOOLCHAINS, encode, key, sha, tools
from proof_catalog import Library, MODES, SCHEMA, SCOPE, lookup, references, require

# This diagnostic runs separately from the proof providers. A dependency
# path is structural evidence. It cannot establish the intent of a theorem.
OBSERVER = """
open Lean
namespace ProofReview
partial def usesLaw (env : Environment) (goal : Name) (seen : NameSet) : List Name → Bool
  | [] => false
  | n :: todo =>
    if n == goal then true
    else if seen.contains n then usesLaw env goal seen todo
    else
      let children := match env.find? n with
        | none => []
        | some c => if n.getRoot == goal.getRoot then c.getUsedConstantsAsSet.toList else []
      usesLaw env goal (seen.insert n) (children ++ todo)

run_cmd do
  let env ← getEnv
"""
CHECK = """
  for (useName, lawName) in links do
    unless usesLaw env lawName.toName {} [useName.toName] do
      throwError "receiving declaration does not depend on its law"
end ProofReview
"""


def review(entries, sources):
    roots = dict.fromkeys(ref["theorem"] for row in entries.values() for ref in references(row))
    links = [(row["application"]["theorem"], row["law"]["theorem"]) for row in entries.values()]
    source = "import Lean\n" + "".join(f"import {name}\n" for name in sources)
    pairs = ",\n    ".join(f'("{use}", "{law}")' for use, law in links)
    source += OBSERVER + f"  let links : List (String × String) := [\n    {pairs}]\n" + CHECK
    source += "".join(f"#print axioms {n}\n" for n in roots)
    output = "".join(f"'{n}' does not depend on any axioms\n" for n in roots)
    return source.encode(), output.encode(), list(roots)


def manifest(lib, selected):
    sources, paths = lib.inventory(selected)
    return sources, {paths[name]: sha(data) for name, data in sources.items()}


def replay(lib, args):
    require(args.trusted_local, "trust", "Review the installation and local Lean tools before --trusted-local.")
    require(args.pin == lib.release, "provider", "Use the independently approved installation pin.")
    selected = lib.select(args.names)
    sources, files = manifest(lib, selected)
    digests = tools(args.lean, lib.files)
    require(args.tool_pin == key(digests), "tools", "Match both verifier binaries to the approved pair.")
    check, output, roots = review(selected, sources)
    with TemporaryDirectory() as tmp:
        kernel = Replay(Path(tmp).resolve(), args.lean)
        version = kernel.version()
        for module, data in sources.items():
            kernel.check(module, data, b"")
        kernel.check("ProofReview", check, output)
    record = dict(schema=SCHEMA, provider=lib.release, state="replayed", lean=version, tools=digests,
                  modules=files, roots=roots, check=sha(check), axioms=[],
                  entries={k: key(row) for k, row in selected.items()}, scope=SCOPE)
    return dict(record, receipt=key(record))


def run(lib, args):
    if args.action == "replay":
        return replay(lib, args)
    result = dict(schema=SCHEMA, provider=lib.release, state="inventory", scope=SCOPE)
    if args.action == "describe":
        result.update(entries=sorted(lib.entries), targets=len(lib.modules), packaged=len(lib.copies),
                      profiles=TOOLCHAINS)
        if args.lean:
            binaries = tools(args.lean, lib.files)
            result.update(tools=binaries, tool_pin=key(binaries))
    elif args.action == "find":
        result["matches"] = lookup(lib.entries, query=args.query, guide=args.guide,
                                   direction=args.direction, have=args.have)
    else:
        selected = lib.select(args.names)
        sources, files = manifest(lib, selected)
        result.update(entries=selected, modules=files)
        if args.sources:
            result["sources"] = {name + ".lean": data.decode() for name, data in sources.items()}
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="action", required=True)
    cmd.add_parser("describe").add_argument("--lean", type=Path)
    find = cmd.add_parser("find")
    find.add_argument("--query", default="")
    find.add_argument("--guide")
    find.add_argument("--direction", choices=MODES)
    find.add_argument("--have", action="append", default=[], help="Filter missing premise names, without proving them.")
    show = cmd.add_parser("show")
    show.add_argument("names", nargs="+")
    show.add_argument("--sources", action="store_true", help="Include complete Lean sources in the response.")
    check = cmd.add_parser("replay")
    check.add_argument("names", nargs="+")
    check.add_argument("--lean", type=Path, required=True)
    check.add_argument("--pin", required=True)
    check.add_argument("--tool-pin", required=True)
    check.add_argument("--trusted-local", action="store_true")
    args = cli.parse_args()
    try:
        library = Library()
        result = run(library, args)
        library.recheck()
        print(encode(result).decode())
    except Refusal as error:
        cli.exit(1, f"{error.field}: NYE-LIB-02 no proof receipt. Restore the approved sources, law links "
                    "and verifier pair, then rerun proof_library.py replay.\n")
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        cli.exit(1, f"proof_library.py: {error}\n")


if __name__ == "__main__":
    main()
