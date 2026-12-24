"""Check exact model examples against their receiving laws and prior typed applications."""

from copy import deepcopy
from fractions import Fraction
import json
import subprocess
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from proof_cases import ROOT, check, compare, run  # noqa: E402

from engine_io import key  # noqa: E402
from proof_catalog import Library  # noqa: E402
import science  # noqa: E402

OWNERS = {
    "guarded-map": ["integrate-formal-theories"],
    "common-energy": ["analyze-dynamical-systems"],
    "mesh-balance": ["verify-conservative-discretizations"],
    "mass-discrepancy": ["validate-scientific-ml"],
    "cyclic-map": ["compare-algebraic-structures"],
    "invariant-sum": ["decompose-representations"],
    "orbit-census": ["justify-symmetry-reductions"],
    "potential": ["validate-equations-of-state"],
    "layer-transfer": ["verify-radiative-transfer"],
    "hidden-flow": ["analyze-nonequilibrium-systems"],
    "ever": ["analyze-stochastic-dynamics"],
    "sectors": ["validate-ensemble-sampling"],
    "race-clock": ["validate-rare-event-rates"],
    "native-policy": ["study-adaptive-systems"],
    "lineage": ["study-evolutionary-dynamics"],
    "disclosure": ["study-observer-effects"],
    "sweep-order": ["test-critical-phenomena"],
}

INPUTS = {
    "analyze-dynamical-systems": "d6ebf4dde39f482e2d2f4134893c9cdfc15df94c7be4d9a6e810a1b679b47f57",
    "analyze-nonequilibrium-systems": "1894c4ecae7bd9f1638c456f6803c8f8a498df6df599280bfc6809c89d39f784",
    "analyze-stochastic-dynamics": "6b96eb5b7e9d2fd59bd70d430391fb553ed2f15a0c6e92eb2968cd7c0ba87dda",
    "study-adaptive-systems": "6d4adf02d3106a8e28be9d784b6c22d84a75f0c8022e717d43354beae451839f",
    "study-evolutionary-dynamics": "3f1313d20b1e77cb6438296acf65496310a9659e1084a86c6452fe7c40f2e08c",
    "study-observer-effects": "9b3261835cfd25b250a1a608f3ca3ec882a051282eeb3bbf42aad1bb7e636f9d",
    "test-critical-phenomena": "6bf8e27e7e1989cebabc72f072976751df48753c6efc79a41b6d1e85bca268a3"
}


def ticks(x, scale=1):
    v = Fraction(x) * scale
    check(v.denominator == 1 and abs(v) < 10**10, ("grid", x, scale))
    return v.numerator


def inputs(lib, guide):
    data = [json.loads(lib.asset(f"skills/{guide}/examples/{n}.json")) for n in ("problem", "evidence")]
    check(key(data) == INPUTS[guide], (guide, "case pins"))
    return data


def observe(guide, data, status="verified"):
    report = science.replay(guide, *data)
    check(report["status"] == status, (guide, report["status"], status))
    return report["details"]


def example(lib, guide, script="example.py", body=b""):
    path = f"skills/{guide}/scripts/{script}"
    check(lib.asset(path) == (ROOT / path).read_bytes(), (guide, script))
    p = subprocess.run([sys.executable, "-IB", ROOT / path], input=body, capture_output=True, timeout=60)
    check(p.returncode == 0 and not p.stderr, (guide, p.stderr[:200]))
    return json.loads(p.stdout)


