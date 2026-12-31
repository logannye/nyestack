"""Project a stalled search into the typed index. Stored text never executes here.

The owner reviews the projection, transcript, provider policy and environment,
retains the memory digest and publishes an authorized revision per recipient.
A wake is a proposal. Recheck that revision around separate cold verification
and admission. Local context indices describe the projection, not proof use.
"""

from copy import deepcopy
from pathlib import Path

import discovery_index as index
import discovery_search as search
import discovery_transfer as transfer
from discovery_search import fields, require
from engine_io import key, pin, sha

SCHEMA = "nyestack.discovery.memory/1"


def _solver(question):
    readers = [sha(Path(module.__file__).read_bytes()) for module in (index, transfer)]
    return key([search.plan(question), readers, sha(Path(__file__).read_bytes())])


def _restore(memory):
    fields(memory, "schema question trace at projection snapshot recipient solver", "memory")
    question, trace, at = memory["question"], memory["trace"], memory["at"]
    require(memory["schema"] == SCHEMA and memory["solver"] == _solver(question),
            "memory.solver", "Reopen the original search and projection after version drift.")
    saved = search.resume(question, trace, at)
    require(trace["status"] in ("budget", "depth", "exhausted") and at >= len(question["resume"]),
            "memory.trace", "Select a stalled branch after every mandatory step, excluding closed searches.")
    projection = memory["projection"]
    fields(projection, "problem structure family role consumed lost environment interpretation task", "projection")
    for name in ("problem", "structure", "family", "environment"):
        pin(projection[name], "projection." + name)
    require(projection["role"] in ("proof", "refutation", "witness", "adapter"), "projection.role",
            "Specify proof, refutation, witness or adapter.")
    contexts = {(i, j) for i, g in enumerate(saved["residual"]) for j in range(len(g["context"]))}
    for name in ("consumed", "lost"):
        for pair in search.rows(projection[name], 65536, name):
            require(type(pair) is list and len(pair) == 2 and all(type(k) is int for k in pair)
                    and tuple(pair) in contexts, name, "Classify each [goal, binder] position exactly once.")
            contexts.remove(tuple(pair))
    require(not contexts, "projection", "Partition all local positions into consumed and lost.")

    snapshot, ref = memory["snapshot"], memory["recipient"]
    fields(snapshot, "schema signature records", "snapshot")
    index._reference(ref, "recipient")
    name, version = ref.split("@")
    task, interpretation = projection["task"], projection["interpretation"]
    fields(task, "pins cost recipient routes", "task")
    fields(interpretation, "symbols decoder parameters", "interpretation")
    # Only transfer's decoder sees an empty prefix. The complete prefix is restored before planning.
    link = dict(interpretation, question=dict(question, resume=[]))
    demand = dict(task, id=name, version=int(version), state="active", checkpoint=key(link))
    prior = index.run(dict(schema=index.SCHEMA, snapshot=snapshot, expected=key(snapshot), records=[demand]))
    require(prior["status"][name] == "pending", "snapshot", "Register the demand before a complete solution.")
    symbols = link["symbols"]
    require(type(symbols) is dict and symbols.keys() == snapshot["signature"].keys(),
            "interpretation.symbols", "Interpret every symbol in this signature.")
    for symbol, value in symbols.items():
        transfer._identifier(value, "symbols." + symbol)
    transfer._identifier(link["decoder"], "decoder")
    for var in search.rows(link["parameters"], 32, "parameters"):
        require(type(var) is str and all(var in r["variables"] for r in task["routes"]),
                "parameters", "Bind each decoder parameter on all routes.")
    return saved, demand, link, prior


def record(question, trace, at, projection, snapshot, recipient):
    """Capture an open state. Store key(result) independently of this private record."""
    memory = deepcopy(dict(schema=SCHEMA, question=question, trace=trace, at=at, projection=projection,
                           snapshot=snapshot, recipient=recipient, solver=_solver(question)))
    _restore(memory)
    return memory


