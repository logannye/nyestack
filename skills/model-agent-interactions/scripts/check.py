"""Reconstruct a local transition law or check a recorded trajectory from a frozen schedule."""

from fractions import Fraction

from interactions import population, step, successors
from science import array, fields, integer


def distribution(model, claim):
    fields(claim, "claim", "state", "weights")
    size = 1 << model.n
    state = integer(claim["state"], "claim.state", 0, size - 1)
    weights = array(claim["weights"], "claim.weights", size, size)
    for i, w in enumerate(weights):
        integer(w, f"claim.weights[{i}]", 0, 10**6)
    total = sum(weights)
    if total == 0:
        raise ValueError("claim.weights: provide at least one positive relative weight")
    law = successors(model, state)
    scale = sum(law)
    result = {"state": state, "weights": law, "scale": scale}
    for i, (given, actual) in enumerate(zip(weights, law)):
        if given * scale != actual * total:
            return "refuted", dict(result, destination=i, claimed=str(Fraction(given, total)),
                                   actual=str(Fraction(actual, scale)))
    return "verified", result


def trajectory(model, claim):
    observed = "sites" in claim
    fields(claim, "claim", "states", "legal", *(["sites"] if observed else []))
    states = array(claim["states"], "claim.states", 2, 129)
    for i, x in enumerate(states):
        integer(x, f"claim.states[{i}]", 0, (1 << model.n) - 1)
    if type(claim["legal"]) is not bool:
        raise ValueError("claim.legal: provide true or false for this recorded trace")
    sites = [None] * (len(states) - 1)
    if observed:
        if model.schedule != "random":
            raise ValueError('claim.sites: supply site observations only for the "random" schedule')
        sites = array(claim["sites"], "claim.sites", len(sites), len(sites))
        for i, site in enumerate(sites):
            integer(site, f"claim.sites[{i}]", 0, model.n - 1)

    probability = Fraction(1)
    witness = {}
    for t, (x, y, site) in enumerate(zip(states, states[1:], sites), 1):
        law = successors(model, x)
        ways = int(step(model, x, site) == y) if observed else law[y]
        probability *= Fraction(ways, sum(law))
        if not ways:
            witness = {"tick": t, "from": x, "observed": y,
                       "allowed": [step(model, x, site)] if observed else [i for i, w in enumerate(law) if w]}
            reads = []
            if model.schedule == "random" and not observed:
                for choice in range(model.n):
                    step(model, x, choice, reads)
            else:
                step(model, x, site, reads)
            witness["reads"] = reads
            if observed:
                witness["site"] = site
            break
    legal = bool(probability)
    return ("verified" if legal == claim["legal"] else "refuted",
            {"legal": legal, "probability": str(probability), **witness})


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay the original schedule")
    model = population(problem["system"])
    claim = problem["claim"]
    if isinstance(claim, dict) and "states" in claim:
        return trajectory(model, claim)
    return distribution(model, claim)
