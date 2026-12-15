"""Check normalized consumer replay against an independent, frozen System One contract."""

import argparse
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import math
from pathlib import Path
import sys


def require(ok, where, fix):
    if not ok:
        raise ValueError(f"{where}: {fix}")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, key, "remove the duplicate JSON key before replay")
        result[key] = value
    return result


def finite(token):
    value = float(token)
    require(math.isfinite(value), token, "supply a finite JSON number")
    try:
        require(Decimal(token) == Decimal(str(value)), token, "choose a precision the checker can replay exactly")
    except InvalidOperation as exc:
        raise ValueError("supply a representable decimal exponent") from exc
    return value


def load(path):
    raw = path.read_bytes()
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=finite, parse_float=finite)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    return value, sha256(raw).hexdigest()


def fields(row, keys, where):
    require(isinstance(row, dict) and row.keys() == set(keys.split()), where, f"supply exactly {keys}")


def label(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def labels(values, where):
    require(isinstance(values, list) and all(map(label, values)) and len(values) == len(set(values)),
            where, "supply a list of distinct, nonblank IDs")


def number(value):
    return type(value) in (int, float) and abs(value) <= sys.float_info.max


def probability(value):
    return number(value) and 0 <= value <= 1


def signal(spec, value, where):
    """Inputs use normalized projections. Check raw provider envelopes before projecting them."""
    require(isinstance(spec, dict) and label(spec.get("kind")), where, "declare the output kind")
    kind = spec["kind"]
    if kind in ("choice", "score"):
        fields(spec, "kind levels", where)
        levels = spec["levels"]
        labels(levels, where)
        require(len(levels) >= 2, where, "declare at least two distinct levels in order")
        fields(value, "mass value", where)
        mass = value["mass"]
        require(isinstance(mass, dict) and mass.keys() == set(levels) and all(map(probability, mass.values()))
                and abs(math.fsum(mass.values()) - 1) <= 1e-6, where,
                "restore the full normalized distribution over the declared levels")
        reported = value["value"]
        if kind == "choice":
            require(label(reported) and reported in mass and mass[reported] == max(mass.values()), where,
                    "bind the selected label to a maximal probability")
        else:
            mean = math.fsum(i * mass[key] for i, key in enumerate(levels))
            require(number(reported) and 0 <= reported <= len(levels) - 1 and abs(reported - mean) <= 1e-6,
                    where, "recompute the zero-based mean in rubric order")
    elif kind == "vector":
        fields(spec, "kind dimension space metric", where)
        require(type(spec["dimension"]) is int and spec["dimension"] > 0 and label(spec["space"])
                and label(spec["metric"]) and spec["metric"].islower(), where,
                "pin dimension, coordinate space and lowercase metric")
        fields(value, "space metric values", where)
        require(value["space"] == spec["space"] and value["metric"] == spec["metric"], where,
                "use the same encoder space and metric as the index")
        numbers = value["values"]
        require(isinstance(numbers, list) and len(numbers) == spec["dimension"] and all(map(number, numbers)),
                where, "supply a finite vector of the declared dimension")
        require(spec["metric"] != "cosine" or any(numbers), where, "withhold zero vectors for cosine similarity")
    elif kind == "box":
        fields(spec, "kind", where)
        fields(value, "top left bottom right confidence", where)
        require(all(probability(value[k]) for k in ("top", "left", "bottom", "right"))
                and value["top"] < value["bottom"] and value["left"] < value["right"]
                and (value["confidence"] is None or probability(value["confidence"])), where,
                "supply normalized positive-area edges and nullable confidence")
    elif kind in ("probability", "noul"):
        fields(spec, "kind", where)
        require(probability(value), where, "supply a numeric probability in [0, 1]")
    elif kind == "scalar":
        fields(spec, "kind unit min max", where)
        fields(value, "unit value", where)
        require(label(spec["unit"]) and value["unit"] == spec["unit"]
                and all(map(number, (spec["min"], value["value"], spec["max"])))
                and spec["min"] <= value["value"] <= spec["max"], where,
                "check the scalar unit and closed numeric range")
    else:
        raise ValueError(f"{where}: unsupported signal kind {kind!r}, review and extend the checker before use")


def indexed(rows, where):
    require(isinstance(rows, list) and rows, where, "supply all replay cases")
    result = {}
    for i, row in enumerate(rows):
        require(isinstance(row, dict) and label(row.get("id")) and row["id"] not in result,
                f"{where}[{i}]", "supply a unique case ID")
        result[row["id"]] = row
    return result


def check(contract_path, observations_path):
    plan, digest = load(contract_path)
    observed, capture = load(observations_path)
    fields(plan, "version subject outputs guards cases", "contract")
    fields(observed, "contract_sha256 subject cases", "observations")
    require(type(plan["version"]) is int and plan["version"] == 1, "version", "use contract version 1")
    require(observed["contract_sha256"] == digest, "contract_sha256", "recapture against these exact contract bytes")
    fields(plan["subject"], "build model adapter inputs policy", "subject")
    require(all(map(label, plan["subject"].values())) and observed["subject"] == plan["subject"], "subject",
            "replay this build with the pinned model, adapter, input and policy revisions")
    outputs, guards = plan["outputs"], plan["guards"]
    require(isinstance(outputs, dict) and outputs and all(map(label, outputs)), "outputs", "declare named signals")
    labels(guards, "guards")
    require(guards, "guards", "declare at least one necessary condition for consumption")
    cases = indexed(plan["cases"], "contract.cases")
    actual = indexed(observed["cases"], "observations.cases")
    require(cases.keys() == actual.keys(), "cases", f"restore exact coverage, differing IDs {sorted(cases.keys() ^ actual.keys())}")
    isolated = set()
    used = 0
    for key, expected in cases.items():
        where = f"cases[{key}]"
        fields(expected, "id evidence failed signals effects", where)
        labels(expected["failed"], where + ".failed")
        failures = set(expected["failed"])
        require(failures <= set(guards), where, "use only declared guard IDs")
        if len(failures) == 1:
            isolated.update(failures)
        row = actual[key]
        fields(row, "id evidence signals outcome effects", where)
        require(label(expected["evidence"]) and row["evidence"] == expected["evidence"], where,
                "restore the binding to the case's evidence snapshot")
        labels(expected["effects"], where + ".effects")
        if failures:
            require(expected["signals"] is None and not expected["effects"], where,
                    "withhold inadmissible signals and forbid protected effects when a guard fails")
        else:
            used += 1
            values = expected["signals"]
            require(isinstance(values, dict) and values.keys() == outputs.keys(), where,
                    "provide one admissible reference value for every required output")
            for name, spec in outputs.items():
                signal(spec, values[name], f"{where}.signals.{name}")
        outcome = "hold" if failures else "use"
        require(row["outcome"] == outcome, where + ".outcome", f"expected {outcome}, recheck every guard at use")
        require(row["effects"] == expected["effects"], where + ".effects",
                "reconcile the ordered effect IDs, including missing, unauthorized or duplicate writes")
        for name, spec in outputs.items():
            if not failures and isinstance(row["signals"], dict) and name in row["signals"]:
                signal(spec, row["signals"][name], f"{where}.signals.{name}")
        require(json.dumps(row["signals"], sort_keys=True) == json.dumps(expected["signals"], sort_keys=True),
                where + ".signals", "restore the exact admitted readings by ID or null on hold")
    require(used, "cases", "add a reachable success to rule out unconditional refusal")
    require(isolated == set(guards), "cases", f"individually falsify each untested guard {sorted(set(guards) - isolated)}")
    return dict(contract_sha256=digest, observations_sha256=capture, cases=len(cases), use=used,
                hold=len(cases) - used, isolated_guards=sorted(isolated))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.contract, args.observations), sort_keys=True))
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        print(f"Replay blocked at {exc}. Repair and rerun check_contract.py on both files.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
