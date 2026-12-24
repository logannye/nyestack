/-!
Finite families of linear idempotents. The proof of uniqueness needs
only the two zero laws and preservation of addition. The scalar and
generator equations give invariant images over the receiver's module.
-/
namespace NyeStack.Projectors
set_option genInjectivity false

variable {K V G : Type}

def sum (zero : V) (add : V → V → V) (v : Nat → V) : Nat → V
  | 0 => zero
  | n+1 => add (sum zero add v n) (v n)

structure Family (K V G : Type) where
  n : Nat
  zero : V
  add : V → V → V
  scalar : K → V → V
  act : G → V → V
  left : ∀ v, add zero v = v
  right : ∀ v, add v zero = v
  p : Nat → V → V
  vanishes : ∀ i, i < n → p i zero = zero
  linear : ∀ i, i < n → ∀ v w, p i (add v w) = add (p i v) (p i w)
  scales : ∀ i, i < n → ∀ a v, p i (scalar a v) = scalar a (p i v)
  idem : ∀ i, i < n → ∀ v, p i (p i v) = p i v
  separate : ∀ i j, i < n → j < n → i ≠ j → ∀ v, p i (p j v) = zero
  commute : ∀ i, i < n → ∀ g v, p i (act g v) = act g (p i v)
  whole : ∀ v, sum zero add (fun i => p i v) n = v

variable (f : Family K V G)
def member (i : Nat) (x : V) := f.p i x = x
def coherent (v : Nat → V) := ∀ i, i < f.n → member f i (v i)
def join (v : Nat → V) := sum f.zero f.add v f.n

theorem image (i : Nat) (hi : i < f.n) (x : V) :
    member f i x ↔ ∃ v, f.p i v = x := by
  constructor
  · exact fun h => ⟨x,h⟩
  · rintro ⟨v,rfl⟩
    exact f.idem i hi v

theorem stable (i : Nat) (hi : i < f.n) (x y : V)
    (a : member f i x) (b : member f i y) (r : K) (g : G) :
    member f i f.zero ∧ member f i (f.add x y) ∧
    member f i (f.scalar r x) ∧ member f i (f.act g x) := by
  unfold member at *
  rw [f.linear i hi,f.scales i hi,f.commute i hi,a,b]
  exact ⟨f.vanishes _ hi,rfl,rfl,rfl⟩

theorem apart (v : Nat → V) (legal : coherent f v) (i j : Nat) (hi : i < f.n)
    (hj : j < f.n) (h : i ≠ j) : f.p i (v j) = f.zero := by
  have e : f.p j (v j) = v j := legal j hj
  exact (congrArg (f.p i) e.symm).trans (f.separate i j hi hj h _)

theorem outside (v : Nat → V) (legal : coherent f v) (i : Nat) (hi : i < f.n)
    (k : Nat) (le : k ≤ i) : f.p i (sum f.zero f.add v k) = f.zero := by
  induction k with
  | zero => exact f.vanishes _ hi
  | succ k ih =>
    have u : k < i := le
    rw [sum,f.linear i hi,ih (Nat.le_of_lt u),
        apart f v legal i k hi (Nat.lt_trans u hi) (fun e => Nat.ne_of_lt u e.symm),f.right]

theorem project (v : Nat → V) (legal : coherent f v) (i k : Nat) (less : i < k)
    (le : k ≤ f.n) : f.p i (sum f.zero f.add v k) = v i := by
  have hi := Nat.lt_of_lt_of_le less le
  induction k with
  | zero => exact False.elim (Nat.not_lt_zero _ less)
  | succ k ih =>
    rw [sum,f.linear i hi]
    cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ less) with
    | inl e =>
      rw [outside f v legal i hi k (Nat.le_of_eq e.symm),f.left,← e]
      exact legal i hi
    | inr u =>
      rw [ih u (Nat.le_of_lt le),apart f v legal _ _ hi le (Nat.ne_of_lt u),f.right]

theorem direct (x : V) :
    coherent f (fun i => f.p i x) ∧ join f (fun i => f.p i x) = x ∧
    ∀ v, coherent f v → join f v = x → ∀ i, i < f.n → v i = f.p i x := by
  refine ⟨fun i h => f.idem i h x,f.whole x,?_⟩
  rintro v h rfl i hi
  exact (project f v h i f.n hi (Nat.le_refl _)).symm

theorem unique (x : V) (v w : Nat → V) (a : coherent f v) (b : coherent f w)
    (y : join f v = x) (z : join f w = x) (i : Nat) (hi : i < f.n) : v i = w i :=
  ((direct f x).2.2 v a y i hi).trans ((direct f x).2.2 w b z i hi).symm

abbrev Plane := Bool × Bool
def swap (v : Plane) : Plane := (v.2,v.1)
def xor (v w : Plane) : Plane := (v.1 ^^ w.1,v.2 ^^ w.2)

theorem failedSplit :
    ¬∃ v w : Plane, swap v=v ∧ swap w=w ∧ xor v w = (false,true) := by
  rintro ⟨⟨a,b⟩,⟨c,d⟩,u,v,e⟩
  have ab : b=a := congrArg Prod.fst u
  have cd : d=c := congrArg Prod.fst v
  rw [ab,cd] at e
  exact Bool.noConfusion ((congrArg Prod.fst e).symm.trans (congrArg Prod.snd e))

end NyeStack.Projectors
