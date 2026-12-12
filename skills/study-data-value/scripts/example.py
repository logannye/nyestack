"""Compare one extra label with every single-point replacement."""

from fractions import Fraction
import json


SEED = (0, 28)
POOL = (18, 22, 26)
TEST = range(1, 28, 2)


def fit_and_test(points, cutoff):
    labels = {x: x >= cutoff for x in points}
    errors = []
    for x in TEST:
        nearest = min(labels, key=lambda y: (abs(x - y), y))
        if labels[nearest] != (x >= cutoff):
            errors.append(x)
    return {"labels": len(labels), "correct": len(TEST) - len(errors), "misses": errors}


def compare(cutoff):
    seed = fit_and_test(SEED, cutoff)
    runs = {p: fit_and_test((*SEED, p), cutoff) for p in POOL}
    candidate = sorted(POOL)[len(POOL) // 2]
    farthest = max(POOL, key=lambda p: min(abs(p - x) for x in SEED))
    random_mean = Fraction(sum(row["correct"] for row in runs.values()), len(runs))
    score = runs[candidate]["correct"]
    return {
        "cases": len(TEST), "seed": seed, "additions": runs,
        "median": candidate, "farthest": farthest,
        "gain_over_seed": score - seed["correct"],
        "gain_over_uniform": str(score - random_mean),
        "gain_over_farthest": score - runs[farthest]["correct"],
    }


if __name__ == "__main__":
    print(json.dumps({cutoff: compare(cutoff) for cutoff in (10, 12)}, sort_keys=True))
