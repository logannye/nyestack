"""Check the installed arithmetic and finite bounds against the precise receiving cases."""

from itertools import product
import json
from math import comb, gcd, prod
import subprocess
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from proof_cases import ROOT, check, compare, run  # noqa: E402
from proof_catalog import Library, lookup  # noqa: E402

OWNERS = {
    "lift-classes": ["prove-arithmetic-reductions"],
    "residue-sum": ["bound-arithmetic-sums"],
    "pell-sequence": ["bound-diophantine-approximation"],
    "sieve-boundary": ["audit-sieve-arguments"],
    "all-moduli": ["analyze-local-global-obstructions"],
    "scan-cost": ["derive-amortized-bounds"],
    "leaf-order": ["derive-graph-decompositions"],
    "cycle-packing": ["prove-extremal-bounds"],
    "pair-code": ["apply-information-theory"],
    "future-reading": ["apply-information-theory"],
    "public-bits": ["prove-communication-bounds"],
    "binary-gates": ["prove-circuit-lower-bounds"],
    "fixed-query": ["audit-proof-barriers"],
    "probe-budget": ["prove-complexity-bounds"],
    "evaluation-points": ["construct-derandomizations"],
}

NAMES = ("Weighted Residue CommonFactor Lifts CongruenceClass PrimeParts Hole Transit SquareCover LiftSquare "
         "SignedProduct Intersective PellTrace BlockError Sieved ScanBill LeafOrder CyclePacking BitChannel "
         "PublicBits Ticks FanIn ProbeTree UniformQuery ProbeBounds ProbePlans LinearMass HittingSet FivePoints")


def fixture(lib, name):
    guide, = OWNERS[name]
    path = f"skills/{guide}/scripts/example.py"
    check(lib.asset(path) == (ROOT / path).read_bytes(), path)
    proc = subprocess.run([sys.executable, "-IB", ROOT / path], capture_output=True, timeout=60)
    check(proc.returncode == 0 and not proc.stderr, (path, proc.stderr[:300]))
    return json.loads(proc.stdout)


def check_row(where, row, expected):
    check(json.dumps(row, sort_keys=True) == json.dumps(expected, sort_keys=True), (where, row, expected))


def flag(value):
    return str(bool(value)).lower()


