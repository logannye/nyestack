"""Reconstruct every successful comparison of the row scan in arXiv:2504.16393v1."""

import json


def scan(x, y):
    """Trace Algorithm 2.1 for two equally long, sorted integer sequences."""
    if len(x) != len(y) or not x:
        raise ValueError("Provide two nonempty lists of equal length.")
    for name, values in (("X", x), ("Y", y)):
        if any(type(v) is not int for v in values) or list(values) != sorted(values):
            raise ValueError(f"{name} must contain nondecreasing integers.")
    values = []
    rows = []
    ip = 0
    for i, a in enumerate(x):
        start = cp = ip
        advances = 0
        for b in y:
            value = a + b
            while cp < len(values) and values[cp] <= value:
                advances += 1
                cp += 1
            values.insert(cp, value)
            if i + 1 < len(x) and value <= x[i + 1] + y[0]:
                ip = cp
        rows.append({"start": start, "end": cp, "advances": advances})
    resets = [prev["end"] - cur["start"] for prev, cur in zip(rows, rows[1:])]
    total = sum(row["advances"] for row in rows)
    limit = 2 * len(x) ** 2
    return {"values": values, "rows": rows, "resets": resets,
            "correct_output": values == sorted(a + b for a in x for b in y),
            "telescoped": rows[-1]["end"] - rows[0]["start"] + sum(resets),
            "advances": total, "limit": limit, "refutes_limit": total > limit}


def example():
    return {"restarts": scan(range(4), [0, 4, 8, 12]),
            "separated_rows": scan([0, 4, 8, 12], range(4))}


if __name__ == "__main__":
    print(json.dumps(example()))
