# Vacuum energy and work

SI conventions on the four coordinate lines through each observation event. E in volts per metre, B in tesla, J in amperes per square metre and b the inverse permeability. The local identity requires the curl equations, without a claim about global flux.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Convex.Extrema
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-! Values along the four coordinate lines through one event in a fixed
    Cartesian frame. e is permittivity and b is inverse permeability.
    SI convention for the sign of prescribed electric current. -/
namespace NyeStack.Vacuum
noncomputable section

structure Vec where
  x : ℝ
  y : ℝ
  z : ℝ

def dot (u v : Vec) := u.x*v.x + u.y*v.y + u.z*v.z
def cross (u v : Vec) : Vec :=
  ⟨u.y*v.z-u.z*v.y, u.z*v.x-u.x*v.z, u.x*v.y-u.y*v.x⟩
def scale (r : ℝ) (u : Vec) : Vec := ⟨r*u.x,r*u.y,r*u.z⟩
def sub (u v : Vec) : Vec := ⟨u.x-v.x,u.y-v.y,u.z-v.z⟩

inductive Axis where | t | x | y | z
open Axis

structure Field where
  value : Vec
  line : Axis → ℝ → Vec
  same : ∀ i, line i 0 = value
  d : Axis → Vec
  smooth : ∀ i, HasDerivAt (fun h => (line i h).x) (d i).x 0 ∧
    HasDerivAt (fun h => (line i h).y) (d i).y 0 ∧
    HasDerivAt (fun h => (line i h).z) (d i).z 0

def curl (F : Field) : Vec :=
  ⟨(F.d y).z - (F.d z).y, (F.d z).x - (F.d x).z, (F.d x).y - (F.d y).x⟩

def divergence (F : Axis → ℝ → Vec) :=
  deriv (fun h => (F x h).x) 0 + deriv (fun h => (F y h).y) 0 +
    deriv (fun h => (F z h).z) 0

def flux (b : ℝ) (E B : Field) (i : Axis) (h : ℝ) :=
  scale b (cross (E.line i h) (B.line i h))

theorem spatial (E B : Field) (b : ℝ) :
    divergence (flux b E B) = b * (dot B.value (curl E) - dot E.value (curl B)) := by
  have dx := ((((E.smooth x).2.1.mul (B.smooth x).2.2).sub
    ((E.smooth x).2.2.mul (B.smooth x).2.1)).const_mul b).deriv
  have dy := ((((E.smooth y).2.2.mul (B.smooth y).1).sub
    ((E.smooth y).1.mul (B.smooth y).2.2)).const_mul b).deriv
  have dz := ((((E.smooth z).1.mul (B.smooth z).2.1).sub
    ((E.smooth z).2.1.mul (B.smooth z).1)).const_mul b).deriv
  unfold divergence
  apply Eq.trans (congrArg₂ (· + ·) (congrArg₂ (· + ·) dx dy) dz)
  simp only [E.same,B.same,dot,curl]
  ring

def density (r : ℝ) (F : Field) (h : ℝ) := (r/2) * dot (F.line t h) (F.line t h)

theorem temporal (F : Field) (r : ℝ) :
    HasDerivAt (density r F) (dot F.value (scale r (F.d t))) 0 := by
  obtain ⟨a,b,c⟩ := F.smooth t
  convert (((a.mul a).add (b.mul b)).add (c.mul c)).const_mul (r/2) using 1
  all_goals try rfl
  simp only [F.same,dot,scale]
  ring

/-- The local identity uses only the two curl equations. No unstated
    boundary condition or global integration is needed. -/
theorem poynting (E B : Field) (J : Vec) (e b : ℝ)
    (faraday : B.d t = scale (-1) (curl E))
    (ampere : scale e (E.d t) = sub (scale b (curl B)) J) :
    deriv (fun h => density e E h + density b B h) 0 +
      divergence (flux b E B) = -dot J E.value := by
  change deriv (density e E + density b B) 0 + _ = _
  rw [((temporal E e).add (temporal B b)).deriv,spatial,faraday,ampere]
  simp only [dot, sub, scale]
  ring

def zero : Vec := ⟨0,0,0⟩

def uniform (u : Vec) : Field where
  value := u
  line _ _ := u
  same _ := rfl
  d _ := zero
  smooth _ := ⟨hasDerivAt_const _ _,hasDerivAt_const _ _,hasDerivAt_const _ _⟩

theorem static (u v : Vec) (e b : ℝ) :
    deriv (fun h => density e (uniform u) h + density b (uniform v) h) 0 +
    divergence (flux b (uniform u) (uniform v)) = 0 := by
  have h := poynting (uniform u) (uniform v) zero e b
    (by simp [uniform,zero,scale,curl]) (by simp [uniform,zero,scale,curl,sub])
  simpa only [dot,zero,zero_mul,add_zero,neg_zero] using h

def discharge : Field where
  value := ⟨1,0,0⟩
  line i h := match i with
    | t => ⟨1-h,0,0⟩
    | _ => ⟨1,0,0⟩
  same := by intro i; cases i <;> simp
  d i := match i with
    | t => ⟨-1,0,0⟩
    | _ => zero
  smooth := by
    intro i
    cases i
    · exact ⟨(hasDerivAt_id' _).const_sub 1, hasDerivAt_const _ _, hasDerivAt_const _ _⟩
    all_goals exact ⟨hasDerivAt_const _ _,hasDerivAt_const _ _,hasDerivAt_const _ _⟩

theorem sourceWork :
    deriv (fun h => density 1 discharge h + density 1 (uniform zero) h) 0 +
      divergence (flux 1 discharge (uniform zero)) ≠ 0 := by
  rw [poynting _ _ ⟨1,0,0⟩]
  all_goals norm_num [discharge,uniform,scale,curl,dot,sub,zero]

end
end NyeStack.Vacuum
```
