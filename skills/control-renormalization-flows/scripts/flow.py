"""Check a polynomial map for box invariance, contraction and stability under bounded errors."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys


MAX_BYTES = 131072


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate key {key[:48]!a} could hide a different value. Keep one entry.")
        obj[key] = value
    return obj


def integer(token):
    require(len(token.lstrip("-")) <= 12,
            f"Integer starting with {token[:13]} is too long. Use at most 12 digits.")
    return int(token)


def number(value, path):
    require(type(value) in (int, str) and re.fullmatch(r"-?[0-9]{1,12}(/[1-9][0-9]{0,11})?", str(value)),
            f"{path} must be exact. Use an integer or a string like '-3/8' with up to 12 digits per part.")
    return Fraction(value)


def vector(values, size, path):
    require(isinstance(values, list) and len(values) == size,
            f"{path} must cover all axes. Supply a list of length {size} in radii order.")
    return values


def axis_bounds(terms, radii, path):
    require(isinstance(terms, list) and len(terms) <= 16,
            f"{path} exceeds the polynomial format. Use a list of at most 16 terms or [] for zero.")
    image = weighted = Fraction(0)
    for k, term in enumerate(terms):
        tp = f"{path}[{k}]"
        require(isinstance(term, dict) and set(term) == {"coefficient", "powers"},
                f"{tp} must define a monomial. Supply exactly coefficient and powers.")
        magnitude = abs(number(term["coefficient"], tp + ".coefficient"))
        powers = vector(term["powers"], len(radii), tp + ".powers")
        for j, exponent in enumerate(powers):
            require(type(exponent) is int and 0 <= exponent <= 8,
                    f"{tp}.powers[{j}] is invalid. Supply a JSON integer from 0 to 8.")
        degree = sum(powers)
        require(degree <= 8, f"{tp}.powers exceeds the degree limit. Use total degree at most 8.")
        for radius, exponent in zip(radii, powers):
            magnitude *= radius ** exponent
        image += magnitude
        weighted += degree * magnitude
    return image, weighted


def evaluate(doc):
    require(isinstance(doc, dict) and set(doc) in ({"radii", "map"}, {"radii", "map", "defect"}),
            "Input must define one flow. Supply only radii, map and optionally defect.")
    require(isinstance(doc["radii"], list) and 1 <= len(doc["radii"]) <= 8,
            "radii sets the dimension. Supply a list of 1 to 8 positive radii.")
    radii = [number(value, f"radii[{j}]") for j, value in enumerate(doc["radii"])]
    for j, radius in enumerate(radii):
        require(radius > 0, f"radii[{j}] scales the norm. Use a strictly positive radius.")
    n = len(radii)
    rows = vector(doc["map"], n, "map")
    defects = vector(doc.get("defect", [0] * n), n, "defect")
    axes = []
    exact = robust = True
    q = delta = Fraction(0)
    for i, radius in enumerate(radii):
        defect = number(defects[i], f"defect[{i}]")
        require(defect >= 0, f"defect[{i}] bounds an absolute error. Use a nonnegative value.")
        image, weighted = axis_bounds(rows[i], radii, f"map[{i}]")
        gain = weighted / radius
        margin = radius - image
        axes.append({"image_bound": str(image), "exact_margin": str(margin),
                     "perturbed_margin": str(margin - defect), "row_gain": str(gain)})
        exact = exact and margin >= 0
        robust = robust and margin >= defect
        q = max(q, gain)
        delta = max(delta, defect / radius)

    converges = exact and q < 1
    certified = robust and converges
    return {
        "scope": "finite_polynomial_box",
        "result": "certified" if certified else "exact_only" if converges else "inconclusive",
        "exact_invariant": exact,
        "perturbed_invariant": robust,
        "contraction_bound": q < 1,
        "exact_convergence": converges,
        "q": str(q),
        "defect_norm": str(delta),
        "distance_limsup_bound": str(delta / (1 - q)) if certified else None,
        "axes": axes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("input", help="one JSON file or - for standard input")
    args = parser.parse_args()
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, f"Input too large. Supply one document within {MAX_BYTES} bytes.")
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_int=integer,
                         parse_float=lambda _: None, parse_constant=lambda _: None)
        report = evaluate(doc)
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(f"{str(exc)[:300].rstrip('.')}. Check the JSON against examples/example.json and rerun.")


if __name__ == "__main__":
    main()
