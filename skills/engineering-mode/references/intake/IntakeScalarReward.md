# IntakeScalarReward

```lean
import IntakeEnclosure

/-! Exact independent path for one affine layer followed by a ReLU.
Bounds at both endpoints suffice even if the sign of the weight changes. -/

namespace NyeStack.Intake

open LeanCert.Core
open scoped NNReal

structure ScalarQuery where
  weight : ℚ
  bias : ℚ
  left : ℚ
  right : ℚ

namespace ScalarQuery

def endpoint (q : ScalarQuery) (x : ℚ) : ℚ := max (q.weight * x + q.bias) 0

noncomputable def value (q : ScalarQuery) (x : ℝ) : ℝ :=
  max ((q.weight : ℝ) * x + (q.bias : ℝ)) 0

/-- Check both output inequalities on both inputs in rational arithmetic. -/
def accepts (q : ScalarQuery) (lo hi : ℚ) : Bool :=
  decide (q.left ≤ q.right ∧
    lo ≤ q.endpoint q.left ∧ q.endpoint q.left ≤ hi ∧
    lo ≤ q.endpoint q.right ∧ q.endpoint q.right ≤ hi)

theorem onBox (q : ScalarQuery) {lo hi : ℚ} (pass : q.accepts lo hi = true)
    {x : ℝ} (hx : (q.left : ℝ) ≤ x ∧ x ≤ (q.right : ℝ)) :
    (lo : ℝ) ≤ q.value x ∧ q.value x ≤ (hi : ℝ) := by
  obtain ⟨_, hl, hl', hu, hu'⟩ := of_decide_eq_true pass
  have lowL : (lo : ℝ) ≤ q.value q.left := by
    unfold value
    exact_mod_cast hl
  have lowR : (lo : ℝ) ≤ q.value q.right := by
    unfold value
    exact_mod_cast hu
  have highL : q.value q.left ≤ (hi : ℝ) := by
    unfold value
    exact_mod_cast hl'
  have highR : q.value q.right ≤ (hi : ℝ) := by
    unfold value
    exact_mod_cast hu'
  rcases le_total 0 (q.weight : ℝ) with hw | hw
  · have hm : Monotone q.value := fun _ _ h =>
      max_le_max (add_le_add_left (mul_le_mul_of_nonneg_left h hw) _) le_rfl
    exact ⟨lowL.trans (hm hx.1), (hm hx.2).trans highR⟩
  · have hm : Antitone q.value := fun _ _ h =>
      max_le_max (add_le_add_left (mul_le_mul_of_nonpos_left h hw) _) le_rfl
    exact ⟨lowR.trans (hm hx.2), (hm hx.1).trans highL⟩

variable {S A : Type*}

/-- Every state-action encoding lies in the domain of the certificate. -/
def covers (q : ScalarQuery) (enc : S → A → ℝ) : Prop :=
  ∀ s a, (q.left : ℝ) ≤ enc s a ∧ enc s a ≤ (q.right : ℝ)

def relu : ScalarQuery := ⟨1, 0, -1, 1⟩

theorem reluAccepted : relu.accepts 0 1 = true := by decide +kernel

theorem changedWeight : ({ relu with weight := 2 }).accepts 0 1 = false := by
  decide +kernel

theorem antiAccepted : ({ relu with weight := -1 }).accepts 0 1 = true := by
  decide +kernel

theorem omitAction :
    ¬ relu.covers (fun (_ : Unit) (a : Bool) => if a then 2 else -1) := by
  intro cover
  have h := (cover () true).2
  norm_num [relu] at h

/-- Choosing a different feature can change the reward while staying inside the box. -/
theorem wrongIndex :
    let features : Fin 2 → ℝ := fun i => if i = 0 then -1 else 1
    relu.value (features 0) ≠ relu.value (features 1) := by
  norm_num [value, relu]

/-- Certification refers to this exact scalar network, with a real input for each action. -/
theorem discounted [Fintype S] [Fintype A] [Nonempty A] (q : ScalarQuery)
    (I : IntervalRat) (pass : q.accepts I.lo I.hi = true) (enc : S → A → ℝ)
    (cover : q.covers enc) (p : S → A → S → ℝ) (hp : ∀ s a t, 0 ≤ p s a t)
    (mass : ∀ s a, ∑ t, p s a t = 1) {γ : ℝ≥0} (hγ : γ < 1) :
    ∃ z, CertifiedLimit (bellman (fun s a => q.value (enc s a)) p γ) γ z ∧
      dist (fun _ : S => (I.midpoint : ℝ) / (1 - (γ : ℝ))) z ≤
        ((I.width : ℝ) / 2) / (1 - (γ : ℝ)) :=
  bellmanInterval I _ p hp mass hγ (fun s a => q.onBox pass (cover s a))

/-- The concrete action set realizes both endpoints. -/
theorem halfDiscounted :
    ∃ z, CertifiedLimit
        (bellman (fun (_ : Unit) (a : Bool) => relu.value (if a then 1 else -1))
          (fun _ _ _ => 1) halfDiscount) halfDiscount z ∧
      dist (fun _ : Unit => (1 : ℝ)) z ≤ 1 := by
  let I : IntervalRat := ⟨0, 1, by norm_num⟩
  have hγ : halfDiscount < 1 := by
    change (1 / 2 : ℝ) < 1
    norm_num
  obtain ⟨z, hz, bound⟩ := relu.discounted I reluAccepted
    (fun (_ : Unit) (a : Bool) => if a then 1 else -1)
    (by intro s a; cases a <;> norm_num [relu]) (fun _ _ _ => 1)
    (fun _ _ _ => zero_le_one) (fun _ _ => by simp) hγ
  refine ⟨z, hz, ?_⟩
  rw [show (halfDiscount : ℝ) = 1 / 2 from rfl] at bound
  norm_num [IntervalRat.midpoint, IntervalRat.width, I] at bound
  exact bound

theorem unitDiscountFails :
    ¬ ∃ z, Function.IsFixedPt
      (bellman (fun (_ : Unit) (_ : Unit) => 1) (fun _ _ _ => 1) 1) z := by
  rintro ⟨z, hz⟩
  have h := congrFun hz ()
  simp [bellman] at h

end ScalarQuery
end NyeStack.Intake
```
