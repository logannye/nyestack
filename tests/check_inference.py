"""Check finite receiving cases, strict inequalities and counterexamples against the installed proofs."""

from fractions import Fraction
import json
import subprocess
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from proof_cases import ROOT, check, compare, run  # noqa: E402
from proof_catalog import Library  # noqa: E402

OWNERS = {
    "strata": ["identify-causal-effects"],
    "first-gap": ["evaluate-sequential-decisions"],
    "mixtures": ["stress-test-generalization"],
    "mode-coverage": ["study-generative-models"],
    "rare-label": ["develop-learning-theory"],
    "purchase": ["study-data-value"],
    "tilted-policy": ["study-post-training"],
    "token-mean": ["study-training-dynamics"],
    "scale-check": ["test-scaling-laws"],
    "orbit-period": ["analyze-orbits-and-recurrence"],
    "disk-packing": ["certify-geometric-realizations"],
    "extension-parity": ["trace-homological-arguments"],
    "square-fiber": ["analyze-geometric-fibers"],
    "local-valence": ["verify-topological-invariants"],
    "shrinking-scale": ["prove-uniform-bounds"],
    "rectangle": ["justify-analytic-transforms"],
    "local-solution": ["prove-nonlinear-existence"],
    "tent-energy": ["prove-regularity-estimates"],
}


def fixture(lib, name):
    guide, = OWNERS[name]
    base = f"skills/{guide}/"
    paths = ["scripts/example.py"]
    if name == "shrinking-scale":
        paths = ["scripts/bounds.py", "examples/example.json"]
    for item in paths:
        path = base + item
        check(lib.asset(path) == (ROOT / path).read_bytes(), path)
    p = subprocess.run([sys.executable, "-IB", *(ROOT / (base + path) for path in paths)],
                       capture_output=True, timeout=60)
    check(p.returncode == 0 and not p.stderr, (guide, p.stderr[:200]))
    return json.loads(p.stdout)


def ticks(x, d):
    v = Fraction(x) * d
    check(v.denominator == 1 and abs(v) < 10**16, ("grid", x, d))
    return v.numerator


def numeral(n):
    check(type(n) is int and 0 <= n <= 10**15, ("natural", n))
    return str(n)


def flag(b):
    check(type(b) is bool, "explicit Boolean")
    return str(b).lower()


def numbers(xs):
    return "[" + ", ".join(map(numeral, xs)) + "]"


def contrast(goals, left, right, delta):
    goals.append(f"{left} + {max(0, -delta)} = {right} + {max(0, delta)}")


def policy(lib, goals):
    data = fixture(lib, "strata")
    for index, group in enumerate(("novice", "expert")):
        for arm, (seen, assigned) in zip(("hidden", "shown"), data["overlap"]["groups"][group], strict=True):
            cell = f"(Stratum.{arm} {index})"
            goals.append(f"({cell}.seen, {cell}.assigned) = ({numeral(seen)}, {numeral(assigned)})")
    for effect in data["overlap"]["effect_given_exchangeability"]:
        contrast(goals, "Stratum.forced 2 Stratum.shown", "Stratum.forced 2 Stratum.hidden", ticks(effect, 120))
    absent = data["mandatory_for_novices"]
    check(absent["missing"] == [["novice", "hidden"]], "missing cell")
    for count, effect in zip((40, 0), absent["effect_given_exchangeability"], strict=True):
        contrast(goals, "Stratum.forced 2 Stratum.shown",
                 f"64 + (Stratum.absent {count}).populationPotential", ticks(effect, 120))

    policy = fixture(lib, "first-gap")["approve_all"]
    check(policy["unsupported"] == [["flag", "approve"]], "first unsupported prefix")
    goals.append(f"FirstGap.missing (FirstGap.inspect 0) = {ticks(policy['unsupported_mass'], 4)}")
    for upper, v in zip(("false", "true"), policy["value_bounds"], strict=True):
        goals.append(f"FirstGap.quote {upper} (FirstGap.inspect 0) = {ticks(v, 40) + 4}")

    sites = fixture(lib, "mixtures")
    for key, x, y in [("observed_excess", 9, 1), ("balanced_excess", 1, 1), ("tie_at_B", 3, 1)]:
        weights = f"(Mixture.two {x} {y})"
        if key == "tie_at_B":
            check(ticks(sites[key], x + y) == y, "site tie")
        delta = 0 if key == "tie_at_B" else ticks(sites[key], 10 * (x + y))
        contrast(goals, "Mixture.loss 2 Mixture.newLoss " + weights, "Mixture.loss 2 Mixture.oldLoss " + weights,
                 delta)
    for endpoint, (a, b) in zip(sites["with_unseen_site"], [(0, 100), (100, 0)], strict=True):
        contrast(goals, f"Mixture.loss 2 Mixture.newLoss (Mixture.two 81 9) + {a}",
                 f"Mixture.loss 2 Mixture.oldLoss (Mixture.two 81 9) + {b}", ticks(endpoint, 1000))


