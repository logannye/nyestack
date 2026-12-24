import Deadline
/-!
For a stopped kernel, a harmonic numerator with a vanishing remainder
certifies the supremum of the finite target probabilities. The theorem
uses every rational strict lower test. The remainder must vanish even
when positive probability flows to a permanent non-target class.
-/
namespace NyeStack.Ever
set_option genInjectivity false
open Weighted Deadline
variable {X : Type}

theorem rearrange (a b c : Nat) : a * (b * c) = b * (a * c) := by
  rw [← regroup,Nat.mul_comm a b,regroup]

theorem sums (p q r : X → Nat) (t : Nat) (h : ∀ x, p x = t * q x + r x)
    (xs : Rows X) : integral p xs = t * integral q xs + integral r xs := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨x,w⟩ := a
    change w*p x + integral p xs = t*(w*q x + integral q xs) + (w*r x + integral r xs)
    rw [h,ih,Nat.mul_add,Nat.mul_add,rearrange w t,Nat.add_assoc,Nat.add_assoc,
      ← Nat.add_assoc (w*r x),Nat.add_comm (w*r x),Nat.add_assoc]

theorem times (p q : X → Nat) (t : Nat) (h : ∀ x, p x = t * q x) (xs : Rows X) :
    integral p xs = t * integral q xs := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨x,w⟩ := a
    change w*p x + integral p xs = t*(w*q x + integral q xs)
    rw [h,ih,Nat.mul_add,rearrange w t]

variable (k : Kernel X X)

theorem eigen (p : X → Nat) (c : Nat)
    (h : ∀ x, integral p (k.atRow x).rows = c * p x) (n : Nat) (x : X) :
    value k p n x = c^n * p x := by
  have bridge (g : X → Nat) (e : ∀ y, g y = c * p y) (m : Nat) :
      value k g m x = c * value k p m x := by
    have scaled (f g : X → Nat) (r : ∀ y, g y = c * f y) (m : Nat) :
        value k g m x = c * value k f m x := by
      induction m generalizing f g with
      | zero => exact r x
      | succ m ih => exact ih _ _ (fun y => times g f c r (k.atRow y).rows)
    exact scaled _ _ e m
  induction n with
  | zero => exact (Nat.one_mul _).symm
  | succ n ih =>
    change value k (fun y => integral p (k.atRow y).rows) n x = _
    rw [bridge _ h,ih,Nat.pow_succ,Nat.mul_comm (c^n) c,regroup]

theorem separate (p q r : X → Nat) (t : Nat) (h : ∀ x, p x = t * q x + r x)
    (n : Nat) (x : X) :
    value k p n x = t * value k q n x + value k r n x := by
  induction n generalizing p q r with
  | zero => exact h x
  | succ n ih => exact ih _ _ _ (fun y => sums p q r t h (k.atRow y).rows)

theorem unscale {n a b : Nat} (h : n*a < n*b) : a < b :=
  Nat.lt_of_not_ge (fun e => Nat.not_lt_of_ge (Nat.mul_le_mul_left n e) h)

theorem exchange (d a t : Nat) : d * (a*t) = t * (a*d) := by
  rw [Nat.mul_comm a t,rearrange d t,Nat.mul_comm d a]

theorem below (d t v q r a b : Nat) (e : d*v = t*q+r)
    (small : b*r < d) (h : a*t < b*v) : a*d < b*q := by
  have le := Nat.mul_le_mul_left d h
  change d*(a*t+1) ≤ d*(b*v) at le
  rw [Nat.mul_succ,exchange,rearrange d b,e,Nat.mul_add,rearrange b t] at le
  exact unscale (Nat.lt_of_add_lt_add_right
    (Nat.lt_of_lt_of_le (Nat.add_lt_add_left small _) le))

theorem above (d t v q r a b : Nat) (pos : 0 < t) (e : d*v = t*q+r)
    (h : a*d < b*q) : a*t < b*v := by
  have bound := Nat.mul_lt_mul_of_pos_left h pos
  apply unscale (n := d)
  rw [exchange,rearrange d b,e,Nat.mul_add,rearrange b t]
  exact Nat.lt_of_lt_of_le bound (Nat.le_add_right _ _)

def Supremum (f : X → Nat) (x : X) (v t : Nat) :=
  ∀ a b : Nat, a*t < b*v ↔ ∃ n, a*k.denominator^n < b*value k f n x

theorem eventual (p f r : X → Nat) (t : Nat) (pos : 0 < t)
    (harmonic : ∀ x, integral p (k.atRow x).rows = k.denominator * p x)
    (splitAt : ∀ x, p x = t*f x+r x) (x : X)
    (vanishes : ∀ b, ∃ n, b*value k r n x < k.denominator^n) :
    Supremum k f x (p x) t := by
  have e (n : Nat) := (eigen k p _ harmonic n x).symm.trans (separate k p f r t splitAt n x)
  intro a b
  constructor
  · intro h
    obtain ⟨n,small⟩ := vanishes b
    exact ⟨n,below _ _ _ _ _ _ _ (e n) small h⟩
  · rintro ⟨n,h⟩
    exact above _ _ _ _ _ _ _ pos (e n) h

end NyeStack.Ever
