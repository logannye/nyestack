"""Check observed rational values and inclusive threshold decisions without float conversion."""

from fractions import Fraction
import re


def _rational(value, path):
    if type(value) is int and value.bit_length() <= 256:
        return Fraction(value)
    if type(value) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,79})(?:/[1-9][0-9]{0,79})?", value):
        return Fraction(value)
    raise ValueError(f"{path}: supply an exact integer or signed numerator/positive denominator string")


def validate(policy):
    if type(policy) is not dict or policy.keys() != {"unit", "threshold", "max_error", "reference"}:
        raise ValueError("policy: pin unit, threshold, max_error and the independent reference vector")
    if type(policy["unit"]) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,63}", policy["unit"]):
        raise ValueError("policy.unit: declare the reference scale with a short unit token")
    _rational(policy["threshold"], "policy.threshold")
    if _rational(policy["max_error"], "policy.max_error") < 0:
        raise ValueError("policy.max_error: set a nonnegative absolute tolerance")
    rows = policy["reference"]
    if type(rows) is not list or not 1 <= len(rows) <= 4096:
        raise ValueError("policy.reference: pin 1 through 4096 results in fixture order")
    for i, raw in enumerate(rows):
        _rational(raw, f"policy.reference[{i}]")


def check(policy, facts):
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"unit", "values", "decisions"}:
        raise ValueError("facts: supply the observed unit, values and actual caller decisions")
    if facts["unit"] != policy["unit"]:
        raise ValueError("facts.unit: convert values and threshold to the same reference scale")
    n = len(policy["reference"])
    for name in ("values", "decisions"):
        if type(facts[name]) is not list or len(facts[name]) != n:
            raise ValueError(f"facts.{name}: return all {n} cases in fixture order to preserve coverage")

    threshold = _rational(policy["threshold"], "policy.threshold")
    tolerance = _rational(policy["max_error"], "policy.max_error")
    worst = Fraction(0)
    for i, raw in enumerate(policy["reference"]):
        exact = _rational(raw, f"policy.reference[{i}]")
        actual = _rational(facts["values"][i], f"facts.values[{i}]")
        error = abs(actual - exact)
        if error > tolerance:
            raise ValueError(f"facts.values[{i}]: error {error} exceeds {tolerance}. Increase precision or rescale")
        if (actual >= threshold) != (exact >= threshold):
            raise ValueError(f"facts.values[{i}]: threshold crossing. Recompute ambiguous cases before deciding")
        if facts["decisions"][i] is not (exact >= threshold):
            raise ValueError(f"facts.decisions[{i}]: inconsistent branch. Apply the inclusive threshold at the caller")
        worst = max(worst, error)
    return {"cases": n, "unit": policy["unit"], "worst_error": str(worst)}


def example():
    policy = {"unit": "ratio", "threshold": "1/2", "max_error": "1/100",
              "reference": ["499/1000", "1/2", "501/1000"]}
    good = {"unit": "ratio", "values": ["49/100", "1/2", "51/100"], "decisions": [False, True, True]}
    bad = {"unit": "ratio", "values": ["1/2", "1/2", "51/100"], "decisions": [True, True, True]}
    return policy, good, bad
