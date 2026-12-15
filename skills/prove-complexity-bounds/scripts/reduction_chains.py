"""Compose power-law upper bounds for a fixed chain with exact exponents."""

from dataclasses import dataclass
from fractions import Fraction
import json


def exact(value):
    if type(value) not in (int, str, Fraction):
        raise ValueError("supply an integer, Fraction or exact decimal string")
    return Fraction(value)


Exponent = int | str | Fraction


@dataclass(frozen=True)
class Edge:
    size: Exponent = Fraction(1)
    calls: Exponent = Fraction(0)
    rounds: Exponent = Fraction(0)
    local_work: Exponent = Fraction(0)
    local_depth: Exponent = Fraction(0)
    parameter_n: Exponent = Fraction(0)
    parameter_k: Exponent = Fraction(1)


def compose(edges, work, depth):
    """Input edges are in source-to-solver order. Bounds exclude parameter factors."""
    work, depth = exact(work), exact(depth)
    if not 0 <= depth <= work:
        raise ValueError("solver exponents need 0 <= depth <= work")
    n_power, k_power = Fraction(0), Fraction(1)
    for index, edge in reversed(list(enumerate(edges))):
        e = Edge(**{key: exact(value) for key, value in vars(edge).items()})
        if min(vars(e).values()) < 0 or e.rounds > e.calls or e.local_depth > e.local_work:
            raise ValueError(f"edge {index}: require nonnegative exponents, rounds <= calls, depth <= work")
        work = max(e.local_work, e.calls + e.size * work)
        depth = max(e.local_depth, e.rounds + e.size * depth)
        n_power, k_power = e.size*n_power + e.parameter_n*k_power, e.parameter_k*k_power
    return dict(work=str(work), depth=str(depth), parameter_n=str(n_power),
                parameter_k=str(k_power))


def preserves_gap(mapped_yes, mapped_no, required_yes, required_no):
    """All scores use the same maximization units."""
    y, n, high, low = map(exact, (mapped_yes, mapped_no, required_yes, required_no))
    if high <= low:
        raise ValueError("the promised yes threshold must exceed the no threshold")
    return y >= high and n <= low


def failure_bound(levels, solver_error):
    """Each outer-to-inner pair supplies a call cap and conditional local error."""
    error = exact(solver_error)
    if not 0 <= error <= 1:
        raise ValueError("solver error must lie in [0,1]")
    for calls, local in reversed(levels):
        local = exact(local)
        if type(calls) is not int or calls < 0 or not 0 <= local <= 1:
            raise ValueError("use nonnegative integer call caps and errors in [0,1]")
        error = min(Fraction(1), local + calls*error)
    return error


def example():
    single = Edge(local_work=2, local_depth=1)
    batch = Edge(calls="0.1", local_work=2, local_depth=1)
    return dict(single=compose([single], "2.9", 2), batch=compose([batch], "2.9", 2),
                gap_ok=preserves_gap("0.9", "0.2", "0.8", "0.2"),
                gap_lost=preserves_gap("0.9", "0.3", "0.8", "0.2"),
                mixed=compose([Edge(parameter_n=1), Edge(parameter_k=2)], 2, 1),
                error=str(failure_bound([(3, "0.01"), (2, 0)], "0.02")))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