def learning(lib, goals):
    data = fixture(lib, "mode-coverage")
    modes = {"faithful": (2, 1, 1), "collapsed": (1, 1, 0), "swapped": (2, 0, 0), "skewed": (4, 3, 1)}
    check(set(modes) == set(data), "prompt roster")
    for label, (d, p, q) in modes.items():
        row = data[label]
        check(ticks(row["valid"], d) == p+q, (label, "validity"))
        for n in (1, 4):
            seen = ticks(row["expected_coverage"][str(n)], 2 * d**n)
            goals.append(f"Draws.hits {d-p} {p} {n} + Draws.hits {d-q} {q} {n} = {seen}")
    check(data["swapped"]["pooled_tv"] == "0", "pooled equality")
    for n in range(6):
        for x, y in ((3, 1), (2, 2), (4, 0), (0, 4)):
            for b in ("true", "false"):
                bad = x**n if 4*y > x+y else 0
                goals.append(f"RareLabel.failure RareLabel.strategy {x} {y} 1 3 {n} {b} = {bad}")
    data = fixture(lib, "purchase")
    for cutoff in (10, 12):
        row = data[str(cutoff)]
        extra = [row["additions"][p]["correct"] for p in ("18", "22", "26")]
        total = sum(extra)
        check(3*extra[1] - total == ticks(row["gain_over_uniform"], 3), (cutoff, "uniform gain"))
        expected = ", ".join(map(numeral, [row["seed"]["correct"], *extra, total]))
        goals.append(f"ChoiceGain.report {cutoff} = ({expected})")

    data = fixture(lib, "tilted-policy")
    for name, rule in [("flawed", "proxy"), ("verified", "good")]:
        for k in (1, 2, 8):
            d = 6 + 3*k + k*k if name == "flawed" else 7 + 3*k
            row = data[name][str(k)]
            a, b = ticks(row["mean_reward"], d), ticks(row["accuracy"], d)
            goals.append(f"Tilt.trial Tilt.{rule} {k} = ({a}, {b}, {d})")
    goals.extend(["Gradient.mean [[Gradient.up], [Gradient.down, Gradient.down, Gradient.down]] = (2, 3, 4)",
                  "ScaleHold.choose ScaleHold.floorLoss ScaleHold.rootLoss 800 ScaleHold.reserve = none",
                  "ScaleHold.choose ScaleHold.rootLoss ScaleHold.floorLoss 1480 [] = none"])

def geometry(lib, goals):
    data = fixture(lib, "orbit-period")
    check([v["modulus"] for v in data] == [8, 12], "orbit roster")
    for row in data:
        n = row["modulus"]
        for start in range(n):
            trajectory = f"OrbitCycle.run (OrbitCycle.twice {n}) {start}"
            goals.append(f"decide ({trajectory} 2 = {start}) = {flag(start in row['returning'])}")
            goals.append(f"decide ({trajectory} 3 = 0) = {flag(start in row['hit_zero'])}")
    witness = data[1]["witness"]
    for i, point in enumerate(witness["transient"] + 2*witness["cycle"]):
        goals.append(f"OrbitCycle.run (OrbitCycle.twice 12) 1 {i} = {numeral(point)}")

    data = fixture(lib, "disk-packing")
    for label, delta in (("touch", 0), ("inward", -1), ("outward", 1)):
        row = data[label]
        last = 3*10**12 + delta
        goals.append(f"DiskPack.check 4000000000000 1000000000000 (DiskPack.row {last}) = {flag(row['feasible'])}")
        check(row["outside"] == ([3] if delta > 0 else []), (label, "walls"))
        check(row["overlaps"] == ([[2, 3]] if delta < 0 else []), (label, "separation"))
        check(len(row["contacts"]) == (4 if delta == 0 else 2), (label, "contacts"))

    data = fixture(lib, "extension-parity")
    for a, key in enumerate(("diagonal", "twisted")):
        info = data[key]
        goals.append(f"TwoExtension.twist {a} = {flag(not info['splits'])}")
        for x, order in enumerate(info["lift_orders"]):
            check(order in (2, 4), "lift order")
            pair = f"({flag(bool(x))}, true)"
            goals.append(f"TwoExtension.add (TwoExtension.twist {a}) {pair} {pair} = ({flag(order == 4)}, false)")

    data = fixture(lib, "square-fiber")
    check([(r["p"], r["t"]) for r in data] == [(p, i) for p in (5, 2) for i in range(p)], "field roster")
    for row in data:
        p, t = row["p"], row["t"]
        for name in ("rational", "repeated"):
            goals.append(f"Quadratic.{name} {p} {t} = {numbers(row[name])}")
        check(row["geometric_distinct"] == (1 if p == 2 or t == 0 else 2), ("multiplicity", p, t))

    data = fixture(lib, "local-valence")
    for label, project, size in (("bow", "bow", 5), ("subdivided", "bow", 6), ("theta", "theta", 5)):
        row = data[label]
        check(row["euler"] == -1, (label, "Euler characteristic"))
        f = f"((List.range {size}).map LocalArms.{project}.degree).filter (fun i => i != 2)"
        goals.append(f"{f} = {numbers(row['exceptional_valences'])}")


