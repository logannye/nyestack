"""Recognize ordered natural-number chains and specialize the pinned Lean decision.

Finite examples suggest the family. The unbounded law and every application
require external Lean replay. No supplied text is evaluated as source.
"""

from copy import deepcopy
import operator
from pathlib import Path
import re

import discovery_search as search
import discovery_synthesis as synthesis
from engine_io import key, sha

SCHEMA = "nyestack.discovery.procedure/1"
MODULE = "DiscoveryChain"
IMPLEMENTATION = "4a2a1781dd41aaf6eb7f1369d2498f549e0e1cbe439b75baa8557beec7ca5b79"
NS = "NyeStack.DiscoveryChain"
RELATIONS = {"le": ("≤", operator.le), "lt": ("<", operator.lt)}
NAT = re.compile(r"0|[1-9][0-9]{0,8}")


def example():
    problem = synthesis.example()
    problem["receivers"] = [dict(id="delay", domain="latency", context=[["lt", "1", "4"]],
                                 premises=[["le", "4", "5"], ["le", "5", "7"], ["le", "7", "9"]],
                                 conclusion=["le", "4", "9"])]
    return dict(schema=SCHEMA, problem=problem, receiver="delay")


def _check(ok, field, repair):
    if not ok:
        raise ValueError(f"{field}: NYE-PROCEDURE-01 unsupported chain. No Lean request. "
                         f"{repair} Retry discovery procedure.")


def _ordered(row, at):
    conclusion = row["conclusion"]
    _check(type(conclusion) is list and len(conclusion) == 3 and conclusion[0] in RELATIONS,
           at + ".conclusion", "Use a homogeneous Nat le or lt judgment.")
    relation, first, last = conclusion
    _check(len(row["premises"]) >= 2, at + ".premises", "Supply at least two connected steps.")
    vertices = [first]
    for i, edge in enumerate(row["premises"]):
        _check(type(edge) is list and len(edge) == 3 and edge[:2] == [relation, vertices[-1]],
               f"{at}.premises[{i}]", "Restore the same relation and ordered intermediate witness.")
        vertices.append(edge[2])
    _check(vertices[-1] == last, at + ".conclusion", "Restore the requested endpoint.")
    for i, value in enumerate(vertices):
        _check(type(value) is str and (NAT.fullmatch(value) or row.get("variables", {}).get(value) == "Nat"),
               f"{at}.vertices[{i}]", "Use typed Nat binders or canonical natural literals.")
    return relation, vertices


def _original(row, entry, relation, at):
    op, vertices = _ordered(row, at)
    _check(relation == op and row["id"] == entry["id"] and entry["instance"]["status"] == "witness",
           at, "Supply a ground instance with every context, premise and conclusion true.")
    context = []
    for i, clause in enumerate(row["context"]):
        _check(type(clause) is list and len(clause) == 3 and clause[0] in RELATIONS
               and all(type(t) is str and NAT.fullmatch(t) for t in clause[1:]),
               f"{at}.context[{i}]", "Keep each ground Nat order assumption explicit.")
        context.append(f"(({clause[1]} : Nat) {RELATIONS[clause[0]][0]} {clause[2]})")
    return [int(x) for x in vertices], context


def _relation(op):
    return f"(fun a b : Nat => a {RELATIONS[op][0]} b)"


def _question(op, receiver):
    path = Path(__file__).resolve().parents[1] / "references" / (MODULE + ".lean")
    raw = path.read_bytes()
    _check(sha(raw) == IMPLEMENTATION, "implementation", "Restore the reviewed DiscoveryChain source.")
    relation = _relation(op)
    call = f"{NS}.checkExact {relation} x expected actual y"
    premises = f"{NS}.Premises {relation} x actual y"
    target = (f"(x : Nat) (expected actual : List Nat) (y : Nat) : "
              f"({call} = true ↔ actual = expected ∧ {premises}) ∧ "
              f"({call} = true → x {RELATIONS[op][0]} y)")
    equivalence = f"{NS}.exact_iff {relation} x expected actual y"
    action = (f"exact ⟨{equivalence}, fun h => {NS}.sound {relation} Nat.{op}_trans (middle := actual) "
              f"(({NS}.correct {relation} x actual y).mpr (({equivalence}).mp h).2)⟩")
    owners = {NS + "." + name: MODULE for name in ("exact_iff", "correct", "sound")}
    q = search.example()
    q.update(target=target, imports=[MODULE], providers=[dict(module=MODULE, source=raw.decode())],
             receiver=deepcopy(receiver), rules=[], resume=[action], owners=owners,
             requires=[*owners, f"Nat.{op}_trans"])
    return search.validate(q)


