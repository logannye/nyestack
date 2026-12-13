"""Check sampled refinements against a conditional geometric bound and compare limit boxes."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys


MAX_BYTES = 131072
MAX_LEVEL = 40


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate JSON field {key[:48]!a} could replace data. Keep one value.")
        obj[key] = value
    return obj


def fields(obj, keys, path, optional=()):
    require(isinstance(obj, dict) and set(keys) <= obj.keys() <= set(keys).union(optional),
            f"{path} needs exactly {', '.join(sorted(keys))}"
            + (f" with optional {', '.join(optional)}" if optional else "")
            + ". Check the field names and remove extras.")


def name(value, path):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,47}", value),
            f"{path} needs an ID. Start with an ASCII letter and use up to 48 letters, digits, dots, _ or -.")
    return value


def number(value, path):
    require(type(value) in (int, str) and re.fullmatch(r"-?[0-9]{1,12}(/[1-9][0-9]{0,11})?", str(value)),
            f"{path} needs an exact value. Use an integer or a fraction like '-1/4' with 1 to 12 digits per part.")
    return Fraction(value)


def vector(obj, names, path, *, nonnegative):
    fields(obj, names, path)
    values = {}
    for key in names:
        values[key] = number(obj[key], f"{path}.{key}")
        require(not nonnegative or values[key] >= 0,
                f"{path}.{key} is a bound. Supply a nonnegative magnitude.")
    return values


def read_samples(rows, names, path):
    require(isinstance(rows, list) and 1 <= len(rows) <= MAX_LEVEL + 1,
            f"{path} needs observations. Supply 1 to {MAX_LEVEL + 1} samples in level order.")
    samples = []
    for j, row in enumerate(rows):
        where = f"{path}[{j}]"
        fields(row, {"n", "values"}, where, ("errors",))
        n = row["n"]
        require(type(n) is int and 0 <= n <= MAX_LEVEL and (not samples or samples[-1][0] < n),
                f"{where}.n must index a new refinement. Use increasing integer levels from 0 to {MAX_LEVEL}.")
        values = vector(row["values"], names, where + ".values", nonnegative=False)
        errors = (vector(row["errors"], names, where + ".errors", nonnegative=True)
                  if "errors" in row else dict.fromkeys(names, 0))
        samples.append((n, {k: (values[k] - errors[k], values[k] + errors[k]) for k in names}))
    return samples


def read_problem(doc):
    fields(doc, {"family", "observables", "branches"}, "input", ("increments",))
    family = name(doc["family"], "family")
    names = doc["observables"]
    require(isinstance(names, list) and 1 <= len(names) <= 8,
            "observables defines the common space. List 1 to 8 distinct IDs.")
    for i, key in enumerate(names):
        name(key, f"observables[{i}]")
        require(key not in names[:i], f"observables[{i}] repeats {key}. Use one ID per component.")

    law = None
    if "increments" in doc:
        inc = doc["increments"]
        fields(inc, {"A", "r"}, "increments")
        ratio = number(inc["r"], "increments.r")
        require(0 <= ratio < 1, "increments.r must yield a summable bound. Use 0 <= r < 1 or omit increments.")
        law = vector(inc["A"], names, "increments.A", nonnegative=True), ratio

    rows = doc["branches"]
    require(isinstance(rows, list) and 1 <= len(rows) <= 8,
            "branches defines the comparison. Supply 1 to 8 branches.")
    branches = {}
    for i, row in enumerate(rows):
        path = f"branches[{i}]"
        fields(row, {"id", "samples"}, path)
        key = name(row["id"], path + ".id")
        require(key not in branches, f"{path}.id repeats {key}. Give each branch a unique ID.")
        branches[key] = read_samples(row["samples"], names, path + ".samples")
    return family, names, law, branches


def widen(interval, radius):
    return interval[0] - radius, interval[1] + radius


def encode(box):
    return {k: [str(lo), str(hi)] for k, (lo, hi) in box.items()}


def propagate(samples, amplitudes, ratio):
    """Carry the reachable interval at each level, including every earlier constraint."""
    previous = None
    for n, observed in samples:
        scale = ratio**n / (1 - ratio)
        if previous is None:
            reachable = observed.copy()
        else:
            for key, (lo, hi) in observed.items():
                allowed = widen(reachable[key], amplitudes[key] * (previous - scale))
                lower, upper = max(lo, allowed[0]), min(hi, allowed[1])
                if lower > upper:
                    return None, {"n": n, "observable": key, "allowed": list(map(str, allowed)),
                                  "observed": [str(lo), str(hi)]}
                reachable[key] = lower, upper
        previous = scale
    tail = {key: a * scale for key, a in amplitudes.items()}
    box = {key: widen(reachable[key], tail[key]) for key in amplitudes}
    return box, {"last_n": n, "last_tail": {k: str(v) for k, v in tail.items()}, "limit_box": encode(box)}


def evaluate(doc):
    family, names, law, branches = read_problem(doc)
    if law is None:
        return {"scope": "finite_samples_only", "family": family, "result": "inconclusive",
                "reason": "missing_increment_bound"}
    answer = {"scope": "conditional_on_shared_increment_bound_and_samples", "family": family}
    boxes, reports = {}, []
    for key, samples in branches.items():
        box, report = propagate(samples, *law)
        if box is None:
            return {**answer, "result": "inconsistent_samples", "conflict": {"id": key, **report}}
        boxes[key] = box
        reports.append({"id": key, **report})

    answer["branches"] = reports
    common = {}
    for k in names:
        right = max(boxes, key=lambda key: boxes[key][k][0])
        left = min(boxes, key=lambda key: boxes[key][k][1])
        lo, hi = boxes[right][k][0], boxes[left][k][1]
        if lo > hi:
            return {**answer, "result": "disjoint_limits",
                    "conflict": {"observable": k, "left": left, "right": right,
                                 "upper": str(hi), "lower": str(lo)}}
        common[k] = lo, hi
    answer["common_box"] = encode(common)
    if len(boxes) == 1:
        return {**answer, "result": "conditional_cauchy"}
    if all(lo == hi for box in boxes.values() for lo, hi in box.values()):
        return {**answer, "result": "conditional_same_limit"}
    return {**answer, "result": "inconclusive", "reason": "overlapping_limit_boxes"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="one JSON file or - for standard input")
    args = parser.parse_args()
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, f"Input too large. Keep the JSON within {MAX_BYTES} bytes.")
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                         parse_int=lambda s: int(s) if len(s.lstrip("-")) <= 12 else None,
                         parse_float=lambda s: None, parse_constant=lambda s: None)
        answer = evaluate(doc)
        answer["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(answer, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(f"{str(exc)[:350]} Check the UTF-8 JSON against examples/example.json and rerun.")


if __name__ == "__main__":
    main()
