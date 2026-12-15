"""Test the fresh-source reduction against all two-state binary automata, starting at zero."""

from itertools import product
import json


def reachable(table, accepting, fresh):
    source = len(table) if fresh else 0
    graph = [*table, table[0]] if fresh else table
    pending = [source]
    visited = set()
    while pending:
        state = pending.pop()
        if state in accepting:
            return True
        if state not in visited:
            visited.add(state)
            pending.extend(graph[state])
    return False


def by_words(table, accepting):
    for length in range(1, len(table) + 1):
        for word in product(range(2), repeat=length):
            state = 0
            for symbol in word:
                state = table[state][symbol]
            if state in accepting:
                return True
    return False


def example():
    machines = positives = 0
    original_errors = []
    fresh_errors = []
    for entries in product(range(2), repeat=4):
        table = (entries[:2], entries[2:])
        for mask in range(4):
            accepting = [s for s in range(2) if mask & (1 << s)]
            expected = by_words(table, accepting)
            machines += 1
            positives += expected
            for fresh, errors in [(False, original_errors), (True, fresh_errors)]:
                if reachable(table, accepting, fresh) != expected:
                    errors.append(dict(table=table, accepting=accepting, expected=expected))
    return dict(machines=machines, positives=positives, original_errors=original_errors,
                fresh_errors=fresh_errors)


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
