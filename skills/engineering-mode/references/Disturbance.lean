import Residual

/-!
One tick is 1/8 of a state or command unit. The controller negates
the current noisy reading. The remaining gain has numerator 0..3
on denominator four. One disturbance and one sensor error are shared
throughout the step. Equations are exact on the common grid.
-/
namespace NyeStack.Disturbance
set_option genInjectivity false
open Residual

abbrev Signal := Nat × Nat
def band (r : Nat) (x : Signal) := Near r x.1 x.2
def plus (x y : Signal) : Signal := (x.1+y.1,x.2+y.2)
def neg (x : Signal) : Signal := (x.2,x.1)
def times (a : Nat) (x : Signal) : Signal := (a*x.1,a*x.2)

theorem addSide {a b c d r s : Nat} (h : a ≤ b+r) (k : c ≤ d+s) :
    a+c ≤ b+d+(r+s) := by
  have t := Nat.add_le_add h k
  rw [Nat.add_assoc,← Nat.add_assoc r,Nat.add_comm r d,Nat.add_assoc d,← Nat.add_assoc] at t
  exact t

theorem combine {x y : Signal} {r s : Nat} (a : band r x) (b : band s y) :
    band (r+s) (plus x y) :=
  ⟨addSide a.1 b.1,addSide a.2 b.2⟩

theorem scaleSide {a b r : Nat} (h : a ≤ b+r) (k : Nat) : k*a ≤ k*b+k*r := by
  rw [← Nat.mul_add]
  exact Nat.mul_le_mul_left k h

theorem gain {x : Signal} {r a b : Nat} (h : band r x) (le : a ≤ b) :
    band (b*r) (times a x) := by
  have w := Nat.mul_le_mul_right r le
  exact ⟨Nat.le_trans (scaleSide h.1 a) (Nat.add_le_add_left w _),
    Nat.le_trans (scaleSide h.2 a) (Nat.add_le_add_left w _)⟩

theorem divide {x : Signal} {r n : Nat} (h : band (n*r) (times n x)) (pos : 0 < n) :
    band r x := by
  have p : n*x.1 ≤ n*x.2+n*r := h.1
  have q : n*x.2 ≤ n*x.1+n*r := h.2
  rw [← Nat.mul_add] at p q
  exact ⟨Nat.le_of_mul_le_mul_left p pos,Nat.le_of_mul_le_mul_left q pos⟩

structure Input where
  numerator : Nat
  noise : Signal
  shock : Signal

def permits (w : Input) := w.numerator ≤ 3 ∧ band 1 w.noise ∧ band 2 w.shock
def command (x : Signal) (w : Input) := neg (plus x w.noise)
def rhs (x : Signal) (w : Input) :=
  plus (times w.numerator x) (times 4 (plus w.shock (neg w.noise)))

/-- Equality of signed signals permits different nonnegative presentations. -/
def Equal (x y : Signal) := x.1+y.2=x.2+y.1
def transition (x : Signal) (w : Input) (y : Signal) := Equal (times 4 y) (rhs x w)

theorem transport {x y : Signal} {r : Nat} (h : band r y) (e : Equal x y) : band r x := by
  unfold Equal at e
  have left := Nat.add_le_add_left h.1 x.2
  have right := Nat.add_le_add_left h.2 x.1
  rw [← e,← Nat.add_assoc,Nat.add_comm x.1,Nat.add_comm x.2,Nat.add_assoc] at left
  rw [e,← Nat.add_assoc,Nat.add_comm x.2,Nat.add_comm x.1,Nat.add_assoc] at right
  exact ⟨cancel _ left,cancel _ right⟩

theorem reversed {x : Signal} {r : Nat} (h : band r x) : band r (neg x) := ⟨h.2,h.1⟩

theorem hard {x y : Signal} {w : Input} (a : band 16 x) (p : permits w)
    (step : transition x w y) :
    band 17 (command x w) ∧ band 15 y := by
  refine ⟨reversed (combine a p.2.1),divide (n := 4) ?_ (by decide)⟩
  have v := combine (gain a p.1) (gain (combine p.2.2 (reversed p.2.1)) (Nat.le_refl 4))
  exact transport v step

theorem contain {x : Signal} (a : band 15 x) : band 16 x :=
  ⟨Nat.le.step a.1,Nat.le.step a.2⟩

inductive History : Signal → List Input → Signal → Prop where
  | nil (x) : History x [] x
  | step {x y z w ws} :
      permits w → transition x w y → History y ws z → History x (w::ws) z

theorem invariant {x y : Signal} {ws : List Input} (h : History x ws y)
    (start : band 16 x) : band 16 y := by
  induction h with
  | nil => exact start
  | step p t _ ih => exact ih (contain (hard start p t).2)

def corner : Input := ⟨3,(0,1),(2,0)⟩

theorem sharp : transition (16,0) corner (15,0) ∧ band 15 (15,0) ∧ ¬band 14 (15,0) := by
  have ok : permits corner := ⟨Nat.le_refl _,⟨Nat.zero_le _,Nat.le_refl _⟩,Nat.le_refl _,Nat.zero_le _⟩
  have step : transition (16,0) corner (15,0) := rfl
  have start : band 16 (16,0) := ⟨Nat.le_refl _,Nat.zero_le _⟩
  exact ⟨step,(hard start ok step).2,fun h => Nat.not_succ_le_self 14 h.1⟩

theorem shared (u : Signal) : band 0 (plus u (neg u)) :=
  ⟨Nat.le_of_eq (Nat.add_comm u.1 u.2),Nat.le_of_eq (Nat.add_comm u.2 u.1)⟩

theorem impossibleCorner : ¬band 0 (plus (1,0) (neg (0,1))) ∧
    ¬∃ u, (plus u (neg u)) = plus (1,0) (neg (0,1)) := by
  have bad : ¬band 0 (plus (1,0) (neg (0,1))) :=
    fun h => (show ¬2 ≤ 0 by decide) h.1
  exact ⟨bad,fun ⟨u,e⟩ => bad (e ▸ shared u)⟩

end NyeStack.Disturbance
