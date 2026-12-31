"""Plan disclosed diagnostic variants and reconcile independent observations.

Only dispatch one reviewed arm's request. The full plan contains reference
information. Digests bind observations supplied by the controller. They do
not authenticate their origin or establish that the executable ran.
"""

from copy import deepcopy
import re

import discovery_search as search
from engine_io import key, sha

SCHEMA = "nyestack.discovery.controls/1"


def example():
    q = search.example()
    binders = "(x y z : Nat) (h : x ≤ y) (k : y ≤ z) : "
    goal = "∃ t : Nat, x ≤ t ∧ t ≤ z"
    q.update(target=binders + goal, rules=["Nat.le_trans", "Nat.add_le_add"], requires=[])
    q["receiver"].update(target=binders + "(" + goal + ") ∧ x ≤ y",
                         reject=binders + "(∃ t : Nat, z ≤ t ∧ t ≤ x) ∧ x ≤ y")
    case = dict(id="interval", search=q, reference=["Nat.le_trans"],
                distractors=["Nat.lt_trans", "Nat.succ_lt_succ"],
                instantiate=["have bound : x ≤ z := Nat.le_trans h k"],
                witness=["refine ⟨z, ?_, Nat.le_refl _⟩"], residual=["exact bound"])
    return dict(schema=SCHEMA, op="plan", cases=[case])


def _check(ok, where, repair):
    if not ok:
        raise ValueError(f"{where}: NYE-CONTROL-01 comparison held. {repair} Retry discovery.py controls.")


def _fields(data, names, where):
    _check(type(data) is dict and set(data) == set(names.split()), where, f"Supply exactly {names}.")


def _variants(case, at):
    q = search.validate(case["search"])
    _check(q["rules"] and not any(q.get(k) for k in ("requires", "owners", "witnesses", "sketches", "resume")),
           at + ".search", "Use ordinary retrieved names without a reference dependency, answer or partial script.")
    reference = search.rows(case["reference"], 32, at + ".reference")
    distractors = search.rows(case["distractors"], 32, at + ".distractors")
    _check(reference, at + ".reference", "Disclose the reference premises for the name-only control.")
    yield "direct", [], []
    yield "typed", q["rules"], []
    if distractors:
        _check(len(distractors) == len(q["rules"]) and
               all(name not in q["rules"] + reference for name in distractors), at + ".distractors",
               "Match the ordinary list width with names absent from both lists.")
        yield "distractor", distractors, []
    yield "reference", reference, []
    steps = []
    for label in ("instantiate", "witness", "residual"):
        part = search.rows(case[label], 32, at + "." + label)
        _check(part, at + "." + label, "Supply a disclosed, nonempty sequence of reference tactics.")
        steps = steps + part
        yield label, reference, steps


def _plan(cases):
    _check(type(cases) is list and 1 <= len(cases) <= 64, "cases", "List 1 to 64 disclosed cases.")
    arms, seen = [], set()
    for i, case in enumerate(cases):
        at = f"cases[{i}]"
        _fields(case, "id search reference distractors instantiate witness residual", at)
        name = case["id"]
        _check(type(name) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name) and name not in seen,
               at + ".id", "Use a distinct short case ID.")
        seen.add(name)
        for label, rules, steps in _variants(case, at):
            request = deepcopy(dict(case["search"], rules=rules, resume=steps))
            plan = search.plan(request)
            arms.append(dict(case=name, arm=label, request=request, approval=plan["approval"],
                             reference_only=label in ("reference", "instantiate", "witness", "residual")))
    return arms


def _sha(value):
    return type(value) is str and bool(re.fullmatch("[0-9a-f]{64}", value))


