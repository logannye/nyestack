import Weighted
/-!
Finite exponential reweighting. The score that selects answers and
the separate test of those answers see the very same normalized law.
-/
namespace NyeStack.Tilt
set_option genInjectivity false
open Weighted
variable {A : Type}

def reweight (w : A → Nat) : Rows A → Rows A
  | [] => []
  | (x,n) :: rest => (x,n*w x)::reweight w rest

theorem weighted (w f : A → Nat) (xs : Rows A) :
    integral f (reweight w xs) = integral (fun x => w x * f x) xs := by
  induction xs with
  | nil => rfl
  | cons r xs ih =>
    obtain ⟨x,n⟩ := r
    change n*w x*f x + integral f (reweight w xs) =
      n*(w x*f x) + integral (fun a => w a * f a) xs
    rw [regroup,ih]

theorem size (w : A → Nat) (xs : Rows A) :
    mass (reweight w xs) = integral w xs := by
  unfold mass
  rw [weighted]
  induction xs with
  | nil => rfl
  | cons r xs ih =>
    obtain ⟨x,n⟩ := r
    change n*(w x*1) + integral (fun a => w a*1) xs = n*w x + integral w xs
    rw [ih,Nat.mul_one]

theorem preserves (w : A → Nat) (h : ∀ x, 0 < w x) (xs : Rows A) :
    mass xs ≤ integral w xs := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons r xs ih =>
    obtain ⟨x,n⟩ := r
    exact Nat.add_le_add (Nat.mul_le_mul_left n (h x)) ih

def law (p : Law A) (w : A → Nat) (h : ∀ x, 0 < w x) : Law A :=
  ⟨reweight w p.rows,by
    rw [size]
    exact Nat.lt_of_lt_of_le p.positive (preserves w h _)⟩

theorem normalized (p : Law A) (w reward test : A → Nat) (h : ∀ x, 0 < w x) :
    0 < integral w p.rows ∧
    expectation (law p w h) reward =
      (integral (fun x => w x * reward x) p.rows,integral w p.rows) ∧
    expectation (law p w h) test =
      (integral (fun x => w x * test x) p.rows,integral w p.rows) := by
  have moment (f : A → Nat) : expectation (law p w h) f =
      (integral (fun x => w x * f x) p.rows,integral w p.rows) :=
    by
      change (integral f (reweight w p.rows),mass (reweight w p.rows)) = _
      rw [weighted,size]
  exact ⟨Nat.lt_of_lt_of_le p.positive (preserves w h _),moment _,moment _⟩

def prior : Law Nat := ⟨[(0,6),(1,3),(2,1)],by decide⟩
def good (a : Nat) := if a = 1 then 1 else 0
def proxy (a : Nat) := a
def trial (r : Nat → Nat) (k : Nat) :=
  let xs := reweight (fun a => k^r a) prior.rows
  (integral r xs,integral good xs,mass xs)

theorem reversal :
    trial proxy 1 = (5,3,10) ∧ trial proxy 2 = (14,6,16) ∧
    trial proxy 8 = (152,24,94) ∧ trial good 8 = (24,24,31) ∧
    (5:Nat)*94 < 152*10 ∧ (24:Nat)*10 < 3*94 :=
  ⟨rfl,rfl,rfl,rfl,by decide,by decide⟩

end NyeStack.Tilt
