"""Replay a one-dimensional balance with independently recorded face amounts."""

from fractions import Fraction
import json


def balance(before, after, left, right, sources, inflow, outflow):
    series = before, after, left, right, sources
    if not before or any(len(row) != len(before) for row in series):
        raise ValueError("Supply one value per cell for every field")
    for row in (*series, (inflow, outflow)):
        if any(type(x) not in (int, Fraction) for x in row):
            raise ValueError("Use integer or rational integrated amounts")
    cells = [b - a + r - l - s for a, b, l, r, s in zip(*series)]
    faces = [r - l for r, l in zip(right[:-1], left[1:])]
    ends = [left[0] - inflow, right[-1] - outflow]
    total = sum(after) - sum(before) + outflow - inflow - sum(sources)
    return dict(cells=list(map(str, cells)), faces=list(map(str, faces)),
                boundary=list(map(str, ends)), total=str(total),
                balanced=not any(cells + faces + ends + [total]))


if __name__ == "__main__":
    reports = dict(
        transfer=balance([3, 1], [2, 2], [1, 2], [2, 1], [0, 0], 1, 1),
        cancellation=balance([3, 1], [3, 1], [1, 2], [2, 1], [0, 0], 1, 1),
        mismatched=balance([1]*3, [1]*3, [0, 1, 0], [0, 1, 0], [0]*3, 0, 0),
        injection=balance([3], [5], [2], [0], [0], 2, 0),
    )
    print(json.dumps(reports, sort_keys=True))
