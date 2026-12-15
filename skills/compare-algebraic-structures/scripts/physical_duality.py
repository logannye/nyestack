"""Two-level real observable algebras. Check both directions on a basis."""

import json


def multiply(a, b):
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in zip(*b)) for row in a)


def transpose(a):
    return tuple(zip(*a))


def check(*, diagonal=False, reverse=False, target_boundary=1):
    """Try exchanging the two states, optionally transposing each operator first."""
    if type(diagonal) is not bool or type(reverse) is not bool:
        raise ValueError("Specify diagonal and reverse as booleans to fix the claimed sector and map.")
    if type(target_boundary) is not int or target_boundary not in (0, 1):
        raise ValueError("Choose target boundary state 0 or 1")
    swap = ((0, 1), (1, 0))
    unit = ((1, 0), (0, 1))
    step = ((1, 0), (0, -1))
    dual_step = ((-1, 0), (0, 1))

    def transport(a):
        return multiply(multiply(swap, transpose(a) if reverse else a), swap)

    def tick(u, a):
        return multiply(multiply(transpose(u), a), u)

    basis = {f"E{i}{j}": tuple(tuple(int(r == i and s == j) for s in range(2))
                               for r in range(2))
             for i in range(2) for j in range(2) if not diagonal or i == j}
    failed = next(([i, j] for i, a in basis.items() for j, b in basis.items()
                   if transport(multiply(a, b)) != multiply(transport(a), transport(b))), None)
    checks = {
        "unit": transport(unit) == unit,
        "inverse": all(transport(transport(a)) == a and transport(a) in basis.values()
                       for a in basis.values()),
        "adjoint": all(transport(transpose(a)) == transpose(transport(a)) for a in basis.values()),
        "product": failed is None,
        "step": all(transport(tick(step, a)) == tick(dual_step, transport(a)) for a in basis.values()),
        "boundary": all(transport(a)[target_boundary][target_boundary] == a[0][0]
                        for a in basis.values()),
    }
    return {"checks": checks, "failed_pair": failed, "equivalent": all(checks.values())}


def example():
    return {"full": check(), "transposed": check(reverse=True),
            "diagonal": check(diagonal=True, reverse=True), "wrong_sector": check(target_boundary=0)}


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
