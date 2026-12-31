"""Bounded, advisory proof search. Every transition comes from the live tactic state."""

from collections import deque
from pathlib import Path
import re

from engine_io import key, sha, encode, MIB
import lean_environment

SCHEMA = "nyestack.discovery.search/1"
TRACE = "nyestack.discovery.trace/1"
LIMITS = {"attempts": 512, "depth": 48, "per_step": 200000, "total": 4000000, "seconds": 600}
IDENT = r"[A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)*"
RESERVED = {"Lean", "Std", "Lake", "Init", "Mathlib", "Observe", "NyProbe", "NyProof", "NyUse", "NyReject"}


def example():
    return {
        "schema": SCHEMA, "profile": "bundled", "imports": [], "opens": [],
        "providers": [], "rules": ["Nat.le_trans"], "requires": ["Nat.le_trans"],
        "target": "(x y z : Nat) (h : x ≤ y) (k : y ≤ z) : x ≤ z",
        "receiver": {"target": "(x y z : Nat) (h : x ≤ y) (k : y ≤ z) : x ≤ z ∧ x ≤ y",
                     "term": "⟨nyAnswer x y z h k, h⟩",
                     "reject": "(x y z : Nat) (h : x ≤ y) (k : y ≤ z) : z ≤ x ∧ x ≤ y"},
        "sketches": [], "witnesses": [], "resume": [],
        "budget": dict(attempts=40, depth=8, per_step=30000, total=240000, seconds=90),
    }


def require(ok, where, repair):
    if not ok:
        raise ValueError(f"{where}: NYE-SEARCH-01 route held. {repair} Rerun discovery.py plan and review.")


def fields(row, names, path):
    require(type(row) is dict and set(row) == set(names.split()), path, f"Supply exactly {names}.")


def rows(array, limit, path):
    require(type(array) is list and len(array) <= limit, path, f"Supply at most {limit} ordered entries.")
    return array


def source(text, path, limit=8192):
    require(type(text) is str and text.strip() and len(text) <= limit and
            all(ch.isprintable() or ch == "\n" for ch in text), path, "Use bounded printable Lean source.")
    require(not re.search(r"\b(?:sorry|admit|axiom|native_decide|unsafe|run_tac|run_cmd|elab_rules)\b|#eval", text),
            path, "Remove placeholders, evaluator escapes and unsupported axioms.")
    return text


def fragment(text, path):
    """Keep commands out of generated declaration fragments. This is not a sandbox."""
    source(text, path)
    require(not re.search(r"--|/-|-/|#|\b(?:where|theorem|lemma|def|abbrev|example|import|namespace|"
                          r"section|end|set_option|instance|inductive|class|structure|syntax|elab|macro)\b", text),
            path, "Remove comments and commands. Move declarations into reviewed providers.")


def signature(text, path):
    fragment(text, path)
    require(":" in text and ":=" not in text, path,
            "Supply only the telescope and result. Move assignments to a reviewed provider.")


def validate(q):
    fields(q, "schema profile imports opens providers rules requires target receiver sketches witnesses resume budget"
           + (" owners" if type(q) is dict and "owners" in q else ""),
           "request")
    require(q["schema"] == SCHEMA and q["profile"] in ("bundled", "mathlib"), "schema",
            "Use the current search schema and select bundled or mathlib.")
    fields(q["budget"], " ".join(LIMITS), "budget")
    for k, cap in LIMITS.items():
        n = q["budget"][k]
        require(type(n) is int and 1 <= n <= cap, f"budget.{k}", f"Select an integer in [1,{cap}].")
    signature(q["target"], "target")
    r = q["receiver"]
    fields(r, "target term reject", "receiver")
    for k in ("target", "reject"):
        signature(r[k], f"receiver.{k}")
    fragment(r["term"], "receiver.term")
    require(r["target"] != r["reject"] and re.search(r"\bnyAnswer\b", r["term"]),
            "receiver", "Consume nyAnswer and change the type for the rejection control.")
    for k in ("imports", "opens", "rules", "requires"):
        for i, name in enumerate(rows(q[k], 32, k)):
            require(type(name) is str and len(name) <= 180 and re.fullmatch(IDENT, name)
                    and name not in q[k][:i], f"{k}[{i}]", "Use distinct qualified Lean names.")
    available = {"Lean", "Std", "Init", "Lake"} | ({"Mathlib"} if q["profile"] == "mathlib" else set())
    for i, item in enumerate(rows(q["providers"], 32, "providers")):
        path = f"providers[{i}]"
        fields(item, "module source", path)
        name = item["module"]
        require(type(name) is str and re.fullmatch("[A-Z][A-Za-z0-9_]{0,63}", name)
                and name not in available | RESERVED, path, "Use a new flat module name.")
        text = source(item["source"], path, 256 * 1024)
        header = imports(text)
        require(all(m.split(".")[0] in available for m in header), path, "List providers in dependency order.")
        available.add(name)
    require(all(m.split(".")[0] in available for m in q["imports"]), "imports",
            "Register every non-bundled import and review the optional environment explicitly.")
    owners = q.get("owners", {})
    require(type(owners) is dict and set(owners) <= set(q["requires"]) and
            all(type(m) is str and m in {p["module"] for p in q["providers"]} for m in owners.values()),
            "owners", "Bind each supplied declaration to its exact reviewed provider.")
    require(not set(q["requires"]).intersection({"nyAnswer", "nyReceived"}), "requires",
            "Do not count the root itself or the receiving theorem as a dependency.")
    for k in ("witnesses", "resume"):
        count, length = (LIMITS["depth"], 8192) if k == "resume" else (32, 2048)
        for i, text in enumerate(rows(q[k], count, k)):
            source(text, f"{k}[{i}]", length)
    for i, row in enumerate(rows(q["sketches"], 64, "sketches")):
        path = f"sketches[{i}]"
        fields(row, "if action", path)
        require(type(row["if"]) is str and len(row["if"]) <= 200, path, "Specify the goal fragment to match.")
        source(row["action"], path, 2048)
    require(len(q["resume"]) <= q["budget"]["depth"], "resume", "Allow depth for every required step.")
    require(len(encode(q)) <= 2 * MIB, "request", "Split a request larger than two MiB.")
    return q


