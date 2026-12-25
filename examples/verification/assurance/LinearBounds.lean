import FiniteSums
import Capability

/-! Certificates against the original array. A continuous optimum needs an
    attained primal value and a matching upper bound. No strong duality premise. -/
namespace NyeStack.Linear
open Std Lean.Grind Finite
universe u
abbrev Vec (R : Type u) (n : Nat) := Fin n → R
abbrev Matrix (R : Type u) (m n : Nat) := Fin m → Vec R n

variable {R : Type u} {m n : Nat} [CommRing R]

def total (x : Vec R n) := sum (List.finRange n) x
def dot (x y : Vec R n) := total (fun i => x i * y i)
def column (A : Matrix R m n) (i : Fin n) : Vec R m := fun j => A j i
def product (A : Matrix R m n) (x : Vec R n) : Vec R m := fun j => dot (A j) x
def dualRow (A : Matrix R m n) (y : Vec R m) : Vec R n := fun i => dot y (column A i)

theorem dot_assoc (A : Matrix R m n) (x : Vec R n) (y : Vec R m) :
    dot (dualRow A y) x = dot y (product A x) := by
  let f := fun i j => y j * (A j i * x i)
  have left : dot (dualRow A y) x =
      sum (List.finRange n) (fun i => sum (List.finRange m) (f i)) := by
    apply congrSum
    intro i _
    change sum _ (fun j => y j * A j i) * x i = _
    rw [CommSemiring.mul_comm,← mul]
    apply congrSum
    intro j _
    unfold f
    grind
  rw [left,swap]
  apply congrSum
  intro j _
  exact mul _ (y j) (fun i => A j i * x i)

def basis (R : Type u) [CommRing R] (i : Fin n) : Vec R n :=
  fun j => if j = i then 1 else 0

theorem unitTotal (i : Fin n) : total (basis R i) = 1 := by
  unfold total basis
  rw [only _ i (fun _ => 1) (distinct n)]
  simp [List.mem_finRange]

theorem dotUnit (x : Vec R n) (i : Fin n) : dot x (basis R i) = x i := by
  calc
    _ = sum (List.finRange n) (fun j => if j = i then x j else 0) := by
      apply congrSum
      intro j _
      unfold basis
      split <;> grind
    _ = x i := by rw [only _ i x (distinct n)]; simp [List.mem_finRange]

def affine (A : Matrix R m n) (b : Vec R m) (x : Vec R n) : Vec R m :=
  fun i => b i + dot (A i) x

theorem expand (A : Matrix R m n) (b : Vec R m) (x : Vec R n) :
    total (affine A b x) = total b + dot (dualRow A (fun _ => 1)) x := by
  rw [dot_assoc]
  unfold total affine
  rw [add]
  congr 1
  apply congrSum
  intro i _
  change dot (A i) x = 1 * dot (A i) x
  grind

theorem affine_sum (A : Matrix R m n) (b : Vec R m)
    (origin : total (affine A b (fun _ => 0)) = 0)
    (directions : ∀ i, total (affine A b (basis R i)) = 1) (x : Vec R n) :
    total (affine A b x) = total x := by
  have null : ∀ v : Vec R n, dot v (fun _ => 0) = 0 := by
    intro v
    exact (congrSum (xs := List.finRange n) (f := fun i => v i * 0)
      (g := fun _ => 0) (by intros; grind)).trans (empty _)
  rw [expand,null] at origin
  have offset : total b = 0 := by grind
  rw [expand,offset,AddCommMonoid.zero_add]
  apply congrSum
  intro i _
  have dir := directions i
  rw [expand,offset,dotUnit,AddCommMonoid.zero_add] at dir
  change dualRow A (fun _ => 1) i * x i = x i
  rw [dir,Semiring.one_mul]

section Order
variable [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R] [OrderedRing R]

def feasible (A : Matrix R m n) (b : Vec R m) (x : Vec R n) :=
  ∀ j, dot (A j) x ≤ b j

def primal (A : Matrix R m n) (b : Vec R m) (x : Vec R n) :=
  (∀ i, 0 ≤ x i) ∧ feasible A b x

def dual (A : Matrix R m n) (c : Vec R n) (y : Vec R m) :=
  (∀ j, 0 ≤ y j) ∧ ∀ i, c i ≤ dualRow A y i

theorem priced {A : Matrix R m n} {x : Vec R n} {b y : Vec R m}
    (feas : feasible A b x) (prices : ∀ j, 0 ≤ y j) :
    dot (dualRow A y) x ≤ dot y b := by
  rw [dot_assoc]
  exact mono (fun j _ => OrderedRing.mul_le_mul_of_nonneg_left (feas j) (prices j))

theorem weakDuality {A : Matrix R m n} {x c : Vec R n} {b y : Vec R m}
    (p : primal A b x) (d : dual A c y) : dot c x ≤ dot y b :=
  le_trans (mono (fun i _ => OrderedRing.mul_le_mul_of_nonneg_right (d.2 i) (p.1 i)))
    (priced p.2 d.1)

def optimum (A : Matrix R m n) (b : Vec R m) (c : Vec R n) : Spec where
  Input := R
  pre _ := True
  Out _ := Vec R n
  post t x := primal A b x ∧ dot c x = t ∧ ∀ z, primal A b z → dot c z ≤ t

def verify [DecidableLE R] [DecidableEq R] (A : Matrix R m n) (b : Vec R m) (c : Vec R n)
    (t : R) (x : Vec R n) (y : Vec R m) :=
  decide ((∀ i, 0 ≤ x i) ∧ (∀ j, dot (A j) x ≤ b j) ∧
    (∀ j, 0 ≤ y j) ∧ (∀ i, c i ≤ dualRow A y i) ∧ dot c x = t ∧ dot y b = t)

