"""Derive typed research leads from a private, caller-pinned history.

Each active offer describes a ground judgment at one exact occurrence.
Supplier support is disjunctive over routes, conjunctive within each route.
An empty support group denotes a root. Questions share typed metavariables
within one ordered route. The caller keeps the snapshot and independent head
in a single authorized scope, refreshing grants and versions before use.
Every match still requires evidence, permission and a receiving check.
"""

from collections import defaultdict, deque
from graphlib import CycleError, TopologicalSorter
import json
import re

from engine_io import decode, encode, key

SCHEMA = "nyestack.discovery.index/1"


def example():
    """A common intermediate object is missing one outgoing arrow."""
    pins = dict(language=key("ordered relation"), context=key("assumptions"), policy=key("local"))
    return dict(schema=SCHEMA, signature={"a": ["Obj"], "b": ["Obj"], "c": ["Obj"],
                                          "R": ["Obj", "Obj", "Prop"]},
                records=[
                    dict(id="r", version=1, pins=pins.copy(), state="active", cost=1,
                         claim=["R", "a", "b"], support=[[]]),
                    dict(id="q", version=1, pins=pins.copy(), state="active", cost=10,
                         recipient="lab", routes=[dict(variables={"?x": "Obj"}, bindings={},
                                                       needs=[["R", "a", "?x"], ["R", "?x", "c"]])]),
                ])


def _check(ok, path, repair):
    if not ok:
        raise ValueError(f"{path}: invalid discovery input, no result. {repair} Retry with a corrected request.")


def _fields(value, expected, path):
    _check(type(value) is dict and set(value) == set(expected.split()), path,
           f"Supply exactly these fields ({expected}).")


def _array(items, path, low, high):
    _check(type(items) is list and low <= len(items) <= high, path,
           f"Use a list with {low} to {high} entries.")
    return items


def _name(text, path):
    _check(type(text) is str and 0 < len(text) <= 128 and text.isprintable()
           and not text.startswith("?") and not any(c.isspace() for c in text),
           path, "Use a visible symbol of 1 to 128 characters without whitespace or a leading '?'.")


def validate_signature(signature, path="signature"):
    """Map each constant or constructor to its input sorts followed by its output sort."""
    _check(type(signature) is dict and 1 <= len(signature) <= 4096, path,
           "Declare 1 to 4096 symbols in a JSON object.")
    for i, (name, sorts) in enumerate(signature.items()):
        at = f"{path}[{i}]"
        _name(name, at)
        for j, sort in enumerate(_array(sorts, at, 1, 33)):
            _name(sort, f"{at}[{j}]")


def validate_variables(variables, signature, path="variables"):
    """Require declared sorts and distinct metavariable spelling under a validated signature."""
    _check(type(variables) is dict and len(variables) <= 256, path,
           "Map up to 256 metavariables to their sorts.")
    known = {sort for sorts in signature.values() for sort in sorts}
    for i, (name, sort) in enumerate(variables.items()):
        at = f"{path}[{i}]"
        _check(type(name) is str and name.startswith("?"), at, "Prefix the variable with '?'.")
        _name(name[1:], at)
        _check(type(sort) is str and sort in known, at, "Use a sort present in the signature.")


def validate_term(term, signature, variables, path="term"):
    """Return the result sort under an already validated signature and variable environment."""
    nodes = 0

    def visit(value, at, depth):
        nonlocal nodes
        nodes += 1
        _check(depth <= 32 and nodes <= 256, at, "Split terms above depth 32 or 256 nodes.")
        if type(value) is str and value in variables:
            return variables[value]
        if type(value) is str:
            name, args = value, []
        else:
            name, *args = _array(value, at, 2, 33)
        _check(type(name) is str and name in signature, at,
               "Declare the symbol or use an in-scope variable at a leaf.")
        sorts = signature[name]
        _check(len(args) + 1 == len(sorts), at, "Supply the declared arity in order.")
        for j, (arg, sort) in enumerate(zip(args, sorts), 1):
            child = f"{at}[{j}]"
            _check(visit(arg, child, depth + 1) == sort, child,
                   "Restore the argument sort from the signature.")
        return sorts[-1]

    return visit(term, path, 0)


def _number(value, path, low=0):
    _check(type(value) is int and low <= value < 2**31, path,
           f"Supply an integer from {low} through 2147483647.")


