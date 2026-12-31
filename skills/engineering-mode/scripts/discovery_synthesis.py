"""Infer first-order implications from aligned observations. Every proof stays open.

Variables are universally quantified, local to one input row. Its ordered
context and premises are both assumptions. The finite challenge restricts
variable assignments only, with exact arithmetic on all intermediate values.
"""

from collections import defaultdict
from copy import deepcopy
from itertools import product
from math import prod
import operator
import re

from discovery_index import validate_signature, validate_term, validate_variables
from engine_io import decode, encode, key

SCHEMA = "nyestack.discovery.synthesis/1"
_OPS = {
    "add": ("Nat Nat Nat", operator.add), "mul": ("Nat Nat Nat", operator.mul),
    "min": ("Nat Nat Nat", min), "max": ("Nat Nat Nat", max),
    "succ": ("Nat Nat", lambda a: a + 1),
    "le": ("Nat Nat Prop", operator.le), "lt": ("Nat Nat Prop", operator.lt),
    "eq": ("Nat Nat Prop", operator.eq),
    "true": ("Bool", True), "false": ("Bool", False),
    "band": ("Bool Bool Bool", operator.and_), "bor": ("Bool Bool Bool", operator.or_),
    "bnot": ("Bool Bool", operator.not_), "isTrue": ("Bool Prop", bool),
    "beq": ("Bool Bool Prop", operator.eq),
    "and": ("Prop Prop Prop", operator.and_), "or": ("Prop Prop Prop", operator.or_),
    "not": ("Prop Prop", operator.not_), "implies": ("Prop Prop Prop", operator.le),
    "iff": ("Prop Prop Prop", operator.eq),
}
_NAT = re.compile(r"0|[1-9][0-9]{0,8}")
_SCOPES = ("context", "premises")


def example():
    def chain(name, domain, a, b, c):
        return dict(id=name, domain=domain, context=[], premises=[["le", a, b], ["le", b, c]],
                    conclusion=["le", a, c])

    wrong = chain("disconnected", "latency", "2", "3", "5")
    wrong["premises"][1][1] = "4"
    return dict(schema=SCHEMA, op="synthesize", bound=3,
                fragments=[chain("d1", "distance", "0", "1", "2"),
                           chain("d2", "duration", "1", "2", "3")],
                receivers=[chain("p1", "population", "2", "3", "4"), wrong])


def balance_example():
    """Recover a shifted resource bound, retaining both distinct appearances of the shift."""
    def row(name, domain, a, b, c, x, y):
        return dict(id=name, domain=domain, context=[["le", ["add", a, b], c]],
                    premises=[["le", x, y]], conclusion=["le", ["add", ["add", a, x], b], ["add", c, y]])

    return dict(schema=SCHEMA, op="synthesize", bound=3,
                fragments=[row("m1", "memory", "1", "2", "3", "1", "4"),
                           row("s1", "schedule", "2", "1", "4", "0", "1"),
                           row("n1", "network", "0", "2", "5", "2", "3")],
                receivers=[row("e1", "energy", "3", "4", "7", "2", "5")])


def _require(ok, path, repair):
    if not ok:
        raise ValueError(f"{path}: invalid synthesis input, no proposal. {repair} Retry synthesis.")


def _parts(row):
    for scope in _SCOPES:
        for i, term in enumerate(row[scope]):
            yield f"{scope}[{i}]", term
    yield "conclusion", row["conclusion"]


def _head(term):
    return term[0] if type(term) is list else term


def _nodes(term):
    yield term
    if type(term) is list:
        for child in term[1:]:
            yield from _nodes(child)


def _shape(row):
    """Domain, example ID and spelling of local variables confer no independence."""
    names = {}

    def canonical(term):
        if type(term) is list:
            return [term[0], *(canonical(t) for t in term[1:])]
        if term.startswith("?"):
            return names.setdefault(term, f"?v{len(names)}")
        return term

    return key([(slot, canonical(t)) for slot, t in _parts(row)])


