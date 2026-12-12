"""Test a candidate periodic diffusion stencil at a fixed elapsed time."""

from fractions import Fraction
import json


def advance(values, ratio):
    return [x + ratio * (values[i - 1] - 2 * x + values[(i + 1) % len(values)])
            for i, x in enumerate(values)]


def run(cells, steps):
    ratio = Fraction(cells * cells, 64 * steps)
    values = [Fraction(2), Fraction(0)] * (cells // 2)
    initial = sum(values) / cells
    for _ in range(steps):
        values = advance(values, ratio)
    return dict(cells=cells, steps=steps, ratio=str(ratio), mass=str(sum(values) / cells),
                conserved=sum(values) / cells == initial, minimum=str(min(values)),
                maximum=str(max(values)), amplitude=str((values[0] - values[1]) / 2))


if __name__ == "__main__":
    print(json.dumps([run(4, 1), run(8, 1), run(8, 4)], sort_keys=True))