def imports(text):
    return [m for m in re.findall(r"(?m)^(?:public )?import ([.\w]+)\s*$", text) if m != "Init"]


def plan(q):
    validate(q)
    here = Path(__file__).resolve().parent
    solver = {name: sha((here / name).read_bytes()) for name in
              ("discovery_search.py", "discovery_lean.py", "discovery_probe.py", "engine_io.py",
               "formal.py", "lean_environment.py", "proof_optional.py", "intake_replay.py")}
    # A reviewed search covers the actual observer, even if someone moves its registry pin.
    solver["observer"] = sha((here.parents[2] / "skills/verify-contracts/references/lean/Observer.lean").read_bytes())
    for file in ("formal-targets.json", "lean-environment.json", "advanced-clients.json"):
        solver[file] = sha((here.parent / "references" / file).read_bytes())
    spec = dict(request=key(q), policy=lean_environment.LOCK_SHA256, solver=key(solver))
    return dict(schema="nyestack.discovery.plan/1", **spec, approval=key(spec),
                providers={p["module"]: sha(p["source"].encode()) for p in q["providers"]},
                executable=True, grants_reuse=False)


def refusal(error):
    text = error.lower()
    for kind, markers in (("resource", ("heartbeat", "timeout", "recursion depth")),
                          ("syntax", ("invalid syntax", "expected token")),
                          ("name", ("unknown identifier", "unknown constant")),
                          ("instance", ("synthesize", "type class")),
                          ("unification", ("mismatch", "unify", "failed to apply")),
                          ("residual", ("unsolved", "failed to close", "no progress"))):
        if any(m in text for m in markers):
            return kind
    return "rejected"


def _order(first, names):
    target = first["target"]
    if first["head"] == "Eq":
        yield "order", "apply le_antisymm"
    if first["head"] == "LE.le":
        if "⊔" in target:
            yield "order", "apply sup_le"
        if "lfp" in target or "least" in target:
            yield "order", "apply OrderHom.lfp_le"
        if " * " in target:
            for name in names:
                if name.startswith("nyFact") and re.fullmatch(IDENT, name):
                    yield "monotonicity", f"refine le_trans {name} ?_"
            yield "monotonicity", "gcongr"
            yield "monotonicity", "apply add_le_add_left"
            yield "monotonicity", "apply mul_le_mul_of_nonneg_left"
    if first["head"] == "Not":
        yield "direct", "intro nyContra"


