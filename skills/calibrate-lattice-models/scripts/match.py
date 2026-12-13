"""Find a jointly calibrated path through a finite table of lattice calculations."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, keys, path):
    require(isinstance(obj, dict) and set(obj) == set(keys),
            f"{path} needs exactly these fields to define the calculation: {', '.join(sorted(keys))}")


def integer(token):
    require(len(token.lstrip("-")) <= 12, "Integer too long. Supply at most twelve digits per integer.")
    return int(token)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate key {key!a} could replace a reading. Keep one value.")
        obj[key] = value
    return obj


def name(value, path):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,47}", value),
            f"{path} needs a stable identifier. Use up to 48 ASCII letters, digits, dots, _ or - starting with a letter.")
    return value


def number(value, path):
    require(type(value) in (int, str) and re.fullmatch(r"-?[0-9]{1,12}(/[1-9][0-9]{0,11})?", str(value)),
            f"{path} must be exact. Use an integer or rational like '3/8', at most 12 digits per part.")
    return Fraction(value)


def interval(value, path):
    require(isinstance(value, list) and len(value) == 2,
            f"{path} needs two endpoints. Supply [lower, upper] even for exact readings.")
    lo, hi = (number(x, f"{path}[{i}]") for i, x in enumerate(value))
    require(lo <= hi, f"{path} is reversed. Put the smaller endpoint first.")
    return lo, hi


def targets_of(obj):
    require(isinstance(obj, dict) and 1 <= len(obj) <= 16, "targets must name 1 to 16 observables.")
    targets = {}
    for key, spec in obj.items():
        name(key, "targets key")
        path = "targets." + key
        fields(spec, {"dimension", "window", "role"}, path)
        dim, role = spec["dimension"], spec["role"]
        require(type(dim) is int and -8 <= dim <= 8,
                f"{path}.dimension must be an integer from -8 to 8 in mass units.")
        require(role in ("fit", "check"), f"Use fit or check for {path}.role to fix selection before diagnostics.")
        targets[key] = (role, dim, interval(spec["window"], path + ".window"))
    require(any(row[0] == "fit" for row in targets.values()), "No selection rule. Mark at least one target as fit.")
    return targets


def accumulated_error(flow, levels):
    fields(flow, {"initial", "budget", "steps"}, "flow")
    bound = number(flow["initial"], "flow.initial")
    budget = number(flow["budget"], "flow.budget")
    require(min(bound, budget) >= 0, "Use nonnegative bounds for flow.initial and flow.budget.")
    steps = flow["steps"]
    require(isinstance(steps, list) and len(steps) == levels - 1,
            "flow.steps needs one [gain, defect] per transition in the order of levels.")
    bounds = [bound]
    for i, step in enumerate(steps):
        path = f"flow.steps[{i}]"
        require(isinstance(step, list) and len(step) == 2, f"Give {path} as [gain, defect].")
        gain, defect = (number(x, f"{path}[{j}]") for j, x in enumerate(step))
        require(min(gain, defect) >= 0, f"{path} needs nonnegative gain and defect for upper propagation.")
        bounds.append(gain * bounds[-1] + defect)
    first = next((i for i, x in enumerate(bounds) if x > budget), None)
    return {"bounds": list(map(str, bounds)), "first_uncovered_level": first,
            "result": "sufficient" if first is None else "inconclusive"}


def classify(reading, target, spacing, path):
    _, dim, (low, high) = target
    if reading is None:
        return {"status": "unknown", "physical": None}
    lo, hi = (x / spacing**dim for x in interval(reading, path))
    status = "overlap"
    if low <= lo and hi <= high:
        status = "inside"
    elif high < lo or hi < low:
        status = "outside"
    return {"status": status, "physical": [str(lo), str(hi)]}


def evaluate(doc):
    require(isinstance(doc, dict), "Use one object with scheme, targets and levels.")
    fields(doc, {"scheme", "targets", "levels"} | ({"flow"} if "flow" in doc else set()), "input")
    scheme = name(doc["scheme"], "scheme")
    targets = targets_of(doc["targets"])
    levels = doc["levels"]
    require(isinstance(levels, list) and 2 <= len(levels) <= 32, "Supply 2 to 32 levels in coarse-to-fine order.")
    trace, seen = [], set()
    certain, possible = {}, {}
    blocked = {"certain": None, "possible": None}
    previous_ids = set()
    prior_spacing = None
    for i, level in enumerate(levels):
        path = f"levels[{i}]"
        fields(level, {"a", "rows"}, path)
        spacing = number(level["a"], path + ".a")
        require(spacing > 0 and (prior_spacing is None or spacing < prior_spacing),
                f"{path}.a breaks refinement. Supply strictly decreasing positive spacings.")
        rows = level["rows"]
        require(isinstance(rows, list) and 1 <= len(rows) <= 32, f"Supply 1 to 32 candidates in {path}.rows.")
        good, viable, current_ids, reports = {}, {}, set(), {}
        for j, row in enumerate(rows):
            rp = f"{path}.rows[{j}]"
            fields(row, {"id", "scheme", "parents", "bare", "values"}, rp)
            key = name(row["id"], rp + ".id")
            require(key not in seen, f"{rp}.id repeats {key}. Use a unique ID for each run.")
            seen.add(key)
            current_ids.add(key)
            bare = row["bare"]
            require(isinstance(bare, dict) and 1 <= len(bare) <= 16, f"Record 1 to 16 bare parameters in {rp}.bare.")
            for k, val in bare.items():
                number(val, rp + ".bare." + name(k, rp + ".bare key"))
            parents = row["parents"]
            require(isinstance(parents, list) and all(isinstance(k, str) for k in parents)
                    and len(set(parents)) == len(parents) and set(parents) <= previous_ids,
                    f"{rp}.parents must list distinct IDs from the immediately preceding level. Start with [].")
            fields(row["values"], targets, rp + ".values")
            same = name(row["scheme"], rp + ".scheme") == scheme
            measurements = {k: classify(v, targets[k], spacing, rp + ".values." + k)
                            for k, v in row["values"].items()}
            fit = {measurements[k]["status"] for k, spec in targets.items() if spec[0] == "fit"}
            for old, new, allowed in ((certain, good, fit == {"inside"}), (possible, viable, "outside" not in fit)):
                if same and allowed:
                    if not i:
                        new[key] = (key,)
                    else:
                        prefix = min((old[k] for k in parents if k in old), default=None)
                        if prefix:
                            new[key] = prefix + (key,)
            reports[key] = {"scheme_matches": same, "measurements": measurements,
                            "certain_prefix": key in good, "possible_prefix": key in viable}
        for label, paths in (("certain", good), ("possible", viable)):
            if not paths and blocked[label] is None:
                blocked[label] = i
        trace.append({"a": str(spacing), "rows": reports})
        certain, possible, previous_ids, prior_spacing = good, viable, current_ids, spacing
    chosen = min(certain.values(), default=None)
    checks = {}
    if chosen:
        for key, spec in targets.items():
            if spec[0] == "check":
                checks[key] = [level["rows"][k]["measurements"][key]["status"]
                               for k, level in zip(chosen, trace)]
    result = "matched" if certain else "inconclusive" if possible else "excluded"
    answer = {"scope": "finite_table_only", "result": result, "scheme": scheme,
              "selected": chosen, "first_blocked_level": blocked, "checks_on_selected": checks,
              "unresolved_path": min(possible.values()) if possible and not certain else None,
              "levels": trace}
    if "flow" in doc:
        answer["flow"] = accumulated_error(doc["flow"], len(levels))
    return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="one JSON file or - for standard input")
    args = parser.parse_args()
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(131073)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(131073)
        require(len(raw) <= 131072, "Input too large. Keep the entire table within 131072 bytes.")
        answer = evaluate(json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_int=integer))
        answer["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(answer, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(f"{str(exc)[:300]}. Check the JSON against examples/example.json and rerun.")


if __name__ == "__main__":
    main()
