"""Solve simultaneous linear ports and audit a synchronous stock update over the rationals."""

from fractions import Fraction

from science import array, fields, integer, rational


def vector(values, path, size=None):
    row = array(values, path, 0, 16) if size is None else array(values, path, size, size)
    return [rational(x, f"{path}[{i}]") for i, x in enumerate(row)]


def parse(system, claim):
    fields(system, "system", "version", "kind", "inputs", "stocks", "delays", "signals", "next", "boundary")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "linear":
        raise ValueError("system.kind: supply linear for a synchronous port system")
    inputs = vector(system["inputs"], "system.inputs")
    boundary = vector(system["boundary"], "system.boundary", len(inputs))
    stocks = vector(system["stocks"], "system.stocks")
    rows = array(system["signals"], "system.signals", 1, 16)
    sources, memory = [], []
    for i, slot in enumerate(array(system["delays"], "system.delays", 0, 16)):
        path = f"system.delays[{i}]"
        fields(slot, path, "signal", "value")
        sources.append(integer(slot["signal"], path + ".signal", 0, len(rows) - 1))
        memory.append(rational(slot["value"], path + ".value"))

    known = inputs + stocks + memory
    width = len(known) + len(rows)
    signals = [vector(row, f"system.signals[{i}]", width) for i, row in enumerate(rows)]
    updates = array(system["next"], "system.next", len(stocks), len(stocks))
    updates = [vector(row, f"system.next[{i}]", width) for i, row in enumerate(updates)]

    if not isinstance(claim, dict) or claim.get("solution") not in ("unique", "inconsistent", "underdetermined"):
        raise ValueError("claim.solution: choose unique, inconsistent or underdetermined")
    names = {"signals": len(rows), "next": len(stocks), "delays": len(memory)}
    optional = [k for k in (*names, "conserved") if k in claim] if claim["solution"] == "unique" else []
    fields(claim, "claim", "solution", *optional)
    expected = dict(claim)
    if "conserved" in expected and type(expected["conserved"]) is not bool:
        raise ValueError("claim.conserved: specify true for zero balance residual or false for a discrepancy")
    for key, size in names.items():
        if key in expected:
            expected[key] = list(map(str, vector(expected[key], "claim." + key, size)))
    return known, sources, signals, updates, boundary, expected


def limited(value):
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > 1024:
        raise OverflowError("Exact elimination or accounting exceeded 1024 bits. Reduce the model or precision burden.")
    return value


def dot(row, values):
    return limited(sum((a * b for a, b in zip(row, values, strict=True)), Fraction(0)))


def solve(signals, known):
    """Eliminate the signal columns in [I - D | B known | I], keeping row combinations."""
    n = len(signals)
    table = []
    for i, row in enumerate(signals):
        unit = [Fraction(int(i == j)) for j in range(n)]
        lhs = [unit[j] - row[len(known) + j] for j in range(n)]
        table.append(lhs + [dot(row[:len(known)], known)] + unit)
    pivots = {}
    for j in range(n):
        k = len(pivots)
        pivot = next((i for i in range(k, n) if table[i][j]), None)
        if pivot is None:
            continue
        table[k], table[pivot] = table[pivot], table[k]
        basis = table[k] = [limited(v / table[k][j]) for v in table[k]]
        for i, row in enumerate(table):
            if i != k and row[j]:
                table[i] = [limited(a - row[j] * b) for a, b in zip(row, basis, strict=True)]
        pivots[j] = k

    rank = len(pivots)
    for row in table[rank:]:
        if row[n]:
            return dict(solution="inconsistent", rank=rank, combination=list(map(str, row[n + 1:])),
                        contradiction=str(row[n]))
    values = [table[pivots[j]][n] if j in pivots else Fraction(0) for j in range(n)]
    if rank < n:
        free = next(j for j in range(n) if j not in pivots)
        direction = [-table[pivots[j]][free] if j in pivots else int(j == free) for j in range(n)]
        return dict(solution="underdetermined", rank=rank, particular=list(map(str, values)),
                    direction=list(map(str, direction)))
    return dict(solution="unique", rank=rank, signals=values)


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: use true to replay all simultaneous equations")
    known, sources, signals, updates, boundary, expected = parse(problem["system"], problem["claim"])
    try:
        result = solve(signals, known)
        if result["solution"] == "unique":
            values = result["signals"]
            after_stocks = [dot(row, known + values) for row in updates]
            after_delays = [values[i] for i in sources]
            before = limited(sum(known[len(boundary):]))
            after = limited(sum(after_stocks + after_delays))
            net = dot(boundary, known[:len(boundary)])
            residual = limited(after - before - net)
            result.update(signals=list(map(str, values)), next=list(map(str, after_stocks)),
                          delays=list(map(str, after_delays)), before=str(before), after=str(after),
                          net=str(net), residual=str(residual), conserved=(residual == 0))
    except OverflowError as error:
        return "unresolved", {"reason": str(error)}
    mismatches = [key for key in expected if result.get(key) != expected[key]]
    if mismatches:
        return "refuted", dict(result, mismatches=mismatches)
    return "verified", result
