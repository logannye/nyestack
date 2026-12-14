"""Check pure unilateral gains and the separate social objective in a finite game."""

from itertools import product
from math import prod

from science import array, fields, integer, rational


MAX_PROFILES = 4096


def incentives(actions, payoffs, profile):
    baseline = payoffs[profile]
    gains = [0] * len(actions)
    count = 0
    best = 0
    witness = None
    for i, size in enumerate(actions):
        for action in range(size):
            if action == profile[i]:
                continue
            alternative = profile[:i] + (action,) + profile[i + 1:]
            value = payoffs[alternative][i]
            gain = value - baseline[i]
            count += 1
            gains[i] = max(gains[i], gain)
            if gain > best:
                best = gain
                witness = dict(player=i, action=action, before=str(baseline[i]), after=str(value))
    return dict(equilibrium=best == 0, gain=str(best), gains=list(map(str, gains)),
                deviations=count, witness=witness)


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to check every unilateral change and social outcome")
    system = fields(problem["system"], "system", "version", "kind", "actions", "payoffs", "welfare")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "game":
        raise ValueError('system.kind: supply "game" for a finite normal form game')
    actions = array(system["actions"], "system.actions", 2, 8)
    for i, size in enumerate(actions):
        integer(size, f"system.actions[{i}]", 1, 64)
    n = len(actions)
    total = prod(actions)
    if total > 8192:
        raise ValueError("system.actions: supply a game with at most 8192 joint profiles")

    claim = fields(problem["claim"], "claim", "profile", "equilibrium", "optimal")
    for key in ("equilibrium", "optimal"):
        if type(claim[key]) is not bool:
            raise ValueError(f"claim.{key}: supply true or false")
    profile = tuple(array(claim["profile"], "claim.profile", n, n))
    for i, action in enumerate(profile):
        integer(action, f"claim.profile[{i}]", 0, actions[i] - 1)

    rows = array(system["payoffs"], "system.payoffs", total, total)
    objective = array(system["welfare"], "system.welfare", total, total)
    payoffs, welfare = {}, {}
    for k, joint in enumerate(product(*map(range, actions))):
        path = f"system.payoffs[{k}]"
        row = array(rows[k], path, n, n)
        values = [rational(x, f"{path}[{i}]") for i, x in enumerate(row)]
        score = rational(objective[k], f"system.welfare[{k}]")
        if total <= MAX_PROFILES:
            payoffs[joint] = values
            welfare[joint] = score
    if total > MAX_PROFILES:
        return "unresolved", {
            "profiles": total,
            "reason": f"Game exceeds {MAX_PROFILES} stored profiles. Replay the full game with a larger budget."
        }

    details = incentives(actions, payoffs, profile)
    optimum = max(welfare, key=welfare.get)
    details.update(profiles=total, welfare=str(welfare[profile]), optimal=welfare[profile] == welfare[optimum],
                   social_optimum=dict(profile=list(optimum), welfare=str(welfare[optimum])))
    matched = all(claim[key] == details[key] for key in ("equilibrium", "optimal"))
    return ("verified" if matched else "refuted"), details
