# IntakeInterval

```lean
import IntakeDynamics
import LeanCert.Core.LogBounds
import Mathlib.Tactic.Linarith

open scoped NNReal

noncomputable section

namespace NyeStack.Intake

/-- A real enclosure obtained from a LeanCert lower bound and an analytic upper bound. -/
theorem logRewardEnclosure : 2 / 5 ≤ Real.log (3 / 2) ∧ Real.log (3 / 2) ≤ 1 / 2 :=
  ⟨LeanCert.Core.log_three_half_ge,
    (Real.log_le_sub_one_of_pos (by norm_num : (0 : ℝ) < 3 / 2)).trans (by norm_num)⟩

def halfDiscount : ℝ≥0 := ⟨1 / 2, by norm_num⟩

/-- Reward uncertainty and the enclosure error enter separately. No sampled transition
or empirical value estimate is required. -/
theorem halfLogBellman {S A : Type*} [Fintype S] [Fintype A] [Nonempty A]
    (r : S → A → ℝ) (p : S → A → S → ℝ)
    (hp : ∀ s a t, 0 ≤ p s a t) (mass : ∀ s a, ∑ t, p s a t = 1)
    {δ : ℝ} (hδ : 0 ≤ δ) (hr : ∀ s a, dist (r s a) (Real.log (3 / 2)) ≤ δ) :
    ∃ z, CertifiedLimit (bellman r p halfDiscount) halfDiscount z ∧
      dist (fun _ : S => (9 / 10 : ℝ)) z ≤ 1 / 10 + 2 * δ := by
  have hγ : halfDiscount < 1 := by
    change (1 / 2 : ℝ) < 1
    norm_num
  obtain ⟨z, hz⟩ := solveBellman r p hp mass hγ
  refine ⟨z, hz, ?_⟩
  have hstep (s : S) (a : A) :
      dist (9 / 10 : ℝ) (r s a + (halfDiscount : ℝ) * (9 / 10)) ≤ 1 / 20 + δ := by
    obtain ⟨lo, hi⟩ := logRewardEnclosure
    have he := hr s a
    rw [Real.dist_eq, abs_sub_le_iff] at he ⊢
    change (9 / 10 : ℝ) - (r s a + 1 / 2 * (9 / 10)) ≤ 1 / 20 + δ ∧
      (r s a + 1 / 2 * (9 / 10)) - 9 / 10 ≤ 1 / 20 + δ
    constructor <;> linarith [he.1, he.2]
  have hc := constantResidual r p mass halfDiscount (9 / 10)
    (by linarith : 0 ≤ 1 / 20 + δ) hstep
  apply (hz.bound _ _ hc).trans
  change (1 / 20 + δ) / (1 - 1 / 2) ≤ 1 / 10 + 2 * δ
  rw [div_le_iff₀ (by norm_num : (0 : ℝ) < 1 - 1 / 2)]
  linarith

/-- A fully specified receiving application with no stochastic or numerical premises. -/
theorem logBellmanWitness :
    ∃ z : Unit → ℝ,
      CertifiedLimit (bellman (fun _ (_ : Unit) => Real.log (3 / 2))
        (fun _ _ _ => 1) halfDiscount) halfDiscount z ∧
      dist (fun _ : Unit => (9 / 10 : ℝ)) z ≤ 1 / 10 := by
  simpa only [mul_zero, add_zero] using
    halfLogBellman (fun (_ _ : Unit) => Real.log (3 / 2)) (fun _ _ _ => 1)
      (fun _ _ _ => zero_le_one) (by intros; simp) (δ := 0) le_rfl
      (fun _ _ => (dist_self _).le)

end NyeStack.Intake
```