def rates(lib, goals):
    guide = "analyze-dynamical-systems"
    check(observe(guide, inputs(lib, guide))["energy_decay_lower"] == "1/11", "discrete loss")
    a, b = [[0, 2], [0, 0]], [[0, 0], [2, 0]]
    for left, right, d, e in [(a, b, 1, 8), (b, a, 8, 1)]:
        case = [{"time": "discrete", "matrices": [left]}, {"metric": [[d, 0], [0, e]]}]
        check(observe(guide, case)["modes"] == 1, "individual loss")
        case[0]["matrices"].append(right)
        check(observe(guide, case, "unresolved")["mode"] == 1, "mixed loss")
    goals.extend(["Switching.run Switching.choose [true,false] (0,1) = (0,4)",
                  "Switching.a (0,1) = (2,0)", "Switching.b (2, 0) = (0, 4)"])
    clock = example(lib, "validate-rare-event-rates")
    a, b = clock["uniform"], clock["unequal"]
    check(a["recovered_time"] == a["reference_time"] == "1/2" and b["factor"] is None
          and b["recovered_time"] is None, "change of clock")
    factor = ticks(a["factor"])
    goals.append((f"RaceClock.Matched JumpUse.baseline JumpUse.fast {factor}", "JumpUse.sameMarks"))
    for name, row, scale in (("uniform", a, 50), ("unequal", b, 23)):
        check(row["reference_a"] == "3/5" and row["sampled_time"] == "1/20", name)
        count = ticks(row["sampled_a"], scale)
        goals.append(f"({count}:Nat) + 20 = {scale}")
    goals.append("RaceClock.arrival JumpUse.jump id JumpUse.partialRise false [()] = none")


def fields(lib, goals):
    reports = example(lib, "verify-conservative-discretizations")
    check({k for k, v in reports.items() if v["balanced"]} == {"injection", "transfer"}, "local conservation")
    check(reports["cancellation"]["cells"] == ["1", "-1"] and reports["cancellation"]["total"] == "0"
          and reports["mismatched"]["faces"] == ["-1", "1"], "global cancellation")
    goals.append(("FaceBalance.balance FaceBalance.one FaceBalance.one 4 4", "FaceBalance.balanced"))
    path = "skills/validate-scientific-ml/examples/balance.json"
    result = example(lib, "validate-scientific-ml", "balance.py", lib.asset(path))
    check(result["certified"] and result["centers"] == ["2", "6", "2"], "mass centers")
    for key_name, vector in [("deployed", "p"), ("witness", "worst"), ("lower", "lower"), ("upper", "upper")]:
        check(len(result[key_name]) == 3, key_name)
        for i, x in enumerate(result[key_name]):
            goals.append(f"BalanceUse.{vector} {i} = {ticks(x, 2)}")
    goals.append(f"MassBox.distance 3 BalanceUse.p BalanceUse.worst = {ticks(result['worst'], 4)}")
    rows = example(lib, "validate-equations-of-state")
    for k, fn in (("consistent", "scaled"), ("drift", "drift")):
        check(len(rows[k]) == 3, k)
        for u, row in enumerate(rows[k]):
            check(row["entropy_error"] == "0" and row["pressure_volume_slope"] == "-2", (k, u))
            goals.append(f"Potential.{fn} {u} 0 = {ticks(row['pressure'], 4)}")
            if k == "drift":
                goals.append(f"Potential.mixedError {u} = {ticks(row['maxwell_error'])}")
                goals.append(f"Potential.drift {u} 0 - Potential.scaled {u} 0 = {ticks(row['pressure_error'], 4)}")
            else:
                check(row["pressure_error"] == row["maxwell_error"] == "0", u)
    layer = example(lib, "verify-radiative-transfer")
    check(layer["vacuum"] == ["10", "6", "2", "1"] and layer["absorption"] == layer["restored"], "beam")
    for i, out in zip(layer["vacuum"], layer["absorption"], strict=True):
        goals.append(f"Slab.pass LinearMass.counts (Slab.half 1) {ticks(i)} 0 = {ticks(out, 2)}")
    goals.extend(["Slab.scale LinearMass.counts (Slab.half 1) = 2",
                  "Slab.pass LinearMass.counts (Slab.half 2) 10 2 = 16"])


def bits(word):
    check(len(word) == 4 and set(word) <= {"0", "1"}, "ring word")
    return "(" + ",".join("true" if c == "1" else "false" for c in word) + ")"


def plane(point):
    check(len(point) == 2 and all(type(x) is int and 0 <= x < 3 for x in point), "plane")
    a, b = point
    return f"(PlaneUse.F.{'zot'[a]},PlaneUse.F.{'zot'[b]})"


