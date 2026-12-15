"""Propagate support overapproximations and compare two parity circuits."""

from itertools import product
import json


def supports(n, depth):
    """Bit masks track possible dependencies including zero for a constant."""
    masks = {0, *(1 << bit for bit in range(n))}
    for _ in range(depth):
        masks = {left | right for left in masks for right in masks}
    return masks


def parity_tree(bits, fan_in):
    if not bits or type(fan_in) is not int or fan_in < 2:
        raise ValueError("use a nonempty input and integral fan-in of at least two")
    wires = list(bits)
    depth = 0
    while len(wires) > 1:
        wires = [sum(wires[i:i + fan_in]) % 2 for i in range(0, len(wires), fan_in)]
        depth += 1
    return wires[0], depth


def example():
    n = 5
    inputs = list(product((0, 1), repeat=n))
    rows = []
    for arity in (2, n):
        outputs = [parity_tree(bits, arity) for bits in inputs]
        rows.append(dict(fan_in=arity, depth=outputs[0][1],
                         table=[answer for answer, _ in outputs]))
    layers = [sorted(supports(n, d)) for d in range(4)]
    return dict(inputs=n, layers=layers, circuits=rows)


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
