"""Project reviewed Lean obligations into the existing, anonymous frontier protocol.

A search result proposes a correspondence. Only the receiving checker can establish the
interpretation, the hypotheses and the requested application.
"""

from copy import deepcopy

import frontier_plan
from engine_io import exact, key, pin, require
from proof_explore import optional_index
from proof_shapes import load_catalog, targets, validate

SCHEMA = "nyestack.lean-frontier/1"
LIMIT = 16
CAVEAT = ("Proposal only. The projection fixes the printed syntax tree, positional binders and repeats "
          "under the permitted symbol renamings. It omits implicit universe instantiations and definitions. "
          "Recheck the original type, every argument, support and permission at the recipient.")


def language(operators):
    """Rigid syntax fingerprints and a separate, injective map on selected operations.

    The 64 hex digits are eight blocks of eight constants. The remaining slots expose
    up to sixteen distinct operations in first-use order. Keep the same vocabulary
    across revisions even when the visible candidates change.
    """
    require(type(operators) is list and len(operators) <= 192 and
            all(type(s) is str and s.isprintable() and 0 < len(s) <= 512 and s != "let"
                and not s.startswith(("λ", "∀", "$", ".", "Sort ")) for s in operators)
            and len(set(operators)) == len(operators), "operations",
            "List up to 192 distinct, explicitly interchangeable operation names.")
    sig = [dict(result=0, args=[]) for _ in range(16)]
    sig += [dict(result=1, args=[0] * 8), dict(result=2, args=[1] * 8)]
    sig += [dict(result=3, args=[]), dict(result=4, args=[2, 5, 5]), dict(result=5, args=[3] * 8)]
    # Bind the ordered alphabet to the ledger scope without revealing any names to workers.
    stamp = bytes.fromhex(key([SCHEMA, operators]))
    sig += [dict(result=6, args=list(stamp[i:i + 8])) for i in range(0, len(stamp), 8)]
    fixed = list(range(len(sig)))
    vocabulary = {s: len(sig) + i for i, s in enumerate(operators)}
    sig += [dict(result=3, args=[0]) for _ in operators]
    return sig, fixed, vocabulary


def pattern(row, part, vocabulary):
    """Normalize bound *names* only. Retain the position, kind and every occurrence."""
    seen = {}

    def clean(term):
        if type(term) is list:
            return [clean(x) for x in term]
        if type(term) is str and term in vocabulary:
            return dict(operation=seen.setdefault(term, len(seen)))
        return term

    args = row["arguments"]
    if part in ("statement", "conclusion"):
        end = len(args)
    else:
        require(type(part) is int and 0 <= part < len(args), row["name"],
                "Use statement, conclusion or a zero-based binder index.")
        end = part + 1
    # Never extract a local variable from its dependent telescope. Two Real
    # arguments can refer to entirely different quantities in a single law.
    surface = [[a["mode"], clean(a["term"])] for a in args[:end]]
    tree = [part, row["universes"], surface]
    if type(part) is str:
        tree.append(clean(row["term"]))
    require(len(seen) <= LIMIT, row["name"], "Choose fewer operations or split the request at a binder.")
    parts = [[int(d, 16)] for d in key(tree)]
    digest = [17, *([16, *parts[i:i + 8]] for i in range(0, 64, 8))]
    names = [[vocabulary[op], [0]] for op in seen] + [[18]] * (LIMIT - len(seen))
    return [19, digest, [20, *names[:8]], [20, *names[8:]]]


