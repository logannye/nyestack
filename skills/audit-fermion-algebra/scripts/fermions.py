"""Check signs, sector leakage and identities of finite spinless fermion operators."""

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys


MAX_BYTES = 65536
MAX_MODES = 8
MAX_TERMS = 32
MAX_WORD = 32


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {ascii(key)[:70]}. Keep one value per field")
        obj[key] = value
    return obj


def fields(obj, path, required, optional=()):
    if type(obj) is not dict:
        raise ValueError(f"{path} needs an object containing {sorted(required)}")
    if missing := required - obj.keys():
        raise ValueError(f"{path} needs missing fields {sorted(missing)}")
    if extra := obj.keys() - required - set(optional):
        raise ValueError(f"{path} has unknown field {ascii(min(extra))[:70]}. Check its spelling")


def integer(value, path, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{path} needs an integer from {low} through {high}")
    return value


def rational(value, path):
    if type(value) is int and abs(value) < 10**9:
        return Fraction(value)
    if type(value) is str and re.fullmatch(r"-?[0-9]{1,9}(/[1-9][0-9]{0,8})?", value):
        return Fraction(value)
    raise ValueError(f"{path} needs an integer or rational string like '-2/3' with up to nine digits per part")


def parse_terms(items, path, modes):
    if type(items) is not list or len(items) > MAX_TERMS:
        raise ValueError(f"{path} needs a list of at most {MAX_TERMS} terms")
    terms = []
    for i, term in enumerate(items):
        at = f"{path}[{i}]"
        fields(term, at, {"coefficient", "word"})
        coefficient = rational(term["coefficient"], at + ".coefficient")
        word = term["word"]
        if type(word) is not list or len(word) > MAX_WORD:
            raise ValueError(f"{at}.word needs a list of at most {MAX_WORD} operators")
        factors = []
        for j, token in enumerate(word):
            if (type(token) is not str or not re.fullmatch(r"[+-][0-9]", token)
                    or int(token[1]) >= modes):
                raise ValueError(f"{at}.word[{j}] needs '+' or '-' followed by a mode "
                                 f"from 0 through {modes - 1}, such as '+0'")
            factors.append((token[0] == "+", 1 << int(token[1])))
        terms.append((coefficient, factors))
    return terms


def matrix(terms, sources):
    """Store nonzero entries by (source, target) after all paths have interfered."""
    values = {}
    for source in sources:
        for coefficient, word in terms:
            state = source
            weight = coefficient
            for create, bit in reversed(word):
                if bool(state & bit) == create:
                    break
                if (state & (bit - 1)).bit_count() % 2:
                    weight = -weight
                state ^= bit
            else:
                key = source, state
                values[key] = values.get(key, 0) + weight
    return {key: value for key, value in values.items() if value}


def mismatch(left, right):
    for source, target in sorted(left.keys() | right.keys()):
        a = left.get((source, target), 0)
        b = right.get((source, target), 0)
        if a != b:
            return dict(source=source, target=target, left=str(a), right=str(b))
    return None


def analyze(data):
    fields(data, "input", {"modes", "terms"}, {"particles", "compare"})
    modes = integer(data["modes"], "modes", 1, MAX_MODES)
    particles = integer(data["particles"], "particles", 0, modes) if "particles" in data else None
    terms = parse_terms(data["terms"], "terms", modes)
    space = range(1 << modes)
    sector = [s for s in space if particles is None or s.bit_count() == particles]
    inside = set(sector)
    operator = matrix(terms, space)
    adjoint = {(t, s): a for (s, t), a in operator.items()}
    selected = {key: a for key, a in operator.items() if key[0] in inside}
    action = [[t, s, str(a)] for (s, t), a in sorted(selected.items())]
    leakage = [entry for entry in action if entry[0] not in inside]
    hermitian_witness = mismatch(operator, adjoint)
    number_witness = next(([t, s, str(a)] for (s, t), a in sorted(operator.items())
                           if t.bit_count() != s.bit_count()), None)
    result = dict(sector=sector, preserves_sector=not leakage, leakage=leakage,
                  conserves_number=number_witness is None, number_witness=number_witness,
                  hermitian=hermitian_witness is None, hermitian_witness=hermitian_witness)
    if "compare" in data:
        other = parse_terms(data["compare"], "compare", modes)
        witness = mismatch(selected, matrix(other, sector))
        result.update(equal_on_sector=witness is None, comparison_witness=witness)
    result["action"] = action
    return dict(scope="finite-spinless-fock", modes=modes, particles=particles, result=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 JSON file or - for standard input")
    args = parser.parse_args()
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.file).open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError(f"input exceeds {MAX_BYTES} bytes. Supply a smaller expression")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_int=lambda token: int(token) if len(token) <= 10 else None,
                          parse_constant=lambda _: None, parse_float=lambda _: None)
        report = analyze(data)
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, indent=2))
    except (ValueError, RecursionError, OSError) as exc:
        print(f"{ascii(args.file)} {exc}. Check against examples/example.json and rerun fermions.py",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
