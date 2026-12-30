# IntakeTransport

```lean
import IntakeMotion
import Dyn
import Mathlib.CategoryTheory.Types.Basic

namespace NyeStack.Intake.Transport

open FormalGen CategoryTheory Matrix ClassicalMechanics Time

noncomputable section

/-- Retain the input signal. A single state curve can admit several inputs. -/
def Path (S : DynObjC) :=
  { p : (ℝ → S.State) × (ℝ → S.Env) //
    (∀ t, S.dom (p.1 t)) ∧ ∀ t, HasDerivAt p.1 (S.f (p.1 t) (p.2 t)) t }

def push {S T : DynObjC} (a : DynMorC S T) (p : Path S) : Path T :=
  ⟨(fun t => a.alpha (p.val.1 t), fun t => a.alpha_env (p.val.2 t)),
    fun t => a.maps _ (p.property.1 t),
    fun t => a.sim p.val.1 p.val.2 t p.property.1 (p.property.2 t)⟩

/-- Transport acts on the supplied path and its environment together. -/
def solutions : DynObjC ⥤ Type where
  obj := Path
  map a := TypeCat.ofHom (push a)
  map_id _ := rfl
  map_comp _ _ := rfl

def states : DynObjC ⥤ Type where
  obj S := {x : S.State // S.dom x}
  map a := TypeCat.ofHom fun x => ⟨DynMorC.alpha a x.val, DynMorC.maps a _ x.property⟩
  map_id _ := rfl
  map_comp _ _ := rfl

def observe (t : ℝ) : solutions ⟶ states where
  app _ := TypeCat.ofHom fun p => ⟨p.val.1 t, p.property.1 t⟩
  naturality _ _ _ := rfl

theorem square {S T : DynObjC} (a : DynMorC S T) (t : ℝ) :
    solutions.map a ≫ (observe t).app T = (observe t).app S ≫ states.map a :=
  (observe t).naturality a

def linear {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) : DynObjC where
  n := n
  m := 0
  f x _ := A *ᵥ x

def flowPath {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) (x : Fin n → ℝ) : Path (linear A) :=
  ⟨(Stability.flow A x, fun _ => 0), fun _ => trivial, Stability.flowDerivative A x⟩

def physical (S : DampedHarmonicOscillator)
    (z : Time → EuclideanSpace ℝ (Fin 1)) (hz : ContDiff ℝ 2 z) (h : S.EquationOfMotion z) :
    Path (linear (Motion.system S)) :=
  ⟨(Motion.phase z, fun _ => 0), fun _ => trivial, Motion.phaseDerivative S z hz h⟩

/-- A supplied intertwiner sends a full solution to the target flow from the mapped initial state. -/
theorem flowPush {m n : ℕ} {A : Matrix (Fin m) (Fin m) ℝ} {B : Matrix (Fin n) (Fin n) ℝ}
    (a : DynMorC (linear A) (linear B)) (p : Path (linear A)) :
    (fun t => a.alpha (p.val.1 t)) = Stability.flow B (a.alpha (p.val.1 0)) :=
  (Stability.flowUnique B _).unique ⟨rfl, (push a p).property.2⟩
    ⟨Stability.flowStart B _, Stability.flowDerivative B _⟩

theorem phaseTransport (S : DampedHarmonicOscillator) {k : ℕ}
    {B : Matrix (Fin k) (Fin k) ℝ} (a : DynMorC (linear (Motion.system S)) (linear B))
    (z : Time → EuclideanSpace ℝ (Fin 1)) (hz : ContDiff ℝ 2 z) (h : S.EquationOfMotion z) :
    (fun t => a.alpha (Motion.phase z t)) = Stability.flow B (a.alpha (Motion.phase z 0)) :=
  flowPush a (physical S z hz h)

/-- Negating every coordinate is a symmetry with a two-sided inverse. -/
def reversal {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) : DynMorC (linear A) (linear A) where
  alpha x := -x
  alpha_env x := x
  jac _ := -ContinuousLinearMap.id ℝ _
  maps _ _ := trivial
  deriv x _ := (hasFDerivAt_id x).neg
  commutes x _ _ := by
    change -(A *ᵥ x) = A *ᵥ (-x)
    exact (Matrix.mulVec_neg (n := Fin n) x A).symm

def signIso {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) : linear A ≅ linear A where
  hom := reversal A
  inv := reversal A
  hom_inv_id := by apply DynMorC.ext <;> funext x <;> first | exact neg_neg x | rfl
  inv_hom_id := by apply DynMorC.ext <;> funext x <;> first | exact neg_neg x | rfl

theorem reverseSolution {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) (x : Fin n → ℝ) :
    (fun t => -Stability.flow A x t) = Stability.flow A (-x) := by
  have eq := flowPush (reversal A) (flowPath A x)
  change (fun t => -Stability.flow A x t) = Stability.flow A (-Stability.flow A x 0) at eq
  rwa [Stability.flowStart] at eq

end
end NyeStack.Intake.Transport
```
