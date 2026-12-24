"""Compare the finite system checkers and the installed laws, including one prior game theorem."""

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
    "safe-game": ["verify-system-viability"],
    "stock": ["compose-dynamical-systems"],
    "plant": ["identify-system-dynamics"],
    "feedback": ["design-feedback-control"],
    "robust-band": ["verify-robust-control"],
    "observed-range": ["identify-system-dynamics"],
    "site-law": ["model-agent-interactions"],
    "consensus": ["analyze-collective-dynamics"],
    "returns": ["analyze-collective-dynamics"],
    "timed-path": ["analyze-interaction-networks"],
    "cascade": ["trace-cascades"],
    "matched-flip": ["test-emergent-mechanisms"],
    "fair-triples": ["prove-probabilistic-bounds"],
    "prefix-density": ["verify-stochastic-analysis"],
    "false-rejections": ["control-statistical-error"],
    "conditional": ["validate-probabilistic-inference"],
}

# These fixed input identities cover the problem and the supplied evidence.
INPUTS = {
    "verify-system-viability": "2cea69288778009200114bacfe9ee73985aca98785e4a8fa3f0083d381e2625d",
    "compose-dynamical-systems": "dd458197df0de9505b3d0afd548c0c0a6b2d421b74b7f196c776a43ce4a3c4e2",
    "identify-system-dynamics": "1b3905b2e6989459bec7fb89d9d5dbbf8c0ce66c6c0cfef402119d287ed481fa",
    "design-feedback-control": "a4fb19aaf3f05da507ae5f757d9069105ace4b9ced533cd89bc0ae9433d85940",
    "verify-robust-control": "60de3afa63cd71dc86a10bb56daaebd5b5be22a2c3670b862e72eda7d34ac21d",
    "model-agent-interactions": "dc251a2b0dbddc40f55d6ed717032022959ff9d1f747d887d7a02b3dcc88125f",
    "analyze-collective-dynamics": "93c9d4b65cb60f24a33f9afd36247b81bb5a7c0cd16bc999aeaf8afe877b8181",
    "analyze-interaction-networks": "0c09b53bb78d0f75d0620eabfed0605af2df904b5d4c273c78b5d6e47e40a26d",
    "trace-cascades": "aa380c9d05edcec34c91e6456c937cc4081b044cf72f35dac15803e8e80839ba",
    "test-emergent-mechanisms": "7aa0c9375b7ba99ebf978f770d286452326027b0e8b7cbc1f8e25547bbc90909",
    "control-statistical-error": "e0902840871267ebd6c317545fca69feff608575d8f64d09778f2b74faa2efe9",
}

GAME = """
open NyeStack GameUse
theorem oldRanks : Viability.descends game.safe game.move kernel rank := by
  intro x hx sx a enabled
  have outside : kernel x = false := by
    cases h : kernel x
    · rfl
    · exact False.elim (hx h)
  obtain ⟨y,e,k,lt⟩ := losing x outside sx a enabled
  exact ⟨y,e,fun h => Bool.noConfusion (k.symm.trans h),lt⟩
"""

SURVIVE = (
    "∀ x, SafetyGame.wins game x ↔ ∀ n, Viability.survive game.safe game.move n x",
    """by
  intro x
  apply Iff.trans (SafetyGame.certify game kernel choice rank keeps losing x).symm
  exact Viability.exactKernel game.safe game.move kernel choice rank keeps oldRanks available x""",
)


def ticks(value, scale):
    n = Fraction(value) * scale
    check(n.denominator == 1 and 0 <= n <= 4096, ("unexpected ticks", value, scale))
    return int(n)


def load(guide):
    root = ROOT / "skills" / guide / "examples"
    inputs = [json.loads((root / f"{s}.json").read_bytes()) for s in ("problem", "evidence")]
    check(key(inputs) == INPUTS[guide], (guide, "check fixture alignment"))
    return inputs


def observe(guide, inputs, status="verified"):
    report = science.replay(guide, *inputs)
    check(report["status"] == status, (guide, report["status"], status))
    return report["details"]


