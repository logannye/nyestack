import Slate

/-!
Iterate comparisons on one fixed roster with fixed billing and readout.
A later decision must start at the exact response history previously
reached. A new run of the same program does not give that identity.
-/
namespace NyeStack.Improvement
open Slate
set_option genInjectivity false

def ceiling : List Slot → Nat
  | [] => 0
  | s :: ss => s.budget + ceiling ss

def penalty : Option Nat → Nat
  | none => 1
  | some _ => 0

def missing : List Response → Nat
  | [] => 0
  | r :: rs => penalty (replay r).current + missing rs

/-- An unanswered question costs more than the whole available budget. -/
def rank (ss : List Slot) (rs : List Response) :=
  (ceiling ss + 1) * missing rs + (totals rs).paid

theorem account (rs : List Response) :
    (totals rs).answered + missing rs = (totals rs).questions := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    change settled r + (totals rs).answered +
      (penalty (replay r).current + missing rs) = (totals rs).questions + 1
    rw [settled]
    cases (replay r).current with
    | none =>
      change 0 + (totals rs).answered + (1 + missing rs) = _
      rw [Nat.zero_add,Nat.add_comm 1,← Nat.add_assoc,ih]
    | some _ =>
      change 1 + (totals rs).answered + (0 + missing rs) = _
      rw [Nat.zero_add,Nat.add_assoc,ih,Nat.add_comm]

theorem bounded {ss : List Slot} {rs : List Response} (ok : Exactly ss rs) :
    (totals rs).paid ≤ ceiling ss := by
  induction ok with
  | done => exact Nat.le_refl _
  | add a _ ih => exact Nat.add_le_add a.2.2.2.2.2.1 ih

theorem noLoss {xs ys : List Response} (h : Keeps xs ys) :
    (totals ys).answered ≤ (totals xs).answered := by
  induction h with
  | done => exact Nat.le_refl _
  | add a _ ih => exact Nat.add_le_add a.1 ih

theorem sameSize {ss : List Slot} {xs ys : List Response}
    (h : Exactly ss xs) (k : Exactly ss ys) :
    (totals xs).answered + missing xs = (totals ys).answered + missing ys :=
  (account xs).trans ((denominator h).1.trans (((denominator k).1.symm).trans (account ys).symm))

theorem fewer {a b x y : Nat} (e : a + x = b + y) (lt : b < a) : x < y := by
  apply Nat.lt_of_not_ge
  intro l
  have bad := Nat.lt_of_lt_of_le (Nat.add_lt_add_left lt y) (Nat.add_le_add l (Nat.le_refl a))
  rw [Nat.add_comm y,Nat.add_comm x,e] at bad
  exact Nat.lt_irrefl _ bad

theorem lower (p : Panel) (ok : Supports p) :
    rank p.roster p.proposed < rank p.roster p.reference := by
  obtain ⟨_,x,y,keep,gain⟩ := ok
  have size := sameSize x y
  unfold rank
  unfold benefit at gain
  cases e : p.measure with
  | answers =>
    rw [e] at gain
    have less := fewer size (Nat.lt_of_le_of_lt (Nat.le_add_right _ _) (of_decide_eq_true gain))
    have h := Nat.add_lt_add_left (Nat.lt_succ_of_le (bounded x))
      ((ceiling p.roster + 1) * missing p.proposed)
    rw [← Nat.mul_succ] at h
    exact Nat.lt_of_lt_of_le h (Nat.le_trans (Nat.mul_le_mul_left _ less) (Nat.le_add_right _ _))
  | cost =>
    rw [e] at gain
    have saved := Nat.lt_of_le_of_lt (Nat.le_add_right _ _) (of_decide_eq_true gain).2
    have rooms : missing p.proposed ≤ missing p.reference := by
      apply Nat.le_of_not_lt
      intro lt
      rw [Nat.add_comm (totals p.proposed).answered,
        Nat.add_comm (totals p.reference).answered] at size
      exact Nat.not_lt_of_ge (noLoss keep) (fewer size lt)
    exact Nat.lt_of_le_of_lt (Nat.add_le_add_right (Nat.mul_le_mul_left _ rooms) _)
      (Nat.add_lt_add_left saved _)

theorem compose {x y z : List Response} (h : Keeps x y) (k : Keeps y z) : Keeps x z := by
  induction h generalizing z with
  | done => cases k; exact .done
  | add a _ ih =>
    cases k with
    | add b _tail =>
      refine .add ⟨Nat.le_trans b.1 a.1,?_⟩ (ih _tail)
      rcases b.2 with v | v
      · exact .inl v
      rcases a.2 with w | w
      · exact False.elim (Bool.false_ne_true (w.symm.trans v))
      · exact .inr w

inductive Series (ss : List Slot) : Nat → List Response → List Response → Prop
  | start {xs : List Response} : Exactly ss xs → Series ss 0 xs xs
  | advance {n : Nat} {xs ys zs : List Response} {m : Measure} {extra : Nat} :
    Series ss n xs ys → Supports ⟨ss,zs,ys,m,extra⟩ → Series ss (n + 1) xs zs

theorem self {ss : List Slot} {xs : List Response} (ok : Exactly ss xs) : Keeps xs xs := by
  induction ok with
  | done => exact .done
  | @add s r ss rs _ _ ih =>
    refine .add ⟨Nat.le_refl _,?_⟩ ih
    cases e : (replay r).attempted
    · exact .inl rfl
    · exact .inr rfl

/-- Each link may choose a different objective and positive margin. -/
theorem descent (ss : List Slot) (n : Nat) (xs ys : List Response)
    (h : Series ss n xs ys) : Keeps ys xs ∧ rank ss ys + n ≤ rank ss xs := by
  induction h with
  | start ok => exact ⟨self ok,Nat.le_refl _⟩
  | @advance n xs ys zs m extra _ ok ih =>
    have better : rank ss zs + 1 ≤ rank ss ys := lower _ ok
    refine ⟨compose ok.2.2.2.1 ih.1,Nat.le_trans ?_ ih.2⟩
    rw [Nat.add_comm n 1,← Nat.add_assoc]
    exact Nat.add_le_add_right better n

theorem finite {ss : List Slot} {n : Nat} {xs ys : List Response}
    (h : Series ss n xs ys) : n ≤ rank ss xs :=
  Nat.le_trans (Nat.le_add_left _ _) (descent _ _ _ _ h).2

theorem noCycle {ss : List Slot} {n : Nat} {xs ys : List Response}
    (h : Series ss (n+1) xs ys) : rank ss ys ≠ rank ss xs := by
  intro e
  have bound := (descent _ _ _ _ h).2
  rw [e,Nat.add_succ] at bound
  exact Nat.not_lt_of_ge (Nat.le_add_right _ n) bound

end NyeStack.Improvement
