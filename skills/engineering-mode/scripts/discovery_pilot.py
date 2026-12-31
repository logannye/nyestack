"""Exercise cumulative memory on one disclosed family of finite path certificates.

The solver sees edges, a requested pair, anonymous available implications and
the same depth cap on each route. The reader expands the witness, checks every
edge against the original graph and independently reconstructs fallback attempts.
All three interpretations use the same relation. This tests the instrument.
"""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

SCRIPT = Path(__file__).resolve()
if __name__ == "__main__":
    sys.path.insert(0, str(SCRIPT.parent))

import discovery_index as index
import discovery_study as study
from engine_io import decode, encode, key, sha

SCHEMA = "nyestack.discovery.pilot/1"
RECEIVERS = ("inclusion", "implication", "transition")
TARIFF = dict(setup="launch and successor entries", library="typed query and card entries",
              search="route starts and compressed hops", memory="loaded and emitted cards",
              verification="expanded card and terminal edges", communication="card and trace items",
              readback="receipt and checked trace nodes", failures="exhausted routes",
              recovery="fresh dispatch and mapped handles", correction="withdrawn receipts")


def example():
    return dict(schema=SCHEMA, span=5, horizon=6, seed=17, correction=False)


def _check(ok, at, repair):
    if not ok:
        raise ValueError(f"{at}: NYE-PILOT-01 invalid pilot. No comparison. {repair} Recheck discovery pilot.")


def _validate(request):
    _check(type(request) is dict and request.keys() == example().keys(), "request",
           "Supply schema, span, horizon, seed and correction.")
    _check(request["schema"] == SCHEMA and type(request["correction"]) is bool, "schema",
           "Select the supported development schema and a boolean correction.")
    for k, low, high in (("span", 3, 24), ("horizon", 1, 72), ("seed", 0, 2**31 - 1)):
        _check(type(request[k]) is int and low <= request[k] <= high, k, f"Use an integer from {low} to {high}.")


def _shortcuts(question, cards):
    """Typed retrieval proposes links. The reader checks the underlying evidence."""
    if not cards:
        return []
    signature = {node: ["Node"] for edge in question["edges"] for node in edge}
    signature["Reach"] = ["Node", "Node", "Prop"]
    pins = dict(language=key(signature), context=key(question["edges"]), policy=key("path"))
    common = dict(pins=pins, version=1, cost=1, state="active")
    records = [dict(**common, id=k, claim=["Reach", a, b], support=[[]]) for k, (a, b, _) in cards.items()]
    route = dict(variables={"?t": "Node"}, bindings={}, needs=[["Reach", question["start"], "?t"]])
    records.append(dict(**common, id="query", recipient="path", routes=[route]))
    result = index.run(dict(schema=index.SCHEMA, signature=signature, records=records))
    hits = [r["selected"][0].partition("@")[0] for r in result["backward"]["query"] if r["ready"]]
    return sorted(hits, key=lambda k: (-cards[k][2], k))


def _search(packet):
    """Try longer applicable shortcuts first. Always keep the original direct route."""
    q, cards, horizon = packet["question"], packet["cards"], packet["horizon"]
    successor = dict(q["edges"])
    attempts = []
    for via in [*_shortcuts(q, cards), None]:
        trace = [cards[via][1] if via else q["start"]]
        for _ in range(horizon - int(via is not None)):
            if trace[-1] == q["goal"] or trace[-1] not in successor:
                break
            trace.append(successor[trace[-1]])
        attempts.append(dict(via=via, trace=trace))
        if trace[-1] == q["goal"]:
            break
    return dict(attempts=attempts)