def algebra(lib, goals):
    bad, good, auto = example(lib, "compare-algebraic-structures")
    check(not bad["well_defined"] and bad["disagreeing_images"] == [0, 4]
          and good["kernel"] == [0, 2] and auto["isomorphism"], "cyclic quotient")
    goals.append(("¬ CyclicMap.Descent 4 6 1", "CyclicMap.wrong"))
    for row in [good, auto]:
        m, n, u = (ticks(row[s]) for s in ("source", "target", "generator"))
        check(len(row["table"]) == m, "cyclic table")
        goals.append((f"CyclicMap.Descent {m} {n} {u}",
                      f"(CyclicMap.criterion {m} {n} {u} (by decide)).mpr ⟨{m * u // n},rfl⟩"))
        for j, value in enumerate(row["table"]):
            goals.append(f"({u}:Nat) * {j} % {n} = {ticks(value)}")
    two, three = example(lib, "decompose-representations")
    check(not two["splits_into_lines"] and three["splits_into_lines"]
          and len(two["invariant_lines"]) == 1 and len(three["invariant_lines"]) == 2, "characteristic")
    for i, line in enumerate(three["invariant_lines"]):
        check(len(line) == 3, "line")
        for pair in line:
            p = plane(pair)
            goals.append(f"PlaneUse.coordinates {i} {p} = {p}")
            goals.append(f"PlaneUse.coordinates {1 - i} {p} = {plane((0, 0))}")
    rings = example(lib, "justify-symmetry-reductions")
    check(rings["labeled"] == 16 and rings["constant_ones"] and len(rings["orbits"]) == 6, "ring")
    covered = []
    for orbit in rings["orbits"]:
        rep = bits(orbit["representative"])
        check(orbit["weight"] == len(orbit["shifts"]) == 4 // len(orbit["stabilizer"]), rep)
        for word, shift in orbit["shifts"].items():
            covered.append(word)
            g = ["idle", "west", "half", "east"][shift]
            goals.append(f"RotationUse.key {bits(word)} = {rep}")
            goals.append(f"RotationUse.slide RotationUse.Shift.{g} {rep} = {bits(word)}")
    check(len(covered) == len(set(covered)) == 16, "labeled lifts")

def chance(lib, goals):
    guide = "analyze-nonequilibrium-systems"
    flow = observe(guide, inputs(lib, guide))
    check(flow["stationary"] and not flow["balanced"] and not flow["visible"], "current")
    micro = flow["state"]["witness"]
    check(micro["edge"] == [0, 1] and micro["net"] == "1/6", "oriented edge")
    goals.append(f"Weighted.expectation FlowImage.triangle FlowImage.arrow = ({ticks(micro['forward'], 12)},12)")
    goals.append("Weighted.expectation FlowImage.triangle (fun e => FlowImage.arrow (e.2,e.1)) = "
                 f"({ticks(micro['reverse'], 12)},12)")
    for i, fn in enumerate(["back", "across"]):
        weight = ticks(flow["observed"]["pairs"][i][1 - i], 12)
        goals.append("Weighted.expectation (FlowImage.observed FlowImage.triangle FlowImage.visible) "
                     f"FlowImage.{fn} = ({weight},12)")
    guide = "analyze-stochastic-dynamics"
    data = inputs(lib, guide)
    row = observe(guide, data)
    check([v["states"] for v in row["classes"]] == [[1], [2]] and row["reachable_classes"] == [0, 1]
          and row["mean_ticks"] == "infinite", "permanent failure")
    hit = Fraction(row["hit"])
    goals.append(("Ever.Supremum RetryUse.kernel RetryUse.payoff RetryUse.State.wait "
                  f"{hit.numerator} {hit.denominator}", "RetryUse.result.1"))
    data[0]["claim"]["hit"] = "1"
    check(observe(guide, data, "refuted")["hit"] == "2/3", "misclassified retry")
    for n in range(7):
        mass = ticks(hit * (4 ** n - 1))
        goals.append(("Weighted.expectation (Deadline.distribution RetryUse.kernel RetryUse.State.wait "
                      f"{n}) RetryUse.payoff = ({mass},{4 ** n})",
                      f"(Deadline.exactValue RetryUse.kernel {n} RetryUse.State.wait RetryUse.payoff).trans rfl"))
    stats = example(lib, "validate-ensemble-sampling")
    for prefix, law, d in [("", "target", 4), ("trapped_", "trapped", 2)]:
        energy, spin = stats[prefix + "energy"], stats[prefix + "magnetization"]
        check(energy["coverage"] == spin["coverage"] == ("1/2" if prefix else "1"), "sectors")
        check((spin["equilibrium"] is None) == bool(prefix), "missing mean")
        goals.append(f"Weighted.expectation Sectors.{law} Sectors.energy = ({ticks(energy['conditional'], d)},{d})")
        positive = (Fraction(spin["conditional"]) + 1) / 2
        goals.append(f"Weighted.expectation Sectors.{law} Sectors.up = ({ticks(positive, d)},{d})")


def joint(state):
    x, y, z, w = state
    check(all(i in (0, 1) for i in state) and z == 0, "adaptive state")
    return f"({str(bool(x)).lower()},{str(bool(y)).lower()},(),{str(bool(w)).lower()})"


def families(lib, goals):
    guide = "study-adaptive-systems"
    data = inputs(lib, guide)
    row = observe(guide, data)
    check(row["period"] == 2 and row["prefix"] == [], "native orbit")
    for i, x in enumerate(data[0]["system"]["next"]):
        state = joint([i // 4, i // 2 % 2, 0, i % 2])
        goals.append(f"NativePolicy.model.update {state} = {joint(x)}")
    data[0]["claim"] = {"force": [0, 1, 1], "realizable": False}
    forced = observe(guide, data)["forced"]
    check(forced["first_mismatch"] == {"tick": 2, "proposed": 0, "forced": 1}, "first different policy")
    for i in range(3):
        goals.append(f"NativePolicy.native NativePolicy.model NativePolicy.start {i} = {joint(row['cycle'][i % 2])}")
        goals.append("NativePolicy.imposed NativePolicy.model NativePolicy.start NativePolicy.hold "
                     f"{i} = {joint(forced['cycle'][i])}")
    guide = "study-evolutionary-dynamics"
    data = inputs(lib, guide)
    ancestry = observe(guide, data)
    check(ancestry["counts"] == [0, 2] and ancestry["extinct"] == [0], "census")
    for name, expr in [("before_mean", "mean Lineage.original"), ("after_mean", "mean Lineage.children"),
                       ("parent_mean", "parentMean Lineage.fromSecond")]:
        goals.append(f"Lineage.{expr} = {ticks(ancestry[name], 2)}")
    for term, fn in [("between", "between"), ("within", "withinFamily")]:
        d = f"(Lineage.{fn} Lineage.fromSecond)"
        goals.append(f"{d}.gain + {-ticks(ancestry[term], 2)} = {d}.loss")
    data[0]["system"]["parents"][1] = None
    check(observe(guide, data, "unresolved")["missing"] == [1], "missing parent")
    guide = "study-observer-effects"
    data = inputs(lib, guide)
    response = observe(guide, data)
    witness = response["witness"]
    check(response["diverges"] and witness["responses"] == [0, 3], "feedback")
    for i, a in enumerate(["false", "true"]):
        for quantity, fn in [("proxy", "display"), ("audit", "outcome")]:
            name = f"(Disclosure.{fn} {a})"
            goals.append(f"{name}.total = {ticks(witness[quantity][i])} * {name}.count")
    for policy, fn in [("hidden", "hidden"), ("disclosed", "publicRule")]:
        for i, (rule, act, following) in enumerate(response[policy]["trace"]):
            check(act in (0, 3) and rule in (0, 1) and following in (0, 1), "response alphabet")
            step = f"Disclosure.renewal false Disclosure.{fn}"
            goals.append(f"Disclosure.reply {step} {i} = {str(bool(act)).lower()}")
            goals.append(f"Disclosure.rule {step} {i + 1} = {str(bool(following)).lower()}")
    data[1]["audit"][-1] = None
    check(observe(guide, data, "unresolved")["missing_on_rises"] == [3], "missing audit")


def ranking(lib, goals):
    guide = "test-critical-phenomena"
    data = inputs(lib, guide)
    forward = observe(guide, data)
    changed = deepcopy(data)
    for j, x in enumerate([33, 17, 1]):
        changed[1]["reverse"][-1][j] = [[x, 34] for _ in range(3)]
    reverse = observe(guide, changed, "refuted")
    check(forward["robust"] and not reverse["robust"], "reversed reserved error")
    for k, case in enumerate([forward, reverse]):
        check(len(case["protocols"]) == 4, "sweep roster")
        for direction, row in case["protocols"].items():
            changed_row = bool(k and direction.startswith("reverse_"))
            check(row["winner"] == ("scaling" if changed_row else "smooth"), direction)
            y = ticks(row["observations"][-1][0], 3060)
            check(y == (90 if changed_row else 306), "reserved row")
            for f in ("smooth", "scaling"):
                model = row[f]
                check(model["slope"] == 4, f)
                family = f"Sweep.Family.{f}"
                for number, name in [(1, "one"), (2, "two"), (4, "four")]:
                    value = ticks(model["training_mse"][str(number)], 6 * 3060 ** 2)
                    goals.append(f"Sweep.train {family} Sweep.Slope.{name} = {value}")
                pred = ticks(model["forecast"][0], 3060)
                goals.append(f"Sweep.forecast {family} Sweep.Slope.four 4 = {pred}")
                goals.append(f"Sweep.error {family} {y} = {ticks(model['reserved_mse'], 3 * 3060 ** 2)}")

# The two prior declarations have a registered propext dependency.
# Keep their applications apart from the new roots with empty axiom sets.
EARLIER = """
import Currents
import Attribution

namespace PriorUse
def edges : List Currents.Edge :=
  [⟨0,1,3⟩,⟨0,2,1⟩,⟨1,2,3⟩,⟨1,0,1⟩,⟨2,0,3⟩,⟨2,1,1⟩]
def label (i : Nat) := !(i == 0)
theorem balance : Currents.across label edges = Currents.back label edges :=
  Currents.binaryBalance label edges rfl

theorem ancestry :
    2 * Attribution.descendants [(4,2),(4,0)] - 2 * ([6,4] : List Int).sum =
    Attribution.between [6,4] [(4,2),(4,0)] + Attribution.within [6,4] [(4,2),(4,0)] :=
  Attribution.price [6,4] [(4,2),(4,0)]
end PriorUse
#print axioms PriorUse.balance
#print axioms PriorUse.ancestry
"""


def prior(lib):
    def axioms(*names):
        return "".join(f"'{name}' depends on axioms: [propext]\n" for name in names).encode()

    old = lib.source("skills/analyze-nonequilibrium-systems/references/Currents.lean")
    price = lib.source("skills/study-evolutionary-dynamics/references/Attribution.lean")
    return [("Currents", old, axioms("Currents.cut", "Currents.binaryBalance")),
            ("Attribution", price, axioms("Attribution.transmission", "Attribution.price")),
            ("EarlierModels", EARLIER.encode(), axioms("PriorUse.balance", "PriorUse.ancestry"))]


def cases(lean, pack):
    lib = Library()
    goals = []
    for group in (rates, fields, algebra, chance, families, ranking):
        group(lib, goals)
    goals.extend(["Currents.across PriorUse.label PriorUse.edges = 4",
                  "Currents.back PriorUse.label PriorUse.edges = 4",
                  "Attribution.between [6,4] [(4,2),(4,0)] = -4",
                  "Attribution.within [6,4] [(4,2),(4,0)] = -12"])
    check(len(goals) == 227, "model comparison count")
    old = prior(lib)
    lib.recheck()
    check(lib.release == pack["provider"], "model inputs changed")
    modules = ("Weighted LinearMass Transit Residual Switching FaceBalance MassBox BalanceUse CyclicMap "
               "Projectors PlaneUse OrbitCount Deadline RingVote RotationUse Potential Slab FlowImage Ever "
               "RetryUse Sectors RaceClock JumpUse NativePolicy Lineage Disclosure Sweep")
    controls = [("Switching.b (2, 0) = (0, 4)", "Switching.b (2, 0) = (0, 0)"),
                ("Slab.scale LinearMass.counts (Slab.half 1) = 2",
                 "Slab.scale LinearMass.counts (Slab.half 1) = 1"),
                ("Lineage.mean Lineage.original = 10", "Lineage.mean Lineage.original = 8")]
    return compare(lean, pack, modules.split(), goals, controls, extra=old)


if __name__ == "__main__":
    run(OWNERS, (149, 29), cases, __doc__)
