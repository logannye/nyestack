"""Reweight three possible answers to 2 + 3 by their reward."""

from fractions import Fraction
import json


PRIOR = {"4": 6, "5": 3, "Certainly 4": 1}


def correct(answer):
    return int(answer.split()[-1]) == 2 + 3


def flawed_reward(answer):
    return 2 if answer.startswith("Certainly") else int(correct(answer))


def evaluate(reward, factor):
    weights = {a: w * factor ** reward(a) for a, w in PRIOR.items()}
    total = sum(weights.values())
    pairs = {"win": 0, "tie": 0, "loss": 0}
    for answer, weight in weights.items():
        for rival, prior in PRIOR.items():
            delta = int(correct(answer)) - int(correct(rival))
            pairs[{-1: "loss", 0: "tie", 1: "win"}[delta]] += weight * prior
    return {
        "mean_reward": str(Fraction(sum(w * reward(a) for a, w in weights.items()), total)),
        "accuracy": str(Fraction(sum(w for a, w in weights.items() if correct(a)), total)),
        "against_prior": {k: str(Fraction(v, total * sum(PRIOR.values()))) for k, v in pairs.items()},
    }


if __name__ == "__main__":
    rewards = {"flawed": flawed_reward, "verified": correct}
    print(json.dumps({
        name: {factor: evaluate(reward, factor) for factor in (1, 2, 8)}
        for name, reward in rewards.items()
    }, sort_keys=True))
