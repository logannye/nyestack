import Ticks
/-! A semantic circuit may share both predecessors freely. A rank
strictly decreases on every dependency. The certificate bounds all
coordinates that are essential, including those seen on other inputs. -/
namespace NyeStack.FanIn
set_option genInjectivity false
open Ticks
abbrev Input := Nat → Bool
abbrev Wire := Input → Bool
def Differs (x y : Input) (i : Nat) := ∀ j, i ≠ j → x j = y j
def Cover (f : Wire) (max : Nat) :=
  ∃ m : Nat → Nat,
    (∀ i x y, Differs x y i → f x ≠ f y → 1 ≤ m i) ∧
    ∀ n, total m n ≤ max

variable {f g h : Wire} {a b : Nat}

theorem pin (i : Nat) : Cover (fun x => x i) 1 := by
  refine ⟨fun j => bit (spike i j),?_,single i⟩
  intro j x y d e
  cases Nat.decEq i j with
  | isTrue q =>
    change 1 ≤ bit (decide (i=j))
    rw [decide_eq_true q]
    exact Nat.le_refl _
  | isFalse q => exact False.elim (e (d i (fun z => q z.symm)))

theorem fixed (b : Bool) : Cover (fun _ => b) 1 :=
  ⟨fun _ => 0,fun _ _ _ _ e => False.elim (e rfl),fun n => by
    rw [constant,Nat.mul_zero]; exact Nat.zero_le _⟩

theorem join (l : Cover f a) (r : Cover g b) (op : Bool → Bool → Bool)
    (eq : ∀ x, h x = op (f x) (g x)) : Cover h (a+b) := by
  obtain ⟨p,s,u⟩ := l
  obtain ⟨q,t,v⟩ := r
  refine ⟨fun i => p i + q i,?_,fun n => by rw [plus]; exact Nat.add_le_add (u n) (v n)⟩
  intro i x y d e
  cases Decidable.em (f x = f y) with
  | inr z => exact Nat.le_trans (s i x y d z) (Nat.le_add_right _ _)
  | inl z =>
    refine Nat.le_trans (t i x y d ?_) (Nat.le_add_left _ _)
    intro w
    apply e
    rw [eq,eq,z,w]

theorem weaken (c : Cover f a) (l : a ≤ b) : Cover f b := by
  obtain ⟨m,e,p⟩ := c
  exact ⟨m,e,fun n => Nat.le_trans (p n) l⟩

structure Diagram (V : Type) where
  rank : V → Nat
  output : V → Wire
  legal : ∀ v, (∃ b, output v = fun _ => b) ∨ (∃ i, output v = fun x => x i) ∨
    ∃ l r, rank l < rank v ∧ rank r < rank v ∧
      ∃ op : Bool → Bool → Bool, ∀ x, output v x = op (output l x) (output r x)

theorem support {V : Type} (c : Diagram V) (v : V) (d : Nat) (bound : c.rank v ≤ d) :
    Cover (c.output v) (2^d) := by
  induction d generalizing v with
  | zero =>
    rcases c.legal v with ⟨b,e⟩|⟨i,e⟩|⟨l,_,p,_⟩
    · rw [e]; exact fixed b
    · rw [e]; exact pin i
    · exact False.elim (Nat.not_lt_zero _ (Nat.lt_of_lt_of_le p bound))
  | succ d ih =>
    rcases c.legal v with ⟨b,e⟩|⟨i,e⟩|⟨l,r,p,q,op,z⟩
    · rw [e]; exact weaken (fixed b) (Nat.pow_pos (by decide))
    · rw [e]; exact weaken (pin i) (Nat.pow_pos (by decide))
    · rw [Nat.pow_succ,Nat.mul_succ,Nat.mul_one]
      exact join (ih l (Nat.le_of_lt_succ (Nat.lt_of_lt_of_le p bound)))
        (ih r (Nat.le_of_lt_succ (Nat.lt_of_lt_of_le q bound))) op z

def parity (x : Input) : Nat → Bool
  | 0 => false
  | n+1 => xor (parity x n) (x n)

theorem allOff (n : Nat) : parity (fun _ => false) n = false := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change xor (parity _ n) false = false
    rw [ih]
    rfl

theorem before (i n : Nat) (h : n ≤ i) : parity (spike i) n = false := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change xor (parity (spike i) n) (decide (i=n)) = false
    rw [ih (Nat.le_of_lt h),decide_eq_false (fun e => Nat.ne_of_lt h e.symm)]
    rfl

theorem essential (n i : Nat) (l : i < n) : parity (spike i) n = true := by
  induction n with
  | zero => exact False.elim (Nat.not_lt_zero _ l)
  | succ n ih =>
    change xor (parity (spike i) n) (decide (i=n)) = true
    cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ l) with
    | inl q =>
      rw [before i n (Nat.le_of_eq q.symm),decide_eq_true q]
      rfl
    | inr q =>
      rw [ih q,decide_eq_false (Nat.ne_of_lt q)]
      rfl

theorem needs (n : Nat) (w : Cover f a) (eq : ∀ x, f x = parity x n) : n ≤ a := by
  obtain ⟨m,e,t⟩ := w
  have each : ∀ i, i < n → 1 ≤ m i := by
    intro i l
    apply e i (spike i) (fun _ => false)
    · exact fun _ d => decide_eq_false d
    · rw [eq,eq,allOff,essential n i l]
      decide
  rw [← Nat.mul_one n]
  exact Nat.le_trans (lower m n 1 each) (t n)

theorem depth {V : Type} (c : Diagram V) (v : V) (d n : Nat) (p : c.rank v ≤ d)
    (eq : ∀ x, c.output v x = parity x n) : n ≤ 2^d :=
  needs n (support c v d p) eq

theorem unrestricted : ¬Cover (fun x => parity x 5) (2^1) :=
  fun w => (by decide : ¬5 ≤ 2^1) (needs 5 w (fun _ => rfl))

end NyeStack.FanIn