def _digest(value, path):
    _check(type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value), path,
           "Supply a lowercase SHA-256 digest.")


def _identity(value, path):
    _name(value, path)
    _check("@" not in value, path, "Use an unversioned identifier without '@'.")


def _reference(value, path):
    _check(type(value) is str, path, "Pin the supplier as id@version.")
    name, _, version = value.rpartition("@")
    _identity(name, path)
    _check(re.fullmatch(r"[1-9][0-9]{0,9}", version), path, "Use id@positive-decimal-version.")
    _number(int(version), path, 1)


def _ref(row):
    return f"{row['id']}@{row['version']}"


def _route(route, signature, path):
    keys = {"variables", "bindings", "needs"}
    _check(type(route) is dict and keys <= route.keys() and
           route.keys() <= keys | {"selected", "proofs", "repair", "validation"}, path,
           "Use variables, bindings, needs and optional selected, proofs, repair, validation.")
    variables = route["variables"]
    validate_variables(variables, signature, path + ".variables")
    bindings = route["bindings"]
    _check(type(bindings) is dict and bindings.keys() <= variables.keys(), path + ".bindings",
           "Bind declared variables only.")
    for i, (var, term) in enumerate(bindings.items()):
        at = f"{path}.bindings[{i}]"
        _check(validate_term(term, signature, {}, at) == variables[var], at,
               "Bind each variable to a ground term of its declared sort.")
    needs = _array(route["needs"], path + ".needs", 1, 16)
    n = len(needs)
    for i, term in enumerate(needs):
        at = f"{path}.needs[{i}]"
        _check(validate_term(term, signature, variables, at) == "Prop", at,
               "Request a proposition including its answer criterion.")
    for field in ("selected", "proofs", "repair"):
        if field in route:
            _array(route[field], path + "." + field, n, n)
    _number(route.get("validation", 0), path + ".validation")
    for i, ref in enumerate(route.get("selected", [None] * n)):
        if ref is not None:
            _reference(ref, f"{path}.selected[{i}]")
        if "proofs" in route:
            digest = route["proofs"][i]
            at = f"{path}.proofs[{i}]"
            if ref is None:
                _check(digest is None, at, "Leave proof identity null for an open slot.")
            else:
                _digest(digest, at)
        if "repair" in route:
            _number(route["repair"][i], f"{path}.repair[{i}]", 1)
    _check("proofs" not in route or "selected" in route, path, "Pin selected before its proofs.")


def _read(rows, signature, current, prefix):
    for i, row in enumerate(rows):
        at = f"{prefix}[{i}]"
        _check(type(row) is dict, at, "Supply an offer or question object.")
        fields = "id version pins state cost " + ("claim support" if "claim" in row else "recipient routes")
        _fields(row, fields + (" checkpoint" if "checkpoint" in row else ""), at)
        if "checkpoint" in row:
            _digest(row["checkpoint"], at + ".checkpoint")
        _identity(row["id"], at + ".id")
        _number(row["version"], at + ".version", 1)
        old = current.get(row["id"])
        _check(not old or (row["version"] > old["version"] and ("claim" in row) == ("claim" in old)),
               at + ".version", "Keep the role and advance this ID beyond every previous version.")
        _fields(row["pins"], "language context policy", at + ".pins")
        for k, value in row["pins"].items():
            _digest(value, at + ".pins." + k)
        _check(row["state"] in ("active", "held", "withdrawn"), at + ".state",
               "Use active, held or withdrawn.")
        _number(row["cost"], at + ".cost")
        if "claim" in row:
            target = at + ".claim"
            _check(validate_term(row["claim"], signature, {}, target) == "Prop", target,
                   "Supply the ground proposition offered at this occurrence.")
            for j, group in enumerate(_array(row["support"], at + ".support", 1, 32)):
                g = f"{at}.support[{j}]"
                for k, ref in enumerate(_array(group, g, 0, 32)):
                    _reference(ref, f"{g}[{k}]")
        else:
            _identity(row["recipient"], at + ".recipient")
            for j, route in enumerate(_array(row["routes"], at + ".routes", 1, 16)):
                _route(route, signature, f"{at}.routes[{j}]")
        current[row["id"]] = row