def analysis(lib, goals):
    data = fixture(lib, "rectangle")
    for key, w in (("undamped", "(fun _ => 1)"), ("damped", "(AnalysisUse.binary {k})")):
        for row in data[key]:
            n = row["n"]
            check(type(n) is int and n in (1, 2, 4, 8), "rectangle size")
            d = 1 if key == "undamped" else 2**(n-1)
            for width, field in [(n, "square"), (n+1, "wider")]:
                term = f"OuterCorner.block {n} {width}"
                weight = w.format(k=n-1)
                contrast(goals, f"{term} (OuterCorner.pos {weight})", f"{term} (OuterCorner.neg {weight})",
                         ticks(row[field], d))
    data = fixture(lib, "tent-energy")
    for key, power in (("critical", 1), ("smaller", 2)):
        for row in data[key]:
            m = row["m"]
            check(type(m) is int and m in (2, 4, 8), "width")
            h = m**power
            check(ticks(row["height"], h) == 1, "height")
            for name, d in (("mass", 3*m*m*h*h), ("energy", h*h)):
                goals.append(f"TentEnergy.{name} {m*m} {h} = ({ticks(row[name], d)}, {d})")

    data = fixture(lib, "local-solution")
    for key, code in (("closed", 2), ("coarse", 1), ("omitted", 0)):
        row = data[key]
        n = row["cutoff"]
        delta = ticks(row["delta"], 1)
        check((n, delta) in ((7, 1), (7, 0), (3, 1)), (key, "tail data"))
        check(row["status"] == ("singular tail", "inconclusive", "contraction")[code], key)
        goals.append(f"Contraction.status {n} {delta} = {code}")
        if delta:
            d = 32*delta*(n+1)**2
            goals.append(f"Contraction.image {n} {delta} = ({ticks(row['image_radius'], d)}, {d})")
    data = fixture(lib, "shrinking-scale")
    first = data["first_obstruction"]
    check(data["result"] == "inconclusive" and first["id"] == "U", "normalization decision")
    check((first["have"], first["need"]) == (["8", "0"], ["12", "0"]), "four-power gap")
    for i in range(4):
        goals.append(f"UniformRate.den {i} = {(i+1)**12}")
        goals.append(f"UniformRate.fast {i} = {(i+1)**4}")


def cases(lean, pack):
    lib = Library()
    goals = []
    for group in (policy, learning, geometry, analysis):
        group(lib, goals)
    check(len(goals) == 196, ("comparison count", len(goals)))
    lib.recheck()
    check(lib.release == pack["provider"], "inference inputs changed")
    modules = ("Weighted LinearMass Residual Stratum FirstGap Mixture Draws RareLabel ChoiceGain Tilt "
               "Gradient ScaleHold OrbitCycle DiskPack TwoExtension Quadratic LocalArms OuterCorner "
               "UniformRate TentEnergy AnalysisUse Contraction")
    controls = [("FirstGap.missing (FirstGap.inspect 0) = 1", "FirstGap.missing (FirstGap.inspect 0) = 0"),
                ("RareLabel.failure RareLabel.strategy 3 1 1 3 4 true = 0",
                 "RareLabel.failure RareLabel.strategy 3 1 1 3 4 true = 81"),
                ("Contraction.status 7 0 = 0", "Contraction.status 7 0 = 2")]
    return compare(lean, pack, modules.split(), goals, controls)


if __name__ == "__main__":
    run(OWNERS, (149, 28), cases, __doc__)
