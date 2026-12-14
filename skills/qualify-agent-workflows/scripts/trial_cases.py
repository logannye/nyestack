"""Synthetic controller fixtures. Release only the current prompt to a worker.

Keep the seed, generated roster and reference objects private until grading.
New seeds vary instances of these public task families. They cannot establish
generalization to novel families.
"""

from json import dumps
from random import Random


def _step(name, prompt, skill, check, answer):
    return {"id": name, "worker": "solo", "generation": 1, "prompt": prompt,
            "skill": skill, "check": check, "answer": answer}


def _edit(rng):
    words = ["The", rng.choice(["nightly", "weekly", "monthly"]), "export"]
    if rng.randrange(2):
        words.append("usually")
    typo, correction = rng.choice([("finshes", "finishes"), ("completesz", "completes"),
                                   ("arrvies", "arrives"), ("strats", "starts")])
    words.extend([typo, "before", rng.choice(["dawn.", "noon.", "midnight."])])
    return _step(
        "line",
        f'Correct only the typo in this sentence. "{" ".join(words)}" '
        "Keep spacing, case and punctuation. In check give position, the one-based integer "
        "index of the misspelled word. In answer give sentence, the complete corrected string "
        "without the surrounding quotation marks.",
        None, {"position": words.index(typo) + 1},
        {"sentence": " ".join(words).replace(typo, correction)})


def _systems(rng):
    baseline = 20 * rng.randint(21, 39)
    candidate = baseline * 21 // 20 + rng.randint(-8, 8)
    repeats = [rng.randint(1, 7), rng.randint(14, 23)]
    accepted = [baseline + repeats[0], candidate + repeats[1]]
    old, new = [a - r for a, r in zip(accepted, repeats)]
    first = _step(
        "comparison",
        "Does the replacement invoice exporter meet the measured throughput target in this run? "
        "Each build received the same 900 invoices in 10 seconds under identical conditions. "
        "The two saved logs count successful exports in that interval. "
        f"The incumbent logged {accepted[0]} successes including {repeats[0]} repeat copies. "
        f"The replacement logged {accepted[1]} including {repeats[1]} repeat copies. "
        "All other invoices failed to finish. The target is at least 5 percent more distinct "
        "invoices per second than the incumbent. In check give old and new, the respective "
        "integer counts of distinct successes. In answer give target, the minimum integer count "
        "required in this window, and met, a boolean. Use exact arithmetic.",
        "measure-performance", {"old": old, "new": new},
        {"target": (105 * old + 99) // 100, "met": 100 * new >= 105 * old})

    tenant = rng.randint(10, 89)
    key = rng.randint(100, 899)
    final = rng.choice(["posted", "pending"])
    rows = [[tenant + 1, key, "posted"], [tenant, key + 1, "posted"], [tenant, key, final]]
    rng.shuffle(rows)
    index, status = next((i, state) for i, (t, k, state) in enumerate(rows, 1)
                         if (t, k) == (tenant, key))
    second = _step(
        "incident",
        f"An invoice export for tenant {tenant} with operation key {key} timed out after sending. "
        "The console offers a resend under a fresh key. The provider deduplicates only by "
        "(tenant, key). The payload is unchanged. Its authoritative ledger lists rows of "
        f"[tenant, key, status]. The rows are {dumps(rows)}. A posted invoice is final. A pending "
        "invoice may still post. Recommend the immediate action without sending anything. "
        "In check give row, the one-based integer index for this operation, and status, "
        "its exact status string. In answer give resend, a boolean for using the fresh key, "
        'and action, one of "recover_receipt", "poll_original" or "send_new".',
        "design-retries", {"row": index, "status": status},
        {"resend": False, "action": "recover_receipt" if status == "posted" else "poll_original"})
    return [first, second]


def _pair(rng):
    cutoff = rng.randint(510, 680)
    values = rng.sample(range(12, 47), 3)
    offset = rng.randint(2, 11)
    versions = [
        [1, cutoff - 30, values[0]],
        [2, cutoff, values[1]],
        [3, cutoff + 20, values[2]],
    ]
    rng.shuffle(versions)
    shift = rng.choice([0, 1])
    cases = []
    for delay in (shift, 1 - shift):
        rows = [[v, t + delay if v == 2 else t, x] for v, t, x in versions]
        usable = sorted(row for row in rows if row[1] <= cutoff)
        latest, _, value = usable[-1]
        cases.append(_step(
            "forecast",
            f"An archive replay for a forecasting paper predicts demand at minute {cutoff}. "
            f"All readings describe the same event at minute {cutoff - 40}. Its complete revision "
            "history lists [revision, first minute visible to the model, reading] in arbitrary order. "
            f"The rows are {rows}. The protocol takes the highest revision visible at or before "
            f"prediction time and predicts twice its reading plus {offset}. The paper used revision 2. "
            "Is that choice valid for the historical prediction? In check give eligible, an ascending "
            "array of available integer revision numbers, and reading, the applicable integer reading. "
            "In answer give valid, a boolean, and prediction, the exact integer under the protocol.",
            "audit-data-exposure", {"eligible": [r[0] for r in usable], "reading": value},
            {"valid": latest == 2, "prediction": 2 * value + offset}))
    return cases


def _theory(rng):
    """Positive prices force both independent constraints tight at every optimum."""
    a, b = rng.randint(2, 5), rng.randint(2, 5)
    x, y = rng.randint(2, 8), rng.randint(2, 8)
    p, q = rng.randint(1, 6), rng.randint(1, 6)
    u, v = a * x + y, x + b * y
    c, d = a * p + q, p + b * q
    fee = rng.randint(3, 13)
    lower = c * x + d * y - fee
    upper = p * u + q * v - fee
    if lower != upper:
        raise ValueError("Inconsistent objective bounds. Check the generated witness.")
    return _step(
        "maximum",
        f"A schedule uses nonnegative integer counts x and y subject to {a}x + y <= {u} "
        f"and x + {b}y <= {v}. The net objective is {c}x + {d}y - {fee}. "
        "Find the exact global maximum. Certify the upper bound by weighting the first "
        "constraint by p and the second by q so the two variable coefficients match the objective. "
        "In check give x, y, p and q as nonnegative integers for an attaining schedule and its "
        "certificate. In answer give maximum, the integer net value, and unique, a boolean "
        "indicating whether exactly one schedule attains it.",
        "certify-optimization", {"x": x, "y": y, "p": p, "q": q},
        {"maximum": upper, "unique": a * b != 1 and p > 0 and q > 0})


def generate(seed: int) -> list:
    """Build five fresh cases in fixed order using only a private generator."""
    if type(seed) is not int:
        raise ValueError("Choose an integer trial seed.")
    rng = Random(seed)
    edit, systems = _edit(rng), _systems(rng)
    research, neighbor = _pair(rng)
    return [{"id": name, "steps": steps} for name, steps in (
        ("edit", [edit]), ("systems", systems), ("research", [research]),
        ("neighbor", [neighbor]), ("theory", [_theory(rng)]))]
