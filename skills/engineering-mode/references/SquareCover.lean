import Hole
import PrimeParts
import Transit
/-!
Over an odd prime the squares and one nonsquare multiple of the
nonzero squares cover every residue. The proof explicitly counts
representatives. It uses neither a primitive root nor a choice axiom.
-/
namespace NyeStack.SquareCover
set_option genInjectivity false
open Weighted Residue CommonFactor PrimeParts
variable {p x y k a b : Nat}

def Root (p a : Nat) := ∃ x, Same p (x*x) a

theorem decideRoot (h : 0 < p) (a : Nat) : Root p a ∨ ¬Root p a := by
  have d : ∀ i : Nat, Same p (i*i) a ∨ ¬Same p (i*i) a := by
    intro i
    cases Decidable.em (residue p (i*i) = residue p a) with
    | inl q => exact .inl ((exactly h).mpr q)
    | inr q => exact .inr (fun z => q ((exactly h).mp z))
  rcases Hole.witness p _ d with ⟨i,_,z⟩|no
  · exact .inl ⟨i,z⟩
  right
  rintro ⟨x,q⟩
  have z := flip (reduce h x)
  exact no _ (division h x).1 (chain (mul z z) q)

theorem smallUnit (hp : Prime p) (l : 0 < x) (r : x < p) : UnitAt x p :=
  invert hp (fun v => Nat.not_le_of_lt r (Lifts.positive v l).2)

theorem odd (hp : Prime p) (g : 2 < p) : ∃ k, p = k+k+1 := by
  obtain ⟨l,i,t⟩ := division (by decide : 0 < 2) p
  cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ l) with
  | inl q =>
    refine ⟨i,?_⟩
    rw [t,q,Nat.add_comm 1]
    rw [show 2*i = i+i from by rw [Nat.mul_comm, Nat.mul_succ,Nat.mul_one]]
  | inr q =>
    rw [Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ q),Nat.zero_add] at t
    exact False.elim (hp.2 2 (by decide) g ⟨i,t⟩)

theorem top (e : p = k+k+1) : k < p := by
  rw [e]
  exact Nat.lt_succ_of_le (Nat.le_add_right _ _)

theorem sameSquare (hp : Prime p) (e : p = k+k+1) (l : x ≤ k) (r : y ≤ k)
    (h : Same p (x*x) (y*y)) : x = y := by
  cases Nat.eq_zero_or_pos (x+y) with
  | inl z =>
    have w : x+y ≤ 0 := Nat.le_of_eq z
    exact (Nat.eq_zero_of_le_zero (Nat.le_trans (Nat.le_add_right _ _) w)).trans
      (Nat.eq_zero_of_le_zero (Nat.le_trans (Nat.le_add_left _ _) w)).symm
  | inr z =>
    have m : x+y < p := by rw [e]; exact Nat.lt_succ_of_le (Nat.add_le_add l r)
    apply unique (Nat.lt_of_le_of_lt l (top e)) (Nat.lt_of_le_of_lt r (top e))
    apply remove (smallUnit hp z m)
    rw [distribute,distribute,Nat.mul_comm y x,Nat.add_comm (x*y)]
    exact add h (refl _ _)

theorem collision (u : UnitAt y p) (eq : Same p (x*x) (a*(y*y))) : Root p a := by
  obtain ⟨t,q⟩ := u
  refine ⟨x*t,?_⟩
  rw [times]
  have z := scale (t*t) eq
  rw [regroup a,times y y] at z
  have v := byLeft a (mul q q)
  rw [Nat.mul_one] at v
  exact chain z v

def code (a k i : Nat) :=
  if i ≤ k then i*i else a*(Transit.rest i k * Transit.rest i k)

def Tag (p a k i v : Nat) :=
  (i ≤ k ∧ Same p v (i*i)) ∨
  ∃ j, 0 < j ∧ j ≤ k ∧ i = k+j ∧ Same p v (a*(j*j))

theorem tag (hp : Prime p) (e : p = k+k+1) (a i : Nat) (h : i < p) :
    Tag p a k i (residue p (code a k i)) := by
  suffices ∀ v, Same p v (code a k i) → Tag p a k i v from this _ (flip (reduce (pos hp) _))
  intro v t
  unfold code at t
  split at t
  · next l => exact .inl ⟨l,t⟩
  · next l =>
    have high := Nat.lt_of_not_ge l
    have q := Transit.remainder i k (Nat.le_of_lt high)
    rw [Nat.add_comm] at q
    have ok : 0 < Transit.rest i k := by
      apply Nat.lt_of_not_ge
      intro z
      rw [Nat.eq_zero_of_le_zero z,Nat.add_zero] at q
      exact Nat.ne_of_lt high q
    right
    refine ⟨_,ok,?_,q.symm,t⟩
    rw [e,← q] at h
    exact Nat.le_of_not_lt (fun lt => Nat.not_lt_of_le (Nat.le_of_lt_succ h)
      (Nat.add_lt_add_left lt k))

theorem separate (hp : Prime p) (e : p = k+k+1) (u : UnitAt a p) (no : ¬Root p a)
    {i j v : Nat} (l : Tag p a k i v) (r : Tag p a k j v) : i = j := by
  rcases l with ⟨s,w⟩|⟨x,xp,xk,rfl,w⟩ <;> rcases r with ⟨t,z⟩|⟨y,yp,yk,rfl,z⟩
  · exact sameSquare hp e s t (chain (flip w) z)
  · exact False.elim (no (collision (smallUnit hp yp (Nat.lt_of_le_of_lt yk (top e)))
      (chain (flip w) z)))
  · exact False.elim (no (collision (smallUnit hp xp (Nat.lt_of_le_of_lt xk (top e)))
      (chain (flip z) w)))
  · exact congrArg (fun n => k+n) (sameSquare hp e xk yk (remove u (chain (flip w) z)))

theorem cover (hp : Prime p) (g : 2 < p) (u : UnitAt a p) (b : Nat) :
    Root p a ∨ Root p b ∨ Root p (a*b) := by
  rcases decideRoot (pos hp) a with yes|no
  · exact .inl yes
  obtain ⟨k,e⟩ := odd hp g
  let f := fun i => residue p (code a k i)
  have inj : Hole.Separates p f := by
    intro i j l r eq
    have t : Tag p a k i (f i) := tag hp e a i l
    rw [eq] at t
    exact separate hp e u no t (tag hp e a j r)
  obtain ⟨i,lt,h⟩ := Hole.onto p f (fun _ _ => (division (pos hp) _).1)
    inj _ (division (pos hp) b).1
  have z : Tag p a k i (f i) := tag hp e a i lt
  rw [h] at z
  rcases z with ⟨_,q⟩|⟨j,_,_,_,q⟩
  · exact .inr (.inl ⟨i,flip (chain (reduce (pos hp) b) q)⟩)
  · right; right
    refine ⟨a*j,?_⟩
    rw [times,regroup]
    exact byLeft a (flip (chain (reduce (pos hp) b) q))

end NyeStack.SquareCover
