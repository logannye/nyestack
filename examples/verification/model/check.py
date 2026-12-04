"""Explore interleavings at one trusted acceptance boundary and replay counterexamples.

This finite design oracle has no network, database, model-provider or third-party dependencies.
Run it with Python 3.10 or later. It never reads or modifies a repository.
"""
from collections import deque
from dataclasses import dataclass, replace
import json


SUBJECTS = ("A@base0", "A@base1", "(A+B)@base1")
BASIC, OVERLAP = 1, 2
FIXED = "guarded"
MUTATIONS = {
    "split_fence_check_from_publish": "expired or superseded grant published",
    "ignore_exact_subject": "evidence belongs to another combined revision",
    "omit_overlap_obligation": "overlap outcome was never checked",
    "skip_effect_deduplication": "second acceptance effect for one revision",
}


@dataclass(frozen=True)
class Attempt:
    subject: int = -1
    delivered: bool = False
    passed: int = 0
    prepared: bool = False


@dataclass(frozen=True)
class State:
    target: int = 0
    issued: int = 0
    live: bool = False
    attempts: tuple = (Attempt(), Attempt())
    published: int = 0


def amend(state, i, attempt):
    updated = list(state.attempts)
    updated[i] = attempt
    return replace(state, attempts=tuple(updated))


def eligible(state, i, mode, *, trust_precheck=False):
    a = state.attempts[i]
    current = (state.live and state.issued == i + 1)
    demand = BASIC
    if state.target == 2 and mode != "omit_overlap_obligation":
        demand |= OVERLAP
    return (
        (current or (trust_precheck and mode == "split_fence_check_from_publish"))
        and (a.subject == state.target or mode == "ignore_exact_subject")
        and (a.passed & demand) == demand
        and (not state.published & (1 << state.target) or mode == "skip_effect_deduplication")
    )


def audit_effect(before, i):
    a = before.attempts[i]
    if not before.live or before.issued != i + 1:
        return "expired or superseded grant published"
    if a.subject != before.target:
        return "evidence belongs to another combined revision"
    if not a.passed & BASIC:
        return "baseline has no passing result"
    if SUBJECTS[before.target].startswith("(A+B)") and not a.passed & OVERLAP:
        return "overlap outcome was never checked"
    if before.published & (1 << before.target):
        return "second acceptance effect for one revision"
    return None


def edges(s, mode):
    if s.target < 2:
        yield "advance target to " + SUBJECTS[s.target + 1], replace(s, target=s.target + 1), None

    if not s.live and s.issued < 2:
        i = s.issued
        changed = amend(s, i, Attempt(subject=s.target))
        yield f"issue grant {i+1} for {SUBJECTS[s.target]}", replace(changed, issued=i+1, live=True), None
    if s.live:
        yield f"expire grant {s.issued} in store", replace(s, live=False), None

    for i in range(s.issued):
        a = s.attempts[i]
        name = f"worker {i+1}"
        if not a.delivered:
            yield f"deliver dispatch to {name}", amend(s, i, replace(a, delivered=True)), None
            continue
        yield f"redeliver same dispatch to {name}", s, None
        for bit, label in ((BASIC, "baseline"), (OVERLAP, "overlap")):
            if bit == OVERLAP and a.subject != 2:
                continue
            if not a.passed & bit:
                yield f"record {label} pass for {name}'s subject", amend(s, i, replace(a, passed=a.passed | bit)), None

        if not a.prepared and eligible(s, i, mode):
            yield f"precheck {name}'s acceptance proposal", amend(s, i, replace(a, prepared=True)), None
        if a.prepared:
            if eligible(s, i, mode, trust_precheck=True):
                successor = replace(s, published=s.published | (1 << s.target))
                yield f"commit acceptance from {name} for {SUBJECTS[s.target]}", successor, audit_effect(s, i)
            else:
                yield f"reject stale or duplicate publication from {name}", s, None


def path(predecessor, state):
    steps = []
    while predecessor[state] is not None:
        state, event = predecessor[state]
        steps.append(event)
    return steps[::-1]


def explore(mode):
    initial = State()
    predecessor = {initial: None}
    queue = deque([initial])
    transitions = duplicates = 0
    accepted = set()
    witness = None
    while queue:
        s = queue.popleft()
        for event, nxt, error in edges(s, mode):
            transitions += 1
            if error:
                return {"result": "counterexample", "violation": error, "trace": path(predecessor, s) + [event]}
            if event.startswith("redeliver"):
                duplicates += 1
            if event.startswith("commit acceptance"):
                accepted.add(SUBJECTS[s.target])
                if witness is None and s.target == 2 and s.issued == 2 and s.attempts[0].prepared:
                    witness = path(predecessor, s) + [event]
            if nxt not in predecessor:
                predecessor[nxt] = (s, event)
                queue.append(nxt)
    return {"result": "reachable graph exhausted", "reachable_states": len(predecessor),
            "enabled_transitions_checked": transitions, "idempotent_redispatch_transitions": duplicates,
            "subjects_with_successful_acceptance": sorted(accepted), "takeover_acceptance_witness": witness}


def main():
    good = explore(FIXED)
    if (good["result"] != "reachable graph exhausted" or not good["takeover_acceptance_witness"]
            or set(good["subjects_with_successful_acceptance"]) != set(SUBJECTS)
            or not good["idempotent_redispatch_transitions"]):
        raise RuntimeError(f"reference safety or reachability failure: {good}")
    controls = {mode: explore(mode) for mode in MUTATIONS}
    for mode, expected in MUTATIONS.items():
        if controls[mode].get("violation") != expected:
            raise RuntimeError(f"{mode} expected {expected!r}, observed {controls[mode]}")
    print(json.dumps({"bound": {"target_sequence": SUBJECTS, "maximum_monotonic_grants": 2,
                      "checks": ["baseline", "overlap when A+B"], "acceptance_slot": 1},
                      "reference": good, "mutation_controls": controls}, indent=2))


if __name__ == "__main__":
    main()