def _history(request):
    _check(type(request) is dict and request.get("schema") == SCHEMA, "schema",
           f"Use schema {SCHEMA}.")
    prior, rows, current = {}, [], {}
    if "snapshot" in request:
        _fields(request, "schema snapshot expected records", "request")
        snapshot = request["snapshot"]
        _fields(snapshot, "schema signature records", "snapshot")
        _check(snapshot["schema"] == SCHEMA, "snapshot.schema", "Restore the original schema.")
        signature = snapshot["signature"]
        validate_signature(signature)
        rows = _array(snapshot["records"], "snapshot.records", 0, 4096)
        _read(rows, signature, prior, "snapshot.records")
        _digest(request["expected"], "expected")
        _check(key(snapshot) == request["expected"], "expected",
               "Restore the prior snapshot matching the independently retained head.")
        current.update(prior)
    else:
        _fields(request, "schema signature records", "request")
        signature = request["signature"]
        validate_signature(signature)
    fresh = _array(request["records"], "records", 0, 4096 - len(rows))
    _read(fresh, signature, current, "records")
    snapshot = dict(schema=SCHEMA, signature=signature, records=rows + fresh)
    return snapshot, prior, current


def _problem(ref, pins, current, proofs):
    row = current.get(ref.partition("@")[0])
    if row is None or "claim" not in row:
        return "missing"
    if _ref(row) != ref:
        return "stale"
    if row["state"] != "active":
        return row["state"]
    for field in ("language", "context", "policy"):
        if row["pins"][field] != pins[field]:
            return field
    if proofs is not None and ref not in proofs:
        return "unsupported"
    return None


def _support(current, language):
    """Linear agenda on support occurrences. Each offer fires once, after all parents in a route."""
    active = {_ref(row): row for row in current.values()
              if "claim" in row and row["state"] == "active"}
    waiting, left, proofs, ready = defaultdict(list), {}, {}, deque()
    for ref, row in sorted(active.items()):
        for i, group in enumerate(row["support"]):
            if not any(_problem(p, row["pins"], current, None) for p in group):
                left[ref, i] = len(group)
                for parent in group:
                    waiting[parent].append((ref, i))
                if not group:
                    ready.append((ref, i))
    while ready:
        ref, i = ready.popleft()
        if ref in proofs:
            continue
        row = active[ref]
        parents = [proofs[p]["digest"] for p in row["support"][i]]
        proofs[ref] = dict(route=i, digest=key([language, row, i, parents]))
        for target in waiting[ref]:
            left[target] -= 1
            if left[target] == 0:
                ready.append(target)

    issues, graph = {}, {}
    for ref, row in sorted(active.items()):
        issues[ref] = [[_problem(p, row["pins"], current, proofs) for p in group]
                       for group in row["support"]]
        if ref not in proofs:
            graph[ref] = [p for group in row["support"] for p in group
                          if p in active and p not in proofs and active[p]["pins"] == row["pins"]]
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        return proofs, issues, error.args[1]
    return proofs, issues, []


def _plug(term, bindings):
    if type(term) is str:
        return bindings.get(term, term)
    return [term[0], *(_plug(child, bindings) for child in term[1:])]


def _match(term, claim, bindings):
    """Both trees were sort-checked. A variable inherits the argument's sort at its position."""
    if type(term) is str:
        if term.startswith("?"):
            return bindings.setdefault(term, claim) == claim
        return term == claim
    return (type(claim) is list and term[0] == claim[0]
            and all(_match(t, c, bindings) for t, c in zip(term[1:], claim[1:])))


def _head(term):
    return term[0] if type(term) is list else term