def actions(q, state):
    """Keep direct attempts first and spend a separate bounded step on typed forward joins."""
    first = state["goals"][0]
    target, head = first["target"], first["head"]
    names = [d["binder"] for d in first["context"] if d["prop"]]
    if len(state["steps"]) < len(q["resume"]):
        yield "resume", q["resume"][len(state["steps"])]
        return
    yield "direct", "assumption"
    if head in ("Eq", "Iff", "HEq"):
        yield "direct", "rfl"
    for sketch in q["sketches"]:
        if sketch["if"] in target and sketch["action"] not in state["steps"]:
            yield "sketch", sketch["action"]
    # Run a closing-only direct alternative before any improving branch can
    # monopolize the agenda. A mandated dependency still has to be used.
    if not state["steps"] and not q["requires"]:
        yield "direct", "solve | grind | simp_all | simp_all <;> grind"
    if target.startswith("∀ ") or (head is None and "→" in target):
        yield "direct", "intros"
    if head == "Exists":
        for witness in q["witnesses"]:
            yield "witness", f"refine ⟨{witness}, ?_⟩"
        # Elaborate the evidence and constructor together. A dependent second component
        # must inhabit the fiber over exactly the first component inferred by Lean.
        for name in [n for n in reversed(names) if re.fullmatch(IDENT, n)][:4]:
            for shape in ("_", "⟨_, _⟩", "⟨_, _, _⟩"):
                yield "infer-witness", f"exact ⟨{shape}, {name}⟩"
    if head in ("And", "Iff"):
        yield "split", "constructor"
    if head in ("Eq", "LE.le", "LT.lt"):
        for name in names:
            if name.startswith("nyFact") and re.fullmatch(IDENT, name):
                yield "local", f"apply {name}"
    if q["rules"] and names:
        yield "unify", ""
    if head == "Eq":
        yield "extensionality", "apply Prod.ext"
    if q["profile"] == "mathlib":
        yield from _order(first, names)
    if head in ("LE.le", "LT.lt", "GE.ge", "GT.gt", "Eq", "Not", "Ne"):
        yield "arithmetic", "omega"
        if q["profile"] == "mathlib":
            yield "arithmetic", "linarith"
    if head == "Eq":
        yield "extensionality", "funext"
    for name in q["rules"]:
        if f"apply {name}.mp" not in state["steps"]:
            yield "direction", f"apply {name}.mpr"
        if f"apply {name}.mpr" not in state["steps"]:
            yield "direction", f"apply {name}.mp"
        if state["steps"].count(f"apply {name}") < 2:
            yield "backward", f"apply {name}"
    for name in names:
        if re.fullmatch(IDENT, name):
            yield "local", f"apply {name}"
    yield "direct", "simp_all"
    yield "direct", "grind"


def suggestions(offers, state):
    first = state["goals"][0]
    var = f"nyFact{len(state['steps'])}"
    while any(d["binder"] == var for d in first["context"]):
        var += "_"
    for row in offers:
        if row["conclusion"] == first["target"]:
            yield "forward", "exact " + row["application"]
    for row in offers:
        yield "derive", f"have {var} := {row['application']}"


def prefix(states, index):
    chain = []
    while index:
        row = states[index]
        chain.append(row["step"])
        index = row["parent"]
    return chain[::-1]


def search(q, initial, step):
    """Schedule one branch at a time. Restore saved Lean states, never parse an error as proof."""
    validate(q)
    budget = q["budget"]
    states = {0: {"goals": initial, "steps": []}}
    seen = {key(initial)}
    pending = deque([(0, deque(actions(q, states[0])))])
    remaining = budget["total"] * 1000
    events = []
    outcome = "exhausted"
    end = None
    deep = False
    size = len(encode(initial))
    while pending:
        parent, options = pending.popleft()
        if not options:
            continue
        if len(events) >= budget["attempts"] or remaining <= 0 or size >= 12 * MIB:
            outcome = "budget"
            break
        mode, code = options.popleft()
        limit = min(budget["per_step"] * 1000, remaining)
        reply = step(dict(parent=parent, code=code, limit=limit, rules=q["rules"] if not code else []))
        cost = reply["cost"]
        require(not reply.get("terminal") or cost == limit, "transition",
                "Charge the entire interrupted attempt.")
        if "id" in reply:
            require(reply["id"] == len(states), "transition", "Restore the complete ordered session.")
        remaining -= cost
        item = dict(parent=parent, mode=mode, action=code, limit=limit, **reply)
        events.append(item)
        size += len(encode(item))
        if cost > limit:
            item["reason"] = "resource"
            outcome = "budget"
            break
        if "error" in reply:
            item["reason"] = refusal(reply["error"])
            if mode == "resume" or reply.get("terminal"):
                outcome = "resume_blocked" if mode == "resume" else "interrupted"
                break
            pending.appendleft((parent, options))
            continue
        if mode == "unify":
            options.extendleft(reversed(list(suggestions(reply["offers"], states[parent]))))
            pending.appendleft((parent, options))
            continue
        index = reply["id"]
        state = dict(goals=reply["goals"], parent=parent, step=code, steps=states[parent]["steps"] + [code])
        states[index] = state
        if not state["goals"]:
            if len(state["steps"]) < len(q["resume"]):
                outcome = "resume_blocked"
                item["pruned"] = "premature"
            else:
                end, outcome = index, "candidate"
            break
        token = key(state["goals"])
        pending.append((parent, options))
        if len(state["steps"]) >= budget["depth"]:
            item["pruned"] = "depth"
            deep = True
        elif token in seen and mode != "resume":
            # Pretty printing may erase a distinction. Lower priority without eliminating a branch.
            pending.append((index, deque(actions(q, state))))
        else:
            seen.add(token)
            pending.appendleft((index, deque(actions(q, state))))
    if deep and outcome == "exhausted":
        outcome = "depth"
    return dict(schema=TRACE, request=key(q), initial=initial, events=events, status=outcome,
                proof=None if end is None else prefix(states, end), total_cost=budget["total"] * 1000 - remaining,
                grants_reuse=False)


