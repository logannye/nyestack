"""Test whether two families of Hermitian matrices define two nontrivial tensor factors."""

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import sys


MAX_BYTES = 65536
MAX_N = 6
MAX_GENERATORS = 8


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {ascii(key)[:64]}. Keep one value per field")
        obj[key] = value
    return obj


def rational(value, path):
    if type(value) is int and abs(value) < 10**9:
        return Fraction(value)
    if type(value) is str and re.fullmatch(r"-?[0-9]{1,9}(/[1-9][0-9]{0,8})?", value):
        return Fraction(value)
    raise ValueError(f"{path} needs an integer or rational string like '-2/3' with at most nine digits per part")


def scalar(value, path):
    if type(value) is not list:
        return rational(value, path), 0
    if len(value) != 2:
        raise ValueError(f"{path} needs a scalar or [real, imaginary]")
    return rational(value[0], path + "[0]"), rational(value[1], path + "[1]")


def matrix(rows, n, path):
    if type(rows) is not list or len(rows) != n:
        raise ValueError(f"{path} needs {n} rows in the same basis as left[0]")
    entries = []
    for i, row in enumerate(rows):
        if type(row) is not list or len(row) != n:
            raise ValueError(f"{path}[{i}] needs exactly {n} entries")
        entries.append([scalar(x, f"{path}[{i}][{j}]") for j, x in enumerate(row)])
        for j in range(i + 1):
            a, b = entries[j][i]
            if entries[i][j] != (a, -b):
                raise ValueError(f"{path}[{i}][{j}] violates Hermiticity. Use conjugate pairs and a real diagonal")
    scale = math.lcm(*(v.denominator for row in entries for pair in row for v in pair))
    if scale >= 2**32:
        raise ValueError(f"{path} needs a common denominator below 2^32. Use an exact rescaling")
    return [[(int(a * scale), int(b * scale)) for a, b in row] for row in entries], scale


def parse(data):
    if type(data) is not dict or set(data) != {"left", "right"}:
        raise ValueError("input needs exactly the fields 'left' and 'right' in a JSON object")
    for side in ("left", "right"):
        if type(data[side]) is not list or not 1 <= len(data[side]) <= MAX_GENERATORS:
            raise ValueError(f"{side} needs 1 through {MAX_GENERATORS} Hermitian matrices")
    first = data["left"][0]
    if type(first) is not list or not 1 <= len(first) <= MAX_N:
        raise ValueError(f"left[0] needs a square matrix with 1 through {MAX_N} rows")
    return [[matrix(rows, len(first), f"{side}[{i}]") for i, rows in enumerate(data[side])]
            for side in ("left", "right")]


def multiply(left, right):
    n = len(left)
    product = []
    for row in left:
        out = []
        for j in range(n):
            real = imag = 0
            for k, (a, b) in enumerate(row):
                c, d = right[k][j]
                real += a*c - b*d
                imag += a*d + b*c
            out.append((real, imag))
        product.append(out)
    return product


def commutator(product):
    """Recover AB - BA from AB when both inputs are Hermitian."""
    return [[(a - product[j][i][0], b + product[j][i][1]) for j, (a, b) in enumerate(row)]
            for i, row in enumerate(product)]


def hermitian_parts(product):
    yield [[(a + product[j][i][0], b - product[j][i][1]) for j, (a, b) in enumerate(row)]
           for i, row in enumerate(product)]
    yield [[(-b, a) for a, b in row] for row in commutator(product)]


def extend(pivots, vector):
    """Keep a real row basis by exact integer elimination in insertion order."""
    for col, pivot in pivots.items():
        if vector[col]:
            a, b = pivot[col], vector[col]
            vector = [a*x - b*y for x, y in zip(vector, pivot)]
            divisor = math.gcd(*vector)
            if divisor > 1:
                vector = [x // divisor for x in vector]
    for col, x in enumerate(vector):
        if x:
            pivots[col] = vector
            return True
    return False


def algebra_basis(generators, n):
    identity = [[(int(i == j), 0) for j in range(n)] for i in range(n)]
    basis = [identity]
    pivots = {}

    def independent(item):
        return extend(pivots, [v for row in item for pair in row for v in pair])

    independent(identity)
    cursor = 0
    while cursor < len(basis) and len(basis) < n*n:
        for generator in generators:
            for candidate in hermitian_parts(multiply(basis[cursor], generator)):
                if independent(candidate):
                    basis.append(candidate)
        cursor += 1
    return basis


def ambient_basis(n):
    for i in range(n):
        for j in range(i + 1):
            for a, b in ([(1, 0)] if i == j else [(1, 0), (0, 1)]):
                item = [[(0, 0)] * n for _ in range(n)]
                item[i][j], item[j][i] = (a, b), (a, -b)
                yield item


def commuting_dimension(basis, generators):
    """Nullity of X -> ([X,G])_G restricted to the supplied Hermitian basis."""
    pivots = {}
    for generator in generators:
        images = [commutator(multiply(item, generator)) for item in basis]
        for i in range(len(generator)):
            for j in range(i + 1):
                for part in ((1,) if i == j else (0, 1)):
                    extend(pivots, [image[i][j][part] for image in images])
        if len(pivots) == len(basis) - 1:
            break
    return len(basis) - len(pivots)


def dimensions(family, n):
    generators = [item for item, scale in family]
    basis = algebra_basis(generators, n)
    if len(basis) == n*n:
        return dict(algebra=n*n, commutant=1, center=1)
    return dict(algebra=len(basis), commutant=commuting_dimension(list(ambient_basis(n)), generators),
                center=commuting_dimension(basis, generators))


def obstruction(left, right):
    for p, (x, u) in enumerate(left):
        for q, (y, v) in enumerate(right):
            for i, row in enumerate(commutator(multiply(x, y))):
                for j, (a, b) in enumerate(row):
                    if a or b:
                        return dict(left=p, right=q, row=i, column=j,
                                    value=[str(Fraction(a, u*v)), str(Fraction(b, u*v))])
    return None


def analyze(data):
    left, right = parse(data)
    n = len(left[0][0])
    a, b, joint = [dimensions(family, n) for family in (left, right, left + right)]
    witness = obstruction(left, right)
    full = joint["algebra"] == n*n
    sizes = None
    if witness is None and full:
        sizes = [math.isqrt(side["algebra"]) for side in (a, b)]
    return dict(tensor_factors=sizes is not None and min(sizes) > 1, factor_dimensions=sizes,
                dimension=n, commute=witness is None, full_generation=full, witness=witness,
                left=a, right=b, joint=joint)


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
            raise ValueError(f"input exceeds {MAX_BYTES} bytes. Supply a smaller JSON object")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_int=lambda token: int(token) if len(token) <= 10 else None,
                          parse_float=lambda token: None, parse_constant=lambda token: None)
        report = dict(scope="finite-observable-algebras", result=analyze(data),
                      input_sha256=hashlib.sha256(raw).hexdigest())
        print(json.dumps(report, indent=2))
    except (ValueError, RecursionError, OSError) as exc:
        print(f"{ascii(args.file)[:100]} {str(exc)[:240]}. Check UTF-8 JSON against examples/example.json "
              "and rerun subsystems.py", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
