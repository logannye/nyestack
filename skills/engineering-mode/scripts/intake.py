"""Look up typed Lean leads and exact receiving proofs. No downloads, admission or writes."""

from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine_io import encode, key
from engine_removal import closure
from gate_arguments import GateParser
from intake_records import Index, PREFIX, SCHEMA, SCOPE, SOURCE_NOTICES, check, client_text, compact, names, order
import intake_models
import intake_opportunities
import intake_transfer
import lean_environment
from proof_catalog import Library, REF as REFERENCE, references
from proof_explore import optional_index
from proof_optional import dependencies
import proof_shapes


def overview(index):
    compiled = Counter(spec[0] for spec in index.policy["modules"].values())
    by_project = {k: dict(rev=v["rev"], upstream=v["lean"], compiled=compiled[k], roots=len(v["roots"]),
                          references=len(v["references"])) for k, v in index.policy["providers"].items()}
    return dict(questions=len(index.questions), leads=len({r["name"] for r in index.leads.values()}),
                modules=len(index.imports), external_modules=len(index.policy["modules"]),
                clients=len(index.clients), exports=len(index.exports), routes=sorted(index.routes),
                rejected=index.rejections, providers=by_project, receipt=index.receipt,
                toolchain=lean_environment.POLICY["toolchain"])


def source(index, q):
    module, spelling, line, digest = index.catalog[q]
    if module.startswith("Mathlib."):
        lock = lean_environment.POLICY["optional"]["mathlib"]
        root = lock["repo"].removesuffix(".git") + "/blob/" + lock["commit"] + "/"
    else:
        root = "https://github.com/leanprover/lean4/blob/" + lean_environment.COMMIT + "/src/"
    return dict(module=module, symbol=index.leads[q]["name"], spelling=spelling, line=line, sha256=digest,
                url=root + module.replace(".", "/") + ".lean#L" + str(line))


def question(index, q):
    check(q in index.questions, "question", "Use one exact theory question ID.")
    r = index.questions[q]
    return dict(id=q, subject=r["subject"], question=r["question"], obligation=r["obligation"],
                structures=r["structures"], guide=r["guide"], source=source(index, q),
                prior_review=r.get("review", {}).get("status", "open"),
                related_applications=index.linked.get(q, []), core_methods=sorted(r["links"]),
                status="source lead", axioms=index.leads[q]["axioms"])


def terms(lib, index):
    """Keep profiles separate even if a name or a term occurs twice."""
    linked = defaultdict(set)
    for q, row in index.questions.items():
        for label in row["links"]:
            for ref in references(lib.entries[label]):
                linked[ref["theorem"]].add(q)
    _, native, _ = proof_shapes.load_projection(lib)
    for name, row in native.items():
        yield "core", name, row, sorted(linked[name])
    for name, row in optional_index(lib).items():
        yield "optional", name, row["signature"], sorted(set(row["questions"]) & index.questions.keys())
    extra = associations(index)
    for name, row in index.terms.items():
        yield "client" if name in index.exports else "source", name, row, sorted(extra[name])


def associations(index):
    linked = defaultdict(set)
    for q, row in index.leads.items():
        linked[row["name"]].add(q)
    for route in index.routes.values():
        for n in route["proofs"]:
            linked[n].update(route["questions"])
    return linked


def module(lib, index, name, include):
    """Materialize one checked receiver on demand. Keep its entire source closure addressable."""
    check(name in index.clients, name, "Use the receiving module from type --profile client.")
    required = dependencies(index.imports, name)
    sequence = order({n: index.imports[n] for n in sorted(required)})
    plan = []
    advanced = lib.table("advanced-clients.json")["modules"]
    for n in sequence:
        if n in index.clients:
            source = dict(client=PREFIX + n + ".md")
        elif n in index.policy["modules"]:
            owner, original = index.policy["modules"][n][:2]
            source = dict(upstream=owner, original=original, port=index.policy["ports"].get(n, {}))
        elif n in advanced:
            source = dict(optional=REFERENCE + "advanced-" + n.lower() + ".md")
        else:
            source = dict(native=REFERENCE + n + ".lean")
        plan.append(dict(module=n, sha256=index.digests[n], **source))
    result = dict(module=name, build_order=plan, direct=index.clients[name]["imports"],
                  source_lock=PREFIX + "sources.json", environment=lean_environment.LOCK_SHA256,
                  notices=[PREFIX + "Apache-2.0.txt", SOURCE_NOTICES], replay=index.receipt,
                  providers={k: dict(repo=spec["repo"], rev=spec["rev"], license=spec["license"],
                                     license_sha256=spec["license_sha256"], notices=spec["notices"],
                                     original_manifest=spec["manifest"], original_lean=spec["lean"])
                             for k, spec in index.policy["providers"].items()
                             if any(index.policy["modules"].get(m, [None])[0] == k for m in required)})
    if include:
        result["source"] = client_text(name, index.clients[name], lib.asset(PREFIX + name + ".md")).decode()
    return result


