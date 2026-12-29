# IntakeEnclosure

```lean
import IntakeInterval
import LeanCert.Core.IntervalRat.Basic

/-! Rational interval arithmetic for signed, uncertain Bellman rewards. -/

open LeanCert.Core
open scoped NNReal

namespace NyeStack.Intake

/-- Enclose the error of replacing an unknown real by a rational midpoint. -/
theorem intervalMidpointError {I : IntervalRat} {x : ℝ} (hx : x ∈ I) :
    dist (I.midpoint : ℝ) x ≤ (I.width : ℝ) / 2 := by
  have hm : (I.midpoint : ℝ) ∈ Set.Icc (I.midpoint : ℝ) (I.midpoint : ℝ) := ⟨le_rfl, le_rfl⟩
  have hs := LeanCert.Core.sub_mem_Icc hm ((IntervalRat.mem_iff_mem_Icc _ _).mp hx)
  rw [Real.dist_eq, abs_le, IntervalRat.width, Rat.cast_sub]
  exact ⟨by linarith [hs.1, I.hi_sub_midpoint], hs.2.trans_eq I.midpoint_sub_lo⟩

/-- A uniform reward enclosure gives a certified value approximation. The same
interval may contain different rewards at every state and action. -/
theorem bellmanInterval {S A : Type*} [Fintype S] [Fintype A] [Nonempty A]
    (I : IntervalRat) (r : S → A → ℝ) (p : S → A → S → ℝ)
    (hp : ∀ s a t, 0 ≤ p s a t) (mass : ∀ s a, ∑ t, p s a t = 1)
    {γ : ℝ≥0} (hγ : γ < 1) (hr : ∀ s a, r s a ∈ I) :
    ∃ z, CertifiedLimit (bellman r p γ) γ z ∧
      dist (fun _ : S => (I.midpoint : ℝ) / (1 - (γ : ℝ))) z ≤
        ((I.width : ℝ) / 2) / (1 - (γ : ℝ)) := by
  let c := (I.midpoint : ℝ) / (1 - (γ : ℝ))
  have pos : 0 < 1 - (γ : ℝ) := sub_pos.mpr hγ
  have prod : c * (1 - (γ : ℝ)) = (I.midpoint : ℝ) := div_mul_cancel₀ _ pos.ne'
  have step (s : S) (a : A) :
      dist c (r s a + (γ : ℝ) * c) ≤ (I.width : ℝ) / 2 := by
    have eq : c - (r s a + (γ : ℝ) * c) = (I.midpoint : ℝ) - r s a := by linarith
    rw [Real.dist_eq, eq, ← Real.dist_eq]
    exact intervalMidpointError (hr s a)
  have hw : 0 ≤ (I.width : ℝ) := Rat.cast_nonneg.mpr I.width_nonneg
  obtain ⟨z, hz⟩ := solveBellman r p hp mass hγ
  exact ⟨z, hz, hz.bound _ _ (constantResidual r p mass γ c (div_nonneg hw (by norm_num)) step)⟩

def logBracket : IntervalRat := ⟨2 / 5, 1 / 2, by norm_num⟩

theorem logBracketMem : Real.log (3 / 2) ∈ logBracket := by
  simpa [logBracket] using logRewardEnclosure

/-- All four endpoint products matter when a gain can change sign. -/
def logAffineRange (gain bias : IntervalRat) : IntervalRat :=
  (gain.mul logBracket).add bias

theorem logAffineMem {gain bias : IntervalRat} {a b : ℝ} (ha : a ∈ gain) (hb : b ∈ bias) :
    a * Real.log (3 / 2) + b ∈ logAffineRange gain bias :=
  IntervalRat.mem_add (IntervalRat.mem_mul ha logBracketMem) hb

def signedGain : IntervalRat := ⟨-2, 1, by norm_num⟩
def offsetRange : IntervalRat := ⟨3, 7 / 2, by norm_num⟩

theorem signedRangeFacts :
    (logAffineRange signedGain offsetRange).lo = 2 ∧
    (logAffineRange signedGain offsetRange).hi = 4 ∧
    (logAffineRange signedGain offsetRange).midpoint = 3 ∧
    (logAffineRange signedGain offsetRange).width = 2 := by
  decide +kernel

/-- A complete signed-gain application with no restriction on correlation between
the gains, offsets and transition rows beyond their individual bounds. -/
theorem signedRewardCertificate {S A : Type*} [Fintype S] [Fintype A] [Nonempty A]
    (a b : S → A → ℝ) (p : S → A → S → ℝ)
    (hp : ∀ s u t, 0 ≤ p s u t) (mass : ∀ s u, ∑ t, p s u t = 1)
    {γ : ℝ≥0} (hγ : γ < 1)
    (ha : ∀ s u, a s u ∈ signedGain) (hb : ∀ s u, b s u ∈ offsetRange) :
    ∃ z, CertifiedLimit
        (bellman (fun s u => a s u * Real.log (3 / 2) + b s u) p γ) γ z ∧
      dist (fun _ : S => (3 : ℝ) / (1 - (γ : ℝ))) z ≤ 1 / (1 - (γ : ℝ)) := by
  have h := bellmanInterval (logAffineRange signedGain offsetRange)
    (fun s u => a s u * Real.log (3 / 2) + b s u) p hp mass hγ
    (fun s u => logAffineMem (ha s u) (hb s u))
  have center : ((logAffineRange signedGain offsetRange).midpoint : ℝ) = 3 := by
    rw [signedRangeFacts.2.2.1]
    norm_num
  have radius : ((logAffineRange signedGain offsetRange).width : ℝ) / 2 = 1 := by
    rw [signedRangeFacts.2.2.2]
    norm_num
  rw [center, radius] at h
  exact h

/-- Using just the product of lower endpoints would discard a valid reward. -/
theorem wrongCornerRejected :
    (-2 : ℝ) * Real.log (3 / 2) + 3 ∈ logAffineRange signedGain offsetRange ∧
    ¬ ((-2 : ℝ) * (2 / 5) + 3 ≤ -2 * Real.log (3 / 2) + 3) := by
  constructor
  · exact logAffineMem (by norm_num [signedGain]) (by norm_num [offsetRange])
  · linarith [LeanCert.Core.log_three_half_gt]

end NyeStack.Intake
```
