"""Enclose the spectrum and observable weight of a finite rational Hermitian matrix."""

import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re
import sys


MAX_BYTES = 65536
MAX_N = 8
REQUIRED = {"hamiltonian", "vector", "cutoff", "shift"}
OPTIONAL = {"vacuum", "ground_energy", "bits"}


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {ascii(key)[:70]}. Keep one value per field")
        obj[key] = value
    return obj


def rational(value, path):
    if type(value) is int and abs(value) < 10**9:
        return F(value)
    if type(value) is str and re.fullmatch(r"-?[0-9]{1,9}(/[1-9][0-9]{0,8})?", value):
        return F(value)
    raise ValueError(f"{path} needs an integer or rational string like '-2/3' with at most nine digits per part")


def block(row, n, path):
    if type(row) is not list or len(row) != n:
        raise ValueError(f"{path} needs exactly {n} entries")
    real, imag = [], []
    for j, z in enumerate(row):
        at = f"{path}[{j}]"
        if type(z) is list:
            if len(z) != 2:
                raise ValueError(f"{at} needs a scalar or [real, imaginary]")
            real.append(rational(z[0], at + "[0]"))
            imag.append(rational(z[1], at + "[1]"))
        else:
            real.append(rational(z, at))
            imag.append(F(0))
    return real + imag


def times_i(v):
    n = len(v) // 2
    return [-x for x in v[n:]] + v[:n]


def scale(values, path):
    d = math.lcm(*(x.denominator for x in values))
    if d.bit_length() > 64:
        raise ValueError(f"{path} needs a common denominator below 2^64. Use compatible rational scales")
    return d


def parse(data):
    if type(data) is not dict:
        raise ValueError(f"input needs a JSON object with {sorted(REQUIRED)}")
    if REQUIRED - data.keys():
        raise ValueError(f"input needs missing fields {sorted(REQUIRED - data.keys())}")
    unknown = data.keys() - REQUIRED - OPTIONAL
    if unknown:
        raise ValueError(f"input has unexpected field {ascii(min(unknown))[:70]}. Remove it or check its spelling")
    bits = data.get("bits", 24)
    if type(bits) is not int or not 1 <= bits <= 64:
        raise ValueError("bits needs an integer from 1 through 64")
    cutoff = rational(data["cutoff"], "cutoff")
    shift = rational(data["shift"], "shift")
    if cutoff < 0 or shift <= 0:
        raise ValueError("use cutoff >= 0 and shift > 0 in the same energy units")
    h = data["hamiltonian"]
    if type(h) is not list or not 1 <= len(h) <= MAX_N:
        raise ValueError(f"hamiltonian needs a square matrix with 1 through {MAX_N} rows")
    n = len(h)
    energy = rational(data.get("ground_energy", 0), "ground_energy")
    rows = [block(row, n, f"hamiltonian[{j}]") for j, row in enumerate(h)]
    top = [v[:n] + [-x for x in v[n:]] for v in rows]
    matrix = top + [times_i(v) for v in top]
    for i, row in enumerate(matrix):
        row[i] -= energy
        for j in range(i):
            if row[j] != matrix[j][i]:
                raise ValueError(f"hamiltonian[{i % n}][{j % n}] violates Hermiticity. "
                                 "Use conjugate entries across the diagonal and a real diagonal")
    d = scale([x for row in matrix for x in row], "hamiltonian minus ground_energy")
    matrix = [[int(x * d) for x in row] for row in matrix]
    v = block(data["vector"], n, "vector")
    scale(v, "vector")
    original = dot(v, v)
    if "vacuum" in data:
        omega = block(data["vacuum"], n, "vacuum")
        scale(omega, "vacuum")
        length = dot(omega, omega)
        if not length or any(apply(matrix, omega)):
            raise ValueError("vacuum needs a nonzero eigenvector at ground_energy")
        for axis in (omega, times_i(omega)):
            component = dot(axis, v) / length
            v = [x - component * y for x, y in zip(v, axis)]
    unit = math.lcm(*(x.denominator for x in v))
    u = [int(x * unit) for x in v]
    return matrix, d, u, unit, original, energy, cutoff, shift, bits


