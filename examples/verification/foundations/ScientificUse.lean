import Residual
import Weighted
import Valuation
import Tangent

/-! Compose a numerical error guarantee with exact finite weights, and
    transport a disjoint family through the tangent coordinate example. -/
namespace NyeStack.ScientificUse
set_option genInjectivity false
open Weighted Residual

variable {X : Type}

theorem monotone (f g : X → Nat) (h : ∀ x, f x ≤ g x) (xs : Rows X) :
    integral f xs ≤ integral g xs := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    exact Nat.add_le_add (Nat.mul_le_mul_left w (h x)) ih

theorem translate (f : X → Nat) (k : Nat) (xs : Rows X) :
    integral (fun x => f x + k) xs = integral f xs + k * mass xs := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    have one : w * 1 = w := Nat.zero_add w
    change w*(f x+k) + integral (fun y => f y + k) rs =
      w*f x + integral f rs + k * (w*1 + mass rs)
    rw [Nat.mul_add,ih,one,Nat.mul_add,Nat.mul_comm w k,
      Nat.add_assoc (w*f x),← Nat.add_assoc (k*w),Nat.add_comm (k*w),
      Nat.add_assoc (integral f rs),Nat.add_assoc (w*f x)]

theorem expectedFirst (p : Law X) (x b y : X → Vec) (r d : Nat)
    (a : ∀ z, close r (matrix (x z)) (b z)) (e : ∀ z, close d (b z) (matrix (y z))) :
    let k := r+d
    Near ((k+(k+k)) * mass p.rows)
      (expectation p (fun z => (x z).1)).1 (expectation p (fun z => (y z).1)).1 := by
  let k := r+d
  have h := fun z => (noisy (x z) (b z) (y z) r d (a z) (e z)).1
  have upper := monotone (fun z => (x z).1) (fun z => (y z).1 + (k+(k+k)))
    (fun z => (h z).1) p.rows
  have lower := monotone (fun z => (y z).1) (fun z => (x z).1 + (k+(k+k)))
    (fun z => (h z).2) p.rows
  rw [translate] at upper lower
  exact ⟨upper,lower⟩

theorem exactMixture :
    expectation (mix skew (deterministic Bool.not)) score = (1,4) :=
  expectationMix skew (deterministic Bool.not) score

def allEvents (Y : Type) : Valuation.SigmaSets Y where
  has _ := True
  top := True.intro
  ext _ _ _ h := h
  complement _ h := h
  union _ _ := True.intro

abbrev Direction := Tangent.Vector Tangent.jets ()
def swap : Valuation.Map (allEvents Direction) (allEvents Direction) :=
  ⟨Tangent.push Tangent.chart.out,fun _ h => h⟩

theorem recover (v : Direction) (a : Tangent.Jet) :
    (swap.run (swap.run v)).act a = v.act a :=
  (Tangent.inverse Tangent.chart v a).2

def energy (n : Nat) (v : Direction) := Tangent.squared v = n

theorem partition {V : Valuation.Values} (m : Valuation.Measure (allEvents Direction) V) :
    V.sum (fun i => (Valuation.push swap m).mass (energy i))
      ((Valuation.push swap m).mass (Valuation.unionOf energy)) :=
  Valuation.transport swap m energy (fun _ => True.intro) (fun _ _ _ a b => a.symm.trans b)

theorem changed :
    (Valuation.push swap (Valuation.point (allEvents Direction) Tangent.dx)).mass (energy 2) ∧
    ¬(Valuation.point (allEvents Direction) Tangent.dx).mass (energy 2) :=
  ⟨Tangent.metric.2.1,fun e => Tangent.metric.2.2 (Eq.trans e Tangent.metric.2.1.symm)⟩

end NyeStack.ScientificUse