def _validate_row(row, signature, path):
    fields = {"id", "domain", "context", "premises", "conclusion"}
    _require(type(row) is dict and set(row) in (fields, fields | {"variables"}), path,
             "Supply id, domain, context, premises, conclusion and optional variables.")
    for name in ("id", "domain"):
        value = row[name]
        _require(type(value) is str and 0 < len(value) <= 128 and value.isprintable() and value.strip(),
                 f"{path}.{name}", "Use a nonblank printable identifier of at most 128 characters.")
    for name in _SCOPES:
        _require(type(row[name]) is list and len(row[name]) <= 8, f"{path}.{name}",
                 "Supply an ordered list of up to eight assumptions.")
    variables = row.get("variables", {})
    validate_variables(variables, signature, f"{path}.variables")
    used = set()
    budget = 256
    for slot, term in _parts(row):
        at = f"{path}.{slot}"
        pending = [term]
        while pending:
            value = pending.pop()
            budget -= 1
            _require(budget >= 0, at, "Split rows above 256 expression nodes.")
            if type(value) is list:
                _require(2 <= len(value) <= 33, at, "Apply each function to 1 to 32 arguments.")
                pending.extend(value[1:])
            elif type(value) is str:
                if _NAT.fullmatch(value):
                    signature[value] = ["Nat"]
                if value.startswith("?"):
                    used.add(value)
        _require(validate_term(term, signature, variables, at) == "Prop", at,
                 "Use a proposition at every judgment position.")
    _require(used == set(variables), f"{path}.variables", "Remove unused binders.")


def _validate(request):
    fields = {"schema", "op", "bound", "fragments", "receivers"}
    _require(type(request) is dict and set(request) in (fields, fields | {"signature"}), "request",
             "Supply schema, op, bound, fragments, receivers and optional signature.")
    _require(request["schema"] == SCHEMA, "schema", f"Use {SCHEMA}.")
    _require(request["op"] in ("synthesize", "cluster"), "op", "Choose synthesize or cluster.")
    _require(type(request["bound"]) is int and 0 <= request["bound"] <= 255, "bound",
             "Use an inclusive natural cutoff from 0 to 255.")
    signature = {name: spec.split() for name, (spec, _) in _OPS.items()}
    if "signature" in request:
        validate_signature(request["signature"])
        for i, (name, sorts) in enumerate(request["signature"].items()):
            if name.isdecimal():
                _require(_NAT.fullmatch(name) and sorts == ["Nat"], f"signature[{i}]",
                         "Use canonical decimal Nat literals of at most nine digits.")
            _require(name not in signature or signature[name] == sorts, f"signature[{i}]",
                     "Preserve built-in sorts or choose a fresh symbol.")
            signature[name] = sorts
    ids = set()
    for group, low in (("fragments", 2), ("receivers", 0)):
        rows = request[group]
        _require(type(rows) is list and low <= len(rows) <= 32, group,
                 f"Supply a list of {low} to 32 items.")
        for i, row in enumerate(rows):
            at = f"{group}[{i}]"
            _validate_row(row, signature, at)
            _require(row["id"] not in ids, f"{at}.id", "Give each observation a distinct ID.")
            ids.add(row["id"])
    validate_signature(signature)
    return signature


def _generalize(rows, signature):
    """Keep common constructors. Share each ordered column of disagreements across every role."""
    names, variables = {}, {}
    substitutions = [{} for _ in rows]

    def visit(terms, sort):
        first = terms[0]
        if type(first) is str:
            if not first.startswith("?") and all(t == first for t in terms):
                return first
        elif all(type(t) is list and t[0] == first[0] for t in terms):
            args = [visit([t[i] for t in terms], s)
                    for i, s in enumerate(signature[first[0]][:-1], 1)]
            return [first[0], *args]
        column = encode([sort, terms])
        if column not in names:
            name = names[column] = f"?v{len(names)}"
            variables[name] = sort
            for binding, value in zip(substitutions, terms, strict=True):
                binding[name] = value
        return names[column]

    law = {"variables": variables}
    for scope in _SCOPES:
        law[scope] = [visit([r[scope][i] for r in rows], "Prop") for i in range(len(rows[0][scope]))]
    law["conclusion"] = visit([r["conclusion"] for r in rows], "Prop")
    return law, substitutions


