"""Check a finite prefix substitution certificate for safety at every word length."""

from itertools import product
import json


# Start at state 0. A visit to state 3 would refute the claim.
ACTIONS = {"a": (1, 2, 0, 3), "b": (0, 0, 1, 3)}


def words(length):
    return ("".join(letters) for letters in product(ACTIONS, repeat=length))


def run(word):
    state = 0
    for letter in word:
        state = ACTIONS[letter][state]
    return state


def check(replacements):
    """Audit the fixed machine's cutoff at two, retaining the finite result independently."""
    base = {w: run(w) for length in range(3) for w in words(length)}
    failures = []
    for prefix in words(3):
        shorter = replacements.get(prefix)
        if shorter not in base or base[shorter] != run(prefix):
            failures.append(prefix)
    safe = 3 not in base.values()
    return {"base": base, "safe_through_two": safe, "uncovered": failures,
            "descent_complete": not failures, "all_lengths_supported": safe and not failures}


def example():
    # The shortest representatives for states 0, 1 and 2 are ε, a and aa.
    replacements = {word: ("", "a", "aa")[run(word)] for word in words(3)}
    return {"certificate": replacements, "with_descent": check(replacements),
            "without_descent": check({})}


if __name__ == "__main__":
    print(json.dumps(example()))
