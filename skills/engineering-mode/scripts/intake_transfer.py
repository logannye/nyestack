"""Read-only structural selection and resumable ordered applications under one verified installation."""

import re

from engine_io import decode, key
from intake_records import check, names, table
from lean_environment import LOCK_SHA256
from proof_optional import dependencies, digest
from proof_shapes import head

FIELDS = ("domain", "codomain", "observation", "variance", "units", "witness")
VARIANCE = {"forward", "reverse", "invariant", "equivalence", "bound", "obstruction"}
IDENTIFIER = re.compile("[a-z][a-z0-9-]{0,79}")
SCHEMA = "nyestack.lean-handoff/2"
LIMIT = 262144


def validate(lib, index):
    rows = table(lib, "transfers")
    check(type(rows) is dict and rows.keys() == index.routes.keys(), "transfers",
          "Describe every route once and remove stale descriptors.")
    for name, row in rows.items():
        check(type(row) is dict and row.keys() == {*FIELDS, "controls", "shape"}
              and all(type(row[k]) is str and IDENTIFIER.fullmatch(row[k]) for k in FIELDS)
              and row["variance"] in VARIANCE and names(row["controls"])
              and set(row["controls"]) <= set(index.rejections), name,
              "Specify exact objects, direction, observation, units, witness sharing and named controls.")
        check(all(row["shape"] == index.exports[root]["shape"] for root in index.routes[name]["proofs"]),
              name, "Rebind the semantic description to the checked statement of every alternative.")
    return rows


def references(term):
    """Return ordered occurrences including repetitions. Bound variables are separate strings."""
    if type(term) is int:
        yield term
    elif type(term) is list:
        for arg in term:
            yield from references(arg)


def required_modules(index, root):
    return dependencies(index.imports, index.origins[root])


def select(index, records, args):
    """Search costs count distinct source modules, never time or probability of success."""
    filters = {k: getattr(args, k) for k in (*FIELDS, "shape") if getattr(args, k) is not None}
    for k, v in filters.items():
        check(digest(v) if k == "shape" else IDENTIFIER.fullmatch(v), k,
              "Use one exact structural label or the complete SHA-256 statement digest.")
    available = args.available
    check(names(available) and set(available) <= index.imports.keys(), "available",
          "Use distinct staged module names from intake.py module.")
    if args.question is not None:
        check(args.question in index.questions, "question", "Use an original theory question ID.")
    staged = {m for n in available for m in dependencies(index.imports, n)}
    matches = []
    for label, card in records.items():
        route = index.routes[label]
        if args.question is not None and args.question not in route["questions"]:
            continue
        if any(card[k] != v for k, v in filters.items()):
            continue
        for proof, premises in route["proofs"].items():
            sig = index.terms[proof]
            if args.conclusion is not None and args.conclusion != head(sig["term"]):
                continue
            imports = required_modules(index, proof)
            missing = imports - staged
            matches.append(dict(route=label, via=proof, questions=route["questions"],
                                additional_modules=len(missing), binders=len(sig["arguments"]),
                                joint=len(premises["requires"]), **card))
    matches.sort(key=lambda r: (r["additional_modules"], r["binders"], r["joint"], r["route"], r["via"]))
    return ["match", filters, args.conclusion, args.question, sorted(available)], matches


def describe(index, records, label, proof=None):
    check(label in records, "route", "Choose a label from intake.py check.")
    route = index.routes[label]
    alternatives = route["proofs"]
    if proof is None and len(alternatives) == 1:
        proof = next(iter(alternatives))
    check(type(proof) is str and proof in alternatives, label,
          "Choose the actual proof with --via. Preserve independent alternatives separately.")
    term = index.terms[proof]
    module = index.origins[proof]
    return dict(route=label, via=proof, alternatives=sorted(alternatives.keys() - {proof}),
                questions=route["questions"], claim=route["claim"], limit=route["limit"],
                **records[label], module=module, imports=sorted(required_modules(index, proof)),
                joint=alternatives[proof]["requires"], challenges=route["challenges"],
                universes=term["universes"], conclusion=term["conclusion"],
                arguments=[dict(slot=i, name=a["name"], mode=a["mode"], type=a["type"],
                                depends=list(references(a["term"]))) for i, a in enumerate(term["arguments"])],
                result_slots=list(references(term["term"])), axioms=index.exports[proof]["axioms"],
                source=index.digests[module], telescope=key(term))


