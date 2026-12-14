"""Check rational polynomial identities, ideal certificates and separating points."""

from fractions import Fraction
import re

from science import array, fields, integer, rational


class Expansion:
    """A sparse polynomial stores only nonzero coefficients by exponent tuple."""

    def __init__(self, variables, assignment):
        self.zero = (0,) * len(variables)
        self.symbols = {}
        for i, name in enumerate(variables):
            if assignment is None:
                unit = tuple(int(i == j) for j in range(len(variables)))
                self.symbols[name] = {unit: Fraction(1)}
            else:
                self.symbols[name] = self.constant(rational(assignment[name], "counterexample." + name))
        self.remaining = 100000

    def constant(self, value):
        return {self.zero: value} if value else {}

    def accumulate(self, result, powers, value, path):
        self.remaining -= 1
        if self.remaining < 0:
            raise ValueError(f"{path}: reduce the expansion to 100000 term updates")
        if sum(powers) > 256:
            raise ValueError(f"{path}: keep intermediate total degree at most 256")
        new = result.get(powers, 0) + value
        if max(new.numerator.bit_length(), new.denominator.bit_length()) > 1024:
            raise ValueError(f"{path}: reduce intermediate coefficients to 1024 bits per part")
        if new:
            result[powers] = new
            if len(result) > 2048:
                raise ValueError(f"{path}: use at most 2048 intermediate monomials per polynomial")
        else:
            result.pop(powers, None)

    def add(self, a, b, sign, path):
        result = a.copy()
        for powers, value in b.items():
            self.accumulate(result, powers, value * sign, path)
        return result

    def multiply(self, a, b, path):
        result = {}
        for i, u in a.items():
            for j, v in b.items():
                self.accumulate(result, tuple(x + y for x, y in zip(i, j)), u * v, path)
        return result

    def expand(self, expression, path, depth=0):
        if depth > 32:
            raise ValueError(f"{path}: reduce expression depth to 32")
        if isinstance(expression, str) and expression in self.symbols:
            return self.symbols[expression]
        if isinstance(expression, str) and expression[:1].isalpha():
            raise ValueError(f"{path}: use a variable declared in the frozen problem")
        if not isinstance(expression, list):
            return self.constant(rational(expression, path))
        op, left, right = array(expression, path, 3, 3)
        a = self.expand(left, path + "[1]", depth + 1)
        if op == "^":
            exponent = integer(right, path + "[2]", 0, 32)
            result = self.constant(Fraction(1))
            for _ in range(exponent):
                result = self.multiply(result, a, path)
            return result
        if op not in ("+", "-", "*"):
            raise ValueError(f"{path}[0]: use +, -, * or ^ over rational polynomials")
        b = self.expand(right, path + "[2]", depth + 1)
        if op == "*":
            return self.multiply(a, b, path)
        return self.add(a, b, 1 if op == "+" else -1, path)


def check(problem, evidence):
    fields(problem, "problem", "variables", "left", "right", "generators")
    variables = array(problem["variables"], "variables", 1, 16)
    for i, name in enumerate(variables):
        if not isinstance(name, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", name):
            raise ValueError(f"variables[{i}]: use an ASCII letter then at most 31 letters, digits or underscores")
    if len(set(variables)) != len(variables):
        raise ValueError("variables: use distinct names to fix the monomial coordinates")
    generators = array(problem["generators"], "generators", 0, 32)
    if isinstance(evidence, dict) and "counterexample" in evidence:
        fields(evidence, "evidence", "counterexample")
        point = fields(evidence["counterexample"], "counterexample", *variables)
    else:
        fields(evidence, "evidence", "multipliers")
        point = None
        multipliers = array(evidence["multipliers"], "multipliers", len(generators), len(generators))

    ring = Expansion(variables, point)
    residual = ring.add(ring.expand(problem["left"], "left"),
                        ring.expand(problem["right"], "right"), -1, "difference")
    for i, expression in enumerate(generators):
        base = ring.expand(expression, f"generators[{i}]")
        if point is not None:
            if base:
                return "unresolved", {"reason": f"counterexample must make generators[{i}] zero"}
        else:
            multiplier = ring.expand(multipliers[i], f"multipliers[{i}]")
            product = ring.multiply(base, multiplier, f"product[{i}]")
            residual = ring.add(residual, product, -1, f"residual[{i}]")

    if point is not None:
        if not residual:
            return "unresolved", {"reason": "counterexample must separate left from right"}
        return "refuted", {"reason": "generators vanish but left differs from right",
                           "counterexample": point, "difference": str(residual[ring.zero])}
    if not residual:
        return "verified", {"ring": "Q", "variables": variables, "generators": len(generators)}
    powers = min(residual)
    if generators:
        status, reason = "unresolved", "multipliers leave a residual, try another representation"
    else:
        status, reason = "refuted", "the formal polynomials differ at a coefficient"
    return status, {"reason": reason, "powers": list(powers), "coefficient": str(residual[powers])}
