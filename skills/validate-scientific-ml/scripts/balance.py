"""Bound the deployed finite-volume discrepancy under one exact total. Read a small study on stdin."""

from fractions import Fraction
import json
import sys


def distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key {ascii(key)[:80]}. Keep one field per quantity")
        result[key] = value
    return result


def number(token):
    if len(token) > 48 or "e" in token.lower():
        raise ValueError("Use finite JSON numbers of at most 48 characters without exponents")
    return Fraction(token)


def vector(study, key, n):
    items = study[key]
    if type(items) is not list or len(items) != n:
        raise ValueError(f"{key} must contain one number for each of the {n} cells")
    for i, x in enumerate(items):
        if type(x) is not Fraction:
            raise ValueError(f"{key}[{i}] requires a JSON number")
        if key == "volumes" and x <= 0:
            raise ValueError(f"{key}[{i}] must be positive")
        if key in ("radii", "predicted") and x < 0:
            raise ValueError(f"{key}[{i}] must be nonnegative")
    return items


def extremum(deployed, lower, upper, total):
    """For equal total mass, half L1 is the largest excess over a subset of cells."""
    n = len(lower)
    best = -1
    for mask in range(1 << n):
        inside = [i for i in range(n) if mask & (1 << i)]
        outside = [i for i in range(n) if not mask & (1 << i)]
        minimum = max(sum(lower[i] for i in inside), total - sum(upper[i] for i in outside))
        excess = sum(deployed[i] for i in inside) - minimum
        if excess > best:
            best, order = excess, outside + inside
    witness = lower.copy()
    remaining = total - sum(witness)
    for i in order:
        add = min(remaining, upper[i] - witness[i])
        witness[i] += add
        remaining -= add
    if remaining or sum(abs(x - y) for x, y in zip(witness, deployed)) != 2 * best:
        raise ArithmeticError("Extremum witness does not reproduce the bound")
    return best, witness


def check(study):
    required = {"volumes", "coarse", "fine", "radii", "predicted", "total", "tolerance", "refinement", "order"}
    if type(study) is not dict or set(study) not in (required, required | {"reported_centers"}):
        raise ValueError(f"Supply exactly {sorted(required)} and optionally reported_centers")
    if type(study["volumes"]) is not list or not 1 <= len(study["volumes"]) <= 12:
        raise ValueError("Supply volumes for 1 to 12 aligned cells")
    n = len(study["volumes"])
    for key, lo, hi in (("refinement", 2, 8), ("order", 1, 6)):
        x = study[key]
        if type(x) is not Fraction or x.denominator != 1 or not lo <= x <= hi:
            raise ValueError(f"{key} requires an integer in [{lo}, {hi}]")
    total, tolerance = study["total"], study["tolerance"]
    if type(total) is not Fraction or total <= 0:
        raise ValueError("total must be positive")
    if type(tolerance) is not Fraction or tolerance < 0:
        raise ValueError("tolerance must be nonnegative")
    factor = study["refinement"] ** int(study["order"])
    volume, coarse, fine, radii, raw = [vector(study, k, n) for k in
                                       ("volumes", "coarse", "fine", "radii", "predicted")]
    centers = [v * (factor * f - c) / (factor - 1) for v, c, f in zip(volume, coarse, fine)]
    if "reported_centers" in study:
        for i, x in enumerate(vector(study, "reported_centers", n)):
            if x != centers[i]:
                raise ValueError(f"reported_centers[{i}] differs from {centers[i]}. Recompute before rounding")
    lower = [max(0, x - v * r) for x, v, r in zip(centers, volume, radii)]
    upper = [x + v * r for x, v, r in zip(centers, volume, radii)]
    for i, (low, high) in enumerate(zip(lower, upper)):
        if high < low:
            raise ValueError(f"Cell {i} has no feasible mass. Check its densities and radius")
    if not sum(lower) <= total <= sum(upper):
        raise ValueError("total lies outside the possible mass range. Check the reference and radii")
    mass = [x * v for x, v in zip(raw, volume)]
    scale = sum(mass)
    if not scale:
        raise ValueError("predicted integrates to zero. Supply a positive raw mass before rescaling")
    deployed = [x * total / scale for x in mass]
    worst, witness = extremum(deployed, lower, upper, total)
    return dict(centers=list(map(str, centers)), lower=list(map(str, lower)), upper=list(map(str, upper)),
                deployed=list(map(str, deployed)), witness=list(map(str, witness)),
                worst=str(worst), certified=worst <= tolerance)


def main():
    try:
        raw = sys.stdin.buffer.read(65537)
        if len(raw) > 65536:
            raise ValueError("Use a UTF-8 study of at most 64 KiB")
        data = json.loads(raw.decode("utf-8"), parse_int=number, parse_float=number,
                          parse_constant=number, object_pairs_hook=distinct)
        report = check(data)
    except (ArithmeticError, OSError, ValueError, RecursionError) as error:
        print(f"Balance check failed at stdin. {error}. Repair the input using references/balance.md and rerun.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
