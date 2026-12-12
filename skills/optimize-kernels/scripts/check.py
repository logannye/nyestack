"""Check integer kernel results and paired time budgets at fixed completed work."""

from copy import deepcopy
import re


def _integer(value, low, high, path):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{path}: supply an integer from {low} through {high} for exact accounting")


def _vector(values, n, path):
    if type(values) is not list or len(values) != n:
        raise ValueError(f"{path}: return all {n} outputs including the partial vector")
    for i, value in enumerate(values):
        _integer(value, -(2**63), 2**63 - 1, f"{path}[{i}]")


def validate(policy):
    fields = {"width", "reference", "workload_sha256", "calls", "pairs", "min_saving_bps"}
    if type(policy) is not dict or policy.keys() != fields:
        raise ValueError(f"policy: pin the comparison using {', '.join(sorted(fields))}")
    digest = policy["workload_sha256"]
    if type(digest) is not str or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("policy.workload_sha256: bind the exact comparison workload with its SHA-256 digest")
    _integer(policy["calls"], 1, 2**63 - 1, "policy.calls")
    _integer(policy["pairs"], 1, 1024, "policy.pairs")
    _integer(policy["min_saving_bps"], 1, 9999, "policy.min_saving_bps")
    _integer(policy["width"], 2, 4096, "policy.width")
    ref = policy["reference"]
    if type(ref) is not list or len(ref) > 32768 or len(ref) <= policy["width"] or len(ref) % policy["width"] == 0:
        raise ValueError("policy.reference: include a full vector and a nonempty tail within 32768 outputs")
    _vector(ref, len(ref), "policy.reference")


def _elapsed(run, calls, path):
    if type(run) is not dict or run.keys() != {"offered", "correct", "ns"}:
        raise ValueError(f"{path}: report offered, correct and ns to account for unfinished work")
    for name in ("offered", "correct"):
        _integer(run[name], 0, 2**63 - 1, f"{path}.{name}")
        if run[name] != calls:
            raise ValueError(f"{path}.{name}: unequal work. Offer and complete all {calls} calls correctly")
    _integer(run["ns"], 1, 2**63 - 1, f"{path}.ns")
    return run["ns"]


def check(policy, facts):
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"workload_sha256", "fast", "fallback", "pairs"}:
        raise ValueError("facts: report workload_sha256, fast and fallback outputs and paired measurements in pairs")
    if facts["workload_sha256"] != policy["workload_sha256"]:
        raise ValueError("facts.workload_sha256: rerun on the pinned workload to compare equivalent work")
    ref = policy["reference"]
    for path in ("fast", "fallback"):
        _vector(facts[path], len(ref), f"facts.{path}")
        for i, value in enumerate(facts[path]):
            if value != ref[i]:
                raise ValueError(f"facts.{path}[{i}]: wrong result. Restore the reference value before timing")

    if type(facts["pairs"]) is not list or len(facts["pairs"]) != policy["pairs"]:
        raise ValueError("facts.pairs: include every planned pair to prevent selective reporting")
    lowest = 10000
    for i, pair in enumerate(facts["pairs"]):
        path = f"facts.pairs[{i}]"
        if type(pair) is not dict or pair.keys() != {"baseline", "candidate"}:
            raise ValueError(f"{path}: pair the baseline and candidate on the same load")
        base = _elapsed(pair["baseline"], policy["calls"], f"{path}.baseline")
        candidate = _elapsed(pair["candidate"], policy["calls"], f"{path}.candidate")
        saving = (base - candidate) * 10000 // base
        if saving < policy["min_saving_bps"]:
            raise ValueError(f"{path}: saving below the required threshold. Keep the baseline pending confirmation")
        lowest = min(lowest, saving)
    return {"pairs": policy["pairs"], "calls_per_run": policy["calls"], "min_observed_saving_bps": lowest,
            "tail": len(ref) % policy["width"]}


def example():
    policy = {"width": 4, "reference": [1, 4, 9, 16, 25], "workload_sha256": "a" * 64,
              "calls": 10, "pairs": 2, "min_saving_bps": 500}
    good = {"fast": [1, 4, 9, 16, 25], "fallback": [1, 4, 9, 16, 25], "workload_sha256": "a" * 64,
            "pairs": [{"baseline": {"offered": 10, "correct": 10, "ns": 1000},
                       "candidate": {"offered": 10, "correct": 10, "ns": t}} for t in (910, 950)]}
    bad = deepcopy(good)
    bad["fast"][-1] = 0
    return policy, good, bad