def ticket(origin, argument, values):
    """A proposed slot is specific to the same context, telescope and already bound arguments."""
    if any(i not in values for i in argument["depends"]):
        return None
    return key([origin, argument, [[i, values[i]] for i in argument["depends"]]])


def handoff(index, spec, context, proposed, previous=None):
    check(digest(context), "context", "Pin the recipient's exact question, definitions and context by SHA-256.")
    identity = dict(format=SCHEMA, installation=index.release, receipt=index.receipt, lock=LOCK_SHA256,
                    context=context, route=spec["route"], via=spec["via"], contract=key(spec))
    origin = key(identity)
    arguments = spec["arguments"]
    values = {}
    if previous is not None:
        check(type(previous) is dict and previous.keys() == {"identity", "bindings", "state"}
              and previous["identity"] == identity and type(previous["bindings"]) is list
              and previous["state"] == key([identity, previous["bindings"]]), "resume",
              "Reopen the same release, contract, context and ordered bindings. Restart after a correction.")
        entries = previous["bindings"]
    else:
        entries = []
    check(len(entries) + len(proposed) <= len(arguments), "bindings", "Bind each numbered position at most once.")
    for value in [*entries, *proposed]:
        check(type(value) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,4})=[0-9a-f]{64}:[0-9a-f]{64}", value),
              "binding", "Pass SLOT=TICKET:ARTIFACT_SHA256 from a ready slot in this handoff.")
        number, body = value.split("=")
        i = int(number)
        seal, artifact = body.split(":")
        check(0 <= i < len(arguments) and i not in values, f"bindings/{i}",
              "Bind each slot once. Start a new application to change a shared witness.")
        check(ticket(origin, arguments[i], values) == seal, f"bindings/{i}",
              "Use this position's ticket after fixing all its dependencies in the same witness context.")
        # Bind the ticket as well as the artifact. Identical raw terms can
        # denote different witnesses after an indirect parameter changes.
        values[i] = (seal, artifact)
    waiting, bindings = [], []
    for i, a in enumerate(arguments):
        seal = ticket(origin, a, values)
        if i in values:
            bindings.append(f"{i}={seal}:{values[i][1]}")
        else:
            waiting.append(dict(**a, ticket=seal))
    snapshot = dict(identity=identity, bindings=bindings, state=key([identity, bindings]))
    return dict(checkpoint=snapshot, gaps=waiting, required=spec["conclusion"],
                state="premises-open" if waiting else "typed-application-required",
                limit="Bindings are local references. Independently check their types, acceptance, authority and joint use.")


def resume(stream):
    data = stream.read(LIMIT + 1)
    check(len(data) <= LIMIT, "checkpoint", "Read one bounded checkpoint on standard input.")
    return decode(data, "checkpoint")


def commands(actions):
    search = actions.add_parser("match", allow_abbrev=False)
    for k in (*FIELDS, "shape", "conclusion", "question"):
        search.add_argument("--" + k)
    search.add_argument("--available", action="append", default=[])
    for name in ("contract", "handoff"):
        cmd = actions.add_parser(name, allow_abbrev=False)
        cmd.add_argument("label")
        cmd.add_argument("--via")
        if name == "handoff":
            cmd.add_argument("--context", required=True)
            cmd.add_argument("--bind", action="append", default=[])
            cmd.add_argument("--resume", action="store_true")
    return search