def control(rows, goals):
    safety = rows["verify-system-viability"]
    check(safety["possible"] and safety["kernel"] == [0] and safety["policy"] == [1, None, None, None],
          "winning region and policy")
    check(safety["ranks"] == [None, 2, 1, 0], "descent ranks")
    goals.append(SURVIVE)
    for i, state in enumerate(["ready", "committed", "trap", "failed"]):
        goals.append(f"kernel State.{state} = {str(i in safety['kernel']).lower()}")
        if i:
            goals.append(f"rank State.{state} = {ticks(safety['ranks'][i], 1)}")
    goals.append("choice State.ready = true")
    flow = rows["compose-dynamical-systems"]
    check(flow["solution"] == "unique" and flow["conserved"], "stock")
    for field, name in (("next", "ready"), ("delays", "moving")):
        goals.append(f"(Transit.advance ⟨5,1⟩ ⟨3,2⟩).{name} = {ticks(flow[field][0], 1)}")
    identify = rows["identify-system-dynamics"]
    check(identify["fit"] == "unique", "probe")
    a, b = [ticks(x, 2) for x in identify["particular_A_B"][0]]
    goals.append(f"PlantProbe.identify 1 2 = ⟨{a},{b}⟩")
    law = rows["design-feedback-control"]
    check(law["stable"] and law["matches_target"], "closed response")
    gain = ticks(law["matrix"][0][0], 2)
    goals.append(f"PlantProbe.feedback ⟨{a},{b}⟩ {gain}")
    bound = rows["verify-robust-control"]
    check(bound["invariant"] and bound["delay"] == 0, "state band")
    goals.append(f"Disturbance.transition (16,0) Disturbance.corner ({ticks(bound['state_max'][0], 8)},0)")
    goals.append(f"Disturbance.command (16,0) ⟨3,(1,0),(2,0)⟩ = (0,{ticks(bound['action_max'][0], 8)})")


def population(rows, goals):
    guide = "analyze-collective-dynamics"
    problem, evidence = load(guide)
    import interactions
    law = interactions.kernel(problem["system"])
    check(law.scale == 4 and len(law.rows) == 16, "event weights")
    for x, row in enumerate(law.rows):
        state = "(" + ",".join(str(bool(x & (1 << i))).lower() for i in reversed(range(4))) + ")"
        check(len(row[0]) == 16 and sum(row[0]) == 4, ("kernel", x))
        for y, weight in enumerate(row[0]):
            goals.append(f"Weighted.expectation (RingVote.transition.atRow {state}) "
                         f"(RingVote.sameWord {y}) = ({ticks(weight, 1)},4)")
    path = rows["model-agent-interactions"]
    check(path == {"legal": True, "probability": "1/16"}, "1100 to 1000 to 0000")
    goals.append(f"(Weighted.expectation (RingVote.transition.atRow RingVote.start) (RingVote.sameWord 8)).1 * "
                 f"(Weighted.expectation (RingVote.transition.atRow RingVote.single) (RingVote.sameWord 0)).1 = "
                 f"{ticks(path['probability'], 16)}")
    other = deepcopy(problem)
    other["claim"]["initial"] = 10
    changed = observe(guide, (other, evidence), "refuted")
    for result, state in [(rows[guide], "start"), (changed, "alternate")]:
        goals.append(f"Weighted.expectation (Deadline.distribution RingVote.arrive RingVote.{state} 2) "
                     f"RingVote.consensus = ({ticks(result['hit'], 16)},16)")
    # The same alternating trajectory separates the three Python and Lean event scores.
    toggle = dict(kind="chain", version=1, scale=1, labels=[0, 1],
                  rows=[[dict(action=0, weights=w, reward=0)] for w in ([0, 1], [1, 0])])
    for n in range(3):
        spec = dict(system=toggle, claim=dict(initial=1, targets=[1], horizon=n, event="hit", action=0, probability=1))
        scores = observe(guide, (spec, evidence))
        for tag in ("hit", "endpoint", "persist"):
            f = "VisitRecord." + tag + ("" if tag == "hit" else " id")
            goals.append(f"Weighted.expectation (VisitRecord.after {n}) ({f}) = ({ticks(scores[tag], 1)},1)")


