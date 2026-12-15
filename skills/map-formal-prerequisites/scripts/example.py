"""Separate a missing declaration from an available result with extra side conditions."""

import json


def gaps(needed, library, available):
    result = {}
    for name, signatures in needed.items():
        if name not in library:
            result[name] = "unlocated"
        elif signatures != library[name][0]:
            result[name] = "type mismatch"
        else:
            result[name] = sorted(set(library[name][1]) - set(available))
    return result


if __name__ == "__main__":
    needs = {"cancel": "field", "add": "group", "halve": "ring", "classify": "module"}
    found = {"cancel": ("field", ["nonzero"]), "add": ("group", []), "halve": ("field", [])}
    print(json.dumps(gaps(needs, found, [])))