def _row(name, op, vertices, actual, context=(), source=None):
    """Evaluate the exact finite condition separately from the emitted Lean call."""
    x, expected, y = vertices[0], vertices[1:-1], vertices[-1]
    path = [x, *actual, y]
    symbol, test = RELATIONS[op]
    output = actual == expected and all(test(a, b) for a, b in zip(path, path[1:]))
    args = f"{x} {expected} {actual} {y}"
    call = f"{NS}.checkExact {_relation(op)} {args}"
    if output:
        goal = f"{call} = true ∧ ({x} : Nat) {symbol} {y}"
        proof = f"⟨rfl, (nyAnswer {args}).2 rfl⟩"
        # Keep the conclusion fixed but demand a missing or additional witness.
        broken = actual[1:] if actual else [x]
        wrong = f"{NS}.checkExact {_relation(op)} {x} {expected} {broken} {y}"
        reject = f"{wrong} = true ∧ ({x} : Nat) {symbol} {y}"
    else:
        shape = f"({actual} : List Nat) = {expected} ∧ {NS}.Premises {_relation(op)} {x} {actual} {y}"
        goal = f"{call} = false ∧ ¬({shape})"
        proof = f"⟨rfl, fun h => Bool.false_ne_true ((nyAnswer {args}).1.mpr h)⟩"
        reject = f"{call} = true ∧ ¬({shape})"
    for assumption in reversed(context):
        goal = assumption + " ∧ (" + goal + ")"
        proof = "⟨by decide, " + proof + "⟩"
        reject = assumption + " ∧ (" + reject + ")"
    receiver = dict(target=": " + goal, term=f"({proof} : {goal})", reject=": " + reject)
    return dict(id=name, x=x, expected=expected, actual=list(actual), y=y, call=call, output=output,
                context=list(context), source=source, receiver=receiver)


def run(request):
    _check(type(request) is dict and request.keys() == {"schema", "problem", "receiver"}
           and request["schema"] == SCHEMA, "request", "Supply the current schema, problem and receiver ID.")
    problem = request["problem"]
    _check(type(problem) is dict and problem.get("op") == "synthesize", "problem.op",
           "Recompute one cohort from its original observations.")
    result = synthesis.run(problem)
    op, pattern = _ordered(result["candidate"], "candidate")
    _check(len(set(pattern)) >= 3, "candidate", "Separate two endpoints and an intermediate role.")
    table = []
    for i, (source, recovery) in enumerate(zip(problem["fragments"], result["recovery"], strict=True)):
        at = f"fragments[{i}]"
        vertices, context = _original(source, recovery, op, at)
        restored = [recovery["substitution"].get(t, t) for t in pattern]
        _check(recovery["recovered"] and restored == list(map(str, vertices)), at,
               "Recover all ordered arguments with a single simultaneous substitution.")
        table.append(_row(f"source-{i}", op, vertices, vertices[1:-1], context, key(source)))
    chosen = [(row, entry) for row, entry in zip(problem["receivers"], result["receivers"], strict=True)
              if row["id"] == request["receiver"]]
    _check(len(chosen) == 1, "receiver", "Name one distinct receiving observation.")
    recipient, entry = chosen[0]
    vertices, context = _original(recipient, entry, op, "receiver")
    _check(len(vertices) != len(pattern) and recipient["domain"] not in {x["domain"] for x in problem["fragments"]},
           "receiver", "Use a separate recipient and a different number of ordered steps.")
    actual = vertices[1:-1]
    use = _row("receiver", op, vertices, actual, context, key(recipient))
    table.extend([use, _row("omitted", op, vertices, actual[1:], context),
                  _row("changed", op, vertices, [actual[0]+1, *actual[1:]], context),
                  _row("wrong-direction", op, [0, 2, 1], [2]),
                  _row("boundary", op, [0, 0], []), _row("direct", op, [1, 2], [])])
    q = _question(op, use["receiver"])
    for row in table:
        search.validate(dict(q, receiver=row["receiver"]))
    return dict(schema=SCHEMA, request=q, request_id=key(q), source=key(request),
                candidate_id=result["typed_id"], synthesis=key(result), implementation=IMPLEMENTATION,
                relation=op, table=table, proof_status="open", grants_reuse=False,
                scope="Ordered Nat judgments only. Ground recovery and finite predictions await cold replay. "
                      "A different-length use specializes the library law beyond the observed template.")
