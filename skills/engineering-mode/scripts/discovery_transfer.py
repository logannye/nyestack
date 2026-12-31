"""Turn a selected, fully matched route into a *proposed* Lean application with exact ports."""

import copy
import re
from graphlib import TopologicalSorter, CycleError

import discovery_index as index
import discovery_search as search
from discovery_search import fields, require
from engine_io import key

SCHEMA = "nyestack.discovery.transfer/1"


def example():
    base = index.example()
    common = dict(module="Journey", source="""namespace Journey
inductive Place where | start | middle | finish
inductive Path : Place → Place → Prop where
  | left : Path .start .middle
  | right : Path .middle .finish
  | join {a b c : Place} : Path a b → Path b c → Path a c
end Journey
""")
    later = dict(module="Continuation", source="""import Journey
theorem continuePath : Journey.Path .middle .finish := Journey.Path.right
""")
    question = search.example()
    question.update(providers=[common], imports=["Journey"], opens=["Journey"], rules=[], requires=[],
                    target=": Path .start .finish",
                    receiver=dict(target=": ∃ p : Place, Path .start p ∧ p = .finish",
                                  term="⟨Place.finish, nyAnswer, rfl⟩",
                                  reject=": ∃ p : Place, Path .finish p ∧ p = .finish"))
    link = dict(question=question, symbols=dict(R="Journey.Path", a="Journey.Place.start",
                                               b="Journey.Place.middle", c="Journey.Place.finish"),
                decoder="Journey.Path.join", parameters=[])
    supplied = {"r@1": dict(name="Journey.Path.left", provider=common),
                "s@1": dict(name="continuePath", provider=later)}
    left, problem = base["records"]
    problem["checkpoint"] = key(link)
    left["checkpoint"] = key(supplied["r@1"])
    right = dict(left, id="s", claim=["R", "b", "c"], checkpoint=key(supplied["s@1"]))
    stalled = index.run(base)
    arrival = dict(schema=index.SCHEMA, snapshot=stalled["snapshot"], expected=stalled["head"], records=[right])
    ready = index.run(arrival)
    return dict(schema=SCHEMA, history=arrival, head=ready["head"], recipient="q@1",
                route=key(ready["backward"]["q"][0]), link=link, supplied=supplied)


def _identifier(value, where):
    require(type(value) is str and len(value) <= 180 and re.fullmatch(search.IDENT, value), where,
            "Restore the exact qualified Lean identifier.")
    return value


def _term(term, symbols):
    if type(term) is str:
        return symbols[term]
    return "(" + " ".join([symbols[term[0]], *(_term(t, symbols) for t in term[1:])]) + ")"


def run(request):
    fields(request, "schema history head recipient route link supplied", "transfer")
    require(request["schema"] == SCHEMA, "schema", "Use the current transfer schema.")
    memo = index.run(request["history"])
    require(request["head"] == memo["head"], "head", "Refresh the approved history before selecting a route.")
    snapshot = memo["snapshot"]
    current = {v["id"]: v for v in snapshot["records"]}
    ref = request["recipient"]
    require(type(ref) is str and ref.partition("@")[0] in memo["backward"], "recipient",
            "Select an exact versioned waiting question.")
    name = ref.partition("@")[0]
    match = [r for r in memo["backward"][name] if r["question"] == ref and key(r) == request["route"]]
    require(len(match) == 1 and match[0]["ready"], "route",
            "Resolve every joint premise on one active alternative and pin its current digest.")
    route = match[0]
    link = request["link"]
    fields(link, "question symbols decoder parameters", "link")
    require(current[name].get("checkpoint") == key(link), "checkpoint",
            "Restore the original target, interpretation and decoder or version the recipient.")
    names = link["symbols"]
    require(type(names) is dict and names.keys() == snapshot["signature"].keys(), "link.symbols",
            "Interpret the complete frozen signature.")
    for symbol, value in names.items():
        _identifier(value, f"link.symbols.{symbol}")
    q = copy.deepcopy(search.validate(link["question"]))
    require(not q["resume"], "resume", "Use the original target before supplying joint premises.")
    providers = {p["module"]: p for p in q["providers"]}
    supplied = request["supplied"]
    require(type(supplied) is dict and supplied.keys() == set(route["selected"]), "supplied",
            "Include exactly the selected proof sources.")
    params = search.rows(link["parameters"], 32, "parameters")
    require(all(type(p) is str and p in route["bindings"] for p in params), "parameters",
            "Select only known fully bound variables in decoder order.")
    arguments = [_term(route["bindings"][p], names) for p in params]
    procedure = _identifier(link["decoder"], "decoder")
    ports = []
    owners = q.setdefault("owners", {})
    for i, ref in enumerate(route["selected"]):
        proof = supplied[ref]
        record = current[ref.partition("@")[0]]
        require(record.get("checkpoint") == key(proof), f"supplied[{i}]",
                "Restore the provider source bound to the selected version.")
        fields(proof, "name provider", "proof")
        declaration = _identifier(proof["name"], "declaration")
        mod = proof["provider"]
        fields(mod, "module source", "provider")
        module = _identifier(mod["module"], "module")
        require(providers.setdefault(module, copy.deepcopy(mod)) == mod, module, "Resolve colliding provider versions.")
        if module not in q["imports"]:
            q["imports"].append(module)
        claim = _term(record["claim"], names)
        arguments.append(f"(show {claim} from {declaration})")
        ports.append(dict(slot=i, supplier=ref, evidence=route["proofs"][i], lean=claim, name=declaration))
        require(owners.setdefault(declaration, module) == module, declaration, "Use one reviewed owner.")
        if declaration not in q["requires"]:
            q["requires"].append(declaration)
    graph = {n: [m for m in search.imports(search.source(p["source"], n, 256 * 1024)) if m in providers]
             for n, p in providers.items()}
    try:
        q["providers"] = [providers[n] for n in TopologicalSorter(graph).static_order()]
    except CycleError as exc:
        raise ValueError("providers: cyclic proof imports. Break the cycle and rerun discovery.py transfer.") from exc
    if procedure not in q["requires"]:
        q["requires"].append(procedure)
    # A single elaboration shares the substitutions. The cold read checks actual dependencies.
    q["resume"] = ["exact " + " ".join([procedure, *arguments])]
    return dict(request=search.validate(q), original=key(link["question"]), head=memo["head"],
                recipient=request["recipient"], route=request["route"], ports=ports, bindings=route["bindings"],
                grants_reuse=False)


def plan(request):
    """Freeze the enclosing cut as well as the Lean work, even for byte-identical questions."""
    proposal = run(request)
    search_plan = search.plan(proposal["request"])
    return dict(approval=key([SCHEMA, key(request), key(proposal), search_plan["approval"]]),
                proposal=proposal, plan=search_plan, grants_reuse=False)


def apply(request, approved, env):
    """One decision at a frozen cut. Obtain fresh grants and check intervening withdrawals outside."""
    import discovery_lean

    target = plan(request)
    require(target["approval"] == approved, "transfer", "Review the original cut and every selected port.")
    proposal = target["proposal"]
    q = proposal["request"]
    outcome = discovery_lean.run(q, target["plan"]["approval"], env)
    require(plan(request)["approval"] == approved, "transfer", "Reopen the changed cut.")
    binding = None
    if outcome["receipt"] is not None:
        binding = {k: proposal[k] for k in ("head", "recipient", "original", "route", "ports", "bindings")}
        binding.update(request=key(q), approval=approved, receipt=key(outcome["receipt"]))
    return dict(binding=binding, observation=outcome, grants_reuse=False)