def dot(v, w):
    return sum(x * y for x, y in zip(v, w))


def apply(matrix, vector):
    return [dot(row, vector) for row in matrix]


def characteristic(matrix):
    """Newton identities on the integer realification. Each trace occurs twice."""
    powers = matrix
    coefficients = [1]
    traces = []
    n = len(matrix) // 2
    for k in range(1, n + 1):
        traces.append(sum(row[i] for i, row in enumerate(powers)) // 2)
        coefficients.append(-dot(coefficients, traces[::-1]) // k)
        if k < n:
            powers = [apply(matrix, row) for row in powers]
    return coefficients


def divide(a, b):
    remainder = [F(x) for x in a]
    quotient = []
    while len(remainder) >= len(b):
        factor = remainder[0] / b[0]
        quotient.append(factor)
        for i, c in enumerate(b):
            remainder[i] -= factor * c
        remainder.pop(0)
    while remainder and not remainder[0]:
        remainder.pop(0)
    return quotient, remainder


def reduce_ratio(numerator, denominator):
    """Cancel common factors so each remaining pole represents one visible level."""
    a, b = denominator, numerator
    while b:
        _, remainder = divide(a, b)
        a, b = b, remainder
    common = [F(x) / a[0] for x in a]
    top, _ = divide(numerator, common)
    bottom, _ = divide(denominator, common)
    return [int(x) for x in top], [int(x) for x in bottom]


def resolvent(matrix, u, poly):
    """Return the reduced ratio for uᵀ(xI−A)⁻¹u, in descending powers."""
    if not any(u):
        return [], [1]
    state = u
    moments = []
    numerator = []
    for _ in poly[1:]:
        moments.append(dot(u, state))
        numerator.append(dot(poly, moments[::-1]))
        state = apply(matrix, state)
    return reduce_ratio(numerator, poly)


def derivative(poly):
    return [i * c for i, c in zip(range(len(poly) - 1, 0, -1), poly)]


def translated(poly, x):
    """Return d^n P((y + a)/d) for x = a/d."""
    shifted = [c * x.denominator**i for i, c in enumerate(poly)]
    if x:
        for stop in range(len(poly), 1, -1):
            for j in range(1, stop):
                shifted[j] += x.numerator * shifted[j - 1]
    return shifted


def counts(poly, x):
    """Count roots strictly below x and equal to x, including multiplicities."""
    shifted = translated(poly, x)
    nonzero = [c for c in shifted if c]
    above = sum(a * b < 0 for a, b in zip(nonzero, nonzero[1:]))
    equal = 0
    while not shifted[-1]:
        shifted.pop()
        equal += 1
    return len(poly) - 1 - above - equal, equal


def bracket(poly, index, bound, bits):
    """Enclose the zero-based ordered root. Integer roots are hit exactly."""
    lo, hi = F(-bound), F(bound)
    for _ in range(bound.bit_length() + bits):
        mid = (lo + hi) / 2
        below, equal = counts(poly, mid)
        if index < below:
            hi = mid
        elif index >= below + equal:
            lo = mid
        else:
            return mid, mid
    return lo, hi


def spectrum(poly, bound, bits, d):
    _, distinct = reduce_ratio(derivative(poly), poly)
    bins = {}
    for index in range(len(poly) - 1):
        pair = bracket(poly, index, bound, bits)
        bins[pair] = bins.get(pair, 0) + 1
    result = []
    for (lo, hi), total in bins.items():
        levels = 1 if lo == hi else counts(distinct, hi)[0] - sum(counts(distinct, lo))
        result.append(dict(lower=str(lo / d), upper=str(hi / d), kind="point" if lo == hi else "open",
                           multiplicity=total, distinct_levels=levels))
    return result


def evaluate(poly, x):
    value = F(0)
    for c in poly:
        value = value * x + c
    return value


def enclosure(poly, lo, hi):
    a = b = F(0)
    for c in poly:
        products = (a * lo, a * hi, b * lo, b * hi)
        a, b = min(products) + c, max(products) + c
    return a, b


def atom(top, poles, index, bound, mass, bits):
    """Enclose a single residue as a fraction of retained spectral mass."""
    slope = derivative(poles)
    grid = 1 << (bits + 5)
    lower, upper = F(0), F(1)
    for extra in range(0, 257, 32):
        lo, hi = bracket(poles, index, bound, bits + extra)
        if lo == hi:
            exact = evaluate(top, lo) / evaluate(slope, lo) / mass
            return exact, exact
        width = (hi - lo) * lo.denominator
        a, b = enclosure(translated(slope, lo), 0, width)
        if a <= 0 <= b:
            continue
        values = enclosure(translated(top, lo), 0, width)
        ratios = [x / y / mass for x in values for y in (a, b)]
        lower = max(lower, F(math.floor(min(ratios) * grid), grid))
        upper = min(upper, F(math.ceil(max(ratios) * grid), grid))
        if (upper - lower) * grid <= 2:
            break
    return lower, upper


def band_fraction(top, poles, start, end, bound, mass, bits):
    count = len(poles) - 1
    use_tail = count - end < end - start
    indices = range(end, count) if use_tail else range(start, end)
    lower = upper = F(0)
    for index in indices:
        a, b = atom(top, poles, index, bound, mass, bits)
        lower += a
        upper += b
    upper = min(upper, F(1))
    return (1 - upper, 1 - lower) if use_tail else (lower, upper)


def interval(lo, hi):
    return dict(lower=str(lo), upper=str(hi))


def analyze(data):
    matrix, d, u, unit, original, energy, cutoff, shift, bits = parse(data)
    poly = characteristic(matrix)
    negative, kernel = counts(poly, 0)
    if negative:
        raise ValueError("hamiltonian has levels below ground_energy. Supply a valid lower bound")
    bound = 1 << max(sum(map(abs, row)) for row in matrix).bit_length()
    top, poles = resolvent(matrix, u, poly)
    single = "vacuum" in data
    start = 0 if single else counts(poles, 0)[1]
    removed_zero = evaluate(top, 0) / evaluate(derivative(poles), 0) if start else F(0)
    mass = dot(u, u) - removed_zero
    weight = mass / unit**2
    below, at = counts(poly, d * cutoff)
    removed = 1 if single else kernel
    before, seen_at = counts(poles, d * cutoff)
    end = before + seen_at
    edge = F(0)
    if seen_at and end > start:
        edge = evaluate(top, d * cutoff) / evaluate(derivative(poles), d * cutoff) / unit**2
    low = dict(cutoff=str(cutoff), multiplicity=below + at - removed,
               at_cutoff=at - removed if not cutoff else at, at_cutoff_weight=str(edge),
               visible_levels=end - start, weight=interval(0, 0), fraction=None)
    rayleigh = None
    if mass:
        a, b = band_fraction(top, poles, start, end, bound, mass, bits)
        low.update(fraction=interval(a, b), weight=interval(a * weight, b * weight),
                   fraction_precision_met=b - a <= F(1, 2**bits))
        rayleigh = str(dot(u, apply(matrix, u)) / mass / d)
    resol = -d * evaluate(top, -d * shift) / evaluate(poles, -d * shift)
    return dict(scope="finite-matrix", dimension=len(matrix) // 2, ground_energy=str(energy),
                vacuum_multiplicity=kernel, vacuum_policy="rank-one" if single else "full-kernel",
                removed_weight=str(original - weight), remaining_weight=str(weight),
                low_band=low, rayleigh=rayleigh, shift=str(shift),
                shifted_resolvent=str((resol - removed_zero / shift) / unit**2),
                eigenvalue_intervals=spectrum(poly, bound, bits, d))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 JSON input file or - for standard input")
    args = parser.parse_args()
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.file).open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError(f"input exceeds {MAX_BYTES} bytes. Supply one smaller matrix")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_int=lambda token: int(token) if len(token) <= 10 else None)
        report = analyze(data)
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, indent=2))
    except (ValueError, RecursionError, OSError) as exc:
        print(f"{ascii(args.file)} {exc}. Check the JSON against examples/example.json and rerun spectrum.py",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
