# IntakeNeural

```lean
import IntakeEnclosure
import TorchLean.Verify.Certificate.CROWNQuery

/-! A CROWN query bounds a real reward, then a finite discounted Bellman fixed point.
The evaluation is the query's own forward pass at its own parameters. -/

namespace NyeStack.Intake

open LeanCert.Core TorchLean
open TorchLean.Certificate
open TorchLean.Certificate.Rational (realTensor_get2 realTensor_getScalar)
open scoped NNReal TorchLean.RationalAlgebraic

/-- Scalar output y, with rows -y + lo ≤ 0 and y - hi ≤ 0 in this order. -/
def rewardRows (I : IntervalRat) : CROWNQuery.Inequalities 1 where
  numConstraints := 2
  rows :=
    { weight := Tensor.stackLeading fun i : Fin 2 =>
        Tensor.ofFn fun _ : Fin 1 => if i = 0 then -1 else 1
      bias := Tensor.ofFn fun i => if i = 0 then I.lo else -I.hi }
  strict := false

/-- Decode both rows at the same output. Dimension one reduces the matrix product
to its only column. -/
theorem rewardRows_mem (I : IntervalRat) (y : Tensor ℝ [1])
    (h : (rewardRows I).Holds y) : y.getScalar 0 ∈ I := by
  have row (w : Tensor ℚ [2, 1]) (b : Tensor ℚ [2]) (i : Fin 2)
      (bound : ((Rational.realTensor w).contract y _ _ [2] .matvec +
        Rational.realTensor b).getScalar i ≤ 0) :
      (w.get2 i 0 : ℝ) * y.getScalar 0 + (b.getScalar i : ℝ) ≤ 0 := by
    simp only [Tensor.getScalar_add, Tensor.getScalar_contract_matvec_eq_sum,
      Fin.sum_univ_one, realTensor_get2, realTensor_getScalar] at bound
    exact bound
  have entry (i : Fin 2) :
      ((if i = 0 then (-1 : ℚ) else 1 : ℚ) : ℝ) * y.getScalar 0 +
        ((if i = 0 then I.lo else -I.hi : ℚ) : ℝ) ≤ 0 := by
    have hr := row (rewardRows I).rows.weight (rewardRows I).rows.bias i (h i)
    simp only [rewardRows, Tensor.get2_eq_getScalar_unstack, Tensor.unstack_stackLeading,
      Tensor.getScalar_ofFn] at hr
    exact hr
  have lo := entry 0
  have hi := entry 1
  norm_num at lo hi
  rw [IntervalRat.mem_iff_mem_Icc]
  exact ⟨by linarith, by linarith⟩

variable {S A : Type*} {n : Nat}

/-- The encoder must cover every state and action, including terminal states. -/
def coversRewardBox (q : CROWNQuery n 1) (enc : S → A → Tensor ℝ [n]) : Prop :=
  ∀ s a i, (q.input.lo.getScalar i : ℝ) ≤ (enc s a).getScalar i ∧
    (enc s a).getScalar i ≤ (q.input.hi.getScalar i : ℝ)

/-- Models, weights and output coordinate are fixed by the accepted query. -/
noncomputable def neuralReward (q : CROWNQuery n 1) (enc : S → A → Tensor ℝ [n])
    (s : S) (a : A) : ℝ :=
  (q.network.layers.model.forwardState (m := Id) .eval q.network.layers.params
    (enc s a)).getScalar 0

theorem neuralReward_mem (q : CROWNQuery n 1) (enc : S → A → Tensor ℝ [n])
    (I : IntervalRat) (pass : q.check = true) (rows : q.output = rewardRows I)
    (cover : coversRewardBox q enc) (s : S) (a : A) : neuralReward q enc s a ∈ I := by
  refine rewardRows_mem I
    (q.network.layers.model.forwardState (m := Id) .eval q.network.layers.params (enc s a)) ?_
  rw [← rows]
  apply CROWNQuery.check_sound q pass (enc s a)
  apply (CROWN.Graph.encloses_iff_getScalar (x := enc s a)).mpr
  intro i
  simp only [realTensor_getScalar]
  exact cover s a i

/-- The supplied reward is identified with the decoded network at every state-action
pair. The distance is the supremum distance over states. -/
theorem neuralBellman [Fintype S] [Fintype A] [Nonempty A] (q : CROWNQuery n 1)
    (enc : S → A → Tensor ℝ [n]) (I : IntervalRat) (pass : q.check = true)
    (rows : q.output = rewardRows I) (cover : coversRewardBox q enc)
    (r : S → A → ℝ) (hr : ∀ s a, r s a = neuralReward q enc s a)
    (p : S → A → S → ℝ) (hp : ∀ s a t, 0 ≤ p s a t)
    (mass : ∀ s a, ∑ t, p s a t = 1) {γ : ℝ≥0} (hγ : γ < 1) :
    ∃ z, CertifiedLimit (bellman r p γ) γ z ∧
      dist (fun _ : S => (I.midpoint : ℝ) / (1 - (γ : ℝ))) z ≤
        ((I.width : ℝ) / 2) / (1 - (γ : ℝ)) := by
  refine bellmanInterval I r p hp mass hγ ?_
  intro s a
  rw [hr s a]
  exact neuralReward_mem q enc I pass rows cover s a

/-- The witness includes an unstable ReLU on [-1,1], with the constant lower
relaxation and the exact chord above the kink. -/
def unitReward : IntervalRat := ⟨0, 1, by norm_num⟩

def reluQuery : CROWNQuery 1 1 where
  network := ⟨.relu [1], .relu (Tensor.ofFn fun _ => 0)⟩
  input := ⟨Tensor.ofFn fun _ => -1, Tensor.ofFn fun _ => 1⟩
  output := rewardRows unitReward
  slopeBits := none

theorem reluQuery_pass : reluQuery.check = true := by decide +kernel

/-- The two actions encode opposite endpoints of the input box. -/
noncomputable def endpointInput (_ : Unit) (a : Bool) : Tensor ℝ [1] :=
  Tensor.ofFn fun _ => if a then 1 else -1

theorem endpointsCovered : coversRewardBox reluQuery endpointInput := by
  intro s a i
  cases a <;> norm_num [reluQuery, endpointInput]

/-- One state, two actions, unit row mass and half discount. -/
theorem reluBellman :
    ∃ z, CertifiedLimit
        (bellman (neuralReward reluQuery endpointInput) (fun _ _ _ => 1) halfDiscount)
        halfDiscount z ∧ dist (fun _ : Unit => (1 : ℝ)) z ≤ 1 := by
  have hγ : halfDiscount < 1 := by
    change (1 / 2 : ℝ) < 1
    norm_num
  obtain ⟨z, hz, bound⟩ := neuralBellman reluQuery endpointInput unitReward reluQuery_pass
    rfl endpointsCovered (neuralReward reluQuery endpointInput) (fun _ _ => rfl)
    (fun _ _ _ => 1) (fun _ _ _ => zero_le_one)
    (fun _ _ => by simp) hγ
  refine ⟨z, hz, ?_⟩
  rw [show (halfDiscount : ℝ) = 1 / 2 from rfl] at bound
  norm_num [IntervalRat.midpoint, IntervalRat.width, unitReward] at bound
  exact bound

/-- Verifying only the first action can miss the other side of the box. -/
theorem omittedAction :
    ¬ coversRewardBox reluQuery
      (fun (_ : Unit) (a : Bool) => Tensor.ofFn fun _ => if a then 2 else -1) := by
  intro h
  have hu := (h () true 0).2
  norm_num [reluQuery] at hu

/-- An undiscounted one-state process with reward one has no finite fixed point. -/
theorem undiscounted :
    ¬ ∃ z, Function.IsFixedPt
      (bellman (fun (_ : Unit) (_ : Unit) => 1) (fun _ _ _ => 1) 1) z := by
  rintro ⟨z, hz⟩
  have h := congrFun hz ()
  simp [bellman] at h

end NyeStack.Intake
```
