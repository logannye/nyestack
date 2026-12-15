"""Find obstructions to computing OR with one deterministic coordinate query."""

from itertools import product
import json


def audit(oracles):
    """Each string is one complete oracle. Query choice precedes its answer."""
    tables = sorted(set(oracles))
    if not tables or not tables[0]:
        raise ValueError("provide a nonempty promise of nonempty bit strings")
    width = len(tables[0])
    if any(len(row) != width or set(row) - set("01") for row in tables):
        raise ValueError("use binary oracle tables of one common length")

    strategies = []
    for position in range(width):
        for zero, one in product("01", repeat=2):
            reply = zero + one
            failures = [table for table in tables
                        if reply[int(table[position])] != max(table)]
            strategies.append(dict(query=position, reply=reply, failures=failures))
    return dict(strategies=strategies,
                uniform=any(not s["failures"] for s in strategies),
                per_oracle=all(any(table not in s["failures"] for s in strategies)
                               for table in tables))


if __name__ == "__main__":
    print(json.dumps(dict(agreement=audit(["00", "11"]),
                          unrestricted=audit(["00", "01", "10", "11"])), sort_keys=True))
