"""Certify a rational function's range on a closed interval by Bernstein subdivision."""

from science import array, fields, rational


def numbers(values, path, low, high):
    return [rational(v, f"{path}[{i}]")
            for i, v in enumerate(array(values, path, low, high))]


def bernstein(coefficients, degree, left, right):
    """Horner multiplication by left*(1-t)+right*t, elevating degree each time."""
    reverse = list(reversed(coefficients + [0] * (degree + 1 - len(coefficients))))
    row = [reverse[0]]
    for d, c in enumerate(reverse[1:], 1):
        row = [c + ((d - i) * left * a + i * right * b) / d
               for i, (a, b) in enumerate(zip(row + [0], [0] + row))]
    return row


def evaluate(coefficients, x):
    value = 0
    for coefficient in reversed(coefficients):
        value = x * value + coefficient
    return value


def check(problem, evidence):
    fields(problem, "problem", "numerator", "denominator", "domain", "range")
    fields(evidence, "evidence", "splits")
    p = numbers(problem["numerator"], "numerator", 1, 17)
    q = numbers(problem["denominator"], "denominator", 1, 17)
    a, b = numbers(problem["domain"], "domain", 2, 2)
    lo, hi = numbers(problem["range"], "range", 2, 2)
    if a >= b or lo > hi:
        raise ValueError("require domain[0] < domain[1] and range[0] <= range[1]")
    edges = [a, *numbers(evidence["splits"], "splits", 0, 64), b]
    cells = list(zip(edges, edges[1:]))
    if any(left >= right for left, right in cells):
        raise ValueError("use strictly increasing splits inside the open domain")

    degree = max(len(p), len(q)) - 1
    lower, upper = [], []
    gap = None
    for left, right in cells:
        for x in (left, (left + right) / 2, right):
            divisor = evaluate(q, x)
            if not divisor:
                return "refuted", {"reason": "zero denominator", "x": str(x)}
            value = evaluate(p, x) / divisor
            if not lo <= value <= hi:
                return "refuted", {"reason": "outside range", "x": str(x), "value": str(value)}

        den = bernstein(q, degree, left, right)
        cell = [str(left), str(right)]
        if den[0] * den[-1] < 0:
            return "refuted", {"reason": "denominator changes sign", "cell": cell}
        if min(den) <= 0 <= max(den):
            gap = {"reason": "denominator sign uncertain, subdivide this cell", "cell": cell}
            continue
        num = bernstein(p, degree, left, right)
        ratios = [n / d for n, d in zip(num, den)]
        lower.append(min(ratios))
        upper.append(max(ratios))
        if not gap and (lower[-1] < lo or upper[-1] > hi):
            gap = {"reason": "enclosure exceeds target, subdivide this cell", "cell": cell,
                   "cell_enclosure": [str(lower[-1]), str(upper[-1])]}
    if gap:
        return "unresolved", gap
    return "verified", {"enclosure": [str(min(lower)), str(max(upper))], "cells": len(cells)}
