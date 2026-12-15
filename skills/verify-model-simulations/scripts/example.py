"""Trace binary widths without materializing a doubly exponential integer."""

import json


def simulate(modulus, steps):
    if type(modulus) is not int or modulus < 2:
        raise ValueError("use an integer modulus of at least two")
    if type(steps) is not int or steps < 0:
        raise ValueError("steps must be a nonnegative integer")
    state = 2 % modulus
    trace = []
    for index in range(steps + 1):
        if index:
            product = state * state
            state = product % modulus
        bits = product.bit_length() if index else 0
        if bits > 2 * modulus.bit_length() or state != pow(2, 1 << index, modulus):
            raise ArithmeticError(f"simulation invariant failed at step {index}")
        trace.append(dict(step=index, exact_bits=(1 << index) + 1,
                          residue=state, product_bits=bits))
    return trace


def example():
    modulus = 251
    trace = simulate(modulus, modulus.bit_length())
    return dict(modulus=modulus, trace=trace)


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