def _pins(pins, profile, at):
    import formal
    lock = search.lean_environment
    _fields(pins, "release observer optional", at)
    r = pins["release"]
    _fields(r, "lock platform commit toolchain tools runtime members", at + ".release")
    spec = lock.POLICY["platforms"].get(r["platform"]) if type(r["platform"]) is str else None
    _check(spec and r["lock"] == lock.LOCK_SHA256 and r["commit"] == lock.COMMIT
           and r["toolchain"] == lock.POLICY["toolchain"] and type(r["members"]) is int
           and all(r[k] == spec[k] for k in ("runtime", "tools", "members"))
           and pins["observer"] == formal.disk_registry()[0]["observer"], at,
           "Match the observer, compiler, kernel checker and complete locked runtime.")
    extra = pins["optional"]
    if profile == "bundled":
        _check(extra is None, at, "Use the bundled release alone.")
        return
    _fields(extra, "lock packages licenses members objects", at + ".optional")
    math = lock.POLICY["optional"]["mathlib"]
    packages = dict(math["packages"], Mathlib=dict(rev=math["commit"], url=math["repo"]))
    _check(extra["lock"] == lock.LOCK_SHA256 and extra["packages"] == packages
           and type(extra["members"]) is int and extra["members"] > 0 and _sha(extra["objects"])
           and type(extra["licenses"]) is dict and extra["licenses"].keys() == packages.keys()
           and all(_sha(x) for x in extra["licenses"].values()), at,
           "Recover the exact approved optional package and object inventory.")


def _refs(items):
    return type(items) is list and all(type(v) is str and v for v in items) and items == sorted(items)


def _modules(q, modules, expected, dependencies, at):
    import formal
    import proof_optional

    _check(type(modules) is dict and modules.keys() == expected.keys(), at,
           "Restore the full set of provider, proof and receiving modules.")
    graph = {}
    for name, text in expected.items():
        item = modules[name]
        site = at + "." + name
        _fields(item, "source imports exports kernel edges values observation", site)
        _check(item["source"] == sha(text.encode()) and item["kernel"] == name and _sha(item["observation"])
               and item["imports"] == search.imports(text), site,
               "Bind the exact source, direct imports, independent kernel and observer records.")
        exports, edges, values = (item[k] for k in ("exports", "edges", "values"))
        _check(all(type(t) is dict and t for t in (exports, edges, values))
               and exports.keys() <= edges.keys() == values.keys() and not graph.keys() & edges.keys(),
               site, "Resolve missing declarations and ownership conflicts.")
        for decl in edges:
            _check(_refs(edges[decl]) and _refs(values[decl]) and set(values[decl]) <= set(edges[decl]),
                   site + "." + decl, "Restore the actual value references within the dependency set.")
        graph.update(values)
        for decl, row in exports.items():
            _fields(row, "kind shape axioms", site + "." + decl)
            _check(type(row["kind"]) is str and row["kind"] and row["kind"] != "axiom" and _sha(row["shape"])
                   and _refs(row["axioms"]) and set(row["axioms"]) <= formal.CORE,
                   site + "." + decl, "Restore the declaration shape and permitted axiom closure.")
    for mod, root in (("NyProof", "nyAnswer"), ("NyUse", "nyReceived")):
        _check(modules[mod]["exports"].get(root, {}).get("kind") == "theorem", at + "." + mod,
               "Recover the named exported theorem.")
    uses = proof_optional.dependencies(graph, "nyAnswer") - {"nyAnswer"}
    _check(dependencies == sorted(uses) and set(q["requires"]) <= uses
           and "nyAnswer" in proof_optional.dependencies(graph, "nyReceived")
           and "nyAnswer" not in q["receiver"]["target"]
           and all(k in modules[v]["exports"] for k, v in q.get("owners", {}).items()), at,
           "Reconcile the actual proof edges, supplier roles and receiving use.")


