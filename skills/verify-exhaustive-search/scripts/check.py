"""Verify an exact partition of the Boolean cube and independently recount each CNF shard."""

from science import array, fields, integer


def partition(evidence, n):
    fields(evidence, "evidence", "shards")
    spans = []
    for i, item in enumerate(array(evidence["shards"], "evidence.shards", 0, 4096)):
        at = f"evidence.shards[{i}]"
        fields(item, at, "prefix", "count")
        prefix = item["prefix"]
        if not isinstance(prefix, str) or len(prefix) > n or set(prefix) - {"0", "1"}:
            raise ValueError(f"{at}.prefix must be a binary string of length 0 to {n}")
        width = 1 << (n - len(prefix))
        start = int(prefix or "0", 2) * width
        spans.append((start, start + width, i, integer(item["count"], at + ".count", 0, width)))
    return sorted(spans)


def truth_table(clauses, n):
    """Bit i represents the assignment given by the n-digit binary expansion of i."""
    size = 1 << n
    bits = {}
    for j in range(1, n + 1):
        stride = 1 << (n - j)
        mask = (1 << stride) - 1
        step = 2 * stride
        while step < size:
            mask |= mask << step
            step *= 2
        bits[-j] = mask
        bits[j] = mask << stride
    possible = (1 << size) - 1
    for clause in clauses:
        matches = 0
        for literal in clause:
            matches |= bits[literal]
        possible &= matches
    return possible


def check(problem, evidence):
    fields(problem, "problem", "variables", "clauses", "claim")
    n = integer(problem["variables"], "problem.variables", 0, 18)
    claim = problem["claim"]
    if claim not in ("sat", "unsat"):
        integer(claim, "problem.claim (sat, unsat or a model count)", 0, 1 << n)
    rows = array(problem["clauses"], "problem.clauses", 0, 2048)
    total = 0
    for i, row in enumerate(rows):
        at = f"problem.clauses[{i}]"
        total += len(array(row, at, 0, 256))
        for j, term in enumerate(row):
            if integer(term, f"{at}[{j}]", -n, n) == 0:
                raise ValueError(f"{at}[{j}] cannot be zero. Use a signed variable index starting at 1.")
    if total > 16384:
        raise ValueError("problem.clauses must contain at most 16384 literals in total")

    spans = partition(evidence, n)
    stop = 0
    for start, end, i, _ in spans:
        if start < stop:
            return "unresolved", {"reason": f"Overlapping prefix at evidence.shards[{i}]. Split into disjoint cases."}
        if start > stop:
            return "unresolved", {"reason": f"Gap before evidence.shards[{i}]. Restore case {stop} and any other omissions."}
        stop = end
    if stop < 1 << n:
        return "unresolved", {"reason": f"Missing tail. Restore case {stop} through {(1 << n) - 1}."}

    matches = truth_table(rows, n)
    count = matches.bit_count()
    result = "sat" if count else "unsat"
    details = {"cases": 1 << n, "shards": len(spans), "count": count, "result": result}
    if count:
        first = (matches & -matches).bit_length() - 1
        details["assignment"] = [(first >> j) & 1 for j in reversed(range(n))]
    for start, end, i, recorded in spans:
        actual = ((matches >> start) & ((1 << (end - start)) - 1)).bit_count()
        if actual != recorded:
            details["reason"] = f"Recount evidence.shards[{i}].count. Expected {actual}, received {recorded}."
            break
    if claim not in (result, count):
        details["reason"] = f"Full replay found {count} satisfying assignments, contradicting the claim."
        return "refuted", details
    if "reason" in details:
        return "unresolved", details
    return "verified", details
