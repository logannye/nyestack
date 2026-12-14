"""Exact discrete systems shared by the four feedback checks. See references/cybernetics.md."""

from fractions import Fraction
from math import lcm
from types import SimpleNamespace

from science import array, fields, integer, rational


def _bounded(values, path):
    denominator = 1
    for x in values:
        denominator = lcm(denominator, x.denominator)
        if denominator > 10**8 or abs(x) > 10**8:
            raise ValueError(f"{path}: use magnitudes and a common denominator at most 10^8")


def vector(data, path, size):
    row = [rational(x, f"{path}[{i}]") for i, x in enumerate(array(data, path, size, size))]
    _bounded(row, path)
    return row


def matrix(data, path, rows, cols):
    result = [vector(row, f"{path}[{i}]", cols)
              for i, row in enumerate(array(data, path, rows, rows))]
    _bounded((x for row in result for x in row), path)
    return result


def linear(system):
    """The sign convention is u = -K y, with the indicated observation delay."""
    fields(system, "system", "version", "kind", "A", "B", "C", "K", "delay",
           "state", "action", "noise", "disturbance")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "linear":
        raise ValueError("system.kind: supply a linear system")
    n, m, p = (len(array(system[k], "system." + k, 1, 6)) for k in ("state", "action", "noise"))
    data = {k: matrix(system[k], "system." + k, r, c)
            for k, r, c in (("A", n, n), ("B", n, m), ("C", p, n), ("K", m, p))}
    numbers = [x for mat in data.values() for row in mat for x in row]
    for k, size in (("state", n), ("action", m), ("noise", p), ("disturbance", n)):
        data[k] = vector(system[k], "system." + k, size)
        if any(x < 0 or (k == "state" and x == 0) for x in data[k]):
            raise ValueError(f"system.{k}: use positive state radii and nonnegative other radii")
        numbers.extend(data[k])
    _bounded(numbers, "system")
    return SimpleNamespace(n=n, m=m, p=p, delay=integer(system["delay"], "system.delay", 0, 1), **data)


def finite(system):
    """Nonempty successor sets give the environment the last move at each step."""
    fields(system, "system", "version", "kind", "observe", "initial", "safe", "next")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "finite":
        raise ValueError("system.kind: supply a finite system")
    labels = array(system["observe"], "system.observe", 1, 16)
    n = len(labels)
    for i, value in enumerate(labels):
        integer(value, f"system.observe[{i}]", 0, 15)

    def subset(values, path):
        items = [integer(x, f"{path}[{i}]", 0, n - 1)
                 for i, x in enumerate(array(values, path, 1, n))]
        if len(set(items)) != len(items):
            raise ValueError(f"{path}: list each state once")
        return items

    rows = array(system["next"], "system.next", n, n)
    a = len(array(rows[0], "system.next[0]", 1, 8))
    for i, row in enumerate(rows):
        where = f"system.next[{i}]"
        for j, states in enumerate(array(row, where, a, a)):
            subset(states, f"{where}[{j}]")
    return SimpleNamespace(n=n, a=a, observe=labels, next=rows,
                           initial=subset(system["initial"], "system.initial"),
                           safe=subset(system["safe"], "system.safe"))


def eye(n):
    return [[Fraction(i == j) for j in range(n)] for i in range(n)]


def transpose(a):
    return [list(row) for row in zip(*a, strict=True)]


def mv(a, x):
    return [sum(u * v for u, v in zip(row, x, strict=True)) for row in a]


def mm(a, b):
    return transpose([mv(a, col) for col in transpose(b)])


def add(a, b):
    return [[x + y for x, y in zip(left, right, strict=True)]
            for left, right in zip(a, b, strict=True)]


def sub(a, b):
    return [[x - y for x, y in zip(left, right, strict=True)]
            for left, right in zip(a, b, strict=True)]


def closed_loop(system):
    """Return the nominal map, augmenting by the previous physical state for a one-tick delay."""
    gain = mm(system.B, mm(system.K, system.C))
    if not system.delay:
        return sub(system.A, gain)
    top = [row + [-x for x in g] for row, g in zip(system.A, gain, strict=True)]
    return top + [row + [Fraction(0)] * system.n for row in eye(system.n)]


def show(value):
    if isinstance(value, (tuple, list)):
        return [show(x) for x in value]
    if isinstance(value, dict):
        return {k: show(v) for k, v in value.items()}
    return str(value) if isinstance(value, Fraction) else value
