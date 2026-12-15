"""Reconstruct labeled binary rings and find a property that breaks rotation symmetry."""

from itertools import product
import json


def rotate(word, shift):
    return word[shift:] + word[:shift]


def rings(width):
    if width < 1:
        raise ValueError("A marked position requires a positive width.")
    orbits = {}
    for bits in product("01", repeat=width):
        word = "".join(bits)
        representative = min(rotate(word, k) for k in range(width))
        shift = next(k for k in range(width) if rotate(representative, k) == word)
        orbits.setdefault(representative, {})[word] = shift
    rows = []
    for representative, shifts in orbits.items():
        stabilizer = [k for k in range(width) if rotate(representative, k) == representative]
        rows.append(dict(representative=representative, shifts=shifts, stabilizer=stabilizer,
                         weight=width // len(stabilizer)))
    return dict(orbits=rows, labeled=sum(r["weight"] for r in rows),
                constant_ones=all(len({w.count("1") for w in orbit}) == 1 for orbit in orbits.values()),
                split_by_mark=[key for key, orbit in orbits.items() if len({w[0] for w in orbit}) > 1])


if __name__ == "__main__":
    print(json.dumps(rings(4), sort_keys=True))