class _Catalog:
    """Index only rigid heads under identical pins. Wildcard heads use the entire pinned bucket."""

    def __init__(self, current, language):
        self.current = current
        self.proofs, self.issues, self.cycle = _support(current, language)
        self.offers = defaultdict(list)
        self.steps = 0
        self.room = 4 << 20
        for ref in sorted(self.proofs):
            row = current[ref.partition("@")[0]]
            pins = key(row["pins"])
            self.offers[pins, _head(row["claim"])].append(row)
            self.offers[pins, None].append(row)

    def compatible(self, pins, need, bindings):
        head = _head(need)
        if head.startswith("?"):
            head = _head(bindings[head]) if head in bindings else None
        for row in self.offers.get((pins, head), ()):
            self.steps += 1
            _check(self.steps <= 100000, "records", "Partition the search below 100000 candidate checks.")
            fresh = bindings.copy()
            if _match(need, row["claim"], fresh):
                yield _ref(row), fresh

    def routes(self, q, i, route):
        needs = route["needs"]
        selected = [None] * len(needs)
        fixed = route.get("selected", selected.copy())
        bindings, gaps = route["bindings"].copy(), {}
        for j, ref in enumerate(fixed):
            if ref is None:
                continue
            issue = _problem(ref, q["pins"], self.current, self.proofs)
            if not issue and "proofs" in route and self.proofs[ref]["digest"] != route["proofs"][j]:
                issue = "changed-support"
            if not issue:
                updated = bindings.copy()
                if _match(needs[j], self.current[ref.partition("@")[0]]["claim"], updated):
                    bindings, selected[j] = updated, ref
                else:
                    issue = "term"
            if issue:
                gaps[j] = issue

        def search(j, env):
            if j == len(needs):
                # A previously skipped slot may now be impossible, e.g. P(a) but Q(b).
                # Keep exactly maximal jointly consistent partial applications.
                missing = [k for k, ref in enumerate(selected) if ref is None]
                if any(k not in gaps and next(self.compatible(pins, needs[k], env), None)
                       for k in missing):
                    return
                refs = [self.proofs[ref]["digest"] if ref else None for ref in selected]
                cost = route.get("validation", 0) + sum(self.current[ref.partition("@")[0]]["cost"]
                                                        for ref in selected if ref)
                repair = route.get("repair", [1] * len(needs))
                unbound = {var: sort for var, sort in route["variables"].items() if var not in env}
                result = dict(ready=not (missing or unbound), unbound=unbound,
                              question=_ref(q), route=i, bindings=env, selected=selected.copy(),
                              proofs=refs, residual=[_plug(needs[k], env) for k in missing],
                              slots=missing, reasons=[gaps.get(k, "open") for k in missing],
                              cost=cost, repair=sum(repair[k] for k in missing))
                self.room = _remaining(result, self.room, "routes")
                yield result
            elif fixed[j] is not None:
                yield from search(j + 1, env)
            else:
                can_skip = True
                for ref, updated in self.compatible(pins, needs[j], env):
                    selected[j] = ref
                    yield from search(j + 1, updated)
                    # A match introducing no new constraint survives every future extension.
                    if len(updated) == len(env):
                        can_skip = False
                selected[j] = None
                if can_skip:
                    yield from search(j + 1, env)

        pins = key(q["pins"])
        yield from search(0, bindings)


def _remaining(value, room, path):
    # Repeated substitutions can expand a tiny input. Bound the serialized tree, including copies.
    for part in json.JSONEncoder(separators=(",", ":")).iterencode(value):
        room -= len(part)
        _check(room >= 0, path, "Split the search into smaller complete dependency scopes.")
    return room


def _free(term):
    return term.startswith("?") if type(term) is str else any(_free(child) for child in term[1:])


def _benefit(task, offers):
    """Sweep increasing repair costs, keeping each recipient's best available gain.

    A repair is paid once at the largest estimate among participating applications.
    The available gain can improve only at an offered price. Prefer the smaller
    price on a tie, then retain all equally good questions for that recipient.
    """
    gains, gross, best, price = {}, 0, None, None
    for amount, who, gain, _, _ in sorted(offers):
        before = gains.get(who, 0)
        if gain > before:
            gross += gain - before
            gains[who] = gain
            if best is None or gross - amount > best:
                best, price = gross - amount, amount
    if best is None:
        return False
    chosen = {}
    for amount, who, gain, _, _ in offers:
        if amount <= price and gain > 0:
            chosen[who] = max(chosen.get(who, (0, 0)), (gain, -amount))
    contributions = [(q, link) for amount, who, gain, q, link in offers
                     if chosen.get(who) == (gain, -amount)]
    task.update(net=best, repair=price, questions=sorted({q for q, _ in contributions}),
                recipients={who: gain for who, (gain, _) in chosen.items()})
    if "links" in task:
        task["links"] = sorted({link for _, link in contributions})
    return True


