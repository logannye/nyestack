"""Check a finite scalar reflection form and exhibit a negative direction if one exists."""

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import sys


MAX_BYTES = 65536
MAX_TIMES = 8
MAX_TIME = 1_000_000
REQUIRED = {"times", "correlator"}


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {ascii(key)[:60]}. Keep one value per key")
        obj[key] = value
    return obj


def rational(value, path):
    if type(value) is int and abs(value) < 10**18:
        return F(value)
    if type(value) is str and re.fullmatch(r"-?[0-9]{1,18}(/[1-9][0-9]{0,17})?", value):
        return F(value)
    raise ValueError(f"{path} needs an exact integer or rational string like '-2/3' "
                     "with a positive denominator and up to 18 digits per part")


def parse(data):
    if type(data) is not dict or REQUIRED - data.keys():
        raise ValueError("input needs an object with both times and correlator")
    extra = data.keys() - REQUIRED
    if extra:
        raise ValueError(f"input has unknown field {ascii(min(extra))[:60]}. Remove it or check its spelling")
    times = data["times"]
    if type(times) is not list or not 1 <= len(times) <= MAX_TIMES:
        raise ValueError(f"times needs a list of 1 through {MAX_TIMES} positive time indices")
    for i, t in enumerate(times):
        if type(t) is not int or not 1 <= t <= MAX_TIME:
            raise ValueError(f"times[{i}] needs an integer from 1 through {MAX_TIME}")
        if i and t <= times[i-1]:
            raise ValueError(f"times[{i}] breaks strict order. Supply distinct indices in increasing order")

    samples = data["correlator"]
    if type(samples) is not dict:
        raise ValueError("correlator needs an object keyed by decimal time sums")
    values = {}
    for t in sorted({a + b for a in times for b in times}):
        if str(t) not in samples:
            raise ValueError(f"correlator is missing time sum {t}. Supply C({t}) under key '{t}'")
        values[t] = rational(samples[str(t)], f"correlator['{t}']")
    unused = samples.keys() - {str(t) for t in values}
    if unused:
        raise ValueError(f"correlator key {ascii(min(unused))[:60]} is unused. Keep only time sums")
    return times, [[values[a + b] for b in times] for a in times]


def violation(matrix, vector):
    value = sum(x * y * hij for x, row in zip(vector, matrix) for y, hij in zip(vector, row))
    if value >= 0:
        raise ArithmeticError("negative witness failed verification in the original coordinates")
    return dict(result="violated", witness=list(map(str, vector)), quadratic_form=str(value))


def check(matrix):
    """Carry the original coordinates of each remaining vector through elimination."""
    n = len(matrix)
    basis = [[F(int(i == j)) for j in range(n)] for i in range(n)]
    gram = [row[:] for row in matrix]
    rank = 0
    for i in range(n):
        p = gram[i][i]
        if p < 0:
            return violation(matrix, basis[i])
        if p == 0:
            for j in range(i + 1, n):
                b = gram[i][j]
                if b:
                    factor = -(gram[j][j] + 1) / (2 * b)
                    vector = [factor * x + y for x, y in zip(basis[i], basis[j])]
                    return violation(matrix, vector)
            continue
        rank += 1
        for j in range(i + 1, n):
            factor = gram[j][i] / p
            basis[j] = [y - factor * x for x, y in zip(basis[i], basis[j])]
            for k in range(i + 1, n):
                gram[j][k] -= factor * gram[i][k]
    return dict(result="positive_semidefinite", rank=rank, nullity=n-rank)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 JSON file or - for standard input")
    args = parser.parse_args()
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.file).open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError(f"input exceeds {MAX_BYTES} bytes. Supply one smaller example")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_int=lambda s: int(s) if len(s) <= 19 else None,
                          parse_float=lambda s: None, parse_constant=lambda s: None)
        times, matrix = parse(data)
    except (ValueError, RecursionError, OSError) as exc:
        print(f"{ascii(args.file)[:100]} {exc}. Check the UTF-8 JSON against examples/example.json "
              "and rerun reflection.py", file=sys.stderr)
        return 2
    report = dict(scope="finite_scalar_reflection_form", **check(matrix), times=times,
                  input_sha256=hashlib.sha256(raw).hexdigest())
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
