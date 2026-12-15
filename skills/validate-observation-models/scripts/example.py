"""Forward-fold rational source rates through an exclusive detection matrix."""

from fractions import Fraction
import json


def observe(source, response, exposure=1, background=None):
    """Rows are recorded bins, columns are source types. Background is in recorded counts."""
    rates = tuple(map(Fraction, source))
    rows = tuple(tuple(map(Fraction, row)) for row in response)
    exposure = Fraction(exposure)
    if not rates or not rows or any(len(row) != len(rates) for row in rows):
        raise ValueError("Provide one response column per source type and at least one bin")
    counts = (0,) * len(rows) if background is None else tuple(map(Fraction, background))
    if len(counts) != len(rows) or min(*rates, *counts, exposure) < 0:
        raise ValueError("Supply one background per bin and nonnegative rates, counts and exposure")
    efficiency = tuple(map(sum, zip(*rows)))
    if any(min(row) < 0 for row in rows) or max(efficiency) > 1:
        raise ValueError("Each type needs nonnegative probabilities summing to at most one")
    expected = tuple(b + exposure * sum(p*s for p, s in zip(row, rates))
                     for row, b in zip(rows, counts))
    total = sum(expected)
    missed = exposure * sum(s*(1-e) for s, e in zip(rates, efficiency))
    blind = tuple(j for j, e in enumerate(efficiency) if exposure * e == 0)
    return dict(expected=expected, conditional=tuple(x / total for x in expected) if total else None,
                missed=missed, blind=blind)


if __name__ == "__main__":
    print(json.dumps({"survey": observe((4, 4), ((1, 0), (0, "1/4"))),
                      "blind": observe((4, 4), ((1, 0), (0, 0)))}, default=str, sort_keys=True))