def _replay(law, row, binding, signature):
    """Check a simultaneous substitution by direct reconstruction without re-running synthesis."""
    def apply(term):
        if type(term) is str:
            return binding.get(term, term)
        return [term[0], *(apply(t) for t in term[1:])]

    if set(binding) != set(law["variables"]):
        return False
    for name, sort in law["variables"].items():
        if validate_term(binding[name], signature, row.get("variables", {}), "substitution") != sort:
            return False
    expected = [(slot, apply(term)) for slot, term in _parts(law)]
    return expected == list(_parts(row))


def _match(law, row, signature, seen):
    binding = {}

    def compare(pattern, target, path):
        if type(pattern) is str:
            if pattern in law["variables"]:
                if binding.setdefault(pattern, target) != target:
                    return path + ".binding"
            elif pattern != target:
                return path + ".constant"
        elif type(target) is not list or pattern[0] != target[0]:
            return path + ".constructor"
        else:
            for i, child in enumerate(pattern[1:], 1):
                issue = compare(child, target[i], f"{path}[{i}]")
                if issue:
                    return issue
        return None

    failure = next((s + ".length" for s in _SCOPES if len(law[s]) != len(row[s])), None)
    if not failure:
        for (slot, pattern), (_, target) in zip(_parts(law), _parts(row), strict=True):
            failure = compare(pattern, target, slot)
            if failure:
                break
    if not failure and not _replay(law, row, binding, signature):
        failure = "substitution"
    return dict(id=row["id"], domain=row["domain"], matches=failure is None, mismatch=failure,
                substitution=binding if not failure else None, seen=_shape(row) in seen)


def _evaluate(term, values):
    if type(term) is list:
        return _OPS[term[0]][1](*(_evaluate(child, values) for child in term[1:]))
    if term in values:
        return values[term]
    return int(term) if _NAT.fullmatch(term) else _OPS[term][1]


def _instance(row):
    """Check supplied observations even outside the finite variable cutoff."""
    if row.get("variables"):
        return dict(status="symbolic")
    if any(_head(t) not in _OPS and not _NAT.fullmatch(_head(t))
           for _, term in _parts(row) for t in _nodes(term)):
        return dict(status="uninterpreted")
    observations = {path: _evaluate(term, {}) for path, term in _parts(row)}
    conclusion = observations.pop("conclusion")
    status = "witness" if conclusion else "counterexample"
    if not all(observations.values()):
        status = "assumption-failed"
    return dict(status=status, assumptions=observations, conclusion=conclusion)


def _challenge(law, bound, budget):
    variables = law["variables"]
    names = [_head(t) for _, term in _parts(law) for t in _nodes(term)]
    unknown = sorted({n for n in names if n not in variables and n not in _OPS and not _NAT.fullmatch(n)})
    sorts = sorted(set(variables.values()) - {"Nat", "Bool", "Prop"})
    result = dict(bound=bound, assignments=0, admissible=0, witness=None, counterexample=None)
    if unknown or sorts:
        return dict(result, status="uninterpreted", unknown_symbols=unknown, unknown_sorts=sorts)
    domains = [range(bound + 1) if s == "Nat" else (False, True) for s in variables.values()]
    total = prod(map(len, domains))
    budget["nodes"] -= total * len(names)
    _require(budget["nodes"] >= 0, "bound", "Reduce the cutoff or cohort to at most 2M evaluated nodes.")
    assumptions = law["context"] + law["premises"]
    for assignment in product(*domains):
        result["assignments"] += 1
        values = dict(zip(variables, assignment, strict=True))
        if all(_evaluate(t, values) for t in assumptions):
            result["admissible"] += 1
            field = "witness" if _evaluate(law["conclusion"], values) else "counterexample"
            if result[field] is None:
                result[field] = values
    if result["counterexample"] is not None:
        result["status"] = "counterexample"
    else:
        result["status"] = "bounded-survivor" if result["admissible"] else "vacuous"
    return result


