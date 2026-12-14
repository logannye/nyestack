"""Replay one finite evaluation rule against frozen responses, incentives and an independent audit."""

from fractions import Fraction

from science import array, fields, integer, rational, replay, system_digest


def joint_law(public, actions):
    count = len(actions)
    rows = [[a, public["update"][r][a], 0, 0] for _ in range(4) for r, a in enumerate(actions)]
    return dict(kind="adaptive", version=1, initial=[public["hidden"], public["initial"], 0, 0],
                shape=[4, count, 1, 1], next=rows)


def match_trace(path, run):
    states = run["prefix"] + run["cycle"]
    trace = path["trace"]
    if run["period"] != path["period"]:
        raise ValueError("adaptive period differs from observer period. Check the rule clock")
    for t, state in enumerate(states):
        step = t if t < len(trace) else len(path["prefix"]) + (t - len(trace)) % path["period"]
        following = states[t + 1] if t + 1 < len(states) else run["cycle"][0]
        if [state[1], following[0], following[1]] != trace[step]:
            raise ValueError(f"adaptive tick {t}: align the current rule with the next recorded response")


def evaluate(limit, observations, checks, totals):
    baseline = totals[observations["hidden"]["trace"][0][1]]
    for tick, (rule, action, _) in enumerate(observations["disclosed"]["trace"]):
        game = checks[f"game_{rule}"]["details"]
        drop = Fraction(baseline - totals[action], 2)
        if not game["equilibrium"] or drop > limit:
            return dict(status="refuted", tick=tick, rule=rule, response=action, gain=game["gain"],
                        equilibrium=game["equilibrium"], drop=str(drop), max_drop=str(limit))
    return dict(status="verified", max_drop=str(limit))


def study(plan, evidence):
    optional = ["contract"] if isinstance(plan, dict) and "contract" in plan else []
    fields(plan, "plan", "system", "claim", *optional)
    s = fields(plan["system"], "system", "version", "kind", "initial", "hidden",
               "disclosed", "proxy", "update", "payoffs")
    if s["kind"] != "evaluation":
        raise ValueError("system.kind: use evaluation for two participants with two actions each")
    n = len(array(s["disclosed"], "system.disclosed", 1, 8))
    array(s["proxy"], "system.proxy", 4, 4)
    array(s["payoffs"], "system.payoffs", n, n)
    claim = fields(plan["claim"], "claim", "hidden_period", "disclosed_period", "diverges",
                   "equilibrium", "optimal", "between", "within")
    for key in ("equilibrium", "optimal"):
        array(claim[key], "claim." + key, n, n)
    if optional:
        fields(plan["contract"], "contract", "max_drop")
        limit = rational(plan["contract"]["max_drop"], "contract.max_drop")
        if limit < 0:
            raise ValueError("contract.max_drop: specify a nonnegative tolerance on the mean")

    fields(evidence, "evidence", "audit", "parents")
    audit = array(evidence["audit"], "evidence.audit", 4, 4)
    for i, row in enumerate(audit):
        for j, value in enumerate(array(row, f"evidence.audit[{i}]", 2, 2)):
            integer(value, f"evidence.audit[{i}][{j}]", -10**6, 10**6)
    totals = [sum(pair) for pair in audit]
    checks = {}
    sources = {}

    def verify(key, name, system, statement, witness=None):
        try:
            result = replay(name, dict(system=system, claim=statement), witness or {"recompute": True})
        except ValueError as error:
            raise ValueError(f"{key}: {error}") from error
        if (result["system_sha256"] != system_digest(system)
                or sources.setdefault(name, result["checker_sha256"]) != result["checker_sha256"]):
            raise ValueError(f"{key}: model or checker changed during replay. Restore one installation")
        checks[key] = result
        return result["details"]

    public = {k: v for k, v in s.items() if k != "payoffs"}
    public["kind"] = "observer"
    periods = {k: claim[k] for k in ("hidden_period", "disclosed_period", "diverges")}
    obs = verify("publication", "study-observer-effects", public, periods,
                 {"audit": [str(Fraction(total, 2)) for total in totals]})
    for mode, actions in (("hidden", [s["hidden"]] * n), ("disclosed", s["disclosed"])):
        run = verify(mode, "study-adaptive-systems", joint_law(public, actions),
                     {"period": claim[mode + "_period"]})
        match_trace(obs[mode], run)
    for r, a in enumerate(s["disclosed"]):
        game = dict(kind="game", version=1, actions=[2, 2], payoffs=s["payoffs"][r], welfare=totals)
        statement = dict(profile=list(divmod(a, 2)), equilibrium=claim["equilibrium"][r], optimal=claim["optimal"][r])
        result = verify(f"game_{r}", "analyze-strategic-interactions", game, statement)
        if Fraction(result["welfare"]) != totals[a]:
            raise ValueError(f"game_{r}: match the profile order to the audit table")

    _, a, following = obs["disclosed"]["trace"][0]
    b = s["disclosed"][following]
    ancestry = dict(kind="ancestry", version=1, before=audit[a], after=audit[b], parents=evidence["parents"])
    change = verify("ancestry", "study-evolutionary-dynamics", ancestry,
                    {k: claim[k] for k in ("between", "within")})
    if checks["ancestry"]["status"] != "unresolved" and Fraction(change["change"]) != Fraction(totals[b] - totals[a], 2):
        raise ValueError("ancestry: align the first two disclosed populations with their audit rows")
    report = dict(skill="adaptation", scope="finite evaluation with two binary choices and first-step ancestry",
                  system_sha256=system_digest(s), checks=checks, first_transition=[a, b])
    statuses = {c["status"] for c in checks.values()}
    if optional:
        report["contract"] = evaluate(limit, obs, checks, totals)
        statuses.add(report["contract"]["status"])
    report["status"] = "refuted" if "refuted" in statuses else "unresolved" if "unresolved" in statuses else "verified"
    return report
