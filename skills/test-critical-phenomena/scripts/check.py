"""Compare a fixed crossover with finite-size sharpening on a reserved sweep."""

from fractions import Fraction

from science import array, fields, integer


def grid(system, key, count, low, high):
    path = "system." + key
    values = array(system[key], path, *count)
    seen = set()
    for i, value in enumerate(values):
        integer(value, f"{path}[{i}]", low, high)
        if key == "slopes":
            if value in seen:
                raise ValueError(f"{path}[{i}]: remove the repeated slope")
            seen.add(value)
        elif i and value <= values[i - 1]:
            raise ValueError(f"{path}[{i}]: supply strictly increasing values")
    return values


def validate_runs(evidence, n, m, minimum):
    fields(evidence, "evidence", "forward", "reverse")
    length = missing = None
    for direction, rows in evidence.items():
        path = "evidence." + direction
        for i, row in enumerate(array(rows, path, n, n)):
            for j, trace in enumerate(array(row, f"{path}[{i}]", m, m)):
                cell = f"{path}[{i}][{j}]"
                if length is None:
                    length = len(array(trace, cell, minimum, 64))
                for t, pair in enumerate(array(trace, cell, length, length)):
                    tick = f"{cell}[{t}]"
                    if pair is None:
                        missing = missing or tick
                        continue
                    cw, total = array(pair, tick, 2, 2)
                    integer(total, tick + "[1]", 1, 10**9)
                    integer(cw, tick + "[0]", 0, total)
    return missing


def fraction(trace, cutoff):
    clockwise, totals = zip(*trace[cutoff:])
    return Fraction(sum(clockwise), sum(totals))


def predict(g, slope, scale):
    z = g * slope * scale
    return (1 + z / (1 + abs(z))) / 2


def fit(training, controls, slopes, scales):
    losses = {}
    for slope in slopes:
        error = sum((predict(g, slope, scales[i]) - y) ** 2
                    for i, row in enumerate(training) for g, y in zip(controls, row))
        losses[slope] = error / (len(training) * len(controls))
    slope = min(slopes, key=lambda k: (losses[k], k))
    forecast = [predict(g, slope, scales[-1]) for g in controls]
    return forecast, dict(slope=slope, training_mse={str(k): str(v) for k, v in losses.items()},
                          forecast=list(map(str, forecast)))


def compare(rows, cutoff, sizes, controls, slopes):
    observations = [[fraction(trace, cutoff) for trace in row] for row in rows]
    report = dict(cutoff=cutoff, observations=[list(map(str, row)) for row in observations])
    losses = {}
    for family, scales in (("smooth", [Fraction(1)] * len(sizes)),
                           ("scaling", [Fraction(n, sizes[0]) for n in sizes])):
        forecast, model = fit(observations[:-1], controls, slopes, scales)
        loss = sum((p - y) ** 2 for p, y in zip(forecast, observations[-1])) / len(controls)
        losses[family] = loss
        report[family] = dict(model, reserved_mse=str(loss))
    report["winner"] = "tie" if losses["smooth"] == losses["scaling"] else min(losses, key=losses.get)
    return report


def check(problem, evidence):
    s = fields(problem["system"], "system", "version", "kind", "sizes", "controls", "slopes", "settle")
    integer(s["version"], "system.version", 1, 1)
    if s["kind"] != "sweep":
        raise ValueError("system.kind: use sweep for finite-size comparisons")
    sizes = grid(s, "sizes", (2, 8), 1, 10**6)
    controls = grid(s, "controls", (2, 9), -10000, 10000)
    if not controls[0] < 0 < controls[-1]:
        raise ValueError("system.controls: include both negative and positive controls")
    slopes = grid(s, "slopes", (1, 16), -10000, 10000)
    settle = grid(s, "settle", (2, 2), 0, 63)
    claim = fields(problem["claim"], "claim", "winner", "robust")
    if claim["winner"] not in ("smooth", "scaling", "tie"):
        raise ValueError("claim.winner: choose smooth, scaling or tie for the short forward sweep")
    if type(claim["robust"]) is not bool:
        raise ValueError("claim.robust: specify true or false for the same strict winner in all four runs")
    missing = validate_runs(evidence, len(sizes), len(controls), settle[1] + 1)
    if missing:
        return "unresolved", dict(missing=missing, reason="Recover the missing tick before replaying the sweeps.")

    protocols = {}
    for direction in ("forward", "reverse"):
        rows = evidence[direction]
        if direction == "reverse":
            rows = [row[::-1] for row in rows]
        for label, cutoff in zip(("short", "long"), settle):
            protocols[direction + "_" + label] = compare(rows, cutoff, sizes, controls, slopes)
    winner = protocols["forward_short"]["winner"]
    robust = winner != "tie" and all(p["winner"] == winner for p in protocols.values())
    actual = dict(winner=winner, robust=robust)
    return ("verified" if actual == claim else "refuted"), dict(
        **actual, reserved=protocols["forward_long"]["observations"][-1], protocols=protocols)
