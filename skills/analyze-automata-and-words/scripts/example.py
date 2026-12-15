"""Find shortest common reset words by breadth-first search on nonempty subsets."""

from collections import deque
from itertools import combinations
import json


def shortest_reset(actions, states):
    """Map each letter to a total transformation of {0, ..., n-1}."""
    if not actions:
        raise ValueError("Specify at least one letter and a total table.")
    n = len(next(iter(actions.values())))
    for letter, image in actions.items():
        if not isinstance(letter, str) or len(letter) != 1 or not n or len(image) != n:
            raise ValueError(f"{letter!r}: use one character and a common nonzero table size.")
        if any(type(q) is not int or not 0 <= q < n for q in image):
            raise ValueError(f"{letter!r}: supply one valid destination per state.")
    original = tuple(states)
    if not original or any(type(q) is not int or not 0 <= q < n for q in original):
        raise ValueError("Choose a nonempty subset of the table's states.")
    start = frozenset(original)
    queue = deque([(start, "")])
    seen = {start}
    while queue:
        current, word = queue.popleft()
        if len(current) == 1:
            return word
        for symbol, image in actions.items():
            target = frozenset(image[q] for q in current)
            if target not in seen:
                seen.add(target)
                queue.append((target, word + symbol))
    return None


def example():
    letters = {"a": (1, 2, 0), "b": (0, 1, 0)}
    pairs = [{"states": pair, "word": shortest_reset(letters, pair)}
             for pair in combinations(range(3), 2)]
    common = shortest_reset(letters, range(3))
    return {"pairs": pairs, "common": common,
            "pairs_within_three": all(p["word"] is not None and len(p["word"]) <= 3 for p in pairs),
            "common_within_three": common is not None and len(common) <= 3}


if __name__ == "__main__":
    print(json.dumps(example(), ensure_ascii=False))