def arithmetic(lib, goals):
    data = fixture(lib, "lift-classes")
    for name, a, b, n in (("reduced", 2, 3, 5), ("lifted", 6, 9, 15),
                          ("unchanged_modulus", 2, 3, 15), ("obstructed", 6, 8, 15)):
        check_row(name, data[name], [i for i in range(n) if (a*i - b) % n == 0])
        for i in range(n):
            value = flag(i in data[name])
            goals.append((f"decide (Residue.residue {n} ({a}*{i}) = Residue.residue {n} {b}) = {value}",
                          "by decide +kernel"))

    for row, (n, q) in zip(fixture(lib, "residue-sum"),
                           ((n, q) for n in (4, 6, 8, 10) for q in (4, 2*n)), strict=True):
        value = 2 * sum(i % q for i in range(n))
        check_row((n, q), row, dict(length=n, modulus=q, total=value, main=n*(q-1),
                                    error=value-n*(q-1), bound=q*q//4))
        goals.append(f"BlockError.twice {q} {n} = {value}")
        goals.append(f"BlockError.twice {q} {n} + {n} + {-row['error']} = {q} * {n}")

    fractions = fixture(lib, "pell-sequence")
    check(len(fractions["sqrt_two"]) == 8 and fractions["sqrt_four_at_two"] == 0, "norm controls")
    p = q = 1
    for i, pair in enumerate(fractions["sqrt_two"]):
        check_row(i, pair, dict(p=p, q=q, norm=p*p-2*q*q, gcd=gcd(p, q)))
        goals.append(f"PellTrace.pair {i} = ({p}, {q})")
        delta = pair["norm"]
        goals.append(f"{p} * {p} + {max(-delta, 0)} = PellTrace.twice {q} + {max(delta, 0)}")
        p, q = p+2*q, p+q

    for row, end in zip(fixture(lib, "sieve-boundary"), [120, 121], strict=True):
        sizes = [sum(v % d == 0 for d in (2, 3, 5, 7)) for v in range(11, end+1)]
        truncations = [sum((-1)**j * comb(num, j) for num in sizes for j in range(k+1)) for k in range(5)]
        prime = sum(all(v % d for d in range(2, v)) for v in range(11, end+1))
        check_row(end, row, dict(upper=end, primes=prime, survivors=sizes.count(0), truncations=truncations))
        goals.append((f"Sieved.count {end-10} = {row['survivors']}", "by decide +kernel"))
        proof = "Sieved.change.1" if end == 120 else "Sieved.change.2.1"
        goals.append((f"Sieved.Counts PrimeParts.Prime {end-10} {prime}", proof))

    local = fixture(lib, "all-moduli")
    squares = [13, 17, 221]
    check_row("local and rational", local, dict(control_roots=[5], factor_roots=[[], [], []],
              integer_roots=[], missing=[], moduli=[1, 120], modulus=15, product_roots=[1, 4, 11, 14],
              radicands=squares))
    for x in range(15):
        value = prod(x*x-a for a in squares)
        check((value % 15 == 0) == (x in local["product_roots"]), ("product", x))
        name = f"(SignedProduct.polynomial {x} 1)"
        plus = max(0, -value)
        minus = max(0, value)
        goals.append((f"{name}.1 + {plus} = {name}.2 + {minus}", "by decide +kernel"))
        for a, roots in zip(squares, local["factor_roots"], strict=True):
            check(((x*x-a) % 15 == 0) == (x in roots), (a, x))
    for m in range(1, 121):
        goals.append((f"Intersective.Has {m}", f"Intersective.all {m} (by decide)"))


def combinatorics(lib, goals):
    traces = fixture(lib, "scan-cost")
    for key, starts, name in (("restarts", [0, 0, 1, 2], "rescans"),
                              ("separated_rows", [0, 3, 7, 11], "ordered")):
        ends = [3, 7, 11, 15]
        rows = [dict(start=a, end=b, advances=b-a) for a, b in zip(starts, ends, strict=True)]
        back = [a-b for a, b in zip(ends[:-1], starts[1:], strict=True)]
        paid = sum(row["advances"] for row in rows)
        check_row(key, traces[key], dict(values=list(range(16)), correct_output=True, rows=rows,
                  resets=back, telescoped=15+sum(back), advances=paid, limit=32, refutes_limit=paid > 32))
        goals.append((f"ScanBill.Trace 0 15 {paid} {sum(back)}", f"ScanBill.{name}"))

    path = fixture(lib, "leaf-order")
    check_row("orders", path, dict(supplied=dict(colors=[1, 0, 1, 0]), defective=dict(bad_vertex=1, later=[0, 2]),
              recovered=dict(order=[0, 1, 2, 3], colors=[1, 0, 1, 0]), cycle=dict(obstruction=[0, 1, 2, 3])))
    for v in range(4):
        goals.append(f"LeafOrder.flip {v} = {[1, 0, 2, 3][v]}")
    for row, n in zip(fixture(lib, "cycle-packing"), range(3, 9), strict=True):
        k, r = divmod(n, 2)
        check_row(n, row, dict(n=n, optimum=k, upper=k, construction=list(range(0, 2*k, 2)),
                              fractional=f"{n}/2" if r else str(k), legal=True, all_even_legal=not r))
        for i in range(n):
            goals.append(f"CyclePacking.choose {r} {k} {i} = {flag(i in row['construction'])}")
        goals.append((f"CyclePacking.Best {n} {k}", f"CyclePacking.optimum {n} {k} {r} (by decide) rfl (by decide)"))


def alphabet_cases(entries, goals):
    boundary = "at-least-two-symbols"
    for name in ("pair-code", "public-bits"):
        entry = entries[name]
        supplied = set(entry["requires"]) - {boundary}
        if lookup({name: entry}, have=supplied)[name]["missing"] != [boundary]:
            raise ValueError(f"proof-arithmetic.json/{name}.requires: lookup omits the alphabet size condition. "
                             f"Add {boundary}, regenerate the index and rerun check_arithmetic.py.")
        check(not lookup({name: entry}, have=supplied | {boundary})[name]["missing"], name)

    # A singleton has no unequal pair. With two symbols the pair carries no extra information.
    goals.extend([
        ("PublicBits.Equal 1 0 PublicBits.send (fun _ => True)",
         "by intro x y hx hy; exact ⟨fun _ => (Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ hx)).trans "
         "(Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ hy)).symm, fun _ => trivial⟩"),
        ("¬ (1+1 ≤ 2^0)", "by decide"),
        ("¬ ∃ p w, PublicBits.Equal 2 1 p w",
         "by rintro ⟨p,w,h⟩; exact (by decide : ¬ (2+1 ≤ 2^1)) (PublicBits.lower (by decide : 2 ≤ 2) h)"),
        ("BitChannel.Blind 2 1", "(BitChannel.alphabet (by decide : 2 ≤ 2) 1).mpr (by decide)"),
        ("¬ BitChannel.Blind 2 0", "fun h => (by decide : ¬ (2 ≤ 2^0)) "
         "((BitChannel.alphabet (by decide : 2 ≤ 2) 0).mp h)"),
        ("∀ d, (∃ e f, BitChannel.Code 2 d e f) ↔ 1 ≤ d", "BitChannel.informed (by decide : 2 ≤ 2)"),
    ])


def communication(lib, goals):
    alphabet_cases(lib.entries, goals)
    data = fixture(lib, "public-bits")
    check_row("diagonal", data["diagonal"], dict(missing=[0, 1], monochromatic=True, valid=False))
    good = dict(missing=None, monochromatic=True, valid=True)
    check_row("singletons", data["singletons"], [good] * 4)
    leaves = {}
    for x, y in product(range(4), repeat=2):
        word = f"{x:02b}{int(x == y)}"
        leaves.setdefault(word, dict(cells=[], **good))["cells"].append([x, y])
        goals.append(f"PublicBits.trace PublicBits.send {x} {y} 3 = {int(word, 2)}")
    check_row("transcripts", data["leaves"], leaves)
    for x, y in product(range(3), repeat=2):
        if x < y:
            for value in (x, y):
                goals.append(f"BitChannel.select {value} ({x}, {y}) = {int(value == y)}")

    gates = fixture(lib, "binary-gates")
    check(gates["inputs"] == 5 and len(gates["layers"]) == 4, "circuit scope")
    for depth, layer in enumerate(gates["layers"]):
        check_row(depth, layer, [m for m in range(32) if m.bit_count() <= 2**depth])
    for circuit, arity, depth in zip(gates["circuits"], (2, 5), (3, 1), strict=True):
        check_row(arity, (circuit["fan_in"], circuit["depth"]), (arity, depth))
        for bits, answer in zip(product((0, 1), repeat=5), circuit["table"], strict=True):
            check_row(bits, answer, sum(bits) % 2)
            clauses = "".join(f"if i = {i} then {flag(b)} else " for i, b in enumerate(bits))
            goals.append(f"FanIn.parity (fun i => {clauses}false) 5 = {flag(answer)}")

    probes = fixture(lib, "fixed-query")
    for name, inputs in (("agreement", ["00", "11"]), ("unrestricted", ["00", "01", "10", "11"])):
        strategies = []
        for i, zero, one in product(range(2), "01", "01"):
            reply = zero + one
            failures = []
            for key in inputs:
                output = reply[int(key[i])] == "1"
                expected = "1" in key
                if output != expected:
                    failures.append(key)
                bits = f"(fun j => if j = 0 then {flag(key[0] == '1')} else {flag(key[1] == '1')})"
                goals.append(f"UniformQuery.target {bits} = {flag(expected)}")
                goals.append(f"ProbeTree.out {bits} (UniformQuery.query {i}) = {flag(key[i] == '1')}")
            strategies.append(dict(query=i, reply=reply, failures=failures))
        check_row(name, probes[name], dict(strategies=strategies, uniform=name == "agreement", per_oracle=True))
    for n in range(1, 10):
        q = (n+1)//2
        goals.append(f"ProbeBounds.charges (ProbePlans.full {n}) 3 = {n}")
        goals.append((f"ProbeBounds.Accurate (ProbePlans.halves {q}) 3 {n}",
                      f"(ProbePlans.upper {n} {q} (by decide)).1"))
        goals.append((f"¬ (∃ p s, ProbeBounds.Accurate p s {n} ∧ ProbeBounds.Hard p s {q-1})",
                      f"fun h => (by decide : ¬ {n} ≤ {q-1} + {q-1}) ((ProbePlans.attainable {n} {q-1}).mp h)"))


def samples(lib, goals):
    data = fixture(lib, "evaluation-points")
    names = ["FivePoints.F." + x for x in ("zero", "one", "two", "three", "four")]
    for name, degree, count in (("full", 2, 3), ("short", 2, 2), ("higher_degree", 5, 5)):
        points = list(range(count))
        misses = [cs for cs in product(range(5), repeat=degree+1)
                  if any(cs) and all(sum(c * pow(x, i) for i, c in enumerate(cs)) % 5 == 0 for x in points)]
        check_row(name, data[name], dict(points=points, tested=5**(degree+1)-1, misses=len(misses),
                                        first_miss=misses[0] if misses else None))
        for cs, x in product(misses, points):
            coeff = "[" + ", ".join(names[i] for i in cs) + "]"
            goals.append(f"HittingSet.eval FivePoints.field {names[x]} {coeff} = {names[0]}")


def cases(lean, pack):
    lib = Library()
    goals = []
    for group in (arithmetic, combinatorics, communication, samples):
        group(lib, goals)
    lib.recheck()
    check(lib.release == pack["provider"], "arithmetic inputs changed")
    check(len(goals) == 509, ("arithmetic comparison count", len(goals)))
    controls = [("PellTrace.pair 7 = (577, 408)", "PellTrace.pair 7 = (577, 409)"),
                ("PublicBits.trace PublicBits.send 3 3 3 = 7", "PublicBits.trace PublicBits.send 3 3 3 = 6"),
                ("ProbeBounds.charges (ProbePlans.full 6) 3 = 6", "ProbeBounds.charges (ProbePlans.full 6) 3 = 2"),
                ("BitChannel.Blind 2 1", "BitChannel.Blind 2 0")]
    return compare(lean, pack, NAMES.split(), goals, controls)


if __name__ == "__main__":
    run(OWNERS, (157, 32), cases, __doc__)
