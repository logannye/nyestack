import BitChannel
/-! Each transcript prefix fixes the speaker and that speaker's
test of one private input. Use dummy bits after an early stop.
A public answer is a predicate of the entire transcript alone. -/
namespace NyeStack.PublicBits
set_option genInjectivity false
open BitChannel
variable {X Y : Type}

abbrev Turn (X Y : Type) := Sum (X → Bool) (Y → Bool)
abbrev Scheme (X Y : Type) := Nat → Nat → Turn X Y

def emit (x : X) (y : Y) : Turn X Y → Bool
  | .inl f => f x
  | .inr g => g y

def trace (p : Scheme X Y) (x : X) (y : Y) : Nat → Nat
  | 0 => 0
  | d+1 => push (trace p x y d) (emit x y (p d (trace p x y d)))

theorem step (p : Scheme X Y) (x : X) (y : Y) (d : Nat) :
    trace p x y (d+1) = push (trace p x y d) (emit x y (p d (trace p x y d))) := rfl

theorem limit (p : Scheme X Y) (x : X) (y : Y) (d : Nat) :
    trace p x y d < 2^d := by
  induction d with
  | zero => exact Nat.zero_lt_succ _
  | succ _ ih => exact fits ih _

theorem rectangular (p : Scheme X Y) (d : Nat) (x u : X) (y v : Y)
    (h : trace p x y d = trace p u v d) : trace p x v d = trace p x y d := by
  induction d with
  | zero => rfl
  | succ d ih =>
    rw [step,step] at h
    obtain ⟨e,w⟩ := both h
    rw [← e] at w
    rw [step,step,ih e]
    generalize p d (trace p x y d) = s at w ⊢
    cases s with
    | inl _ => rfl
    | inr _ => exact congrArg (push _) w.symm

theorem cell (p : Scheme X Y) (d : Nat) (label : Nat → Prop)
    (goal : X → Y → Prop) (correct : ∀ x y, label (trace p x y d) ↔ goal x y)
    (x u : X) (y v : Y) (h : trace p x y d = trace p u v d) :
    (goal x y ↔ goal u v) ∧ (goal x v ↔ goal x y) := by
  have z := rectangular p d x u y v h
  have move {i j : Nat} (e : i=j) : label i ↔ label j := by rw [e]
  exact ⟨(correct x y).symm.trans ((move h).trans (correct u v)),
    (correct x v).symm.trans ((move z).trans (correct x y))⟩

def Equal (n d : Nat) (p : Scheme Nat Nat) (win : Nat → Prop) :=
  ∀ x y, x < n → y < n → (win (trace p x y d) ↔ x=y)

theorem distinct {p : Scheme Nat Nat} {n d : Nat} {win : Nat → Prop}
    (h : Equal n d p win) : Hole.Separates n (fun i => trace p i i d) := by
  intro i j l m w
  have e := rectangular p d i j i j w
  apply (h _ _ l m).mp
  rw [e]
  exact (h i i l l).mpr rfl

theorem lower {p : Scheme Nat Nat} {n d : Nat} {win : Nat → Prop} (l : 2 ≤ n)
    (h : Equal n d p win) : n+1 ≤ 2^d := by
  let f := fun i => if i < n then trace p i i d else trace p 0 1 d
  have no : ¬win (trace p 0 1 d) := fun w =>
    Nat.ne_of_lt (Nat.zero_lt_succ _) ((h _ _ (Nat.lt_trans (Nat.zero_lt_succ _) l) l).mp w)
  apply Hole.bound _ _ f
  · intro i _
    unfold f
    split <;> exact limit _ _ _ _
  · intro i j u v
    unfold f
    split
    · next a =>
      split
      · next b => exact distinct h _ _ a b
      · intro eq
        have t := (h i i a a).mpr rfl
        rw [eq] at t
        exact False.elim (no t)
    · next a =>
      split
      · next b =>
        intro eq
        have t := (h j j b b).mpr rfl
        rw [← eq] at t
        exact False.elim (no t)
      · next b =>
        exact fun _ => Nat.le_antisymm (Nat.le_trans (Nat.le_of_lt_succ u) (Nat.le_of_not_lt b))
          (Nat.le_trans (Nat.le_of_lt_succ v) (Nat.le_of_not_lt a))

def send : Scheme Nat Nat
  | 0, _ => .inl (fun x => decide (2 ≤ x))
  | 1, _ => .inl (fun x => decide (x=1 ∨ x=3))
  | _+2, k => .inr (fun y => decide (k=y))

theorem row (x y : Nat) (a : x < 4) : trace send x y 2 = x := by
  cases x with
  | zero => rfl
  | succ x =>
    cases x with
    | zero => rfl
    | succ x =>
      cases x with
      | zero => rfl
      | succ x =>
        cases x with
        | zero => rfl
        | succ x => exact False.elim (Nat.not_lt_of_le (Nat.le_add_left 4 x) a)

def lastOne (k : Nat) := ∃ i, k = push i true

theorem three : Equal 4 3 send lastOne := by
  intro x y l _
  rw [step,row x y l]
  change (∃ i, push x (decide (x=y)) = push i true) ↔ x = y
  constructor
  · rintro ⟨i,h⟩
    exact of_decide_eq_true (both h).2
  · intro e
    exact ⟨x,congrArg (push x) (decide_eq_true e)⟩

theorem four : Equal 4 3 send lastOne ∧ ¬∃ p w, Equal 4 2 p w := by
  refine ⟨three,?_⟩
  rintro ⟨p,w,h⟩
  exact (by decide : ¬5 ≤ 2^2) (lower (by decide) h)

theorem privateOnly :
    (∀ x y, x < 4 → y < 4 → (trace send x y 2 = y ↔ x=y)) ∧ ¬∃ w, Equal 4 2 send w := by
  refine ⟨fun x y a _ => by rw [row x y a],?_⟩
  rintro ⟨w,h⟩
  exact four.2 ⟨send,w,h⟩

end NyeStack.PublicBits
