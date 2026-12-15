"""Compare complete lifting with cancellation at an unchanged modulus."""

from math import gcd
import json


def lift(a, b, modulus):
    """Return every class modulo a positive modulus solving a*x = b."""
    if modulus < 1:
        raise ValueError("modulus must be positive")
    divisor = gcd(a, modulus)
    if b % divisor:
        return []
    step = modulus // divisor
    first = 0 if step == 1 else ((b // divisor) * pow(a // divisor, -1, step)) % step
    return [first + j * step for j in range(divisor)]


if __name__ == "__main__":
    print(json.dumps({
        "reduced": lift(2, 3, 5),
        "lifted": lift(6, 9, 15),
        "unchanged_modulus": lift(2, 3, 15),
        "obstructed": lift(6, 8, 15),
    }, sort_keys=True))
