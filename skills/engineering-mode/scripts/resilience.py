"""Derive the probability law and safety game from the same delayed review queue."""

from fractions import Fraction

from science import array, fields, integer, load_checker, rational, replay, system_digest


def probability(value, path):
    p = rational(value, path)
    if not 0 <= p <= 1:
        raise ValueError(f"{path}: supply an exact probability between zero and one")
    return p


def inputs(plan, request):
    fields(request, "evidence", "recompute")
    if request["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to derive every model from the plan")
    contract = "contract" in plan
    fields(plan, "plan", "version", "system", "claim", *(["contract"] if contract else []))
    integer(plan["version"], "version", 1, 1)
    if contract:
        fields(plan["contract"], "contract", "min_clear")
        probability(plan["contract"]["min_clear"], "contract.min_clear")
    s = fields(plan["system"], "system", "kind", "version", "capacity", "limit", "initial", "admit",
               "thresholds", "weights", "loss", "shocks")
    integer(s["version"], "system.version", 1, 1)
    if s["kind"] != "review":
        raise ValueError("system.kind: choose review for the delayed queue study")
    integer(s["capacity"], "system.capacity", 0, 10**6)
    integer(s["limit"], "system.limit", 0, 7)
    for i, rate in enumerate(array(s["admit"], "system.admit", 1, 4)):
        integer(rate, f"system.admit[{i}]", 0, 6)
    q, d = array(s["initial"], "system.initial", 2, 2)
    integer(q, "system.initial[0]", 0, s["limit"])
    integer(d, "system.initial[1]", 0, max(s["admit"]))
    n = len(array(s["thresholds"], "system.thresholds", 1, 8))
    for i, loss in enumerate(array(s["loss"], "system.loss", n, n)):
        integer(loss, f"system.loss[{i}]", 0, 10**6)
    shocks = array(s["shocks"], "system.shocks", 1, 8)
    for i, shock in enumerate(shocks):
        at = f"system.shocks[{i}]"
        fields(shock, at, "seeds", "weight")
        integer(shock["weight"], at + ".weight", 1, 125000)
    claim = fields(plan["claim"], "claim", "action", "active", "clear", "overflow", "fixed", "adaptive")
    integer(claim["action"], "claim.action", 0, len(s["admit"]) - 1)
    array(claim["active"], "claim.active", len(shocks), len(shocks))
    for key in ("clear", "overflow"):
        probability(claim[key], "claim." + key)
    for key in ("fixed", "adaptive"):
        if type(claim[key]) is not bool:
            raise ValueError(f"claim.{key}: state true or false for indefinite containment")
    return s, claim


def capacities(s, expected, request, checks):
    available = []
    for i, shock in enumerate(s["shocks"]):
        graph = dict(kind="threshold", version=1, thresholds=s["thresholds"], weights=s["weights"],
                     seeds=shock["seeds"])
        problem = dict(system=graph, claim={"active": expected[i]})
        try:
            result = replay("trace-cascades", problem, request)
        except ValueError as error:
            raise ValueError(f"shock {i} (system.shocks[{i}], claim.active[{i}]): {error}") from error
        checks[f"shock-{i}"] = result
        if result["status"] == "unresolved":
            return None
        lost = sum(s["loss"][j] for j in result["details"]["active"])
        available.append(max(0, s["capacity"] - lost))
    if len({r["checker_sha256"] for r in checks.values()}) != 1:
        raise ValueError("shock checker changed during replay. Restore a single installation")
    return available


def transition(q, d, rate, served, compose, request):
    system = dict(version=1, kind="linear", inputs=[rate, served], stocks=[q],
                  delays=[{"signal": 0, "value": d}], signals=[[1, 0, 0, 0, 0]],
                  next=[[0, -1, 1, 1, 0]], boundary=[1, -1])
    claim = dict(solution="unique", conserved=True, next=[q + d - served], delays=[rate], signals=[rate])
    status, details = compose(dict(system=system, claim=claim), request)
    if status != "verified":
        raise ValueError(f"queue transition {q, d, rate, served}: inspect composition and delay accounting")
    return int(details["next"][0]), int(details["delays"][0])


