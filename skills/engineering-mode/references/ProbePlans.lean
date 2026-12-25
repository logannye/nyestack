import ProbeBounds
/-!
The two optimal costs differ. Use three equally weighted seeds.
For a hard limit, put the two half-scans on different seeds. For
mean cost, spend a full scan on just one seed. All error guarantees
are for each fixed input under the zero-or-singleton promise.
-/
namespace NyeStack.ProbePlans
set_option genInjectivity false
open Ticks ProbeTree ProbeBounds

def halves (q : Nat) : Policy
  | 0 => .leaf true
  | 1 => scan 0 q
  | _+2 => scan q q

def full (n : Nat) : Policy
  | 0 => .leaf true
  | 1 => .leaf false
  | _+2 => scan 0 n

theorem upper (n q : Nat) (h : n ≤ q+q) : Accurate (halves q) 3 n ∧ Hard (halves q) 3 q := by
  refine ⟨⟨by decide,?_,?_⟩,?_⟩
  · change 2*3 ≤ 3*(0+bit (!(out off (scan 0 q)))+bit (!(out off (scan q q))))
    rw [(scanOff _ _).1,(scanOff _ _).1]
    decide
  · intro i l
    change 3*(0+bit (!(out (spike i) (scan 0 q)))+bit (!(out (spike i) (scan q q)))) ≤ 3
    cases Nat.lt_or_ge i q with
    | inl a =>
      rw [hit 0 q i (Nat.zero_le _) (by rw [Nat.zero_add]; exact a)]
      cases out (spike i) (scan q q) <;> decide
    | inr a =>
      rw [hit q q i a (Nat.lt_of_lt_of_le l h)]
      cases out (spike i) (scan 0 q) <;> decide
  · intro r _ x
    cases r with
    | zero => exact Nat.zero_le _
    | succ r =>
      cases r with
      | zero => exact price x 0 q
      | succ _ => exact price x q q

theorem attainable (n q : Nat) :
    (∃ p s, Accurate p s n ∧ Hard p s q) ↔ n ≤ q+q := by
  constructor
  · rintro ⟨_,_,h,v⟩
    exact half h v
  · exact fun h => ⟨_,_,upper n q h⟩

theorem average (n : Nat) : Accurate (full n) 3 n ∧
    (∀ x, total (fun r => cost x (full n r)) 3 ≤ n) ∧ charges (full n) 3 = n := by
  refine ⟨⟨by decide,?_,?_⟩,?_,?_⟩
  · change 2*3 ≤ 3*(1+bit (!(out off (scan 0 n))))
    rw [(scanOff _ _).1]
    decide
  · intro i h
    change 3*(1+bit (!(out (spike i) (scan 0 n)))) ≤ 3
    rw [(tight n).2.2.1 i h]
    decide
  · intro x
    change 0+cost x (scan 0 n) ≤ n
    rw [Nat.zero_add]
    exact price x 0 n
  · change 0+cost off (scan 0 n) = n
    rw [Nat.zero_add,(scanOff _ _).2]

theorem sharp {p : Policy} {s n : Nat} (h : Accurate p s n) :
    charges (full n) 3 * s ≤ 3 * charges p s := by
  rw [(average n).2.2]
  exact expected h

theorem gap :
    Accurate (full 6) 3 6 ∧ (∀ x, total (fun r => cost x (full 6 r)) 3 ≤ 3*2) ∧
    ¬(∃ p s, Accurate p s 6 ∧ Hard p s 2) ∧ (∃ p s, Accurate p s 6 ∧ Hard p s 3) :=
  ⟨(average 6).1,(average 6).2.1,
    fun h => (by decide : ¬6 ≤ 2+2) ((attainable 6 2).mp h),(attainable 6 3).mpr (by decide)⟩

end NyeStack.ProbePlans
