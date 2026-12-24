import Weighted

/-!
Continuous affine pieces on [−1,1]. Each sloped piece has width 1/w.
Heights are in units 1/h. The flat pieces vanish. The segment rules
are the squared mass and squared slope integrals for linear elements.
Identification of these rules with weak derivatives in a particular
analytic library is a separate obligation.
-/
namespace NyeStack.TentEnergy
set_option genInjectivity false
open Weighted

abbrev Ratio := Nat × Nat

def massPart (a b : Nat) := a*a + a*b + b*b
def slopePart (a b : Nat) := (a-b)^2 + (b-a)^2

def mass (w h : Nat) : Ratio :=
  (massPart 0 1 + massPart 1 0,3*w*(h*h))
def energy (w h : Nat) : Ratio :=
  ((slopePart 0 1+slopePart 1 0)*w,h*h)

/-- On either half of the spike z/d is the fraction of the height
    remaining. Include z=0 for the zero extension. -/
def value (h z d : Nat) : Ratio := (z,d*h)
def peak (h : Nat) := value h 1 1

def TendsToZero (f : Nat → Ratio) :=
  ∀ k, ∃ n, ∀ m, n ≤ m → 0 < (f m).2 ∧ k * (f m).1 < (f m).2

theorem bound (h z d : Nat) (_pos : 0 < h) (_grid : 0 < d) (inside : z ≤ d) :
    (value h z d).1 * (peak h).2 ≤ (peak h).1 * (value h z d).2 := by
  change z * (1*h) ≤ 1 * (d*h)
  rw [Nat.one_mul,Nat.one_mul]
  exact Nat.mul_le_mul_right _ inside

theorem uniform :
    ∀ k, ∃ n, ∀ m, n ≤ m → ∀ z d, 0 < d → z ≤ d →
      k * (value m z d).1 < (value m z d).2 := by
  intro k
  refine ⟨k+1,?_⟩
  intro m h z d p u
  change k*z < d*m
  rw [Nat.mul_comm d m]
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul_left k u) (Nat.mul_lt_mul_of_pos_right h p)

theorem exactEnergy (m : Nat) (pos : 0 < m) :
    let v := energy (m*m) m
    0 < v.2 ∧ v.1 = 2*v.2 := ⟨Nat.mul_pos pos pos,rfl⟩

theorem fails : ¬TendsToZero (fun m => energy (m*m) m) := by
  intro h
  obtain ⟨n,t⟩ := h 1
  have q : 1 * (2 * (n*n)) < n*n := (t n (Nat.le_refl _)).2
  rw [Nat.one_mul] at q
  exact Nat.not_lt_of_le (Nat.le_mul_of_pos_left _ (by decide : 0 < 2)) q

theorem critical :
    (∀ k, ∃ n, ∀ m, n ≤ m → ∀ z d, 0 < d → z ≤ d →
      k * (value m z d).1 < (value m z d).2) ∧
    (∀ m, 0 < m → let v := energy (m*m) m
      0 < v.2 ∧ v.1 = 2*v.2) ∧ ¬TendsToZero (fun m => energy (m*m) m) :=
  ⟨uniform,exactEnergy,fails⟩

theorem smaller : TendsToZero (fun m => energy (m*m) (m*m)) := by
  intro k
  refine ⟨k*2+1,?_⟩
  intro m h
  have p := Nat.lt_of_le_of_lt (Nat.zero_le _) h
  have d := Nat.mul_pos p p
  refine ⟨Nat.mul_pos d d,?_⟩
  change k*(2*(m*m)) < (m*m)*(m*m)
  rw [← regroup]
  exact Nat.mul_lt_mul_of_pos_right (Nat.lt_of_lt_of_le h (Nat.le_mul_of_pos_right _ p)) d

theorem lightMass : TendsToZero (fun m => mass (m*m) m) := by
  intro k
  refine ⟨k*2+1,?_⟩
  intro m h
  have p := Nat.lt_of_le_of_lt (Nat.zero_le _) h
  have d := Nat.mul_pos p p
  have t := Nat.lt_of_lt_of_le h (Nat.le_mul_of_pos_right _ p)
  exact ⟨Nat.mul_pos (Nat.mul_pos (by decide : 0 < 3) d) d,Nat.lt_of_lt_of_le t
    (Nat.le_mul_of_pos_left _ (Nat.mul_pos (by decide : 0 < 3) d))⟩

end NyeStack.TentEnergy