def _weakenings(law, bound, budget):
    for scope in _SCOPES:
        for index in range(len(law[scope])):
            weaker = deepcopy(law)
            removed = weaker[scope].pop(index)
            used = {_head(t) for _, term in _parts(weaker) for t in _nodes(term)}
            weaker["variables"] = {k: s for k, s in law["variables"].items() if k in used}
            yield dict(scope=scope, index=index, removed=removed, candidate=weaker,
                       challenge=_challenge(weaker, bound, budget))


def _definitions(law, signature):
    """Propose typed abbreviations for repeated, nonconstant subexpressions."""
    occurrences = defaultdict(list)

    def visit(term, path):
        if type(term) is list:
            occurrences[encode(term)].append(path)
            for i, child in enumerate(term[1:], 1):
                visit(child, f"{path}[{i}]")

    for slot, term in _parts(law):
        visit(term, slot)
    for raw, paths in occurrences.items():
        if len(paths) > 1:
            body = decode(raw, "definition")
            variables = {v: law["variables"][v] for v in _nodes(body) if type(v) is str and v.startswith("?")}
            if variables:
                yield dict(variables=variables, body=body, sort=signature[body[0]][-1], occurrences=paths)


def _cohort(rows, request, signature, budget):
    seen = {_shape(r) for r in rows}
    _require(len(seen) > 1, "fragments", "Supply two structurally different observations per cohort.")
    law, substitutions = _generalize(rows, signature)
    validate_variables(law["variables"], signature, "candidate.variables")
    for slot, term in _parts(law):
        _require(validate_term(term, signature, law["variables"], slot) == "Prop", slot,
                 "Restore matching typed roles in the observations.")
    recovery = []
    for row, binding in zip(rows, substitutions, strict=True):
        _require(_replay(law, row, binding, signature), "recovery",
                 "Check source scopes and the simultaneous substitution.")
        recovery.append(dict(id=row["id"], domain=row["domain"], substitution=binding,
                             recovered=True, instance=_instance(row)))
    challenge = _challenge(law, request["bound"], budget)
    weakenings = list(_weakenings(law, request["bound"], budget))
    receivers = [dict(_match(law, row, signature, seen), instance=_instance(row))
                 for row in request["receivers"]]
    needs = law["context"] + law["premises"]
    route = dict(variables=law["variables"], bindings={}, needs=needs) if needs else None
    originals = [[r.get("variables", {}), r["context"], r["premises"], r["conclusion"]] for r in rows]
    decoders = [[r.get("variables", {}), b] for r, b in zip(rows, substitutions, strict=True)]
    cost = dict(source_bytes=len(encode(originals)), generalized_bytes=len(encode([law, decoders])),
                assignments=challenge["assignments"] + sum(w["challenge"]["assignments"] for w in weakenings))
    symbols = {_head(node) for _, term in _parts(law) for node in _nodes(term)}
    vocabulary = {s: signature[s] for s in symbols - law["variables"].keys()}
    return dict(candidate=law, candidate_id=key(law), binder_order=list(law["variables"]),
                recovery=recovery, receivers=receivers,
                typed_id=key([SCHEMA, vocabulary, law]), definitions=list(_definitions(law, signature)),
                route=route, challenge=challenge, weakenings=weakenings, cost=cost)


def run(request):
    """Return proposals and conditional routes. Syntactic matches never authorize a use."""
    signature = _validate(request)
    cohorts = defaultdict(list)
    for row in request["fragments"]:
        roles = tuple((slot, "?" if _head(term).startswith("?") else _head(term)) for slot, term in _parts(row))
        cohorts[roles].append(row)
    output = dict(schema=SCHEMA, request_id=key(request), signature=signature,
                  proof_status="open", grants_reuse=False)
    budget = {"nodes": 2_000_000}
    if request["op"] == "synthesize":
        _require(len(cohorts) == 1, "fragments",
                 "Align ordered context, premise and conclusion predicates or use cluster.")
        output.update(_cohort(request["fragments"], request, signature, budget))
    else:
        output.update(cohorts=[], deferred=[])
        for rows in cohorts.values():
            if len({_shape(row) for row in rows}) < 2:
                output["deferred"].extend(r["id"] for r in rows)
            else:
                output["cohorts"].append(_cohort(rows, request, signature, budget))
    return decode(encode(output), "synthesis")
