# From order to geometry

Independent mathematical prerequisites. The connection comparison is pointwise on differentiable fields, the circle has positive circumference and an operator in the spectral result is bounded.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import UniversalMaps
import Mathlib.Order.FixedPoints
import Mathlib.GroupTheory.Coset.Card
import Mathlib.LinearAlgebra.FiniteDimensional.Lemmas
import Mathlib.Combinatorics.Enumerative.Partition.Glaisher
import Mathlib.Combinatorics.SimpleGraph.Acyclic
import Mathlib.Combinatorics.Matroid.Basic
import Mathlib.Topology.Covering.FundamentalGroupCircle
import Mathlib.Topology.UniformSpace.HeineCantor
import Mathlib.MeasureTheory.Integral.DominatedConvergence
import Mathlib.Analysis.CStarAlgebra.Spectrum
import Mathlib.Analysis.CStarAlgebra.ContinuousLinearMap
import Mathlib.Geometry.Manifold.VectorBundle.CovariantDerivative.LeviCivita

namespace NyeStack.Canonical

/-- Realize the core theorem with an external complete lattice. -/
theorem fixedPoint {α : Type*} [CompleteLattice α] (f : α → α) (h : Monotone f) :
    ∃ x, f x = x ∧ ∀ y, f y = y → x ≤ y := by
  let order : UniversalMaps.Meets α :=
    ⟨(· ≤ ·), le_refl, le_trans, fun s => sInf {x | s x},
      fun s x => ⟨fun h y hy => h.trans (sInf_le (show y ∈ {z | s z} from hy)),
        fun h => le_sInf (fun y hy => h y hy)⟩⟩
  exact UniversalMaps.tarski order f (fun _ _ => le_antisymm) (fun he => h he)

section Linear
variable {K V W : Type*} [Field K] [AddCommGroup V] [AddCommGroup W]
  [Module K V] [Module K W]

noncomputable def firstIso (f : V →ₗ[K] W) :
    (V ⧸ f.ker) ≃ₗ[K] f.range := f.quotKerEquivRange

theorem rankNullity [FiniteDimensional K V] (f : V →ₗ[K] W) :
    Module.finrank K f.range + Module.finrank K f.ker = Module.finrank K V := by
  rw [← (firstIso f).finrank_eq]
  exact Submodule.finrank_quotient_add_finrank _

end Linear

/-- Parity classes cannot be decoded into the original integer. -/
theorem losesRepresentative : ¬∃ r : ZMod 2 → ℕ, ∀ n : ℕ, r n = n := by
  rintro ⟨r,h⟩
  have e : ((0 : ℕ) : ZMod 2) = ((2 : ℕ) : ZMod 2) := by decide
  exact (by decide : (0 : ℕ) ≠ 2) ((h 0).symm.trans ((congrArg r e).trans (h 2)))

theorem lagrange {G : Type*} [Group G] [Finite G] (H : Subgroup G) :
    Nat.card H ∣ Nat.card G := H.card_subgroup_dvd_card

theorem partitions (n : ℕ) :
    (Nat.Partition.distincts n).card = (Nat.Partition.odds n).card :=
  (Nat.Partition.card_odds_eq_card_distincts n).symm

theorem tree {V : Type*} [Finite V] {G : SimpleGraph V} (h : G.IsTree) :
    G.edgeSet.ncard = Nat.card V - 1 := Nat.eq_sub_of_add_eq h.ncard_edgeSet_add_one

theorem bases {α : Type*} [Finite α] {M : Matroid α} {A B : Set α}
    (a : M.IsBase A) (b : M.IsBase B) : A.ncard = B.ncard :=
  a.ncard_eq_ncard_of_isBase b

/-- Comparing endpoints after enumeration can lose multiplicity. -/
theorem multiplicity : ([1,1] : List ℕ).toFinset = [1].toFinset ∧
    ([1,1] : List ℕ).length ≠ [1].length := by decide