def checker [DecidableLE R] [DecidableEq R] (A : Matrix R m n) (b : Vec R m) (c : Vec R n) :
    (optimum A b c).Checker where
  Witness _ _ := Vec R m
  test t x y := verify (R := R) A b c t x y
  sound t x y _ h := by
    simp only [verify,decide_eq_true_eq] at h
    obtain ⟨a,d,p,q,e,f⟩ := h
    refine ⟨⟨a,d⟩,e,fun z hz => ?_⟩
    rw [← f]
    exact weakDuality hz ⟨p,q⟩

/-- Signed states are allowed. The equality constraints on the dual rows
    pay for removing the coordinatewise nonnegativity assumption. -/
structure Extremes (R : Type u) (m n : Nat) where
  lo : Vec R n
  hi : Vec R n
  lowerPrice : Vec R m
  upperPrice : Vec R m

def supports [DecidableEq R] [DecidableLE R] (A : Matrix R m n) (b : Vec R m)
    (c : Vec R n) (p : Extremes R m n) : Bool :=
  decide ((∀ j, dot (A j) p.lo ≤ b j) ∧ (∀ j, dot (A j) p.hi ≤ b j) ∧
    (∀ j, 0 ≤ p.lowerPrice j) ∧ (∀ j, 0 ≤ p.upperPrice j) ∧
    (∀ i, dualRow A p.lowerPrice i = -c i) ∧ (∀ i, dualRow A p.upperPrice i = c i) ∧
    dot p.lowerPrice b = -dot c p.lo ∧ dot p.upperPrice b = dot c p.hi)

theorem sharp [DecidableEq R] [DecidableLE R] {A : Matrix R m n} {b : Vec R m} {c : Vec R n}
    (p : Extremes R m n) (ok : supports A b c p = true) :
    feasible A b p.lo ∧ feasible A b p.hi ∧
    ∀ x, feasible A b x → dot c p.lo ≤ dot c x ∧ dot c x ≤ dot c p.hi := by
  simp only [supports,decide_eq_true_eq] at ok
  obtain ⟨left,right,ln,un,lr,ur,low,high⟩ := ok
  refine ⟨left,right,?_⟩
  intro x hx
  have lower := priced hx ln
  have upper := priced hx un
  rw [funext ur,high] at upper
  rw [funext lr,low] at lower
  have neg : dot (fun i => -c i) x = - dot c x := by
    calc
      _ = sum (List.finRange n) (fun i => (-1) * (c i * x i)) :=
        congrSum (by intros; grind)
      _ = _ := by rw [mul]; unfold dot total; grind
  rw [neg] at lower
  exact ⟨by grind,upper⟩
end Order
end NyeStack.Linear

namespace NyeStack.Linear.Examples

section
-- Construct closed rational literals with denominator one and a checked reduction proof.
local instance literal0 : OfNat Rat 0 := ⟨{num := 0}⟩
local instance literal1 : OfNat Rat 1 := ⟨{num := 1}⟩

def cycleMatrix : Matrix Rat 3 3 := fun i j =>
  if (i.val+2)%3 = j.val then 0 else 1
def ones : Vec Rat 3 := fun _ => 1
def half : Vec Rat 3 := fun _ => 1/2

def two (x y : Rat) : Vec Rat 2 := fun i => if i.val = 0 then x else y

def strip : Matrix Rat 4 2 := fun j =>
  match j.val with
  | 0 => two (-1) 0
  | 1 => two 0 (-1)
  | 2 => two 1 1
  | _ => two (-1) (-1)

def limits : Vec Rat 4 := fun j => if j.val < 2 then 0 else if j.val = 2 then 1 else -1

/-- x+y=1, x≥0, y≥0. Endpoints differ in x, and agree on the sum. -/
def endpoints : Extremes Rat 4 2 where
  lo := two 0 1
  hi := two 1 0
  lowerPrice := fun j => if j.val = 0 then 1 else 0
  upperPrice := fun j => if j.val = 1 ∨ j.val = 2 then 1 else 0

def drift : Matrix Rat 2 2 := fun i _ => if i.val = 0 then 1 else -1
end

theorem certified :
    ((checker cycleMatrix ones ones).submit ⟨(3/2 : Rat),trivial⟩ half half).isSome = true :=
  (Spec.Checker.exact _ _ _ _).mpr (by decide +kernel)

theorem differentDomain : ¬ (∀ i, half i = 0 ∨ half i = 1) ∧
    verify cycleMatrix ones ones (3/2) half (fun _ => 1/4) = false := by decide +kernel

theorem supportCheck : supports strip limits (two 1 0) endpoints = true ∧
    supports strip limits (two 1 1) endpoints = false := by decide +kernel

theorem inverse :
    dot (two 1 0) endpoints.lo = 0 ∧ dot (two 1 0) endpoints.hi = 1 ∧
    total endpoints.lo = total endpoints.hi ∧
    ∀ x, feasible strip limits x → 0 ≤ dot (two 1 0) x ∧ dot (two 1 0) x ≤ 1 := by
  have a : dot (two 1 0) endpoints.lo = 0 := by decide +kernel
  have b : dot (two 1 0) endpoints.hi = 1 := by decide +kernel
  refine ⟨a,b,by decide +kernel,?_⟩
  simpa only [a,b] using (sharp endpoints supportCheck.1).2.2

theorem basisAlone :
    (∀ i, total (affine drift (two 0 1) (basis Rat i)) = 1) ∧
    total (affine drift (two 0 1) (two 0 0)) ≠ 0 := by decide +kernel
end NyeStack.Linear.Examples
