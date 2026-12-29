"""Find, export or replay named capability laws from this reviewed installation."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import Refusal, Replay, TOOLCHAINS, encode, key, sha, tools
from gate_arguments import GateParser
import proof_shapes
from proof_catalog import Library, MODES, SCHEMA, SCOPE, TABLES, lookup, references, require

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
        if args.signatures:
            shapes, declarations, dependencies = proof_shapes.observe(lib, kernel, selected, sources)
    record = dict(schema=SCHEMA, provider=lib.release, state="replayed", lean=version, tools=digests,
                  modules=files, roots=roots, check=sha(check), axioms=[],
                  entries={k: key(row) for k, row in selected.items()}, scope=SCOPE)
    if args.signatures:
        record["signatures"] = shapes
        record["declarations"] = declarations
        record["dependencies"] = dependencies
    return dict(record, receipt=key(record))


def rebuild(lib, args):
    """Replay separate joint imports to respect the per-invocation module limit."""
    def observations():
        for name in TABLES:
            labels = list(lib.table(name)["entries"])
            yield replay(lib, argparse.Namespace(**vars(args), names=labels, signatures=True))

    return proof_shapes.render(proof_shapes.projection(lib, observations()))


def run(lib, args):
    if args.action == "replay":
        return replay(lib, args)
    result = dict(schema=SCHEMA, provider=lib.release, state="inventory", scope=SCOPE)
    if args.action == "explore":
        from proof_explore import explore
        opts = {k: v for k, v in vars(args).items() if k != "action"}
        if opts.pop("view", "full") == "brief":
            from proof_brief import present
            return present(lib, **opts)
        for option in ("cursor", "expand", "pin", "max_bytes"):
            if opts.pop(option, None) is not None:
                raise ValueError(f"--{option.replace('_', '-')}: NYE-BRIEF-01 discovery held. "
                                 "Rerun proof_library.py explore --view brief with this option.")
        result["discovery"] = explore(lib, **opts)
    elif args.action == "progress":
        from engine_io import MIB, decode
        from proof_progress import progress
        require(args.trusted_local, "trust", "Use only reviewed local owner ledgers and --trusted-local.")
        body = lib.files.read(args.task, MIB, "progress", args.pin)
        result["progress"] = progress(lib, decode(body, "progress"), args.db, args.store)
    elif args.action == "handoff":
        from engine_io import MIB, decode
        from proof_clients import compile_requests
        body = lib.files.read(args.task, 16 * MIB, "handoff", args.pin)
        result["handoff"] = compile_requests(lib, decode(body, "handoff"))
    elif args.action == "generalize":
        from engine_io import MIB, decode
        from proof_structures import propose
        body = lib.files.read(args.task, MIB, "examples", args.pin)
        result["abstraction"] = propose(decode(body, "examples"), lib.release)
    elif args.action == "describe":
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
    cli = GateParser(description=__doc__)
    cmd = cli.add_subparsers(dest="action", required=True)
    cmd.add_parser("describe").add_argument("--lean", type=Path)
    find = cmd.add_parser("find")
    find.add_argument("--query", default="")
    find.add_argument("--guide")
    find.add_argument("--direction", choices=MODES)
    find.add_argument("--have", action="append", default=[], help="Filter missing premise names, without proving them.")
    search = cmd.add_parser("explore", help="Search subject questions, structures and checked interfaces.")
    search.add_argument("--view", choices=("full", "brief"), default="full",
                        help="Brief ranks over all matched questions, then pages each candidate stream.")
    search.add_argument("--cursor", help="Continue one brief stream using its next cursor and the same filters.")
    search.add_argument("--expand", help="Read one exact question:ID, law:ID or client:ID from a brief search.")
    search.add_argument("--pin", help="The same brief search's discovery.snapshot, required with --expand.")
    search.add_argument("--max-bytes", type=int, help="Brief response cap including LF. Default 4096, 1 MiB on expansion.")
    search.add_argument("--theorem", help="Exact core declaration or optional target name.")
    search.add_argument("--uses", help="Core direct references or explicit optional dependency checks.")
    search.add_argument("--conclusion", help="Outer symbol of the elaborated result.")
    search.add_argument("--binder", action="append", default=[], help="Zero-based SLOT=HEAD, in Lean binder order.")
    search.add_argument("--symbol", action="append", default=[], help="Require a symbol. Repeats count separately.")
    search.add_argument("--overview", action="store_true", dest="summary")
    search.add_argument("--query", default="")
    for name in ("question", "structure", "family", "guide", "law", "needs"):
        search.add_argument("--" + name)
    search.add_argument("--anchors-only", action="store_true")
    search.add_argument("--direction", choices=MODES)
    search.add_argument("--have", action="append", default=[], help="Report a label without discharging it.")
    search.add_argument("--limit", type=int, default=5)
    search.add_argument("--offset", type=int, default=0, help="Start at this question in the ordered result.")
    progress = cmd.add_parser("progress", help="Reconstruct local waiting uses and historical applications.")
    progress.add_argument("--task", type=Path, required=True)
    progress.add_argument("--pin", required=True)
    progress.add_argument("--db", type=Path, help="Owner frontier ledger.")
    progress.add_argument("--store", type=Path, help="Owner project store.")
    progress.add_argument("--trusted-local", action="store_true")
    bridge = cmd.add_parser("handoff", help="Project approved Lean requests into an anonymous frontier manifest.")
    bridge.add_argument("--task", type=Path, required=True)
    bridge.add_argument("--pin", required=True)
    suggest = cmd.add_parser("generalize", help="Infer a typed pattern from existing method applications.")
    suggest.add_argument("--task", type=Path, required=True)
    suggest.add_argument("--pin", required=True, help="Independent SHA-256 of the reviewed examples.")
    show = cmd.add_parser("show")
    show.add_argument("names", nargs="+")
    show.add_argument("--sources", action="store_true", help="Include complete Lean sources in the response.")
    check = cmd.add_parser("replay")
    check.add_argument("names", nargs="+")
    build = cmd.add_parser("rebuild-signatures", help="Replay all core tables and emit the search index on stdout.")
    for reader in (check, build):
        reader.add_argument("--lean", type=Path, required=True)
        reader.add_argument("--pin", required=True)
        reader.add_argument("--tool-pin", required=True)
        reader.add_argument("--trusted-local", action="store_true")
    check.add_argument("--signatures", action="store_true", help="Read ordered arguments of all replayed declarations.")
    args = cli.parse_args()
    vars(args).pop("_supplied", None)
    try:
        library = Library()
        if args.action == "rebuild-signatures":
            rendered = rebuild(library, args)
            library.recheck()
            sys.stdout.buffer.write(rendered)
            return
        result = run(library, args)
        library.recheck()
        print(encode(result).decode())
    except Refusal as error:
        if args.action in ("explore", "generalize", "handoff", "progress"):
            message = str(error).removesuffix(" Rerun engine_read.py read.")
            cli.exit(1, f"{message} Rerun proof_library.py {args.action}.\n")
        cli.exit(1, f"{error.field}: NYE-LIB-02 no proof receipt. Restore the approved sources, law links "
                    "and verifier pair, then rerun proof_library.py replay.\n")
    except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError) as error:
        cli.exit(1, f"proof_library.py: {error}\n")


if __name__ == "__main__":
    main()
