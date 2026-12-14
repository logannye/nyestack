"""Check full Boolean assignments and replay binary resolution. Small searches emit either witness."""

from science import array, fields, integer


def literal(value, path, n):
    integer(value, path, -n, n)
    if not value:
        raise ValueError(f"{path} must name a variable from 1 to {n} with an optional minus sign")
    return value


def formula(problem):
    fields(problem, "problem", "variables", "clauses", "claim")
    n = integer(problem["variables"], "problem.variables", 0, 128)
    if problem["claim"] not in ("sat", "unsat"):
        raise ValueError("problem.claim must be sat or unsat")
    clauses = []
    for i, row in enumerate(array(problem["clauses"], "problem.clauses", 0, 2048)):
        at = f"problem.clauses[{i}]"
        clauses.append(frozenset(literal(x, f"{at}[{j}]", n)
                                 for j, x in enumerate(array(row, at, 0, 256))))
    return n, clauses


def search(n, clauses):
    """A failed prefix returns the ID of a clause falsified by that prefix."""
    proof = []
    rows = list(clauses)

    def visit(prefix):
        if len(prefix) == n:
            for i, row in enumerate(clauses, 1):
                if all(prefix[abs(x) - 1] != (x > 0) for x in row):
                    return i
            return prefix
        pivot = len(prefix) + 1
        left = visit(prefix + [0])
        if isinstance(left, list) or pivot not in rows[left - 1]:
            return left
        right = visit(prefix + [1])
        if isinstance(right, list) or -pivot not in rows[right - 1]:
            return right
        proof.append([left, right, pivot])
        rows.append((rows[left - 1] - {pivot}) | (rows[right - 1] - {-pivot}))
        return len(rows)

    result = visit([])
    return {"assignment": result} if isinstance(result, list) else {"resolution": proof}


def check(problem, evidence):
    n, clauses = formula(problem)
    if not isinstance(evidence, dict):
        raise ValueError("evidence must be an object with assignment, resolution or search")
    generated = "search" in evidence
    if generated:
        fields(evidence, "evidence", "search")
        if evidence["search"] is not True:
            raise ValueError("evidence.search must be true")
        if n > 10 or len(clauses) > 256:
            return "unresolved", {"reason": "Search exceeds 10 variables or 256 clauses. Supply a certificate."}
        evidence = search(n, clauses)
    if "assignment" in evidence:
        fields(evidence, "evidence", "assignment")
        values = array(evidence["assignment"], "evidence.assignment", n, n)
        model = {i if integer(value, f"evidence.assignment[{i-1}]", 0, 1) else -i
                 for i, value in enumerate(values, 1)}
        for i, row in enumerate(clauses, 1):
            if model.isdisjoint(row):
                return "unresolved", {"reason": f"Assignment fails clause {i}. Supply a satisfying assignment or proof."}
        result = "sat"
        details = {"assignment": values}
    else:
        fields(evidence, "evidence", "resolution")
        steps = array(evidence["resolution"], "evidence.resolution", 0, 4096)
        for i, step in enumerate(steps):
            at = f"evidence.resolution[{i}]"
            a, b, pivot = array(step, at, 3, 3)
            if not clauses:
                raise ValueError(f"{at} has no input clauses to reference. Supply a model.")
            left = clauses[integer(a, at + "[0]", 1, len(clauses)) - 1]
            right = clauses[integer(b, at + "[1]", 1, len(clauses)) - 1]
            literal(pivot, at + "[2]", n)
            if pivot not in left or -pivot not in right:
                return "unresolved", {"reason": f"{at} needs {pivot} in clause {a} and {-pivot} in clause {b}."}
            clauses.append((left - {pivot}) | (right - {-pivot}))
        if all(clauses):
            return "unresolved", {"reason": "No empty clause. Supply a complete refutation or a model."}
        result = "unsat"
        details = {"steps": len(steps)}
    details["result"] = result
    if generated:
        details["certificate"] = evidence
    if result != problem["claim"]:
        return "refuted", dict(details, reason=f"The checked certificate establishes {result}.")
    return "verified", details
