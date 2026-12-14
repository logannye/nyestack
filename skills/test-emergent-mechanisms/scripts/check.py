"""Compare copying with a common drive on the same eight input triples."""

from fractions import Fraction
from itertools import product
import re

from science import fields, integer, rational


def probability(value, path):
    result = rational(value, path)
    if not 0 <= result <= 1:
        raise ValueError(f"{path}: supply a probability from 0 through 1")
    return result


def observed_probability(x):
    if isinstance(x, str) and re.fullmatch(r"-?[0-9]{1,96}(/[1-9][0-9]{0,95})?", x):
        value = Fraction(x)
    elif type(x) is int:
        value = Fraction(x)
    else:
        raise ValueError("evidence.observed_flip: use an exact fraction with up to 96 digits per part")
    if not 0 <= value <= 1:
        raise ValueError("evidence.observed_flip: give a probability from 0 through 1")
    return value


def joint(p, q, source, flip=False):
    law = [Fraction(0)] * 4
    drive, switch = (1 - p, p), (1 - q, q)
    for x, y, c in product((0, 1), repeat=3):
        a = 1 - x if flip else x
        b = {"interaction": a, "cut": y, "rival": x}[source] if c else y
        law[2 * a + b] += drive[x] * drive[y] * switch[c]
    return law


def check(problem, evidence):
    system = fields(problem["system"], "system", "version", "kind", "activity", "coupling", "threshold")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "coordination":
        raise ValueError("system.kind: use coordination for this binary pair")
    p, q, threshold = (probability(system[k], "system." + k) for k in ("activity", "coupling", "threshold"))
    claim = problem["claim"]
    compare = isinstance(claim, dict) and "flip_match" in claim
    flags = ("pattern", "necessary", "separates")
    fields(claim, "claim", *flags, *(["flip_match"] if compare else []))
    fields(evidence, "evidence", "recompute", *(["observed_flip"] if compare else []))
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: set true to replay all six regimes")
    for key in flags:
        if type(claim[key]) is not bool:
            raise ValueError(f"claim.{key}: specify true or false")
    if compare and claim["flip_match"] not in ("interaction", "rival", "both", "neither"):
        raise ValueError("claim.flip_match: choose interaction, rival, both or neither")

    laws = dict(agreement=joint(p, q, "interaction"), cut=joint(p, q, "cut"),
                restored=joint(p, q, "interaction"), rival=joint(p, q, "rival"),
                flip=joint(p, q, "interaction", True), rival_flip=joint(p, q, "rival", True))
    scores = {k: law[0] + law[3] for k, law in laws.items()}
    contrast = scores["flip"] - scores["rival_flip"]
    pattern = scores["agreement"] >= threshold
    details = dict(pattern=pattern, necessary=pattern and scores["cut"] < threshold,
                   separates=contrast != 0, flip_contrast=str(contrast),
                   joint={k: list(map(str, law)) for k, law in laws.items()},
                   marginals={k: [str(v[2] + v[3]), str(v[1] + v[3])] for k, v in laws.items()},
                   **{k: str(v) for k, v in scores.items()})

    if compare:
        observed = evidence["observed_flip"]
        details["flip_match"] = None
        if observed is not None:
            value = observed_probability(observed)
            pair = value == scores["flip"], value == scores["rival_flip"]
            details["flip_match"] = {(True, False): "interaction", (False, True): "rival",
                                     (True, True): "both", (False, False): "neither"}[pair]
    mismatches = [k for k in claim if details[k] is not None and claim[k] != details[k]]
    missing = compare and details["flip_match"] is None
    status = "refuted" if mismatches else "unresolved" if missing else "verified"
    return status, dict(**details, mismatches=mismatches, scope="model predictions and exact matches only")
