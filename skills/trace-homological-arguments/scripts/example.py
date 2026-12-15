"""Read the extension class from lifts in two quotients of the integer lattice."""

import json


def quotient(twist):
    """Relations 2e = 0 and twist*e + 2f = 0, with e in the subobject."""
    def reduce(x, y):
        multiples, b = divmod(y, 2)
        return ((x - twist*multiples) % 2, b)

    def order(x, y):
        return next(k for k in range(1, 5) if reduce(k*x, k*y) == (0, 0))

    subgroup = [reduce(x, 0) for x in range(2)]
    lifts = [reduce(x, 1) for x in range(2)]
    lift_orders = [order(*v) for v in lifts]
    return dict(subgroup=subgroup, lifts=lifts, lift_orders=lift_orders,
                splits=2 in lift_orders)


if __name__ == "__main__":
    print(json.dumps({"diagonal": quotient(0), "twisted": quotient(1)}, sort_keys=True))