def _derive(payload):
    selected = type(payload) is dict and "route" in payload
    fields(payload, "schema memory expected records supplied" + (" route" if selected else ""), "memory request")
    memory, supplied = payload["memory"], payload["supplied"]
    require(payload["schema"] == SCHEMA and payload["expected"] == key(memory),
            "expected", "Restore the retained digest of the complete memory record.")
    saved, demand, link, prior = _restore(memory)
    history = dict(schema=index.SCHEMA, snapshot=prior["snapshot"], expected=prior["head"], records=payload["records"])
    current = index.run(history)
    ref, name = memory["recipient"], demand["id"]
    answers = current["backward"][name]
    if any(row["id"] == name for row in payload["records"]):
        answers = []
    status = current["status"][name] if answers else "stale"
    projection = dict(memory["projection"], task=demand, language=key(memory["snapshot"]["signature"]),
                      request=key(memory["question"]), transcript=saved["prior"], prior_cost=saved["prior_cost"],
                      at=memory["at"], goals=saved["residual"], prefix=saved["request"]["resume"])
    result = dict(schema=SCHEMA, status=status, recipient=ref, head=current["head"], projection=projection,
                  routes=answers, revision=None, approved=False, grants_reuse=False)
    require(type(supplied) is dict, "supplied", "Supply the selected proof sources or an empty object.")
    if not supplied:
        require(not selected, "route", "Include the suppliers for this route or omit it to inspect.")
        return result, None
    matches = [r for r in answers if r["ready"] and set(r["selected"]) == supplied.keys()
               and (not selected or key(r) == payload["route"])]
    require(len(matches) == 1, "supplied", "Supply one ready route's sources. Pin route=key(row) to break ties.")
    route = matches[0]
    target = transfer.plan(dict(schema=transfer.SCHEMA, history=history, head=current["head"],
                                recipient=ref, route=key(route), link=link, supplied=supplied))
    proposal = target["proposal"]
    q = proposal["request"]
    resumed = dict(q, resume=projection["prefix"] + q["resume"])
    plan = search.plan(resumed)
    require(len(resumed["resume"]) <= resumed["budget"]["attempts"], "budget.attempts",
            "Reopen the search with enough steps for the entire prefix and decoder.")
    result.update(route=key(route), ports=proposal["ports"], transfer=target["approval"],
                  revision=key([SCHEMA, key(payload), target["approval"], plan["approval"]]))
    return result, dict(request=resumed, plan=plan)


def run(request: dict) -> dict:
    """Dry inspection only, including when the history supplies a complete route."""
    return _derive(deepcopy(request))[0]


def wake(request, lookup):
    """lookup(recipient) returns the owner's authorized current digest or None."""
    frozen = deepcopy(request)
    result, candidate = _derive(frozen)
    require(candidate is not None and callable(lookup), "wake",
            "Supply a complete candidate and an independent current revision lookup.")
    revision = lookup(result["recipient"])
    memory = frozen["memory"]
    require(type(revision) is str and revision == result["revision"] and key(frozen) == key(request)
            and memory["solver"] == _solver(memory["question"]),
            "revision", "Reopen a changed, missing or revoked grant before proposing this route.")
    return dict(result, **candidate)


def example():
    """Synthetic trace for dry inspection. The owner supplies real observations separately."""
    case = transfer.example()
    snapshot = case["history"]["snapshot"]
    task = snapshot["records"].pop()
    link = case["link"]
    q = link.pop("question")
    q.update(target=": True → Path .start .finish", sketches=[{"if": "", "action": "intro h"}])
    q["receiver"]["term"] = "⟨Place.finish, nyAnswer trivial, rfl⟩"
    q["budget"]["attempts"] = 2
    h = dict(binder="h", type="True", mode="explicit", prop=True, value=None)
    initial = [dict(target=q["target"][2:], head=None, shape="forall", context=[])]
    goal = dict(target="Path .start .finish", head="Journey.Path", shape="application", context=[h])
    replies = iter([dict(cost=3, error="assumption failed"), dict(cost=4, id=1, goals=[goal])])
    trace = search.search(q, initial, lambda _: next(replies))
    projection = dict(problem=key("p"), structure=key("s"), family=key("f"), role="proof",
                      consumed=[], lost=[[0, 0]], environment=key("fixture"), interpretation=link,
                      task={k: task[k] for k in ("pins", "cost", "recipient", "routes")})
    memory = record(q, trace, 1, projection, snapshot, case["recipient"])
    return dict(schema=SCHEMA, memory=memory, expected=key(memory), records=case["history"]["records"],
                supplied=case["supplied"])
