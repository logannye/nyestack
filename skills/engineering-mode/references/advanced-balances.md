# Linear observations and thermodynamic signs

Finite-dimensional data use a common time interval and one unit for each stock. The engine is cyclic with two reservoirs, absolute temperatures, positive heat intake and delivered work.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import ColumnBalance
import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.LinearAlgebra.FiniteDimensional.Lemmas
import Mathlib.Analysis.Convex.Extrema
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp

/-! f records integrated extents over one common time interval. Columns
    encode signed stock changes per extent. The external vector uses stock units.
    Neither nonnegativity of unobserved stocks nor admissibility follows here. -/
namespace NyeStack.Balances
noncomputable section
open Finset

theorem annihilator {E V R : Type*} [AddCommGroup E] [AddCommGroup V]
    [Module ℝ E] [Module ℝ V] [Fintype R] (g : E →ₗ[ℝ] V) (s : R → E)
    (h : ∀ j, g (s j) = 0) (x source : E) (f : R → ℝ) :
    g (x + ∑ j, f j • s j + source) = g x + g source := by
  simp [map_sum,h]

/-- Different properties can use different conserved units per stock. -/
theorem composition {I R A : Type*} [Fintype I] [Fintype R]
    (w : A → I → ℝ) (s : R → I → ℝ) (x : I → ℝ) (f : R → ℝ)
    (h : ∀ a j, ∑ i, w a i * s j i = 0) (a : A) :
    ∑ i, w a i * (x i + ∑ j, f j * s j i) = ∑ i, w a i * x i := by
  let g : (I → ℝ) →ₗ[ℝ] ℝ :=
    { toFun := fun v => ∑ i, w a i * v i
      map_add' := by intros; simp [mul_add, sum_add_distrib]
      map_smul' := by
        intros
        simp only [Pi.smul_apply, smul_eq_mul, RingHom.id_apply, mul_sum]
        exact sum_congr rfl (fun _ _ => by ring) }
  have H := annihilator g s (h a) x 0 f
  simp only [add_zero, map_zero] at H
  change ∑ i, w a i * ((x + ∑ j, f j • s j) i) = ∑ i, w a i * x i at H
  simpa only [Pi.add_apply, Finset.sum_apply, Pi.smul_apply, smul_eq_mul] using H

theorem exchange {I R : Type*} [Fintype I] [Fintype R]
    (s : R → I → ℝ) (x : I → ℝ) (f : R → ℝ)
    (closed : ∀ j, ∑ i, s j i = 0) :
    ∑ i, (x i + ∑ j, f j * s j i) = ∑ i, x i := by
  have h := composition (fun (_ : Unit) (_ : I) => 1) s x f
    (fun _ j => by simpa using closed j) ()
  simpa using h

theorem reading {I R : Type} (is : List I) (w : I → ℕ) (p q : R → I → ℕ)
    (balanced : ∀ j, ColumnBalance.dot w (p j) is = ColumnBalance.dot w (q j) is)
    {xs : List (R × ℕ)} {x y input output : I → ℕ}
    (t : ColumnBalance.Ledger p q xs x y input output) :
    (ColumnBalance.dot w y is : ℝ) - ColumnBalance.dot w x is =
      (ColumnBalance.dot w input is : ℝ) - ColumnBalance.dot w output is := by
  have counts := congrArg (Nat.cast : ℕ → ℝ) (ColumnBalance.boundary is w p q balanced t)
  push_cast at counts
  linarith

theorem openPort : ∃ x s : ℝ, s > 0 ∧ x + s ≠ x := ⟨0,1,one_pos,by norm_num⟩

/-- Joules per full cycle, heat intake Q and rejection q positive,
    work out W. Reservoir temperatures T,t are absolute. -/
structure Engine where
  T : ℝ
  t : ℝ
  Q : ℝ
  q : ℝ
  W : ℝ
  cold : 0 < t
  ordered : t < T
  intake : 0 < Q
  exhaust : 0 ≤ q
  delivered : 0 < W
  cyclic : W = Q - q
  entropy : 0 ≤ q/t - Q/T

theorem carnot (e : Engine) :
    e.W / e.Q ≤ 1 - e.t / e.T ∧
    (e.W / e.Q = 1 - e.t / e.T ↔ e.q / e.t = e.Q / e.T) := by
  have ht := e.cold
  have hT := ht.trans e.ordered
  have hQ := e.intake
  have h := e.entropy
  rw [e.cyclic]
  field_simp at h ⊢
  constructor
  · nlinarith
  · constructor <;> intro h' <;> nlinarith

theorem reversible :
    let e : Engine := ⟨2,1,2,1,1,by norm_num,by norm_num,by norm_num,
      by norm_num,by norm_num,by norm_num,by norm_num⟩
    e.W / e.Q = 1 - e.t / e.T := by
  exact (carnot _).2.mpr (by norm_num)

theorem ignoringExhaust :
    (2:ℝ) / 2 > 1 - 1/2 ∧ ¬ 0 ≤ (0:ℝ)/1 - 2/2 := by norm_num

end
end NyeStack.Balances
```