def _isolated(packet):
    """One fresh interpreter per observation. No catalog, prior process state or reference answers."""
    with TemporaryDirectory() as scratch:
        try:
            proc = subprocess.run([sys.executable, "-IBS", str(SCRIPT), "--solve"], cwd=scratch,
                                  input=encode(packet), capture_output=True, env={}, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError("solver: NYE-PILOT-01 unavailable. Score withheld. "
                             "Reconcile worker startup and recheck discovery pilot.") from error
    _check(proc.returncode == 0 and not proc.stderr, "solver", "Restore the pinned isolated solver.")
    return decode(proc.stdout, "solver")


def _source():
    files = (SCRIPT, Path(index.__file__), Path(study.__file__), SCRIPT.with_name("engine_io.py"))
    return key([list(sys.version_info), [(p.name, sha(p.read_bytes())) for p in files]])


def _pairs(path):
    return [[a, b] for a, b in zip(path, path[1:])]


def _freeze(request):
    span, depth, seed = (request[k] for k in ("span", "horizon", "seed"))
    size = 3 * span + 1
    vertices = sorted((f"x{j:03d}" for j in range(2 * size)), key=lambda x: key([seed, x]))
    path, other = vertices[:size], vertices[size:]
    edges = sorted(_pairs(path) + _pairs(other), key=key)
    source = _source()
    pins = {k: key([SCHEMA, k, request, source]) for k in study.PINS}
    pins["tariff"] = key(TARIFF)
    pins["fallback"] = key([source, "direct", depth])
    tasks, initial = [], {}

    def register(witness):
        code = key(witness)
        initial[code] = witness
        return code

    for j, kind in enumerate(RECEIVERS, 1):
        end = span * j
        question = dict(edges=edges, start=path[0], goal=path[end])
        controls = [register(other[:end + 1])] if j < len(RECEIVERS) else []
        tasks.append(dict(field=key(kind), question=encode(question).decode(),
                          target=key([kind, question]), reference=key([kind, path[:end + 1]]),
                          controls=controls))
    unit = dict(family=key(["pair", edges]), dependency=key(edges), template=key("transitivity"),
                author=key(["generator", source]), tasks=tasks)
    # At most five cards, four attempts, 6*span edges and depth hops per attempt.
    # Reserve the same upper bound, charge each actual item under TARIFF.
    cap = 3 * (64 + 32 * span + 20 * depth)
    plan = dict(schema=study.SCHEMA, exposure="development", budget=cap, seed=seed, pins=pins,
                catalog=[register(path[:3])], units=[unit])
    return plan, initial


def _receive(q, kind, path):
    """A path composes inclusion premises, forward implications or transition witnesses."""
    edges = {tuple(edge) for edge in q["edges"]}
    _check(path[0] == q["start"] and path[-1] == q["goal"] and
           all((a, b) in edges for a, b in zip(path, path[1:])), "receipt.path",
           "Rebuild the original directed witness before checking the recipient.")
    if kind == "inclusion":
        # Backward propagation of the missing membership constraint.
        absent = {q["goal"]}
        for a, b in reversed(_pairs(path)):
            if b in absent:
                absent.add(a)
        _check(q["start"] in absent, "inclusion", "Restore the backwards membership derivation.")
    elif kind == "implication":
        known = {q["start"]}
        for a, b in _pairs(path):
            if a in known:
                known.add(b)
        _check(q["goal"] in known, "implication", "Restore the forward Horn derivation.")
    else:
        _check(kind == "transition", "transition", "Select a declared finite receiver.")


def _inspect(packet, submission, witnesses):
    """Reconstruct order without the search index. Check paid failures and every exposed link."""
    q, cards, horizon = packet["question"], packet["cards"], packet["horizon"]
    _check(type(submission) is dict and submission.keys() == {"attempts"}
           and type(submission["attempts"]) is list, "submission", "Return all attempted traces.")
    edges = {tuple(edge) for edge in q["edges"]}
    for k, (a, b, length) in cards.items():
        witness = witnesses[k]
        _check(key(witness) == k and [witness[0], witness[-1], len(witness) - 1] == [a, b, length]
               and all(pair in edges for pair in zip(witness, witness[1:])), "cards",
               "Recheck each visible card against the original edge set.")
    eligible = [k for k in cards if witnesses[k][0] == q["start"]]
    priority = sorted(eligible, key=lambda k: (-len(witnesses[k]), k)) + [None]
    attempts = submission["attempts"]
    _check(1 <= len(attempts) <= len(priority), "attempts", "Include the original fallback after misses.")
    for i, row in enumerate(attempts):
        at = f"attempts[{i}]"
        via = priority[i]
        prefix = witnesses[via] if via else [q["start"]]
        _check(type(row) is dict and row.keys() == {"via", "trace"} and row["via"] == via,
               at, "Use the frozen order of visible applicable links and direct fallback.")
        trace = row["trace"]
        _check(type(trace) is list and 1 <= len(trace) <= horizon + int(via is None)
               and all(type(x) is str for x in trace) and trace[0] == prefix[-1]
               and all(pair in edges for pair in zip(trace, trace[1:])), at + ".trace",
               "Recover a connected trace within the common depth cap.")
        if q["goal"] in trace:
            _check(trace[-1] == q["goal"] and i == len(attempts)-1, at, "Stop on the first solution.")
            return prefix + trace[1:], via
        _check(len(trace) == horizon + int(via is None) or all(a != trace[-1] for a, _ in edges),
               at, "Continue to the first solution, boundary or depth cap.")
    _check(len(attempts) == len(priority), "attempts", "Restore the omitted direct fallback.")
    return None, None


def _cost(packet, attempts, path, withdrawals, memory):
    cards = packet["cards"]
    trace = sum(len(r["trace"]) for r in attempts)
    failed = len(attempts) - int(path is not None)
    costs = dict.fromkeys(study.COSTS, 0)
    costs.update(setup=1 + len(packet["question"]["edges"]), library=int(bool(cards)) + len(cards),
                 search=trace + sum(r["via"] is not None for r in attempts), failures=failed,
                 memory=memory + int(path is not None), verification=sum(v[2] for v in cards.values())
                 + (len(path)-1 if path else 0), communication=trace + len(cards),
                 readback=1 + trace, recovery=1 + len(cards), correction=len(withdrawals))
    return costs


class _Reader:
    def __init__(self, request, plan, initial):
        self.request = request
        self.plan = plan
        self.witnesses = initial
        self.history = {key([]): []}

    def packet(self, view):
        available = view["memory"] + view["catalog"]
        cards = {}
        for k in available:
            path = self.witnesses[k]
            cards[k] = [path[0], path[-1], len(path) - 1]
        return dict(question=decode(view["question"].encode(), "question"), cards=cards,
                    horizon=self.request["horizon"])

    def read(self, ticket, view, submission):
        prior = self.history[ticket["checkpoint"]]
        stage = len(prior)
        kind = RECEIVERS[stage]
        packet = self.packet(view)
        q = packet["question"]
        _check(ticket["target"] == key([kind, q]) and ticket["view"] == key(view), "target",
               "Match this receiver and this question-only dispatch.")
        path, via = _inspect(packet, submission, self.witnesses)
        earned, recovered, withdrawn = [], [], []
        if path:
            _receive(q, kind, path)
            _check(key([kind, path]) == ticket["reference"], "reference",
                   "Reconcile the witness with the separately frozen unique path.")
            earned.append(key(path))
            self.witnesses[key(path)] = path
            # The unused twin remains visible after a targeted cut. A separately
            # reconstructed path can recover an earlier prefix at current cost.
            for j, row in enumerate(prior):
                twin = self.plan["units"][0]["tasks"][j]["controls"][0]
                for old in row["products"]:
                    if twin in view["memory"] and old not in view["memory"]:
                        end = (j+1) * self.request["span"]
                        if key(path[:end + 1]) == old:
                            recovered.append(old)
        if self.request["correction"] and stage == 1 and prior[0]["products"]:
            withdrawn.append(prior[0]["receipt"])
        attempts = submission["attempts"]
        failures = attempts[:-1] if path else attempts
        costs = _cost(packet, attempts, path, withdrawn, len(view["memory"]))
        receipt = key([ticket, submission, costs, earned, recovered, withdrawn])
        row = study.observation(ticket, view, submission, status="accepted" if path else "failed",
                                costs=costs, receipt=receipt, products=earned,
                                used=[via] if via else [], hints=[r["via"] for r in failures if r["via"]],
                                withdrawn=withdrawn, regenerated=recovered, failures=[key(r) for r in failures])
        self.history[key(prior + [row])] = prior + [row]
        return row


def _full_direct(request, plan, growing, solver, submissions):
    """Separate control with the same total tariff cap and no short route cutoff."""
    tasks = plan["units"][0]["tasks"]
    # A simple path cannot have more edges than the entire input graph.
    horizon = max(len(decode(t["question"].encode(), "question")["edges"]) for t in tasks)
    policy = key(["full-direct", key(plan), horizon])
    reader = _Reader(dict(request, horizon=horizon), plan, {})
    rows, ledger = [], []
    paid = 0
    for j, task in enumerate(tasks):
        view = dict(question=task["question"], catalog=[], memory=[], seed=plan["seed"],
                    budget=plan["budget"] - paid)
        ticket = dict(plan=policy, checkpoint=key(rows), target=task["target"], reference=task["reference"],
                      nonce=key([policy, j]), view=key(view))
        submission = solver(reader.packet(view)) if submissions is None else submissions[j]
        row = reader.read(ticket, view, submission)
        rows.append(row)
        ledger.append(submission)
        paid += sum(row["costs"].values())
        if paid >= plan["budget"]:
            break
    fits = paid <= plan["budget"] and len(rows) == len(tasks)
    accepted = fits and rows[-1]["status"] == "accepted" and rows[-1]["receipt"] not in rows[-1]["withdrawn"]
    delta = int(accepted) - int(growing["accepted"])
    return dict(label="auxiliary-full-horizon-direct", policy=policy, horizon=horizon, budget=plan["budget"],
                paid=paid, within_budget=fits, accepted=accepted, events=rows, ledger=ledger,
                answer_delta=delta, paid_delta=paid - growing["paid"],
                matches_or_beats_growing=fits and delta >= 0,
                scope="Direct minus growing at the original operation budget. The depth limit is relaxed.")


def _exercise(request, solver, submissions=None, auxiliary=None):
    _validate(request)
    plan, initial = _freeze(request)
    expected = key(plan)
    reader = _Reader(request, plan, initial)
    ledger = []

    def dispatch(view):
        if submissions is None:
            submission = solver(reader.packet(view))
        else:
            _check(len(ledger) < len(submissions), "ledger", "Restore every submitted attempt.")
            submission = submissions[len(ledger)]
        ledger.append(submission)
        return submission

    result = study.execute(plan, dispatch, reader.read, expected=expected)
    baseline = _full_direct(request, plan, result["units"][0]["arms"]["growing"], solver, auxiliary)
    _check(expected == key(_freeze(request)[0]), "pins", "Restore unchanged solver and receiver revisions.")
    _check(submissions is None or len(ledger) == len(submissions), "ledger", "Remove undeclared replays.")
    return dict(schema=SCHEMA, plan=plan, tariff=TARIFF.copy(), study=result, ledger=ledger, grants_reuse=False,
                auxiliary=baseline, scope="Disclosed finite path calculus. Three views of one generator. "
                      "The short-depth contrast is an instrument control. Compare the full direct route "
                      "at the same tariff cap. Elapsed time is observational. No discovery estimate.")


def run(request):
    """Run the disclosed generator or independently recheck the supplied submissions."""
    if type(request) is dict and request.get("op") == "replay":
        _check(request.keys() == {"op", "request", "report"}, "replay", "Supply only request and report.")
        return replay(request["request"], request["report"])
    start = monotonic_ns()
    result = _exercise(request, _isolated)
    return dict(result, elapsed_ns=monotonic_ns() - start)


def replay(request, report):
    """Reconstruct every verdict from submitted witnesses. Exclude unverified clock readings."""
    _check(type(report) is dict and type(report.get("elapsed_ns")) is int and report["elapsed_ns"] >= 0,
           "report", "Supply the complete original pilot report.")
    ledger = report.get("ledger")
    _check(type(ledger) is list and len(ledger) <= 18, "ledger", "Restore the bounded attempt history.")
    aux = report.get("auxiliary")
    _check(type(aux) is dict and type(aux.get("ledger")) is list and len(aux["ledger"]) == 3,
           "auxiliary.ledger", "Restore all three independent direct submissions.")
    expected = _exercise(request, None, ledger, aux["ledger"])
    _check(key(expected) == key({k: v for k, v in report.items() if k != "elapsed_ns"}),
           "report", "Reconcile the plan, submissions, receipts, costs and outcomes.")
    projected = study.run(dict(op="assess", plan=report["plan"], transcript=report["study"]["transcript"]))
    _check(projected["primary"] == expected["study"]["primary"], "study", "Rebuild the primary contrast.")
    return dict(schema=SCHEMA, replayed=key(expected), attempts=len(ledger), auxiliary_attempts=len(aux["ledger"]),
                grants_reuse=False,
                elapsed_verified=False, scope="Conditional on recorded submissions. Execution origin unverified.")


if __name__ == "__main__":
    _check(sys.argv[1:] == ["--solve"], "worker", "Use the discovery pilot interface.")
    sys.stdout.buffer.write(encode(_search(decode(sys.stdin.buffer.read(1048576), "packet"))))