def declarations(lib, external):
    import proof_optional
    policy = proof_optional.profile(lib)
    imported = proof_optional.suppliers(lib, policy)
    known = {n: (v["signature"], key(v)) for n, v in imported.items()}
    laws, roots = load_catalog(lib)
    paths = targets(lib.entries)

    def structure(row):
        # Imports can change notation in the rendered conclusion and argument types.
        return (row["name"], row["universes"], row["term"],
                [(a["mode"], a["name"], a["term"]) for a in row["arguments"]])

    for name, row in roots.items():
        if name in imported:
            require(imported[name]["source"] == lib.resources[paths[name]] and
                    structure(imported[name]["signature"]) == structure(row), name,
                    "Replay the shared source in both profiles and reconcile the ordered signatures.")
        known[name] = (row, key([lib.release, name, row]))
    for label, law in laws.items():
        name = law["name"]
        known[name] = (roots[name], key([lib.release, label, law]))
    for name, row in optional_index(lib).items():
        require(name not in known, name, "Separate identical names from different providers.")
        known[name] = (row["signature"], key([lib.release, row["policy"], name]))
    require(type(external) is dict and len(external) <= 128, "external", "Use at most 128 local declarations.")
    reserved = {name for module in lib.modules.values() for name in module["exports"]}
    for name, row in external.items():
        exact(row, "source signature", name)
        pin(row["source"], name)
        require(name not in known and name not in reserved, name, "Keep provider declarations distinct from local candidates.")
        validate(row["signature"], name, name)
        known[name] = (row["signature"], key(row))
    return known


def compile_requests(lib, task):
    """Populate a local frontier input. Preserve grants and costs exactly, never create evidence."""
    exact(task, "schema manifest operations external", "task")
    require(task["schema"] == SCHEMA, "schema", "Use the supported Lean frontier request schema.")
    doc = deepcopy(task["manifest"])
    exact(doc, "schema view questions library dispatch", "manifest")
    view = doc["view"]
    exact(view, "schema provider run consumer purpose theory tools current previous", "view")
    require(view["provider"] == lib.release and view["previous"] is None, "view",
            "Use the current provider. Supply one cut and let frontier.py load its parent.")
    sig, fixed, ops = language(task["operations"])
    view["signature"], doc["fixed"] = sig, fixed
    known = declarations(lib, task["external"])
    records = {}

    def convert(ref):
        exact(ref, "name part", "reference")
        name = ref["name"]
        require(name in known, "reference.name", "Supply the exact qualified declaration or a local signature.")
        row, origin = known[name]
        term = pattern(row, ref["part"], ops)
        records[key(ref)] = dict(reference=ref, origin=origin, signature=key(row), pattern=key(term),
                                 binders=[dict(position=i, name=b["name"], mode=b["mode"], type=b["type"])
                                          for i, b in enumerate(row["arguments"])])
        return term

    def bind(owner, field, refs):
        pin(owner[field], field)
        owner[field] = key([owner[field], [records[key(v)] for v in refs]])

    current = view["current"]
    reader = key([view[n] for n in ("run", "consumer", "purpose", "theory")])
    for client in current["clients"]:
        goal = client["goal"]
        client["goal"] = convert(goal)
        bind(doc["questions"][client["external"]], "context", [goal])
    for group in ("methods", "evidence"):
        for item in current[group]:
            require(item["reader"] == reader, group, "Filter out all unauthorized rows before projection.")
            body = item["body"]
            if group == "methods":
                raw = [body["conclusion"], *body["ports"]]
                body["conclusion"] = convert(body["conclusion"])
                body["ports"] = [convert(p) for p in body["ports"]]
                require("origin" not in body, "methods.origin", "Let handoff compute the declaration provenance.")
                body["origin"] = key([records[key(v)] for v in raw])
            else:
                goal = body["goal"]
                body["goal"] = convert(goal)
                bind(body, "origin", [goal])
    for row in doc["library"]:
        require(row["reader"] == reader, "library", "Supply only approved sources for this receiver and purpose.")
        raw = [row["pattern"], *row["premises"]]
        row["pattern"] = convert(row["pattern"])
        row["premises"] = [convert(p) for p in row["premises"]]
        bind(row, "origin", raw)
    info, _, (_, _, jobs) = frontier_plan.prepare(doc, lib.release)
    return dict(schema=SCHEMA, source=key(task), provider=lib.release, authority="none",
                operations=ops, records=records, manifest=doc, manifest_digest=key(doc),
                proposal_jobs=len(jobs), eligible=info["eligible"], scope=CAVEAT)
