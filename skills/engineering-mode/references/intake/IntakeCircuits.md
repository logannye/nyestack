# IntakeCircuits

```lean
import Cslib.Computability.Circuit.Shannon
import Cslib.Computability.Circuit.Full
import Cslib.Computability.Circuit.Boolean.Lupanov

/-! Compare exact translations on the same Boolean function. Circuit size counts constants
and negations. Input wires and designated output wires are free. -/

namespace NyeStack.Intake.CircuitBounds

open Cslib.Circuits

universe u v

/-- Transfer a lower bound for the full basis to any basis with the same fan-in limit.
The alphabet and operation set may be infinite. -/
theorem full_transfer {U : Type u} {k n m : ℕ} {b : ℝ} (f : (Fin n → U) → Fin m → U)
    (hard : ∀ c : Circuit (fullSignature k U) n m,
      c.Computes fullInterpretation f → b < (c.size : ℝ))
    {σ : Signature.{v}} (I : Interpretation σ U) (arity : ∀ op, σ.Arity op ≤ k)
    (d : Circuit σ n m) (hd : d.Computes I f) : b < (d.size : ℝ) := by
  obtain ⟨e, he, heCost⟩ := d.exists_simulation_le (fullInterpretation_simulatesWithCost I arity)
  have heval : e.Computes fullInterpretation f := fun x => (congrFun he x).trans (hd x)
  have hsize : e.size ≤ d.size := by simpa using heCost
  exact (hard e heval).trans_le (Nat.cast_le.mpr hsize)

/-- The witness is chosen before the target gate set. Both bounds apply to a single function,
even when the target can choose any binary operations. -/
theorem simultaneous_bounds (ε : ℝ) (hε : 0 < ε) :
    ∃ N : ℕ, ∀ n ≥ N, ∃ c : Circuit Boolean.signature n 1,
      (c.size : ℝ) ≤ (1 + ε) * 2 ^ n / n ∧
      ∀ (σ : Signature.{v}) (I : Interpretation σ Bool), (∀ op, σ.Arity op ≤ 2) →
        ∀ d : Circuit σ n 1, d.eval I = c.eval Boolean.interpretation →
          (2 : ℝ) ^ n / n < (d.size : ℝ) := by
  have arity : ∀ op, (fullSignature 2 Bool).Arity op ≤ 2 := by
    intro op
    cases op <;> simp [fullSignature]
  obtain ⟨a, lower⟩ := Shannon.exists_hard_function
    (fullInterpretation (k := 2) (Carrier := Bool)) arity
  obtain ⟨b, upper⟩ := Boolean.Lupanov.exists_circuit ε hε
  refine ⟨max a b, fun n hn => ?_⟩
  obtain ⟨f, hf⟩ := lower n ((le_max_left a b).trans hn)
  obtain ⟨c, hc, hs⟩ := upper n ((le_max_right a b).trans hn) f
  have hard : ∀ e : Circuit (fullSignature 2 Bool) n 1,
      e.Computes fullInterpretation (single f) → (2 : ℝ) ^ n / n < (e.size : ℝ) := by
    intro e he
    simpa [Nat.card_eq_fintype_card] using hf e he
  refine ⟨c, hs, ?_⟩
  intro σ I hI d hd
  exact full_transfer (single f) hard I hI d (fun x => (congrFun hd x).trans (hc x))

/-- No exact translation can shrink every De Morgan circuit by a fixed factor greater than one
at all large input lengths, even with a different binary gate set for each source circuit. -/
theorem no_uniform_shrink (ε : ℝ) (hε : 0 < ε) :
    ∃ N : ℕ, ∀ n ≥ N, ∃ c : Circuit Boolean.signature n 1,
      ∀ (σ : Signature.{v}) (I : Interpretation σ Bool), (∀ op, σ.Arity op ≤ 2) →
        ∀ d : Circuit σ n 1, d.eval I = c.eval Boolean.interpretation →
          (c.size : ℝ) < (1 + ε) * d.size := by
  obtain ⟨N, hN⟩ := simultaneous_bounds.{v} ε hε
  refine ⟨N, fun n hn => ?_⟩
  obtain ⟨c, hc, hard⟩ := hN n hn
  refine ⟨c, ?_⟩
  intro σ I hI d hd
  rw [mul_div_assoc] at hc
  exact hc.trans_lt (mul_lt_mul_of_pos_left (hard σ I hI d hd) (add_pos zero_lt_one hε))

/-- Identity translation refutes the zero-slack strict inequality. -/
theorem zero_slack_fails (n : ℕ) :
    ¬ ∃ c : Circuit Boolean.signature n 1,
      ∀ d : Circuit Boolean.signature n 1, d.eval Boolean.interpretation =
        c.eval Boolean.interpretation → (c.size : ℝ) < (1 + (0 : ℝ)) * d.size := by
  rintro ⟨c, h⟩
  have hlt := h c rfl
  rw [add_zero, one_mul] at hlt
  exact lt_irrefl _ hlt

/-- A specified projection can cost zero gates, regardless of the size of the alphabet. -/
theorem free_projection {U : Type u} {σ : Signature.{v}} (I : Interpretation σ U)
    {n : ℕ} (i : Fin n) :
    ∃ c : Circuit σ n 1, c.Computes I (single fun x => x i) ∧ c.size = 0 :=
  ⟨Circuit.wiring σ (fun _ => i), fun _ => rfl, rfl⟩

end NyeStack.Intake.CircuitBounds
```
