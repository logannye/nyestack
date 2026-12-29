# Finite probability and identification

A finite population with normalized real weights. The causal contrast uses common stratum weights, a fixed horizon, consistency, exchangeability and positive mass in both arms. No observed data or biological fit is inferred.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Weighted
import Mathlib.Analysis.Convex.Extrema
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! Finite distributions with real weights. Every sum is over labeled elementary
    outcomes. Do not silently replace the joint law by a product of marginals. -/
namespace NyeStack.Conditioning
open Finset
noncomputable section

structure Law (Ω : Type*) [Fintype Ω] where
  p : Ω → ℝ
  positive : ∀ i, 0 ≤ p i
  total : ∑ i, p i = 1

variable {U V W : Type*} [Fintype U] [Fintype V] [Fintype W]

def Law.bind (P : Law U) (K : U → Law V) : Law V where
  p j := ∑ i, P.p i * (K i).p j
  positive _ := sum_nonneg fun i _ => mul_nonneg (P.positive i) ((K i).positive _)
  total := by rw [sum_comm]; simp [← mul_sum, Law.total]

theorem bind_assoc (P : Law U) (K : U → Law V) (L : V → Law W) (w : W) :
    ((P.bind K).bind L).p w = (P.bind fun i => (K i).bind L).p w := by
  simp only [Law.bind, sum_mul, mul_sum, mul_assoc]
  rw [sum_comm]

def point [DecidableEq V] (v : V) : Law V where
  p j := if v = j then 1 else 0
  positive j := by split <;> simp
  total := by simp

def Law.push [DecidableEq V] (P : Law U) (f : U → V) := P.bind (point ∘ f)

def product (P : Law U) (Q : Law V) : Law (U × V) where
  p z := P.p z.1 * Q.p z.2
  positive _ := mul_nonneg (P.positive _) (Q.positive _)
  total := by simp [Fintype.sum_prod_type, ← mul_sum, Law.total]

def genotype [DecidableEq U] (J : Law (U × U)) (a b : U) :=
  if a = b then J.p (a,a) else J.p (a,b) + J.p (b,a)

/-- Genotypes forget parental order. Independence and a common law are explicit. -/
theorem hardyWeinberg [DecidableEq U] (P : Law U) (J : Law (U × U))
    (independent : ∀ z, J.p z = (product P P).p z) (a b : U) :
    genotype J a b = if a = b then (P.p a)^2 else 2 * P.p a * P.p b := by
  simp only [genotype, independent, product]
  split <;> ring

def coin : Law Bool where
  p _ := 1/2
  positive _ := by norm_num
  total := by norm_num

theorem mixed : genotype (product coin coin) false true = 1/2 := by
  rw [hardyWeinberg coin _ (fun _ => rfl)]
  norm_num [coin]

theorem dependent :
    let J := coin.push (fun b => (b,b))
    (∀ b, (J.push Prod.fst).p b = coin.p b ∧ (J.push Prod.snd).p b = coin.p b) ∧
    genotype J false true ≠ genotype (product coin coin) false true := by
  dsimp
  rw [mixed]
  constructor
  · intro b; cases b <;> norm_num [Law.push, Law.bind, point, coin, Fintype.sum_prod_type]
  · norm_num [genotype, Law.push, Law.bind, point, coin]

section Reading
open Weighted

def readRatio (x : ℕ × ℕ) := (x.1 : ℝ) / x.2

/-- The core kernel's common denominator makes pooling a normalized expectation. -/
theorem pooled {X Y : Type} (p : Weighted.Law X) (k : Weighted.Kernel X Y) (f : Y → ℕ) :
    readRatio (expectation (mix p k) f) =
    readRatio (expectation p (fun x => (expectation (k.atRow x) f).1)) / k.denominator := by
  rw [expectationMix]
  simp [readRatio, expectation, mul_comm, div_eq_mul_inv, mul_assoc]

end Reading

section Trial
variable [DecidableEq V] (P : Law U) (X : U → V) (A : U → Bool)

/-- All outcomes are measured at the same horizon in the same target population. -/
def moment (Y : U → ℝ) (v : V) := ∑ i, if X i = v then P.p i * Y i else 0

def arm (Y : U → ℝ) (a : Bool) (v : V) :=
  ∑ i, if X i = v ∧ A i = a then P.p i * Y i else 0

theorem total (Y : U → ℝ) : ∑ v, moment P X Y v = ∑ i, P.p i * Y i := by
  unfold moment
  rw [sum_comm]
  simp

/-- Conditional exchangeability in moment form for every test of the potential
    outcome. The covariate type indexes the supported strata. -/
def Exchangeable (Y : Bool → U → ℝ) :=
  ∀ a v (g : ℝ → ℝ),
    arm P X A (g ∘ Y a) a v * moment P X 1 v =
      moment P X (g ∘ Y a) v * arm P X A 1 a v

theorem adjustment {Y : Bool → U → ℝ} {seen : U → ℝ}
    (consistency : ∀ i, seen i = Y (A i) i)
    (exchange : Exchangeable P X A Y)
    (overlap : ∀ a v, 0 < arm P X A 1 a v) :
    ∑ i, P.p i * (Y true i - Y false i) =
      ∑ v, moment P X 1 v * (arm P X A seen true v / arm P X A 1 true v -
        arm P X A seen false v / arm P X A 1 false v) := by
  have identify (a : Bool) (v : V) :
      moment P X 1 v * (arm P X A seen a v / arm P X A 1 a v) =
      moment P X (Y a) v := by
    have replace : arm P X A seen a v = arm P X A (Y a) a v := by
      apply sum_congr rfl
      intro i _
      by_cases h : X i = v ∧ A i = a
      · rw [ite_eq_left h, ite_eq_left h, consistency i, h.2]
      · rw [ite_eq_right h, ite_eq_right h]
    rw [replace, ← mul_div_assoc, div_eq_iff (overlap a v).ne', mul_comm]
    exact exchange a v id
  simp only [mul_sub, identify, sum_sub_distrib, total]

/-- No treated observations can distinguish two constant treated outcomes. -/
theorem noOverlap :
    let a : Bool → Bool := fun _ => false
    let y : Bool → ℝ := fun b => if b then 1 else 0
    (∀ i, y (a i) = 0) ∧ (∑ i, coin.p i * y true) ≠ 0 ∧
      arm coin id a 1 true false = 0 := by
  norm_num [coin, arm]

end Trial
end
end NyeStack.Conditioning
```
