# Identification over countably many strata

An arbitrary probability space carries two integrable real potential responses at a common horizon, a measurable binary assignment and countably many measurable pre-assignment strata. Consistency holds almost surely. Both arms need positive mass only within supported strata. Exchangeability is an assumption. No empirical validity or estimation accuracy follows.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.MeasureTheory.Integral.Bochner.Set
import Mathlib.MeasureTheory.Measure.Real
import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! The same population, outcome scale and horizon apply to both assignments.
    X is observed before assignment A. There is no selection or missing response.
    These are identification statements under explicit assumptions on one law. -/
namespace NyeStack.Adjustment
open MeasureTheory Set Filter
open scoped ENNReal
noncomputable section

variable {Ω S : Type*} [MeasurableSpace Ω] (μ : Measure Ω) (X : Ω → S) (A : Ω → Bool)

def stratum (z : S) := {ω | X ω = z}

def cell (z : S) (a : Bool) := stratum X z ∩ {ω | A ω = a}

/-- The denominator is positive on supported strata. Other terms carry zero weight. -/
def armMean (seen : Ω → ℝ) (z : S) (a : Bool) :=
  (∫ ω in cell X A z a, seen ω ∂μ) / μ.real (cell X A z a)

def contrast (seen : Ω → ℝ) (z : S) :=
  μ.real (stratum X z) * (armMean μ X A seen z true - armMean μ X A seen z false)

def Overlap :=
  ∀ z, 0 < μ.real (stratum X z) → ∀ a, 0 < μ.real (cell X A z a)

/-- Conditional exchangeability, expressed through all integrable measurable
    tests of each potential outcome for either observed assignment. -/
def Ignorable (Y : Bool → Ω → ℝ) :=
  ∀ a b z (g : ℝ → ℝ), Measurable g → Integrable (g ∘ Y a) μ →
    (∫ ω in cell X A z b, g (Y a ω) ∂μ) * μ.real (stratum X z) =
      (∫ ω in stratum X z, g (Y a ω) ∂μ) * μ.real (cell X A z b)

/-- Only the corresponding arm's first moment is needed to identify each mean. -/
def MeanExchangeable (Y : Bool → Ω → ℝ) :=
  ∀ a z, (∫ ω in cell X A z a, Y a ω ∂μ) * μ.real (stratum X z) =
    (∫ ω in stratum X z, Y a ω ∂μ) * μ.real (cell X A z a)

variable {μ X A} {Y : Bool → Ω → ℝ} {seen : Ω → ℝ}

theorem firstMoment (finite : ∀ a, Integrable (Y a) μ) (h : Ignorable μ X A Y) :
    MeanExchangeable μ X A Y :=
  fun a z => h a a z id measurable_id (finite a)

theorem observedIntegrable (assigned : Measurable A) (finite : ∀ a, Integrable (Y a) μ)
    (consistency : ∀ᵐ ω ∂μ, seen ω = Y (A ω) ω) : Integrable seen μ := by
  classical
  have ht : MeasurableSet {ω | A ω = true} := assigned (measurableSet_singleton true)
  have h := Integrable.piecewise ht.nullMeasurableSet
    (finite true).integrableOn (finite false).integrableOn
  apply h.congr
  filter_upwards [consistency] with ω hω
  rw [hω]
  cases e : A ω <;> simp [piecewise, e]

/-- Integrating over a countable measurable partition gives an unconditional sum.
    Neither an enumeration nor a finite population is required. -/
theorem partition [Countable S] {f : Ω → ℝ}
    (strata : ∀ z, MeasurableSet (stratum X z)) (finite : Integrable f μ) :
    HasSum (fun z => ∫ ω in stratum X z, f ω ∂μ) (∫ ω, f ω ∂μ) := by
  have cover : (⋃ z, stratum X z) = univ :=
    eq_univ_of_forall fun ω => mem_iUnion.mpr ⟨X ω, rfl⟩
  have split := hasSum_integral_iUnion strata
    (fun _ _ ne => disjoint_left.mpr fun _ hx hy => ne (Eq.trans (Eq.symm hx) hy))
    (finite.integrableOn (s := ⋃ z, stratum X z))
  rwa [cover, setIntegral_univ] at split