def timeline(rows, goals):
    guide = "analyze-interaction-networks"
    after, evidence = load(guide)
    after["system"]["events"][1][2:] = [3, 4]
    after["claim"].update(deadline=4, possible=True)
    onward = observe(guide, (after, evidence))
    check(onward["path"] == after["system"]["events"] and rows[guide]["path"] is None, "contact order")
    for result, table in [(rows[guide], "before"), (onward, "after")]:
        for j, node in enumerate(("send", "relay", "receive")):
            x = result["frontier"][j]
            v = "none" if x is None else f"some {ticks(x, 1)}"
            goals.append(f"ContactPath.{table} ContactPath.Node.{node} = {v}")
    r = rows["trace-cascades"]
    check(r["waves"] == [[0], [1, 2], [3]] and r["active"] == [0, 1, 2, 3], "activation order")
    active = set()
    for i, wave in enumerate(r["waves"] + [[]]):
        active.update(wave)
        for j, name in enumerate(("seed", "left", "right", "both", "short")):
            goals.append(f"Cascade.round Cascade.fork {i} Cascade.Node.{name} = {str(j in active).lower()}")


def probability(rows, goals):
    r = rows["test-emergent-mechanisms"]
    check(r["joint"]["agreement"] == r["joint"]["rival"] and r["flip_contrast"] == "1/2", "mechanisms")
    choices = [("agreement", "copy", "false"), ("rival", "common", "false"),
               ("cut", "remove", "false"), ("restored", "copy", "false"),
               ("flip", "copy", "true"), ("rival_flip", "common", "true")]
    for name, model, flag in choices:
        cmd = f"Counterfactual.count Counterfactual.drive Counterfactual.Mechanism.{model} {flag}"
        goals.append(f"{cmd} Counterfactual.agree = ({ticks(r[name], 32)},32)")
        for i, n in enumerate(r["joint"][name]):
            a, b = str(i >= 2).lower(), str(i % 2 == 1).lower()
            cell = f"(fun v => Weighted.score ((v.1 == {a}) && (v.2 == {b})))"
            goals.append(f"{cmd} {cell} = ({ticks(n, 32)},32)")
    tests = rows["control-statistical-error"]
    check(tests["reject"] == ["alternative"], "direct decision")
    looks = tests["looks"]["baseline"] + tests["looks"]["alternative"]
    charges = [ticks(x["spend"], 80) for x in looks]
    goals.append(f"LookBudget.looks.map LookBudget.Look.charge = {charges}")
    goals.append(f"LookBudget.cost LookBudget.looks = {ticks(tests['allocated'], 80)}")
    more, evidence = load("control-statistical-error")
    more["streams"]["restart"] = [[1, "1/80"]]
    evidence["outcomes"]["restart"] = "0"
    held = observe("control-statistical-error", (more, evidence), "unresolved")
    goals.append("LookBudget.cost (LookBudget.fourth :: LookBudget.looks) = " + str(ticks(held["allocated"], 80)))
    demo = ROOT / "skills/prove-probabilistic-bounds/scripts/example.py"
    p = subprocess.run([sys.executable, "-IB", demo], capture_output=True, timeout=30)
    check(p.returncode == 0 and not p.stderr, "triple example")
    sample = json.loads(p.stdout)
    for name, a, b in (("independent", 1, 1), ("even", 2, 0), ("odd", 0, 2)):
        pair = sample[name]["pairs"]
        check(set(pair) == {"01", "02", "12"} and all(row == ["1/4"] * 4 for row in pair.values()), name)
        goals.append(f"FairTriples.parity {a} {b} false false false = {ticks(sample[name]['all_zero'], 8)}")


def cases(lean, pack):
    goals = []
    rows = {g: observe(g, load(g)) for g in INPUTS}
    control(rows, goals)
    population(rows, goals)
    timeline(rows, goals)
    probability(rows, goals)
    check(len(goals) == 345, "receiving goals")
    library = Library()
    old = library.source("skills/verify-system-viability/references/Viability.lean")
    library.recheck()
    check(library.release == pack["provider"], "game source pin")
    axioms = (b"'Viability.exclusion' does not depend on any axioms\n"
              b"'Viability.exactKernel' does not depend on any axioms\n")
    imports = ("FixedPoints SafetyGame GameUse Weighted Transit PlantProbe Residual Disturbance "
               "Deadline VisitRecord RingVote ContactPath Cascade Counterfactual LookBudget FairTriples")
    challenge = [("kernel State.ready = true", "kernel State.ready = false"),
                 ("ContactPath.before ContactPath.Node.receive = none",
                  "ContactPath.before ContactPath.Node.receive = some 1")]
    return compare(lean, pack, imports.split(), goals, challenge, extra=[("Viability", old, axioms)], opening=GAME)


if __name__ == "__main__":
    run(OWNERS, (126, 23), cases, __doc__)