def signature(lib, index, which, profile, expand=False):
    selected = [(p, sig, ids) for p, n, sig, ids in terms(lib, index)
                if which == n and (profile is None or profile == p)]
    check(len(selected) == 1, which, "Choose a unique qualified declaration and its --profile from find.")
    p, sig, ids = selected[0]
    if not expand:
        sig = dict(sig, term=compact(sig["term"]))
    output = dict(profile=p, signature=sig, related=ids)
    if p == "client":
        output.update(module=index.origins[which], contract=index.exports[which],
                      references=index.edges[which], value_references=index.proofs[which])
    if p == "source":
        output.update(leads=[source(index, q) for q in ids])
    return output


def page(index, query, args, rows):
    check(1 <= args.limit <= 25 and 0 <= args.offset < max(1, len(rows)), "page",
          "Use 1 to 25 results and an offset from next_offset.")
    stamp = key([SCHEMA, index.release, query, rows])
    check(args.snapshot == stamp or (args.offset == 0 and args.snapshot is None), "snapshot",
          "Restart this exact search at offset 0, then use its --snapshot for continuation.")
    end = args.offset + args.limit
    return dict(snapshot=stamp, count=len(rows), items=rows[args.offset:end],
                next_offset=end if end < len(rows) else None)


def find(lib, index, args):
    from proof_explore import query_shape
    shape = query_shape(args.conclusion, args.binder, args.symbol)
    hits = []
    for profile, n, row, ids in terms(lib, index):
        if args.profile and profile != args.profile:
            continue
        if args.name and args.name.casefold() not in n.casefold():
            continue
        if not proof_shapes.matches(row, **shape):
            continue
        if args.structure and not any(args.structure in index.questions[q]["structures"] for q in ids):
            continue
        hits.append(dict(profile=profile, name=n, conclusion=proof_shapes.head(row["term"]),
                         binders=len(row["arguments"]), related=ids))
    query = ["find", args.profile, args.name, args.structure, args.conclusion, args.binder, args.symbol]
    return page(index, query, args, sorted(hits, key=lambda x: (x["name"], x["profile"])))


def related(index, q, args):
    check(q in index.questions, "question", "Select one of the pinned theory questions.")
    lead = index.leads[q]["name"]
    ref = index.terms[lead]
    shape = proof_shapes.head(ref["term"])
    heads = [proof_shapes.head(x["term"]) for x in ref["arguments"]]
    structures = set(index.questions[q]["structures"])
    rows = []
    for i, candidate in index.questions.items():
        if q == i or (args.cross_domain and q[0] == i[0]):
            continue
        n = index.leads[i]["name"]
        target = index.terms[n]
        same = shape == proof_shapes.head(target["term"])
        slots = [[k, a] for k, (a, b) in enumerate(zip(heads, target["arguments"]))
                 if a == proof_shapes.head(b["term"]) and not a.startswith(("Sort ", "@"))]
        shared = sorted(structures.intersection(candidate["structures"]))
        if not shared and not (slots and same):
            continue
        rows.append(dict(id=i, symbol=n, shared=shared, same_conclusion_head=same, matching_positions=slots,
                         obligation=candidate["obligation"], related_applications=index.linked.get(i, [])))
    rows.sort(key=lambda x: (x["symbol"] != lead, not x["same_conclusion_head"], -len(x["matching_positions"]),
                             -len(x["shared"]), x["id"]))
    return dict(source=q, status="comparison candidates", **page(index, ["related", q, args.cross_domain], args, rows))


def changes(routes, edges, withdrawn, *, include_all=False):
    """Follow every actual reference. Only reviewed witnesses can be alternatives."""
    touched, _ = closure(withdrawn, [(d, n) for n, deps in edges.items() for d in deps])
    rows = []
    for label, r in sorted(routes.items()):
        alternatives = set(r["proofs"])
        lost = alternatives & touched
        stopped = sorted(set(r["challenges"]) & touched)
        if include_all or lost or stopped or not withdrawn:
            rows.append(dict(route=label, lost=sorted(lost), remaining=sorted(alternatives - lost),
                             affected_controls=stopped, recheck=r["questions"],
                             state="held" if stopped or lost == alternatives else "remaining"))
    return rows


