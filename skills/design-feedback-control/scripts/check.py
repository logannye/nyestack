"""Synthesize an exact map or check a frozen discrete-time output feedback law."""

from fractions import Fraction
from math import gcd, lcm

from cybernetics import closed_loop, eye, linear, matrix, mm, show, sub
from science import fields


def characteristic(f):
    """Faddeev–LeVerrier in descending powers of z, including the leading one."""
    size = len(f)
    coeff = [Fraction(1)]
    block = eye(size)
    for order in range(1, size + 1):
        block = mm(f, block)
        coeff.append(-sum((block[i][i] for i in range(size)), Fraction()) / order)
        for i in range(size):
            block[i][i] += coeff[-1]
    return coeff


def failed_degree(coeff):
    """Return the first failing degree of the real Schur recursion, zero on success."""
    scale = lcm(*(v.denominator for v in coeff))
    poly = [int(v * scale) for v in coeff]
    while len(poly) > 1:
        first, last = poly[0], poly[-1]
        if abs(last) >= abs(first):
            return len(poly) - 1
        reduced = [first * x - last * y for x, y in zip(poly[:-1], reversed(poly[1:]), strict=True)]
        factor = gcd(*reduced)
        poly = [v // factor for v in reduced]
    return 0


def solve(rows, rhs):
    """Reduce [H | b | I] and return either a solution or a contradicting row combination."""
    cols = len(rows[0])
    work = [row + [value] + tag for row, value, tag in zip(rows, rhs, eye(len(rows)), strict=True)]
    pivots = []
    for col in range(cols):
        k = len(pivots)
        index = next((i for i in range(k, len(work)) if work[i][col]), None)
        if index is None:
            continue
        work[k], work[index] = work[index], work[k]
        pivot = work[k][col]
        work[k] = [v / pivot for v in work[k]]
        for i, row in enumerate(work):
            if i != k and row[col]:
                work[i] = [x - row[col] * y for x, y in zip(row, work[k], strict=True)]
        pivots.append(col)
    for row in work[len(pivots):]:
        if row[cols]:
            return None, row[cols + 1:]
    values = [Fraction(0)] * cols
    for i, col in enumerate(pivots):
        values[col] = work[i][cols]
    return values, None


def synthesize(s, target, feasible):
    rows = [[s.B[i][a] * s.C[b][j] for a in range(s.m) for b in range(s.p)]
            for i in range(s.n) for j in range(s.n)]
    rhs = [x for row in sub(s.A, target) for x in row]
    values, witness = solve(rows, rhs)
    if values is None:
        residual = sum(x * y for x, y in zip(witness, rhs, strict=True))
        if any(mm([witness], rows)[0]) or not residual:
            return "unresolved", {"reason": "Could not replay the inconsistent row. Check the elimination."}
        details = {"feasible": False, "weights": show(witness), "residual": str(residual)}
    else:
        gain = [values[i:i + s.p] for i in range(0, len(values), s.p)]
        actual = sub(s.A, mm(mm(s.B, gain), s.C))
        if actual != target:
            return "unresolved", {"reason": "Gain failed substitution. Check the design equation."}
        details = {"feasible": True, "gain": show(gain), "matrix": show(actual)}
    details["mode"] = "synthesize"
    if details["feasible"] != feasible:
        return "refuted", dict(details, reason="The exact map has the opposite feasibility verdict.")
    return "verified", details


def check(problem, evidence):
    fields(problem, "problem", "system", "claim")
    s = linear(problem["system"])
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to recompute the map from the system")
    claim = problem["claim"]
    if not isinstance(claim, dict) or claim.get("mode") not in ("synthesize", "verify"):
        raise ValueError("claim.mode: choose synthesize or verify")
    if claim["mode"] == "synthesize":
        fields(claim, "claim", "mode", "target", "feasible")
        if type(claim["feasible"]) is not bool:
            raise ValueError("claim.feasible: supply true or false")
        if s.delay:
            raise ValueError("system.delay: synthesis requires zero delay. Verify a delayed gain separately.")
        target = matrix(claim["target"], "claim.target", s.n, s.n)
        return synthesize(s, target, claim["feasible"])

    fields(claim, "claim", "mode", "target")
    size = s.n * (1 + s.delay)
    target = matrix(claim["target"], "claim.target", size, size)
    actual = closed_loop(s)
    coeff = characteristic(actual)
    failed = failed_degree(coeff)
    details = {"mode": "verify", "gain": show(s.K), "matrix": show(actual),
               "matches_target": actual == target, "characteristic": show(coeff), "stable": not failed}
    if actual != target:
        i, j = next((i, j) for i in range(size) for j in range(size) if actual[i][j] != target[i][j])
        return "refuted", dict(details, reason=f"claim.target[{i}][{j}] differs from {actual[i][j]}. "
                               "Check the gain, sign and sample delay.")
    if failed:
        return "refuted", dict(details, failed_degree=failed,
                               reason="The nominal map has a root on or outside the unit circle.")
    return "verified", details
