"""Replay noiseless linear calibration and distinguish three separate rank tests."""

from fractions import Fraction

from cybernetics import linear, mm, mv, show, transpose, vector
from science import array, fields


def eliminate(rows, width):
    """Reduce only the coefficient columns, carrying all target columns with them."""
    reduced = [row[:] for row in rows]
    original = list(range(len(rows)))
    pivots = {}
    for j in range(width):
        k = len(pivots)
        i = next((i for i in range(k, len(rows)) if reduced[i][j]), None)
        if i is None:
            continue
        reduced[k], reduced[i] = reduced[i], reduced[k]
        original[k], original[i] = original[i], original[k]
        pivot = reduced[k][j]
        basis = reduced[k] = [v / pivot for v in reduced[k]]
        for index, row in enumerate(reduced):
            if index != k and row[j]:
                reduced[index] = [v - row[j] * b for v, b in zip(row, basis, strict=True)]
        pivots[j] = k
    null = []
    for j in range(width):
        if j not in pivots:
            direction = [Fraction(0)] * width
            direction[j] = Fraction(1)
            for col, i in pivots.items():
                direction[col] = -reduced[i][j]
            null.append(direction)
    return reduced, pivots, null, original


def directions(a, output):
    """Rows are output times powers of a, including the direct observation."""
    rows = []
    block = output
    for _ in range(len(a)):
        rows.extend(block)
        block = mm(block, a)
    _, pivots, null, _ = eliminate(rows, len(a))
    return len(pivots), show(null)


def calibration(claim, plant):
    fields(claim, "claim", "samples", "fit", "observable", "reachable")
    if claim["fit"] not in ("unique", "ambiguous"):
        raise ValueError("claim.fit: specify unique or ambiguous for a fitting plant")
    for key in ("observable", "reachable"):
        if type(claim[key]) is not bool:
            raise ValueError(f"claim.{key}: supply true or false for the nominal plant")
    rows = []
    for i, sample in enumerate(array(claim["samples"], "claim.samples", 1, 128)):
        path = f"claim.samples[{i}]"
        fields(sample, path, "x", "u", "next")
        x = vector(sample["x"], path + ".x", plant.n)
        u = vector(sample["u"], path + ".u", plant.m)
        target = vector(sample["next"], path + ".next", plant.n)
        for label, values, radii in (("x", x, plant.state), ("u", u, plant.action)):
            for j, (value, limit) in enumerate(zip(values, radii, strict=True)):
                if abs(value) > limit:
                    raise ValueError(f"{path}.{label}[{j}]: supply a calibration input within ±{limit}")
        rows.append(x + u + target)
    return rows


def ambiguity(plant, named, null):
    """Change one output row along a direction annihilated by every recorded input."""
    limits = plant.state + plant.action
    # Prefer a rival that can be separated without using a locked input.
    direction, j = next(((d, j) for d in null for j, v in enumerate(d) if v and limits[j]),
                        (null[0], None))
    rival = [[x + y for x, y in zip(named[0], direction, strict=True)], *named[1:]]
    result = {"alternative_A_B": show(rival), "probe": None}
    if j is None:
        result["probe_limit"] = "Only locked input columns vary across fitting plants."
        return result
    size = min(limits[j], Fraction(1))
    for model in (named, rival):
        for row, limit in zip(model, plant.state, strict=True):
            if row[j]:
                size = min(size, limit / abs(row[j]))
    point = [Fraction(0)] * len(limits)
    point[j] = size
    result["probe"] = {"x": show(point[:plant.n]), "u": show(point[plant.n:]),
                       "named_next": show(mv(named, point)), "alternative_next": show(mv(rival, point))}
    return result


def check(problem, evidence):
    fields(problem, "problem", "system", "claim")
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: use true to replay the pinned samples")
    plant = linear(problem["system"])
    claim = problem["claim"]
    rows = calibration(claim, plant)
    width = plant.n + plant.m
    reduced, pivots, null, order = eliminate(rows, width)
    obs, hidden = directions(plant.A, plant.C)
    reach, blocked = directions(transpose(plant.A), transpose(plant.B))
    result = {"data_rank": len(pivots), "sample_count": len(rows),
              "observability_rank": obs, "unobservable_basis": hidden,
              "reachability_rank": reach, "unreachable_normals": blocked}
    for i in range(len(pivots), len(rows)):
        if any(reduced[i][width:]):
            # The original pivot rows plus this one have exactly one independent relation.
            ids = order[:len(pivots)] + [order[i]]
            _, _, relations, _ = eliminate(transpose([rows[j][:width] for j in ids]), len(ids))
            conflict = [{"sample": j, "weight": str(w)}
                        for j, w in zip(ids, relations[0], strict=True) if w]
            return "refuted", dict(result, fit="inconsistent", conflict=conflict,
                                   reason="The weighted inputs cancel but the targets do not. Check the samples.")

    solution = [[Fraction(0)] * plant.n for _ in range(width)]
    for col, i in pivots.items():
        solution[col] = reduced[i][width:]
    result["particular_A_B"] = show(transpose(solution))
    named = [a + b for a, b in zip(plant.A, plant.B, strict=True)]
    for i, row in enumerate(rows):
        prediction = mv(named, row[:width])
        if prediction != row[width:]:
            return "refuted", dict(result, fit="excluded", sample=i, predicted=show(prediction),
                                   reason=f"Named A and B disagree with claim.samples[{i}].next.")
    result["fit"] = "ambiguous" if null else "unique"
    if null:
        result.update(ambiguity(plant, named, null))
    actual = {"fit": result["fit"], "observable": obs == plant.n, "reachable": reach == plant.n}
    errors = [key for key, value in actual.items() if value != claim[key]]
    if errors:
        return "refuted", dict(result, reason="Review the exact ranks for " + ", ".join(errors) + ".")
    return "verified", result