def _goals(goals, where):
    require(type(goals) is list and len(goals) <= 1024, where, "Restore the ordered list of goals.")
    for goal in goals:
        fields(goal, "target head context shape", where)
        require(type(goal["target"]) is str and goal["target"] and type(goal["shape"]) is str
                and goal["shape"] and (goal["head"] is None or type(goal["head"]) is str),
                where, "Restore the target and elaborated expression.")
        for d in rows(goal["context"], 4096, where):
            fields(d, "binder type mode prop value", where)
            require(all(type(d[k]) is str for k in ("binder", "type", "mode")) and type(d["prop"]) is bool
                    and (d["value"] is None or type(d["value"]) is str), where,
                    "Restore each local declaration and let value.")


def _reply(e, where):
    require(type(e) is dict and type(e.get("cost")) is int and e["cost"] >= 0, where,
            "Supply the measured nonnegative heartbeat charge.")
    if "error" in e:
        fields(e, "cost error" + (" terminal" if "terminal" in e else ""), where)
        require(type(e["error"]) is str and e.get("terminal", True) is True, where, "Restore the failure.")
    elif "offers" in e:
        fields(e, "cost offers", where)
        for row in rows(e["offers"], 192, where):
            fields(row, "rule arguments conclusion application", where)
            require(all(type(row[k]) is str for k in ("rule", "conclusion", "application"))
                    and all(type(a) is str for a in rows(row["arguments"], 4096, where)),
                    where, "Restore the recorded rule instantiation.")
    else:
        fields(e, "cost id goals", where)
        require(type(e["id"]) is int and e["id"] > 0, where, "Restore the live state number.")
        _goals(e["goals"], where)


def inspect(trace, q):
    """Reconstruct the complete schedule and first blocked step. No Lean code runs in this reader."""
    fields(trace, "schema request initial events status proof total_cost grants_reuse", "trace")
    require(trace["schema"] == TRACE and trace["request"] == key(validate(q)) and trace["initial"],
            "trace", "Supply the frozen request and its nonempty initial state.")
    _goals(trace["initial"], "initial")
    events = rows(trace["events"], LIMITS["attempts"], "events")
    cursor = 0

    def replay(command):
        nonlocal cursor
        at = f"events[{cursor}]"
        require(cursor < len(events) and type(events[cursor]) is dict, at, "Restore the complete branch log.")
        e = events[cursor]
        cursor += 1
        answer = {k: v for k, v in e.items() if k not in
                  ("parent", "mode", "action", "limit", "reason", "pruned")}
        _reply(answer, at)
        require("error" in answer or ("offers" in answer) == (not command["code"]),
                at, "Use a join response only on a unification step.")
        return answer

    reconstructed = search(q, trace["initial"], replay)
    require(encode(reconstructed) == encode(trace), "trace",
            "Restore the exact schedule, residuals, budget, outcomes and charges.")
    states = {0: dict(goals=trace["initial"])}
    blocked = None
    for i, e in enumerate(events):
        if blocked is None and ("reason" in e or "pruned" in e):
            blocked = dict(attempt=i, last_completed=prefix(states, e["parent"]),
                           goals=states[e["parent"]]["goals"], action=e["action"],
                           reason=e.get("reason", e.get("pruned")))
        if "id" in e and "reason" not in e:
            states[e["id"]] = dict(parent=e["parent"], step=e["action"], goals=e["goals"])
    return dict(first_blocked=blocked, attempts=len(events), states=len(states), proof=trace["proof"],
                total_cost=trace["total_cost"], trace=key(trace), grants_reuse=False)


def resume(q, trace, at):
    """Return an unapproved edit retaining the selected path. Re-elaboration is mandatory."""
    inspect(trace, q)
    states = {0: dict(goals=trace["initial"])}
    for e in trace["events"]:
        if "id" in e and "reason" not in e:
            states[e["id"]] = dict(parent=e["parent"], step=e["action"], goals=e["goals"])
    require(type(at) is int and at in states and states[at]["goals"], "resume",
            "Choose an actual open state under the original request.")
    steps = prefix(states, at)
    # Reopening an earlier transition cannot silently cancel a mandatory tail.
    steps.extend(q["resume"][len(steps):])
    return dict(request=validate(dict(q, resume=steps)), residual=states[at]["goals"],
                prior=key(trace), prior_cost=trace["total_cost"], grants_reuse=False)
