"""Decide whether a regulator can succeed using only the observations available before action."""

from cybernetics import finite, linear, mv, show, vector
from science import array, fields, integer


class SearchLimit(Exception):
    """No decision is released without a complete, bounded certificate."""


def partitions(states, observe):
    groups = {}
    for state in sorted(states):
        groups.setdefault(observe[state], []).append(state)
    return [tuple(group) for group in groups.values()]


def safety_game(system, claim):
    fields(claim, "claim", "horizon", "possible")
    horizon = integer(claim["horizon"], "claim.horizon", 0, 32)
    safe = set(system.safe)
    decisions = {}

    def solve(belief, left):
        key = (belief, left)
        if key in decisions:
            return decisions[key][0]
        if len(decisions) >= 2048:
            raise SearchLimit("Exceeded 2048 belief and time pairs. Reduce the horizon or state space.")
        decisions[key] = None
        bad = next((s for s in belief if s not in safe), None)
        if bad is not None:
            decisions[key] = False, {"unsafe": bad}, []
            return False
        if left == 0:
            decisions[key] = True, {}, []
            return True

        defeats = []
        for action in range(system.a):
            states = {t for s in belief for t in system.next[s][action]}
            successors = partitions(states, system.observe)
            for group in successors:
                if not solve(group, left - 1):
                    defeats.append(group)
                    break
            else:
                decisions[key] = True, {"action": action}, successors
                return True
        decisions[key] = False, {"replies": [system.observe[g[0]] for g in defeats]}, defeats
        return False

    roots = partitions(system.initial, system.observe)
    for root in roots:
        if not solve(root, horizon):
            roots = [root]
            possible = False
            break
    else:
        possible = True

    # Follow all observations for the winning action, or one losing observation per action.
    pending = [(b, horizon) for b in roots]
    rows = {}
    while pending:
        key = pending.pop()
        if key in rows:
            continue
        if len(rows) >= 512:
            raise SearchLimit("Certificate exceeds 512 rows. Reduce the horizon or state space.")
        belief, left = key
        _, step, children = decisions[key]
        rows[key] = dict(remaining=left, states=list(belief), observation=system.observe[belief[0]], **step)
        pending.extend((g, left - 1) for g in children)
    return {"possible": possible, "horizon": horizon, "evaluated": len(decisions),
            "policy" if possible else "obstruction": list(rows.values())}


def exceeds(values, limits):
    return next((i for i, (x, bound) in enumerate(zip(values, limits, strict=True)) if abs(x) > bound), None)


def linear_menu(system, claim):
    fields(claim, "claim", "cases", "menu", "possible")
    if system.delay != 0:
        raise ValueError("system.delay must be 0 for the one-step menu. Model stale observations as finite states.")
    controls = [vector(u, f"claim.menu[{i}]", system.m)
                for i, u in enumerate(array(claim["menu"], "claim.menu", 1, 32))]
    effect = [mv(system.B, u) for u in controls]
    observations = []
    forecasts = []
    for i, case in enumerate(array(claim["cases"], "claim.cases", 1, 64)):
        path = f"claim.cases[{i}]"
        fields(case, path, "x", "v")
        x = vector(case["x"], path + ".x", system.n)
        v = vector(case["v"], path + ".v", system.p)
        for name, values, limits in (("x", x, system.state), ("v", v, system.noise)):
            j = exceeds(values, limits)
            if j is not None:
                raise ValueError(f"{path}.{name}[{j}] exceeds the system box. Supply an admissible case.")
        observations.append(tuple(a + b for a, b in zip(mv(system.C, x), v, strict=True)))
        forecasts.append(mv(system.A, x))

    def blocker(cases, index):
        axis = exceeds(controls[index], system.action)
        if axis is not None:
            return {"action_axis": axis}
        for case in cases:
            for i, (a, b) in enumerate(zip(forecasts[case], effect[index], strict=True)):
                center = a + b
                if abs(center) + system.disturbance[i] > system.state[i]:
                    w = system.disturbance[i] if center >= 0 else -system.disturbance[i]
                    return {"case": case, "state_axis": i, "w": str(w), "next": str(center + w)}
        return None

    policy = []
    for group in partitions(range(len(observations)), observations):
        row = {"cases": list(group), "observation": show(list(observations[group[0]]))}
        defeats = []
        for index in range(len(controls)):
            failure = blocker(group, index)
            if failure is None:
                policy.append(dict(row, action=index))
                break
            defeats.append(failure)
        else:
            return {"possible": False, "obstruction": dict(row, blockers=defeats)}
    return {"possible": True, "policy": policy}


def check(problem, evidence):
    fields(problem, "problem", "system", "claim")
    fields(evidence, "evidence", "search")
    if evidence["search"] is not True:
        raise ValueError("evidence.search must be true to recompute the regulation decision")
    system, claim = problem["system"], problem["claim"]
    if not isinstance(claim, dict) or type(claim.get("possible")) is not bool:
        raise ValueError("claim.possible must be true or false")
    if isinstance(system, dict) and system.get("kind") == "finite":
        try:
            result = safety_game(finite(system), claim)
        except SearchLimit as limit:
            return "unresolved", {"reason": str(limit)}
    else:
        result = linear_menu(linear(system), claim)
    if claim["possible"] != result["possible"]:
        return "refuted", dict(result, reason="The computed regulation decision contradicts claim.possible.")
    return "verified", result