def _receipt(arm, row, at):
    receipt, trace = row["receipt"], row["trace"]
    _check(key(receipt) == row["receipt_digest"], at + ".receipt_digest",
           "Restore the independently pinned receipt digest, including null for an unresolved arm.")
    if trace["proof"] is None:
        _check(receipt is None and row["source"] is None, at, "Keep unresolved source and receipt null.")
        return None
    from discovery_lean import sources, mismatch

    _fields(receipt, "schema request approval pins proof modules dependencies refusal grants_reuse", at + ".receipt")
    _check(receipt["schema"] == "nyestack.discovery.receipt/1" and receipt["grants_reuse"] is False
           and receipt["request"] == row["request"] and receipt["approval"] == arm["approval"]
           and receipt["proof"] == trace["proof"], at + ".receipt",
           "Bind the same reviewed request, complete branch and cold observation.")
    q, pins = arm["request"], receipt["pins"]
    _pins(pins, q["profile"], at + ".pins")
    proof, use, term = sources(q, trace["proof"])
    expected = {p["module"]: p["source"] for p in q["providers"]}
    expected.update(NyProof=proof, NyUse=use)
    modules = receipt["modules"]
    _modules(q, modules, expected, receipt["dependencies"], at + ".modules")
    refusal = receipt["refusal"]
    _fields(refusal, "source kind diagnostic", at + ".refusal")
    header = use.partition("theorem nyReceived ")[0]
    negative = header + "theorem nyDenied " + q["receiver"]["reject"] + " :=\n  " + term + "\n"
    _check(row["source"] == modules["NyProof"]["source"] and mismatch(refusal["diagnostic"])
           and refusal.get("kind") == "type_mismatch" and refusal.get("source") == sha(negative.encode()), at,
           "Restore the proof source digest and nearby receiving rejection.")
    return key(pins)


def _compare(arms, observations):
    _check(type(observations) is list and len(observations) == len(arms), "observations",
           "Provide exactly one ordered observation per arm, including every failure.")
    initial, profiles, outcomes, reports = {}, {}, {}, []
    for i, (arm, row) in enumerate(zip(arms, observations)):
        at = f"observations[{i}]"
        _fields(row, "case arm request trace receipt source trace_digest receipt_digest", at)
        q, trace = arm["request"], row["trace"]
        _check((row["case"], row["arm"]) == (arm["case"], arm["arm"]) and row["request"] == key(q)
               and row["trace_digest"] == key(trace), at, "Restore the ordered case, arm, request and trace pins.")
        summary = search.inspect(trace, q)
        start = key(trace["initial"])
        _check(initial.setdefault(row["case"], start) == start, at, "Keep the same initial goals within each case.")
        pins = _receipt(arm, row, at)
        if pins:
            _check(profiles.setdefault(q["profile"], pins) == pins, at, "Use identical pins for each profile.")
        status = trace["status"]
        stopped = any(e.get("terminal") for e in trace["events"])
        outcomes.setdefault(row["arm"], []).append("interrupted" if stopped else status)
        reports.append(dict(case=row["case"], arm=row["arm"], reference_only=arm["reference_only"],
                            status=status, source=row["source"], request=row["request"],
                            receipt_digest=row["receipt_digest"], trace_digest=row["trace_digest"],
                            first_blocked=summary["first_blocked"], attempts=summary["attempts"],
                            total_cost=summary["total_cost"]))
    flags = {}
    for label, results in outcomes.items():
        if len(results) != len(initial) or "interrupted" in results:
            flags[label] = "incomplete"
        elif all(s == "candidate" for s in results):
            flags[label] = "ceiling"
        elif "candidate" not in results:
            flags[label] = "floor"
        else:
            flags[label] = "mixed"
    return dict(reports=reports, flags=flags, profiles=profiles, evidence=key(observations))


def run(request):
    _check(type(request) is dict and request.get("schema") == SCHEMA and request.get("op") in ("plan", "compare"),
           "schema", f"Select plan or compare with {SCHEMA}.")
    compare = request["op"] == "compare"
    _fields(request, "schema op cases" + (" expected observations" if compare else ""), "controls")
    arms = _plan(request["cases"])
    head = key([SCHEMA, arms])
    # An exact repeated target is diagnostic data, even if it has a fresh case label.
    first, repeated = {}, {}
    for case in request["cases"]:
        signature = key([case["search"][k] for k in ("profile", "imports", "opens", "providers", "target")])
        original = first.setdefault(signature, case["id"])
        if original != case["id"]:
            repeated[case["id"]] = original
    if compare:
        _check(request["expected"] == head, "expected", "Restore the reviewed plan and search implementation.")
        result = _compare(arms, request["observations"])
    else:
        result = dict(arms=arms)
    return dict(schema=SCHEMA, head=head, repeated=repeated, **result, grants_reuse=False, sealed_trial=False,
                scope="Disclosed calibration only. No proof verdict or discovery claim.")