def frontier(index, args):
    known = set(index.edges).union(*(set(deps) for deps in index.edges.values()))
    check(names(args.withdraw) and names(args.restore) and set(args.restore) <= set(args.withdraw) <= known,
          "withdraw", "Use distinct observed dependencies and restore only a withdrawn dependency.")
    removed = set(args.withdraw) - set(args.restore)
    off, restored = args.withdraw_module, args.restore_module
    check(names(off) and names(restored) and set(restored) <= set(off) <= index.imports.keys(), "withdraw-module",
          "Use exact module names. Only restore a module that was withdrawn in this scenario.")
    frontier_modules = set(off) - set(restored)
    blocked, _ = closure(frontier_modules, [(d, m) for m, deps in index.imports.items() for d in deps])
    unavailable = {name for name, module in index.origins.items() if module in blocked}
    selected = args.route
    check(selected is None or selected in index.routes, "route", "Select one registered receiving application.")
    routes = index.routes if selected is None else {selected: index.routes[selected]}
    rows = changes(routes, index.edges, removed | unavailable, include_all=selected is not None)
    events = ["frontier", args.withdraw, args.restore, off, restored, selected]
    return dict(withdrawn=sorted(removed), restored=sorted(args.restore),
                withdrawn_modules=sorted(frontier_modules), restored_modules=sorted(restored),
                blocked_receivers=sorted(set(index.clients) & blocked), receipt=index.receipt,
                status="counterfactual within recorded references only",
                **page(index, events, args, rows))


def parser():
    cli = GateParser(description=__doc__, allow_abbrev=False)
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("check")
    commands.add_parser("show").add_argument("question")
    commands.add_parser("route").add_argument("label")
    commands.add_parser("opportunity", allow_abbrev=False).add_argument("key", nargs="?")
    model = commands.add_parser("model", allow_abbrev=False)
    model.add_argument("name", choices=tuple(sorted(intake_models.MODELS)))
    model.add_argument("--source", action="store_true")
    material = commands.add_parser("module", allow_abbrev=False)
    material.add_argument("module")
    material.add_argument("--source", action="store_true")
    detail = commands.add_parser("type", allow_abbrev=False)
    detail.add_argument("name")
    detail.add_argument("--expand", action="store_true")
    search = commands.add_parser("find", allow_abbrev=False)
    search.add_argument("--name")
    search.add_argument("--structure")
    search.add_argument("--binder", action="append", default=[], metavar="SLOT=HEAD")
    search.add_argument("--symbol", action="append", default=[])
    search.add_argument("--conclusion")
    for command in (detail, search):
        command.add_argument("--profile", choices=("core", "optional", "source", "client"))
    nearby = commands.add_parser("related", allow_abbrev=False)
    nearby.add_argument("question")
    nearby.add_argument("--cross-domain", action="store_true")
    impact = commands.add_parser("frontier", allow_abbrev=False)
    impact.add_argument("--route")
    for arg in ("--withdraw", "--restore", "--withdraw-module", "--restore-module"):
        impact.add_argument(arg, action="append", default=[])
    matcher = intake_transfer.commands(commands)
    for command in (search, nearby, impact, matcher):
        command.add_argument("--limit", type=int, default=5)
        command.add_argument("--offset", type=int, default=0)
        command.add_argument("--snapshot")
    return cli


def run(lib, args):
    index = Index(lib)
    cards = intake_transfer.validate(lib, index)
    if args.action == "opportunity":
        return intake_opportunities.query(intake_opportunities.validate(lib, index), args.key)
    if args.action == "model":
        return intake_models.lookup(lib, args.name, args.source)
    if args.action == "match":
        query, rows = intake_transfer.select(index, cards, args)
        return dict(status="candidate applications", **page(index, query, args, rows))
    if args.action in ("contract", "handoff"):
        spec = intake_transfer.describe(index, cards, args.label, args.via)
        if args.action == "contract":
            return spec
        previous = intake_transfer.resume(sys.stdin.buffer) if args.resume else None
        return intake_transfer.handoff(index, spec, args.context, args.bind, previous)
    if args.action == "check":
        return overview(index)
    if args.action == "show":
        return question(index, args.question)
    if args.action == "route":
        check(args.label in index.routes, "route", "Select a receiving application from intake.py check.")
        return dict(id=args.label, **index.routes[args.label])
    if args.action == "find":
        return find(lib, index, args)
    if args.action == "module":
        return module(lib, index, args.module, args.source)
    if args.action == "type":
        return signature(lib, index, args.name, args.profile, args.expand)
    if args.action == "related":
        return related(index, args.question, args)
    return frontier(index, args)


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        lib = Library()
        result = run(lib, args)
        lib.recheck()
        print(encode(dict(schema=SCHEMA, provider=lib.release, authority="none", scope=SCOPE, **result)).decode())
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        cli.exit(2, f"intake.py: {exc}\n")


if __name__ == "__main__":
    main()
