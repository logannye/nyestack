"""Replay the rational proofs, their interface and the three-state example with Lean 4.37.1."""

import argparse
from pathlib import Path
import subprocess


SKILLS = Path(__file__).resolve().parents[1] / "skills"
COMMIT = "6be762c4573d467cf3159beda61a8e74cc269a36"
FILES = {
    "control-renormalization-flows/references/Flow.lean":
        ("Flow.fixed_envelope", "Flow.transport", "Flow.in_box", "Flow.increments"),
    "establish-continuum-limits/references/Tail.lean":
        ("Tail.balance", "Tail.telescoping", "Tail.small_radius", "Tail.cauchy"),
    "test-emergent-geometry/references/Metric.lean": ("Geometry.valid", "Geometry.attainable"),
    "establish-continuum-limits/references/ThreeStates.lean": ("States.readings", "States.separated"),
}

JOIN = """
example (q δ : Rat) (e : Nat → Rat) (h : 0 ≤ q) (k : q < 1)
    (step : ∀ i, e (i+1) ≤ q * e i + δ) (n : Nat) :
    e n ≤ δ / (1-q) + (e 0 - δ / (1-q)) * q^n := Flow.transport q δ e h k step n

example (A r : Rat) (d : Nat → Nat → Rat) (ha : 0 ≤ A) (hr : 0 ≤ r) (h : r < 1)
    (z : ∀ i, d i i = 0) (s : ∀ i j, d i j = d j i)
    (t : ∀ i j k, d i k ≤ d i j + d j k) (b : ∀ i, d i (i+1) ≤ A*r^i)
    (eps : Rat) (pos : 0 < eps) : ∃ N, ∀ i j, N ≤ i → N ≤ j → d i j < eps :=
  Tail.cauchy A r ha hr h d z s t b eps pos

example {V : Type} (d : V → V → Rat) (h : Geometry.IsMetric d)
    (obs : V → V → Prop) (i j : V) (ne : i ≠ j) (x : Rat) :
    (∃ m, Geometry.IsMetric m ∧ (∀ u v, obs u v → m u v = d u v) ∧
        (∀ u v, m u v ≤ d u v) ∧ m i j = x) ↔
    0 < x ∧ x ≤ d i j ∧ ∀ u v, obs u v →
        d u v ≤ d u i + x + d j v ∧ d u v ≤ d u j + x + d i v :=
  Geometry.attainable h obs i j ne x

open Flow States

theorem two_limits (eps : Rat) (pos : 0 < eps) :
    (∃ N, ∀ n m, N ≤ n → N ≤ m → diff (orbit n) (orbit m) < eps) ∧
    (∀ n, dist a b = 1/2 ∧ dist b (plus (orbit n)) = 1/2 ∧ dist b (minus (orbit n)) = 1/2 ∧
        dist a (plus (orbit n)) = 1/2 + orbit n ∧ dist a (minus (orbit n)) = 1 - orbit n) ∧
    (∀ k, dist a (minus (orbit (2+k))) + 1/32 ≤ dist a (plus (orbit (2+k)))) := by
  refine ⟨?_, ?_, ?_⟩
  · apply Tail.cauchy (1/4) (1/4) (by decide +kernel) (by decide +kernel) (by decide +kernel)
      (fun n m => diff (orbit n) (orbit m)) _ _ _ _ eps pos
    · intro i; unfold diff; grind
    · intro i j; unfold diff; grind
    · intro i j k; unfold diff; grind
    · intro i; have := increments i; unfold diff; grind
  · intro n
    exact (readings _ (in_box n)).2.2.2.2
  · exact separated orbit in_box (fun n => (increments n).1) (by simp [orbit]; grind)

#print axioms two_limits
example : Flow.orbit 3 = 4385/16384 := by simp [Flow.orbit]; grind
example : Tail.radius (1/4) (1/4) 3 = 1/192 := by decide +kernel
example : (1/2 : Rat) + 4385/16384 - 1/192 = 37475/49152 := by decide +kernel
example : (1 : Rat) - 4385/16384 + 1/192 = 36253/49152 := by decide +kernel
example : (1/2 : Rat) + 4385/16384 - 1/192 > 1 - 4385/16384 + 1/192 := by decide +kernel
"""
FALSE_CLAIM = "37475 ≤ 36253"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    lean = parser.parse_args().lean
    if not lean.is_absolute():
        parser.error("Pass the absolute path to Lean 4.37.1")
    version = subprocess.check_output([lean, "--version"], timeout=15, text=True)
    if "version 4.37.1," not in version or f"commit {COMMIT}," not in version:
        parser.error(f"Use Lean 4.37.1 at {COMMIT}. Got {version}")

    def check(source, label, names=(), reject=False):
        p = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], input=source, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=75)
        if reject:
            if p.returncode != 1 or f"proved that the proposition {FALSE_CLAIM} is false" not in " ".join(p.stdout.split()):
                raise ValueError(f"{label} should fail by reduction. Review the level 3 endpoints. {p.stdout[:1500]}")
            return
        if p.returncode:
            raise ValueError(f"Review the theorem or inputs in {label} and rerun this check. {p.stdout[:2000]}")
        for name in names:
            report = f"'{name}' depends on axioms: [propext, Classical.choice, Quot.sound]"
            if p.stdout.splitlines().count(report) != 1:
                raise ValueError(f"Check the assumptions of {name} in {label}. Expected {report}. Got {p.stdout[:1200]}")

    combined = "import Std\n"
    for path, names in FILES.items():
        source = (SKILLS / path).read_text(encoding="utf-8")
        check(source, path, names)
        combined += source.removeprefix("import Std\n") + "\n"
    check(combined + JOIN, "joined declarations and two_limits", ["two_limits"])
    check(f"import Std\nexample : {FALSE_CLAIM} := by decide\n", "overlap claim", reject=True)
    print("Lean checked the flow, tail, metric and three-state theorems and rejected overlap at level 3.")


if __name__ == "__main__":
    main()
