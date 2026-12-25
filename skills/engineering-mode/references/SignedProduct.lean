import LiftSquare
/-!
The pair (a,b) represents the signed difference a−b. At a rational
input of magnitude x/q the two parts of a quadratic factor represent
its numerator after multiplication by q². This also gives a modular
test at q = 1 without assuming a field.
-/
namespace NyeStack.SignedProduct
set_option genInjectivity false
open Weighted Residue CommonFactor PrimeParts
abbrev Pair := Nat × Nat
def prod (u v : Pair) : Pair := (u.1*v.1+u.2*v.2,u.1*v.2+u.2*v.1)
def Zero (u : Pair) := u.1 = u.2
def Vanish (m : Nat) (u : Pair) := Same m u.1 u.2
def Match (m : Nat) (u v : Pair) := Same m u.1 v.1 ∧ Same m u.2 v.2
def quad (x q a : Nat) : Pair := (x*x,a*(q*q))
def polynomial (x q : Nat) :=
  prod (prod (quad x q 13) (quad x q 17)) (quad x q 221)
variable {x y a b c d q m : Nat} {u v w z : Pair}

theorem first (h : Vanish m u) : Vanish m (prod u v) := by
  change Same m (u.1*v.1+u.2*v.2) (u.1*v.2+u.2*v.1)
  rw [Nat.add_comm (u.1*v.2)]
  exact add (scale v.1 h) (scale v.2 (flip h))

theorem second (h : Vanish m v) : Vanish m (prod u v) :=
  add (byLeft u.1 h) (byLeft u.2 (flip h))

theorem product (l : Match m u v) (r : Match m w z) : Match m (prod u w) (prod v z) :=
  ⟨add (mul l.1 r.1) (mul l.2 r.2),add (mul l.1 r.2) (mul l.2 r.1)⟩

theorem transport (h : Same m x y) (q : Nat) (v : Vanish m (polynomial y q)) :
    Vanish m (polynomial x q) := by
  have z : ∀ a, Match m (quad x q a) (quad y q a) :=
    fun _ => ⟨mul h h,refl _ _⟩
  have p := product (product (z 13) (z 17)) (z 221)
  exact chain p.1 (chain v (flip p.2))

theorem cancelDifference (high : b < a) (h : a*c+b*d = a*d+b*c) : c=d := by
  let k := Transit.rest a b
  have e : b+k=a := (Nat.add_comm _ _).trans (Transit.remainder a b (Nat.le_of_lt high))
  have p : 0 < k := by
    apply Nat.lt_of_not_ge
    intro z
    rw [Nat.eq_zero_of_le_zero z,Nat.add_zero] at e
    exact Nat.ne_of_lt high e
  rw [← e,distribute,distribute,Nat.add_assoc,Nat.add_comm (k*c),← Nat.add_assoc,
    Nat.add_assoc (b*d),Nat.add_comm (k*d),← Nat.add_assoc (b*d),Nat.add_comm (b*d)] at h
  exact Lifts.timesCancel k p (cancel _ _ _ h)

theorem zeroProduct (h : Zero (prod u v)) : Zero u ∨ Zero v := by
  change u.1*v.1+u.2*v.2 = u.1*v.2+u.2*v.1 at h
  cases Nat.lt_or_ge u.2 u.1 with
  | inl l => exact .inr (cancelDifference l h)
  | inr r =>
    cases Nat.eq_or_lt_of_le r with
    | inl q => exact .inl q
    | inr q =>
      rw [Nat.add_comm,Nat.add_comm (u.1*v.2)] at h
      exact .inr (cancelDifference q h.symm)

theorem denominator (c : Coprime x q) (p : 0 < q) (h : Zero (quad x q a)) : q = 1 := by
  have u := inverse p c
  obtain ⟨t,r⟩ := unitProduct u u
  have d : Divides q (x*x) := by
    change x*x = a*(q*q) at h
    exact ⟨q*a,h.trans (by rw [Nat.mul_comm a,regroup])⟩
  have w := scale t (dvdZero d)
  rw [Nat.zero_mul] at w
  exact Lifts.only (zeroDvd (chain (flip r) w))

theorem square (p : 0 < q) (h : Zero (quad x q a)) : ∃ k, k*k=a := by
  obtain ⟨g,gp,v⟩ := greatest x q (Nat.lt_of_lt_of_le p (Nat.le_add_left _ _))
  obtain ⟨i,e⟩ := v.1
  obtain ⟨j,f⟩ := v.2.1
  rw [e,f] at v h
  have c := Lifts.reduced gp v
  have u : 0 < j := by
    apply Nat.lt_of_not_ge
    intro z
    rw [f,Nat.eq_zero_of_le_zero z,Nat.mul_zero] at p
    exact Nat.lt_irrefl _ p
  change g*i*(g*i) = a*(g*j*(g*j)) at h
  rw [times,times g j,Nat.mul_comm a,regroup (g*g),Nat.mul_comm (j*j)] at h
  have z := Lifts.timesCancel _ (Nat.mul_pos gp gp) h
  have unit := denominator c u (a:=a) z
  rw [unit,Nat.mul_one] at z
  exact ⟨i,z⟩

theorem between (n : Nat) (l : n*n < a) (r : a < (n+1)*(n+1)) : ¬∃ k, k*k=a := by
  rintro ⟨k,q⟩
  cases Nat.lt_or_ge n k with
  | inl v => exact Nat.not_le_of_lt r (q ▸ Nat.mul_le_mul v v)
  | inr v => exact Nat.not_le_of_lt l (q ▸ Nat.mul_le_mul v v)

theorem global (x q : Nat) (p : 0 < q) : ¬Zero (polynomial x q) := by
  intro h
  rcases zeroProduct h with l|r
  · rcases zeroProduct l with s|t
    · exact between (a:=13) 3 (by decide) (by decide) (square p s)
    · exact between (a:=17) 4 (by decide) (by decide) (square p t)
  · exact between (a:=221) 14 (by decide) (by decide) (square p r)

end NyeStack.SignedProduct