def _rank(current, backward, language):
    """Estimate shared repairs. Alternatives must avoid the very premise being priced."""
    tasks, offers = {}, defaultdict(list)
    for name, answers in backward.items():
        q = current[name]
        plans = [(q["cost"], {}, None)]
        for answer in answers:
            if answer["ready"]:
                plans.append((answer["cost"], {}, None))
                continue
            missing = answer["residual"]
            if not missing or any(reason != "open" for reason in answer["reasons"]):
                continue
            # Free witnesses remain local. Even one ground member of a joint gap can be shared.
            scope = key(answer) if answer["unbound"] else None
            joint = key(["joint", language, q["pins"], missing, scope])
            charges = {joint: answer["repair"]}
            route = q["routes"][answer["route"]]
            costs = route.get("repair", [1] * len(route["needs"]))
            for j, term in zip(answer["slots"], missing):
                single = key(["term", language, q["pins"], term, scope if _free(term) else None])
                charges[single] = charges.get(single, 0) + costs[j]
                tasks.setdefault(single, dict(id=single, pins=q["pins"], residual=[term], links=[]))
            tasks.setdefault(joint, dict(id=joint, pins=q["pins"], residual=missing))
            plans.append((answer["cost"] + answer["repair"], charges, joint))

        # Only tasks in the cheapest plan can change its price when excluded.
        best, selected, _ = min(plans, key=lambda p: p[0])
        choices = {task: min(cost for cost, parts, _ in plans if task not in parts) for task in selected}
        for total, parts, link in plans:
            for task, price in parts.items():
                gain = choices.get(task, best) - (total - price)
                offers[task].append((price, q["recipient"], gain, _ref(q), link))
    joint, premises = [], []
    for name, task in tasks.items():
        if _benefit(task, offers[name]):
            (premises if "links" in task else joint).append(task)
    for group in (joint, premises):
        group.sort(key=lambda t: (-t["net"], -len(t["recipients"]), t["repair"], t["id"]))
    return joint, premises


def _view(current, language):
    catalog = _Catalog(current, language)
    forward, backward, status, edges = {}, {}, {}, set()
    for name, row in sorted(current.items()):
        status[name] = row["state"]
        if "claim" in row:
            forward.setdefault(name, set())
            if row["state"] == "active":
                status[name] = "available" if _ref(row) in catalog.proofs else "unsupported"
            continue
        answers = backward[name] = []
        if row["state"] != "active":
            continue
        for i, route in enumerate(row["routes"]):
            answers.extend(catalog.routes(row, i, route))
        answers.sort(key=lambda a: (not a["ready"], len(a["residual"]), a["cost"], a["route"], key(a)))
        status[name] = "candidate" if answers[0]["ready"] else "pending"
        for answer in answers:
            for j, ref in enumerate(answer["selected"]):
                if ref:
                    forward.setdefault(ref.partition("@")[0], set()).add(name)
                    edges.add((answer["question"], answer["route"], j, ref, answer["proofs"][j]))
    return dict(forward={k: sorted(v) for k, v in forward.items()}, backward=backward, status=status,
                support=catalog.proofs, issues=catalog.issues, unsupported_cycle=catalog.cycle), edges


def _changes(edges):
    return [dict(question=q, route=i, slot=j, supplier=r, proof=p) for q, i, j, r, p in sorted(edges)]


def run(request: dict) -> dict:
    """Reconstruct from versioned records. Surface changes relative to the pinned starting cut.

    Keep the direct route available. Costs are estimates in a common caller-defined unit.
    Charge each selected occurrence, each receiver validation and one repair per joint gap.
    A designated exploratory task comes from outside the top-ranked group when possible.
    """
    snapshot, prior, current = _history(request)
    _remaining(snapshot, 4 << 20, "snapshot")
    language = key(snapshot["signature"])
    before = _view(prior, language)[1] if prior else set()
    result, after = _view(current, language)
    tasks, premises = _rank(current, result["backward"], language)
    explore = min(tasks[1:], key=lambda t: (len(t["recipients"]), t["repair"], t["id"]), default=None)
    result.update(schema=SCHEMA, head=key(snapshot), snapshot=snapshot, priorities=tasks, premises=premises,
                  explore=explore["id"] if explore else None, grants_reuse=False,
                  delta=dict(wake=_changes(after - before), reopen=_changes(before - after)))
    _remaining(result, 16 << 20, "index")
    # The API also serves in-process clients. No returned list aliases an input or another view.
    return decode(encode(result), "index")
