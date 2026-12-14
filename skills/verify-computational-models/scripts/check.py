"""Check a finite-horizon reachability limit over all choices in a rational decision process."""

from fractions import Fraction

from science import array, fields, integer, rational


def check(problem, evidence):
    fields(problem, "problem", "actions", "initial", "targets", "horizon", "denominator", "ceiling")
    actions = array(problem["actions"], "actions", 1, 32)
    size = len(actions)
    start = integer(problem["initial"], "initial", 0, size - 1)
    horizon = integer(problem["horizon"], "horizon", 0, 128)
    scale = integer(problem["denominator"], "denominator", 1, 10**6)
    ceiling = rational(problem["ceiling"], "ceiling")
    if not 0 <= ceiling <= 1:
        raise ValueError("ceiling: supply a probability in [0,1]")
    targets = array(problem["targets"], "targets", 1, size)
    for index, state in enumerate(targets):
        integer(state, f"targets[{index}]", 0, size - 1)
    if len(set(targets)) != len(targets):
        raise ValueError("targets: remove duplicate states")
    for s, options in enumerate(actions):
        for a, weights in enumerate(array(options, f"actions[{s}]", 1, 8)):
            path = f"actions[{s}][{a}]"
            for j, weight in enumerate(array(weights, path, size, size)):
                integer(weight, f"{path}[{j}]", 0, scale)
            if sum(weights) != scale:
                raise ValueError(f"{path}: use transition weights summing to {scale}")
    fields(evidence, "evidence", "policy")
    policy = array(evidence["policy"], "policy", horizon, horizon)
    maximum = fixed = [int(s in targets) for s in range(size)]
    denominator = 1
    optimizer = []
    for i, row in enumerate(policy):
        array(row, f"policy[{i}]", size, size)
        denominator *= scale
        best_values, fixed_values, choices = [], [], []
        for s, options in enumerate(actions):
            chosen = integer(row[s], f"policy[{i}][{s}]", 0, len(options) - 1)
            if s in targets:
                best_values.append(denominator)
                fixed_values.append(denominator)
                choices.append(0)
                continue
            values = [sum(w * v for w, v in zip(weights, maximum)) for weights in options]
            best_values.append(max(values))
            choices.append(values.index(best_values[-1]))
            fixed_values.append(sum(w * v for w, v in zip(options[chosen], fixed)))
        maximum, fixed = best_values, fixed_values
        optimizer.append(choices)
    worst = Fraction(maximum[start], denominator)
    attained = Fraction(fixed[start], denominator)
    details = {"maximum": str(worst), "submitted": str(attained), "ceiling": str(ceiling),
               "horizon": horizon, "maximizing_policy": optimizer}
    if worst > ceiling:
        return "refuted", dict(details, reason="A policy reaches the target above the stated ceiling.")
    if attained != worst:
        return "unresolved", dict(details, reason="The submitted policy misses the computed maximum.")
    return "verified", details
