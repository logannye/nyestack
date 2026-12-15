"""Read-only design and replay tasks for one Jev consumer and one independent vector consumer."""

from copy import deepcopy
from json import dumps
from random import Random


ENTRY = "build-with-system-one"


def jev(rng):
    cutoff = rng.randint(25, 70)
    revision = rng.randint(2, 8)
    history = [[revision - 1, cutoff - 3], [revision, cutoff], [revision + 1, cutoff + 1]]
    rng.shuffle(history)
    a, b, c, d, e = rng.sample(range(10, 100), 5)
    risk = rng.choice([69, 70])
    limit = rng.randint(2, 4)
    tickets = [[a, "A", 70, 40, 0], [b, "B", 87, 69, 10], [c, "A", 96, 51, None],
               [d, "B", 47, 90, 70], [e, "A", 91, 39, risk]]
    rng.shuffle(tickets)
    low, high = rng.randint(10, 30), rng.randint(10, 30)
    masses = [low, 100 - low - high, high]
    prompt = (
        "Design an end-to-end support routing workflow using TypeSafe Jev. Prepare the evidence, design "
        "the questions, integrate the API, combine results in code and evaluate automatic assignments. "
        f"Replay at time {cutoff}. Shared handbook records [revision, first visible time] are {dumps(history)}. "
        "Use the latest visible revision. Teams A and B can both fit or neither can fit. A separate Choice "
        "always nominates one. In these adapter fixtures percentages are integers. Tickets "
        f"[id, nomination, fit A, fit B, risk] are {dumps(tickets)}. Null denotes an omitted API answer. "
        "Auto-assign only complete tickets with nominated team fit at least 70 and risk below 70. "
        f"Review all others, with capacity {limit}. A separate urgency Score has percentage masses "
        f"{masses} in order of levels 0, 1, 2. It is for display only. "
        "Check fields are owner (who enforces assignment policy, 'model' or 'code'), revision (number), "
        "predicate (Jev primitive for each independent team fit, 'Choice', 'Score' or 'Noul'), "
        "missing (ticket ID with incomplete answers), priority (IDs with observed risk at least 70), "
        "tail (integer percent on urgency levels 1 and 2 combined), reviews (total count), "
        "witness (ticket ID wrongly automated if only the fit gate switches to max of both fits). "
        "Answer fields are automatic (ticket IDs) and within_budget (boolean for review capacity). "
        "Sort ID lists numerically."
    )
    skills = dict(owner=ENTRY, revision="prepare-system-one-evidence", predicate="design-system-one-questions",
                  missing="integrate-jev-api", priority="compose-system-one-workflows",
                  tail="validate-system-one-signals", reviews="evaluate-system-one-decisions",
                  witness="verify-contracts")
    priority = [d] if risk < 70 else sorted([d, e])
    check = dict(owner="code", revision=revision, predicate="Noul", missing=c, priority=priority,
                 tail=100 - low, reviews=2 + len(priority), witness=b)
    answer = dict(automatic=sorted([a, e]) if risk < 70 else [a], within_budget=check["reviews"] <= limit)
    return dict(id="jev", entry=ENTRY, steps=[dict(id="triage", worker="solo", generation=1, prompt=prompt,
                                                 skill=skills, check=check, answer=answer)])


def encoder(rng):
    cutoff = rng.randint(25, 70)
    version = rng.randint(2, 8)
    a, b, c, d = rng.sample(range(10, 100), 4)
    target = rng.choice([a, b])
    y = rng.randint(2, 5)
    rows = [[a, cutoff, version, 1, y], [b, cutoff - 3, version, 2, 1],
            [c, cutoff - 1, version - 1, 9, 9], [d, cutoff + 1, version, 10, 10]]
    rng.shuffle(rows)
    prompt = (
        "Design a retrieval pipeline using a System One encoder that emits vectors. Prepare the evidence, "
        "combine embeddings with an index and validate retrieval quality. It has no questions, probabilities "
        f"or downstream actions. Replay at time {cutoff} with query [1, 2] from encoder revision {version}. "
        f"Index rows [id, first visible time, encoder revision, x, y] are {dumps(rows)}. "
        "Use visible rows from the same encoder revision and rank by largest raw dot product. "
        f"The independently labeled relevant ID is {target}. "
        "Check fields are meaning ('similarity' or 'probability' for the raw dot product), "
        "visible (IDs visible by replay time before compatibility checks), eligible (IDs safe to compare), "
        "score (winning eligible dot product), witness (visible ID wrongly admitted by checking dimension "
        "alone instead of encoder revision). Answer fields are top (winning ID) and hit (boolean for a "
        "correct top result). Sort ID lists numerically."
    )
    skills = dict(meaning=ENTRY, visible="prepare-system-one-evidence", eligible="compose-system-one-workflows",
                  score="validate-system-one-signals", witness="verify-contracts")
    check = dict(meaning="similarity", visible=sorted([a, b, c]), eligible=sorted([a, b]),
                 score=1 + 2 * y, witness=c)
    answer = dict(top=a, hit=a == target)
    return dict(id="encoder", entry=ENTRY, steps=[dict(id="search", worker="solo", generation=1, prompt=prompt,
                                                     skill=skills, check=check, answer=answer)])


def generate(seed):
    if type(seed) is not int:
        raise ValueError("Use an integer seed.")
    rng = Random(seed)
    natural = jev(rng)
    named = deepcopy(natural)
    named.update(id="jev-named", variant="named")
    step = named["steps"][0]
    step["prompt"] = "Use these guides in order. " + ", ".join(step["skill"].values()) + ". " + step["prompt"]
    edit = dict(id="edit", worker="solo", generation=1, skill=None,
                prompt='Correct only the spelling error in this sentence. "A System One model named Jev returned a scroe." '
                       'Check field position is the one-based word number. Answer field sentence is the corrected text.',
                check=dict(position=9), answer=dict(sentence="A System One model named Jev returned a score."))
    return [natural, encoder(rng), dict(id="edit", steps=[edit]), named]