theorem image {X Y : Type*} [TopologicalSpace X] [TopologicalSpace Y]
    {K : Set X} {f : X → Y} (hk : IsCompact K) (hf : ContinuousOn f K) :
    IsCompact (f '' K) := hk.image_of_continuousOn hf

theorem interval {a b : ℝ} {f : ℝ → ℝ} (h : ContinuousOn f (Set.Icc a b)) :
    UniformContinuousOn f (Set.Icc a b) := isCompact_Icc.uniformContinuousOn_of_continuous h

theorem imageAndModulus {a b : ℝ} {f : ℝ → ℝ} (h : ContinuousOn f (Set.Icc a b)) :
    IsCompact (f '' Set.Icc a b) ∧ UniformContinuousOn f (Set.Icc a b) :=
  ⟨image isCompact_Icc h, interval h⟩

/-- A circle of positive circumference with arbitrary base point. -/
noncomputable def winding {p : ℝ} [Fact (0 < p)] (x : AddCircle p) :
    FundamentalGroup (AddCircle p) x ≃* Multiplicative ℤ := AddCircle.windingNumberIso x

theorem loopRecovery {p : ℝ} [Fact (0 < p)] (x : AddCircle p)
    (g : FundamentalGroup (AddCircle p) x) :
    (winding x).symm (winding x g) = g := (winding x).symm_apply_apply g

section Geometry
open Bundle FiberBundle NormedSpace CovariantDerivative
open scoped Manifold ContDiff
variable {E H M : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E] [FiniteDimensional ℝ E]
  [TopologicalSpace H] (I : ModelWithCorners ℝ E H)
  [TopologicalSpace M] [ChartedSpace H M] [IsManifold I 2 M]
  [RiemannianBundle (fun x : M => TangentSpace I x)]
  [IsContMDiffRiemannianBundle I 1 E (fun x : M => TangentSpace I x)]

/-- Connection equality is evaluated on differentiable vector fields. -/
theorem connection :
    ∃ D : CovariantDerivative I E (TangentSpace I : M → Type _),
      D.IsLeviCivitaConnection ∧ ∀ D' : CovariantDerivative I E (TangentSpace I : M → Type _),
        D'.IsLeviCivitaConnection → ∀ (x : M) (Y : ∀ y : M, TangentSpace I y),
          MDiffAt (T% Y) x → ∀ X : TangentSpace I x, D Y x X = D' Y x X := by
  exact ⟨leviCivitaConnection I M, isLeviCivitaConnection_leviCivitaConnection I,
    fun _ h _ _ hy X =>
      (isLeviCivitaConnection_leviCivitaConnection I).uniqueness I h hy X⟩

end Geometry

open MeasureTheory Filter
open scoped Topology

theorem dominated {X : Type*} [MeasurableSpace X] {μ : Measure X}
    {g : ℕ → X → ℝ} {f : X → ℝ} {b : X → ℝ}
    (m : ∀ n, AEStronglyMeasurable (g n) μ) (i : Integrable b μ)
    (d : ∀ n, ∀ᵐ x ∂μ, ‖g n x‖ ≤ b x)
    (c : ∀ᵐ x ∂μ, Tendsto (fun n => g n x) atTop (𝓝 (f x))) :
    Tendsto (fun n => ∫ x, g n x ∂μ) atTop (𝓝 (∫ x, f x ∂μ)) :=
  tendsto_integral_of_dominated_convergence b m i d c

set_option maxHeartbeats 900000 in
theorem spectrumReal {H : Type*} [NormedAddCommGroup H] [InnerProductSpace ℂ H]
    [CompleteSpace H] {T : H →L[ℂ] H} (h : IsSelfAdjoint T)
    {z : ℂ} (hz : z ∈ spectrum ℂ T) : z.im = 0 :=
  IsSelfAdjoint.im_eq_zero_of_mem_spectrum (A := H →L[ℂ] H) (a := T) h hz

end NyeStack.Canonical
```
