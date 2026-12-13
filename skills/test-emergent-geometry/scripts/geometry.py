"""Find sharp bounds on missing distances in a finite labeled metric."""
import argparse
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import sys


MAX_BYTES = 131072


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"JSON has duplicate key {key[:48]!a}. Keep one value to prevent replacement.")
        obj[key] = value
    return obj


def edges(rows, field, vertices):
    require(isinstance(rows, list) and len(rows) <= 276,
            f"{field} needs a list with at most 276 pairs. Use one [label, label, distance] per pair.")
    weights = {}
    for index, row in enumerate(rows):
        path = f"{field}[{index}]"
        require(isinstance(row, list) and len(row) == 3, f"Give {path} as [label, label, distance].")
        u, v, value = row
        for col, label in enumerate((u, v)):
            require(isinstance(label, str) and label in vertices,
                    f"{path}[{col}] is unknown. Use a label from vertices.")
        require(u != v, f"{path} is a self-pair. Omit the implicit zero diagonal.")
        pair = tuple(sorted((u, v)))
        require(pair not in weights, f"{path} repeats {pair}. Use each unordered pair once.")
        require(type(value) in (int, str) and re.fullmatch(r"[1-9][0-9]{0,11}(/[1-9][0-9]{0,11})?", str(value)),
                f"{path}[2] needs a positive exact distance. Use 1 or '3/8' with up to 12 digits per part.")
        weights[pair] = Fraction(value)
    return weights


def parse(raw):
    require(len(raw) <= MAX_BYTES, f"JSON input too large. Keep the file within {MAX_BYTES} bytes.")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                     parse_int=lambda s: int(s) if len(s) <= 12 else None,
                     parse_float=lambda s: None, parse_constant=lambda s: None)
    require(isinstance(doc, dict) and set(doc) == {"vertices", "observed", "held_out"},
            "Use one JSON object with exactly vertices, observed and held_out. Use [] for no diagnostics.")
    vertices = doc["vertices"]
    require(isinstance(vertices, list) and 1 <= len(vertices) <= 24, "Supply a list of 1 to 24 vertices.")
    seen = set()
    for index, label in enumerate(vertices):
        require(isinstance(label, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,47}", label),
                f"vertices[{index}] needs a label. Use up to 48 ASCII letters, digits, dots, _ or - starting with a letter.")
        require(label not in seen, f"vertices[{index}] repeats {label}. Give each vertex a distinct label.")
        seen.add(label)
    observed = edges(doc["observed"], "observed", seen)
    held_out = edges(doc["held_out"], "held_out", seen)
    for pair in held_out:
        require(pair not in observed, f"held_out repeats observed pair {pair}. Assign each pair to only one role.")
    return sorted(vertices), observed, held_out


def shortest(vertices, weights):
    dist = {i: {i: Fraction(0)} for i in vertices}
    for (u, v), weight in weights.items():
        dist[u][v] = dist[v][u] = weight
    for k in vertices:
        for i in vertices:
            if k in dist[i]:
                for j in vertices:
                    if j in dist[k]:
                        via = dist[i][k] + dist[k][j]
                        if j not in dist[i] or via < dist[i][j]:
                            dist[i][j] = via
    for j in vertices:
        require(j in dist[vertices[0]],
                f"observed has no path from {vertices[0]} to {j}. Supply connected observations or test each component.")
    return dist


def conflicts(weights, dist):
    neighbors = {u: {} for u in dist}
    for (u, v), weight in sorted(weights.items()):
        neighbors[u][v] = neighbors[v][u] = weight
    rows = []
    for (u, v), weight in sorted(weights.items()):
        if dist[u][v] < weight:
            path = [u]
            while path[-1] != v:
                i = path[-1]
                path.append(next(j for j, w in neighbors[i].items() if w + dist[j][v] == dist[i][v]))
            rows.append({"pair": [u, v], "value": str(weight), "shortest": str(dist[u][v]), "path": path})
    return rows


def bounds(i, j, observed, dist):
    lower = Fraction(0)
    for (u, v), weight in observed.items():
        detour = min(dist[u][i] + dist[j][v], dist[v][i] + dist[j][u])
        lower = max(lower, weight - detour)
    return lower, dist[i][j]


def evaluate(vertices, observed, held_out):
    dist = shortest(vertices, observed)
    violations = conflicts(observed, dist)
    report = {"scope": "finite_labeled_metrics", "result": "inconsistent", "conflicts": violations,
              "missing": None, "diagnostics": None, "jointly_compatible": None, "joint_conflicts": None}
    if violations:
        return report
    ranges = {(i, j): bounds(i, j, observed, dist)
              for i, j in combinations(vertices, 2) if (i, j) not in observed}
    report["missing"] = [{"pair": pair, "lower": str(lo), "lower_attained": lo > 0,
                          "upper": str(hi), "forced": lo == hi}
                         for pair, (lo, hi) in ranges.items()]
    report["result"] = "unique" if all(lo == hi for lo, hi in ranges.values()) else "ambiguous"

    diagnostics = []
    for pair, value in sorted(held_out.items()):
        lo, hi = ranges[pair]
        status = "compatible" if lo <= value <= hi else "excluded"
        diagnostics.append({"pair": pair, "value": str(value), "status": status})
    report["diagnostics"] = diagnostics
    combined = observed | held_out
    joint = conflicts(combined, shortest(vertices, combined)) if held_out else []
    report["joint_conflicts"] = joint
    report["jointly_compatible"] = not joint
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="one JSON file like examples/example.json or - for standard input")
    args = parser.parse_args()
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        report = evaluate(*parse(raw))
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(f"{str(exc)[:300].rstrip('.')}. Check the JSON against examples/example.json and rerun.")


if __name__ == "__main__":
    main()
