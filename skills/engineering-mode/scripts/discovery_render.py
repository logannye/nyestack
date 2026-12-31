"""Translate closed synthesis observations to reviewable Lean search questions.

Only fixed constructors, generated binders and canonical literals reach Lean.
The original statements, uses and rejection controls still require cold replay.
"""

import re

import discovery_search as search
import discovery_synthesis as synthesis
from engine_io import key

SCHEMA = "nyestack.discovery.render/1"
_INFIX = {
    "add": "+", "mul": "*", "eq": "=", "le": "≤", "lt": "<", "beq": "=",
    "band": "&&", "bor": "||", "and": "∧", "or": "∨", "iff": "↔", "implies": "→",
}
_PREFIX = {"min": "min", "max": "max", "succ": "Nat.succ", "bnot": "Bool.not", "not": "¬"}


def example():
    return dict(schema=SCHEMA, problem=synthesis.example(), receiver="p1")


def balance_example():
    return dict(schema=SCHEMA, problem=synthesis.balance_example(), receiver="e1")


def false_example():
    """Every example satisfies x && y = x. The missing Boolean combination refutes it."""
    def observation(name, x, y):
        return dict(id=name, domain="switch", context=[], premises=[], conclusion=["beq", ["band", x, y], x])

    data = dict(schema=synthesis.SCHEMA, op="synthesize", bound=1,
                fragments=[observation("a", "false", "true"), observation("b", "true", "true"),
                           observation("c", "false", "false")],
                receivers=[observation("d", ["bnot", "true"], "false")])
    return dict(schema=SCHEMA, problem=data, receiver="d")


def _check(condition, field, repair):
    if not condition:
        raise ValueError(f"{field}: NYE-RENDER-01 no Lean question. {repair} Retry discovery.py render.")


def _term(t, names):
    if type(t) is str:
        if t in names:
            return names[t]
        if re.fullmatch(r"0|[1-9][0-9]{0,8}", t):
            return f"({t} : Nat)"
        _check(t in ("true", "false"), "atom", "Use only ground Nat and Bool literals.")
        return t
    op = t[0]
    args = [_term(arg, names) for arg in t[1:]]
    if op in _INFIX:
        return f"({args[0]} {_INFIX[op]} {args[1]})"
    if op == "isTrue":
        return f"({args[0]} = true)"
    _check(op in _PREFIX, "constructor", "Choose a built-in operation with a fixed interpretation.")
    return f"({_PREFIX[op]} {' '.join(args)})"


def _body(row, names):
    return dict(context=[_term(t, names) for t in row["context"]],
                premises=[_term(t, names) for t in row["premises"]],
                conclusion=_term(row["conclusion"], names))


def _assumptions(body):
    return body["context"] + body["premises"]


def _conjunction(props):
    result = props[-1]
    for p in reversed(props[:-1]):
        result = f"({p} ∧ {result})"
    return result


def _telescope(law, order):
    names = {var: f"v{i}" for i, var in enumerate(order)}
    types = law["variables"]
    _check(set(names) == set(types) and all(t in ("Nat", "Bool", "Prop") for t in types.values()),
           "candidate.variables", "Use a complete Nat, Bool or Prop binder order.")
    binders = [f"({name} : {types[var]})" for var, name in names.items()]
    body = _body(law, names)
    contexts = [f"(ctx{i} : {p})" for i, p in enumerate(body["context"])]
    premises = [f"(h{i} : {p})" for i, p in enumerate(body["premises"])]
    target = " ".join([*binders, *contexts, *premises, ":", body["conclusion"]])
    claim = " → ".join([*_assumptions(body), body["conclusion"]])
    if binders:
        claim = f"∀ {' '.join(binders)}, {claim}"
    return target, claim


def _question(target, result, term, *, finite=False):
    q = search.example()
    q.update(target=target, rules=[], requires=[],
             sketches=[{"if": "", "action": "decide"}] if finite else [],
             receiver=dict(target=": " + result, term=f"(({term}) : {result})", reject=": False"))
    return search.validate(q)


def _observation(law, order, row, entry, field):
    _check(entry["id"] == row["id"] and entry["instance"]["status"] == "witness", field,
           "Supply a ground built-in example with true assumptions and a true conclusion.")
    subst = entry["substitution"]
    _check(type(subst) is dict and set(subst) == set(order), field, "Bind every variable simultaneously.")
    args = {var: _term(subst[var], {}) for var in order}
    body = _body(row, {})
    _check(_body(law, args) == body, field, "Recover this exact ordered judgment before translation.")
    evidence = ["(by decide)" for _ in _assumptions(body)]
    application = " ".join(["nyAnswer", *args.values(), *evidence])
    return dict(id=row["id"], source=key(row), substitution=subst, application=application, **body)