variable [IsProbabilityMeasure μ]

theorem identifyArm (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (consistency : ∀ᵐ ω ∂μ, seen ω = Y (A ω) ω)
    (exchange : MeanExchangeable μ X A Y) (positive : Overlap μ X A) (a : Bool) (z : S) :
    μ.real (stratum X z) * armMean μ X A seen z a = ∫ ω in stratum X z, Y a ω ∂μ := by
  rcases eq_or_lt_of_le (measureReal_nonneg (μ := μ) (s := stratum X z)) with zero | mass
  · rw [← zero, zero_mul]
    exact (setIntegral_measure_zero (Y a) ((measureReal_eq_zero_iff (measure_ne_top μ _)).mp
      zero.symm)).symm
  have hm : MeasurableSet (cell X A z a) :=
    (strata z).inter (assigned (measurableSet_singleton a))
  have replace : (∫ ω in cell X A z a, seen ω ∂μ) = ∫ ω in cell X A z a, Y a ω ∂μ := by
    apply setIntegral_congr_ae hm
    filter_upwards [consistency] with ω hω hcell
    rw [hω, show A ω = a from hcell.2]
  rw [armMean, replace, ← mul_div_assoc, div_eq_iff (positive z mass a).ne', mul_comm]
  exact exchange a z

/-- Each adjusted arm series sums to its potential-outcome expectation. -/
theorem armSeries [Countable S]
    (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (finite : ∀ a, Integrable (Y a) μ) (consistency : ∀ᵐ ω ∂μ, seen ω = Y (A ω) ω)
    (exchange : MeanExchangeable μ X A Y) (positive : Overlap μ X A) (a : Bool) :
    HasSum (fun z => μ.real (stratum X z) * armMean μ X A seen z a)
      (∫ ω, Y a ω ∂μ) :=
  (partition strata (finite a)).congr_fun (identifyArm strata assigned consistency exchange positive a)

theorem adjustment [Countable S]
    (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (finite : ∀ a, Integrable (Y a) μ) (consistency : ∀ᵐ ω ∂μ, seen ω = Y (A ω) ω)
    (exchange : MeanExchangeable μ X A Y) (positive : Overlap μ X A) :
    Integrable seen μ ∧ Summable (fun z => |contrast μ X A seen z|) ∧
    (∫ ω, Y true ω - Y false ω ∂μ) = ∑' z, contrast μ X A seen z := by
  have arm := armSeries strata assigned finite consistency exchange positive
  have sum : HasSum (contrast μ X A seen) ((∫ ω, Y true ω ∂μ) - ∫ ω, Y false ω ∂μ) :=
    ((arm true).sub (arm false)).congr_fun fun _ => mul_sub _ _ _
  exact ⟨observedIntegrable assigned finite consistency, sum.summable.abs,
    (integral_sub (finite true) (finite false)).trans sum.tsum_eq.symm⟩

theorem standardized [Countable S]
    (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (finite : ∀ a, Integrable (Y a) μ) (consistency : ∀ᵐ ω ∂μ, seen ω = Y (A ω) ω)
    (exchange : Ignorable μ X A Y) (positive : Overlap μ X A) :
    Summable (fun z => |contrast μ X A seen z|) ∧
    (∫ ω, Y true ω - Y false ω ∂μ) = ∑' z, contrast μ X A seen z :=
  (adjustment strata assigned finite consistency (firstMoment finite exchange) positive).2

omit [IsProbabilityMeasure μ] in
/-- Treatment may depend on the stratum. If both potential responses are
    functions of the stratum, assignment provides no further information. -/
theorem stratumResponse (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (value : Bool → S → ℝ) : Ignorable μ X A (fun a ω => value a (X ω)) := by
  intro a b z g _ _
  have localize (s : Set Ω) (hs : MeasurableSet s) (inside : s ⊆ stratum X z) :
      (∫ ω in s, g (value a (X ω)) ∂μ) = μ.real s * g (value a z) := by
    have equal : EqOn (fun ω => g (value a (X ω))) (fun _ => g (value a z)) s := by
      intro ω hω
      exact congrArg (fun k => g (value a k)) (inside hω)
    rw [setIntegral_congr_fun hs equal, setIntegral_const, smul_eq_mul]
  rw [localize (cell X A z b) ((strata z).inter (assigned (measurableSet_singleton b)))
        inter_subset_left, localize (stratum X z) (strata z) (Subset.refl _)]
  ring

theorem varyingEffect [Countable S]
    (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (positive : Overlap μ X A) (value : Bool → S → ℝ)
    (finite : ∀ a, Integrable (fun ω => value a (X ω)) μ) :
    let seen := fun ω => value (A ω) (X ω)
    Summable (fun z => |contrast μ X A seen z|) ∧
    (∫ ω, value true (X ω) - value false (X ω) ∂μ) = ∑' z, contrast μ X A seen z :=
  standardized (Y := fun a ω => value a (X ω)) strata assigned finite
    (ae_of_all μ fun _ => rfl) (stratumResponse strata assigned value) positive

omit [IsProbabilityMeasure μ] in
/-- Constant potential responses satisfy every test of ignorability,
    independently of the actual assignment rule. -/
theorem constantResponse (c : Bool → ℝ) : Ignorable μ X A (fun a _ => c a) := by
  intro a b z g _ _
  rw [setIntegral_const, setIntegral_const, smul_eq_mul, smul_eq_mul]
  ring

theorem constantEffect [Countable S]
    (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (positive : Overlap μ X A) (c : Bool → ℝ) :
    Integrable (c ∘ A) μ ∧ Summable (fun z => |contrast μ X A (c ∘ A) z|) ∧
    (∑' z, contrast μ X A (c ∘ A) z) = c true - c false := by
  have result := adjustment (seen := c ∘ A) (Y := fun a _ => c a) strata assigned
    (fun a => integrable_const (c a)) (ae_of_all μ fun _ => rfl)
    (firstMoment (fun a => integrable_const (c a)) (constantResponse c)) positive
  exact ⟨result.1, result.2.1, result.2.2.symm.trans (integral_eq_const (ae_of_all μ fun _ => rfl))⟩

def bit (a : Bool) : ℝ := if a then 1 else 0

/-- The same observations admit a unit effect or no effect. In the second
    world a common cause fixes both assignment and response. Only the first
    world satisfies exchangeability, even though both have overlap. -/
theorem confounding [Countable S]
    (strata : ∀ z, MeasurableSet (stratum X z)) (assigned : Measurable A)
    (positive : Overlap μ X A) :
    let observed := bit ∘ A
    let active := fun (a : Bool) (_ : Ω) => bit a
    let hidden := fun (_ : Bool) (ω : Ω) => observed ω
    (∀ ω, observed ω = active (A ω) ω ∧ observed ω = hidden (A ω) ω) ∧
    (∀ a, Integrable (active a) μ ∧ Integrable (hidden a) μ) ∧
    Ignorable μ X A active ∧ ¬ MeanExchangeable μ X A hidden ∧
    (∫ ω, active true ω - active false ω ∂μ) = 1 ∧
    (∫ ω, hidden true ω - hidden false ω ∂μ) = 0 ∧
    (∑' z, contrast μ X A observed z) = 1 := by
  intro observed active hidden
  have h := constantEffect strata assigned positive bit
  have result : (∑' z, contrast μ X A observed z) = 1 := by simpa [bit] using h.2.2
  have zero : (∫ ω, hidden true ω - hidden false ω ∂μ) = 0 := by simp [hidden]
  refine ⟨fun _ => ⟨rfl,rfl⟩,fun a => ⟨integrable_const (bit a),h.1⟩,
    constantResponse bit,?_,?_,zero,result⟩
  · intro exchange
    have wrong := (adjustment (seen := observed) strata assigned (fun _ => h.1)
      (ae_of_all μ fun _ => rfl) exchange positive).2.2
    exact zero_ne_one (zero.symm.trans (wrong.trans result))
  · exact integral_eq_const (ae_of_all μ fun _ => by simp [active, bit])

/-- In a population assigned only to false, the unobserved true response
    cannot be read from the data even when ignorability holds. -/
theorem absentArm (μ : Measure Ω) [IsProbabilityMeasure μ] :
    let X := fun _ : Ω => ()
    let A := fun _ : Ω => false
    let Y := fun (a : Bool) (_ : Ω) => bit a
    (∀ ω, Y (A ω) ω = 0) ∧ (∀ a, Integrable (Y a) μ) ∧
    Ignorable μ X A Y ∧ ¬ Overlap μ X A ∧
    (∫ ω, Y true ω - Y false ω ∂μ) = 1 ∧
    (∑' z, contrast μ X A (fun _ => 0) z) = 0 := by
  intro X A Y
  refine ⟨fun _ => rfl,fun a => integrable_const (bit a),constantResponse bit,?_,?_,?_⟩
  · intro overlap
    have h := overlap () (by simp [stratum, X]) true
    simp [cell, A] at h
  · exact integral_eq_const (ae_of_all μ fun _ => by simp [Y, bit])
  · simp [contrast, armMean]

/-! A probability space with infinitely many positive strata and one unused label. -/

def label (ω : ℕ × Bool) := ω.1 + 1

def pair (n : ℕ) : Measure (ℕ × Bool) :=
  (2⁻¹ : ℝ≥0∞) • (Measure.dirac (n,true) + Measure.dirac (n,false))

def sample : Measure (ℕ × Bool) :=
  Measure.sum fun n : ℕ => ((2⁻¹ : ℝ≥0∞) ^ (n+1)) • pair n

theorem sampleLaw : IsProbabilityMeasure sample := by
  have normalized (n : ℕ) : pair n univ = 1 := by
    rw [pair, smul_apply, add_apply, Measure.dirac_apply_of_mem (mem_univ _),
      Measure.dirac_apply_of_mem (mem_univ _), smul_eq_mul, one_add_one_eq_two]
    exact ENNReal.inv_mul_cancel (by norm_num) (by simp)
  constructor
  rw [sample, Measure.sum_apply _ MeasurableSet.univ]
  simp only [smul_apply, normalized, smul_eq_mul, mul_one]
  simp_rw [pow_succ, ENNReal.tsum_mul_right, ENNReal.tsum_geometric_two]
  exact ENNReal.mul_inv_cancel (by norm_num) (by simp)

theorem everyArm (n : ℕ) (a : Bool) :
    0 < sample.real (cell label Prod.snd (n+1) a) := by
  let := sampleLaw
  let s := cell label Prod.snd (n+1) a
  have mass : pair n s = (2⁻¹ : ℝ≥0∞) := by
    cases a <;> simp [pair, s, cell, label, stratum, Measure.dirac_apply, indicator]
  have h : 0 < sample s := by
    refine lt_of_lt_of_le ?_ ((Measure.le_sum (fun k : ℕ =>
      ((2⁻¹ : ℝ≥0∞) ^ (k+1)) • pair k) n) s)
    rw [smul_apply, smul_eq_mul, mass]
    exact pos_iff_ne_zero.mpr (by simp)
  exact ENNReal.toReal_pos h.ne' (measure_ne_top sample _)

theorem supported :
    sample.real (stratum label 0) = 0 ∧ Overlap sample label Prod.snd := by
  have unused : sample.real (stratum label 0) = 0 := by simp [stratum, label]
  refine ⟨unused,?_⟩
  intro z mass a
  cases z with
  | zero => exact (mass.ne' unused).elim
  | succ n => exact everyArm n a

theorem infiniteExample :
    Summable (fun z => |contrast sample label Prod.snd (bit ∘ Prod.snd) z|) ∧
    (∑' z, contrast sample label Prod.snd (bit ∘ Prod.snd) z) = 1 := by
  let := sampleLaw
  have result := constantEffect (fun _ => MeasurableSet.of_discrete)
    measurable_snd supported.2 bit
  exact ⟨result.2.1, by simpa [bit] using result.2.2⟩


end
end NyeStack.Adjustment
```