def build(s, available, request):
    compose, digest = load_checker("compose-dynamical-systems")
    width = max(s["admit"]) + 1
    sink = (s["limit"] + 1) * width
    start = s["initial"][0] * width + s["initial"][1]
    scale = sum(shock["weight"] for shock in s["shocks"])
    rows, branches = [], []
    for x in range(sink):
        q, d = divmod(x, width)
        options = []
        for a, rate in enumerate(s["admit"]):
            weights = [0] * (sink + 1)
            for i, cap in enumerate(available):
                served = min(q + d, cap)
                waiting, pending = transition(q, d, rate, served, compose, request)
                y = sink if waiting > s["limit"] else waiting * width + pending
                weights[y] += s["shocks"][i]["weight"]
                branches.append([x, a, i, served, waiting, pending, y])
            options.append(dict(action=a, weights=weights, reward=0))
        rows.append(options)
    rows.append([dict(action=a, weights=[0] * sink + [scale], reward=0) for a in range(len(s["admit"]))])
    law = dict(version=1, kind="chain", labels=[0] * sink + [1], scale=scale, rows=rows)
    composition = dict(status="verified", skill="compose-dynamical-systems", checker_sha256=digest,
                       branches=len(branches), branches_sha256=system_digest(branches),
                       columns=["state", "action", "shock", "served", "waiting", "pending", "destination"],
                       initial_branches=[b for b in branches if b[0] == start])
    return law, composition, width, sink, start


def study(plan, request):
    s, claim = inputs(plan, request)
    checks = {}
    report = dict(skill="resilience", scope="delayed review queue under independent shocks and support game",
                  system_sha256=system_digest(s), checks=checks)
    available = capacities(s, claim["active"], request, checks)
    if available is None:
        return dict(report, status="unresolved", reason="Resolve every shock closure before deriving capacity")
    law, checks["balance"], width, sink, start = build(s, available, request)
    digest = system_digest(law)
    report.update(capacities=available, chain=law, chain_sha256=digest, width=width, overflow=sink, initial=start)
    action = claim["action"]
    for key, targets in (("clear", list(range(width))), ("overflow", [sink])):
        event = dict(action=action, initial=start, targets=targets, hit=claim[key])
        checks[key] = replay("analyze-stochastic-dynamics", dict(system=law, claim=event), request)
    for key in ("fixed", "adaptive"):
        game = dict(initial=[start], safe=list(range(sink)), possible=claim[key])
        if key == "fixed":
            game["action"] = action
        checks[key] = replay("verify-system-viability", dict(system=law, claim=game), request)
    derived = [checks[k] for k in ("clear", "overflow", "fixed", "adaptive")]
    if (any(r["system_sha256"] != digest for r in derived)
            or len({r["model_sha256"] for r in derived}) != 1
            or checks["fixed"]["checker_sha256"] != checks["adaptive"]["checker_sha256"]
            or checks["clear"]["checker_sha256"] != checks["overflow"]["checker_sha256"]):
        raise ValueError("derived models or checkers changed during study. Restore a single installation")
    statuses = {c["status"] for c in checks.values()}
    if "contract" in plan and "unresolved" in statuses:
        report["contract"] = dict(status="unresolved", action=action)
    elif "contract" in plan:
        required = Fraction(plan["contract"]["min_clear"])
        clears = Fraction(checks["clear"]["details"]["hit"]) >= required
        contained = checks["fixed"]["details"]["possible"]
        status = "verified" if clears and contained else "refuted"
        report["contract"] = dict(status=status, action=action, meets_min_clear=clears, contained=contained)
        statuses.add(status)
    report["status"] = "refuted" if "refuted" in statuses else "unresolved" if "unresolved" in statuses else "verified"
    return report