def _uses(target, cases):
    """The receiver type contains actual conclusions. Every premise is discharged in its use."""
    body = _conjunction([r["conclusion"] for r in cases])
    applications = [r["application"] for r in cases]
    term = applications[-1]
    for application in reversed(applications[:-1]):
        term = f"⟨{application}, {term}⟩"
    return _question(target, body, term)


def _literal(value, sort):
    if sort == "Nat":
        return _term(str(value), {})
    if sort == "Bool":
        return "true" if value else "false"
    return "True" if value else "False"


def _refutation(law, order, assignment, scope, index, cases):
    """A ground separating valuation supplies every premise of the universal claim."""
    order = [v for v in order if v in law["variables"]]
    _, claim = _telescope(law, order)
    args = {v: _literal(assignment[v], law["variables"][v]) for v in order}
    body = _body(law, args)
    premises = _assumptions(body)
    goal = _conjunction([*premises, f"(¬ {body['conclusion']})"])
    deny = "nyAnswer"
    proof_args = []
    for _ in premises:
        proof_args.append(deny + ".1")
        deny += ".2"
    applied = " ".join(["alleged", *args.values(), *proof_args])
    negative = f"(¬ ({claim}))"
    # This second conjunct forces a separate kernel check of every motivating instance.
    positive = _conjunction([_conjunction([*_assumptions(r), r["conclusion"]]) for r in cases])
    term = f"⟨fun alleged => {deny} ({applied}), by decide⟩"
    question = _question(": " + goal, f"({negative} ∧ {positive})", term, finite=True)
    return dict(scope=scope, index=index, assignment=assignment, candidate_id=key(law),
                claim=claim, request=question)


def run(request: dict) -> dict:
    _check(type(request) is dict and set(request) == {"schema", "problem", "receiver"}, "request",
           "Supply exactly schema, problem and receiver.")
    _check(request["schema"] == SCHEMA, "schema", f"Use {SCHEMA}.")
    data = request["problem"]
    _check(type(data) is dict and data.get("op") == "synthesize", "problem",
           "Select a single aligned cohort in a synthesis request.")
    out = synthesis.run(data)
    chosen = next((i for i, r in enumerate(out["receivers"]) if r["id"] == request["receiver"]), None)
    _check(chosen is not None, "receiver", "Name one receiver from the synthesis request.")
    use = out["receivers"][chosen]
    _check(use["matches"] and not use["seen"], "receiver",
           "Choose a distinct matching observation with the same ordered hypotheses.")
    law, order = out["candidate"], out["binder_order"]
    cases = [_observation(law, order, data["receivers"][chosen], use, "receiver")]
    for i, (row, entry) in enumerate(zip(data["fragments"], out["recovery"], strict=True)):
        cases.append(_observation(law, order, row, entry, f"fragments[{i}]"))
    # Different DSL constructors can denote the same Lean proposition. Binder
    # labels, field names and the context / premise split do not distinguish uses.
    signatures = set()
    for i, case in enumerate(cases):
        statement = (*_assumptions(case), case["conclusion"])
        _check(statement not in signatures, "receiver" if not i else f"fragments[{i-1}]",
               "Choose distinct rendered Lean judgments for all source and receiving uses.")
        signatures.add(statement)
    critique = out["challenge"]
    _check(critique["status"] in ("counterexample", "bounded-survivor"), "problem.bound",
           "Supply a built-in interpretation and include a nonvacuous valuation in the cutoff.")
    target, claim = _telescope(law, order)
    proposals = []
    question = None
    if critique["counterexample"] is not None:
        proposals.append(_refutation(law, order, critique["counterexample"], "candidate", None, cases))
    else:
        _check(not any(r["matches"] and r["instance"]["status"] == "counterexample" for r in out["receivers"]),
               "problem.bound", "Increase the cutoff to cover the observed false instance.")
        question = _uses(target, cases)
    for weak in out["weakenings"]:
        values = weak["challenge"]["counterexample"]
        if values is not None:
            proposals.append(_refutation(weak["candidate"], order, values, weak["scope"], weak["index"], cases))
    return dict(schema=SCHEMA, source=out["request_id"], candidate_id=out["candidate_id"],
                typed_id=out["typed_id"], binder_order=order, claim=claim, receiver=cases[0], recovery=cases[1:],
                request=question, refutations=proposals, proof_status="open", grants_reuse=False)
