# IntakeRelax

```lean
import Relax
import Shortest
import Mathlib.Algebra.Group.Nat.Defs

namespace NyeStack.Intake.Relaxation

variable {W R : Type}

/-- `none` denotes absence. Every word, including the largest, has a finite cost. -/
def decode (read : W → ℕ) : Option W → WithTop ℕ
  | none => ⊤
  | some w => ↑(read w)

def exceeds (read : W → ℕ) (limit : ℕ) (pending : Bool) (src edge : Option W) : Prop :=
  pending = true ∧ ∃ x y, src = some x ∧ edge = some y ∧ limit < read x + read y

/-- A complete result contract. In particular the old cost cannot mask overflow. -/
def exactStep (read : W → ℕ) (limit : ℕ) (value : Option W → R) (overflow : R)
    (pending : Bool) (old src edge : Option W) (result : R) : Prop :=
  (result = overflow ∧ exceeds read limit pending src edge) ∨
  ∃ out, result = value out ∧ ¬ exceeds read limit pending src edge ∧
    decode read out = if pending then min (decode read old) (decode read src + decode read edge)
      else decode read old

variable {read : W → ℕ} {limit : ℕ} {value : Option W → R} {overflow : R}
  {pending : Bool} {old src edge : Option W} {result : R}

theorem skipped (h : pending = false ∨ src = none ∨ edge = none) :
    exactStep read limit value overflow pending old src edge (value old) := by
  refine .inr ⟨old, rfl, ?_, ?_⟩
  · rcases h with h | h | h <;> simp [exceeds, h]
  · rcases h with h | h | h <;> simp [decode, h]

theorem updated {x y z : W} (bound : read x + read y ≤ limit)
    (sum : read z = read x + read y) (out : Option W)
    (chosen : decode read out = min (decode read old) (decode read (some z))) :
    exactStep read limit value overflow true old (some x) (some y) (value out) := by
  refine .inr ⟨out, rfl, ?_, ?_⟩
  · simpa [exceeds] using bound
  · change decode read out = min (decode read old) (↑(read x + read y))
    rw [← sum]
    exact chosen

theorem overflowIff (h : exactStep read limit value overflow pending old src edge result)
    (separate : ∀ out, value out ≠ overflow) :
    result = overflow ↔ exceeds read limit pending src edge := by
  rcases h with ⟨e, h⟩ | ⟨out, e, h, _⟩
  · exact ⟨fun _ => h, fun _ => e⟩
  · exact ⟨fun eq => False.elim (separate out (e.symm.trans eq)), fun bad => (h bad).elim⟩

theorem refines {V : Type*} [DecidableEq V] (g : V → V → Option W)
    (rest : List V) (d : V → Option W) (u v : V)
    (h : exactStep read limit value overflow (decide (v ∈ rest)) (d v) (d u) (g u v) result)
    (fits : ¬ exceeds read limit (decide (v ∈ rest)) (d u) (g u v)) :
    ∃ out, result = value out ∧
      decode read out = Shortest.relax (fun i j => decode read (g i j))
        rest (fun i => decode read (d i)) u v ∧
      decode read out ≤ decode read (d v) := by
  obtain ⟨out, he, _, hcost⟩ := h.resolve_left (fun bad => fits bad.2)
  refine ⟨out, he, ?_⟩
  have agree : decode read out = Shortest.relax (fun i j => decode read (g i j))
      rest (fun i => decode read (d i)) u v := by
    simpa only [Shortest.relax, decide_eq_true_eq] using hcost
  exact ⟨agree, agree.le.trans (Shortest.relaxLe _ _ _ _ _)⟩

open Aeneas.Std

/-- No input restrictions. The generated function returns either a successful
overflow tag or a successful value, including when inputs are absent. -/
theorem rustRelax (p : Bool) (prior src edge : Option U32) :
    exactStep UScalar.val 4294967295 (fun out => Result.ok (relax.Update.Value out))
      (Result.ok relax.Update.Overflow) p prior src edge (relax.relax p prior src edge) := by
  cases p with
  | false => exact skipped (.inl rfl)
  | true =>
    cases src with
    | none => exact skipped (.inr (.inl rfl))
    | some x =>
      cases edge with
      | none => exact skipped (.inr (.inr rfl))
      | some y =>
        have spec := U32.checked_add_bv_spec x y
        rw [U32.max_eq] at spec
        simp only [relax.relax, ite_true, Aeneas.Std.lift]
        rw [Aeneas.Std.bind_ok]
        cases add : U32.checked_add x y with
        | none =>
          rw [add] at spec
          exact .inl ⟨rfl, rfl, x, y, rfl, rfl, spec⟩
        | some z =>
          rw [add] at spec
          obtain ⟨bound, sum, _⟩ := spec
          cases prior with
          | none => exact updated (old := none) bound sum (some z) (min_eq_right le_top).symm
          | some v =>
            by_cases lt : v < z
            · simp only [ite_eq_left lt]
              have small := (UScalar.lt_equiv v z).mp lt
              exact updated (old := some v) bound sum (some v)
                (min_eq_left (WithTop.coe_le_coe.mpr small.le)).symm
            · simp only [ite_eq_right lt]
              have big := le_of_not_gt (mt (UScalar.lt_equiv v z).mpr lt)
              exact updated (old := some v) bound sum (some z)
                (min_eq_right (WithTop.coe_le_coe.mpr big)).symm

theorem rustRelaxOverflow (p : Bool) (prior src edge : Option U32) :
    relax.relax p prior src edge = Result.ok relax.Update.Overflow ↔
      p = true ∧ ∃ x y, src = some x ∧ edge = some y ∧ 4294967295 < x.val + y.val := by
  apply overflowIff (rustRelax p prior src edge)
  intro out h
  cases Result.ok_injective h

/-- The caller only needs a sum bound on pending, fully present edges. -/
theorem rustRelaxRefines {V : Type*} [DecidableEq V] (g : V → V → Option U32)
    (rest : List V) (d : V → Option U32) (u v : V)
    (fits : ∀ x y, v ∈ rest → d u = some x → g u v = some y →
      x.val + y.val ≤ 4294967295) :
    ∃ out, relax.relax (decide (v ∈ rest)) (d v) (d u) (g u v) =
        Result.ok (relax.Update.Value out) ∧
      decode UScalar.val out = Shortest.relax (fun i j => decode UScalar.val (g i j))
        rest (fun i => decode UScalar.val (d i)) u v ∧
      decode UScalar.val out ≤ decode UScalar.val (d v) := by
  apply refines g rest d u v (rustRelax _ _ _ _)
  rintro ⟨pending, x, y, hx, hy, bad⟩
  exact (not_lt_of_ge (fits x y (of_decide_eq_true pending) hx hy)) bad

abbrev largest : U32 := ⟨BitVec.ofNat 32 4294967295⟩
abbrev zeroWord : U32 := ⟨BitVec.ofNat 32 0⟩
abbrev oneWord : U32 := ⟨BitVec.ofNat 32 1⟩

theorem finiteMax :
    decode UScalar.val (some largest) = (↑(4294967295 : ℕ) : WithTop ℕ) ∧
    decode UScalar.val (some largest) ≠ decode UScalar.val (none : Option U32) :=
  ⟨rfl, WithTop.coe_ne_top⟩

/-- Even an old zero cost does not suppress the overflow result. -/
theorem wrapRejected (prior : Option U32) :
    relax.relax true prior (some largest) (some oneWord) = Result.ok relax.Update.Overflow ∧
    relax.relax true prior (some largest) (some oneWord) ≠
      Result.ok (relax.Update.Value (some zeroWord)) := by
  have over := (rustRelaxOverflow true prior (some largest) (some oneWord)).mpr
    ⟨rfl, largest, oneWord, rfl, rfl, by decide⟩
  refine ⟨over, fun h => ?_⟩
  cases Result.ok_injective (over.symm.trans h)

theorem skipOverflow (prior : Option U32) :
    relax.relax false prior (some largest) (some oneWord) = Result.ok (relax.Update.Value prior) :=
  rfl

end NyeStack.Intake.Relaxation
```
