# Consensus on finite networks

Fixed stochastic rows cover the edges of a finite connected graph. The synchronous clock needs positive self-weight. For asynchronous copying, a uniform listener samples a speaker from its row. Balanced weights and a finite opinion set give the voter probabilities. Results about paths require a process satisfying VoterPaths. Only the two-site coin model is realized here.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Algebra.BigOperators.Field
import Mathlib.Combinatorics.SimpleGraph.Connectivity.Connected
import Mathlib.MeasureTheory.MeasurableSpace.Instances
import Mathlib.MeasureTheory.Measure.Dirac.Basic
import Mathlib.MeasureTheory.Measure.Continuity
import Mathlib.MeasureTheory.Measure.Real
import Mathlib.MeasureTheory.Measure.Typeclasses.Probability
import Mathlib.Topology.Order.MonotoneConvergence
import Mathlib.Topology.Algebra.Order.Field
import Mathlib.Data.Fintype.Pi
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Positivity

namespace NyeStack.Averaging

open Filter Finset
open scoped Topology
noncomputable section

variable {V : Type*} [Fintype V]

/-- A finite probability law. Each instance fixes all probabilities before an update. -/
structure Law (V : Type*) [Fintype V] where
  weight : V → ℝ
  nonnegative : ∀ i, 0 ≤ weight i
  total : ∑ i, weight i = 1

def mean (w : Law V) (x : V → ℝ) : ℝ := ∑ i, w.weight i * x i

theorem meanConst (w : Law V) (c : ℝ) : mean w (fun _ => c) = c := by
  rw [mean, ← sum_mul, w.total, one_mul]

theorem meanMono (w : Law V) {x y : V → ℝ} (h : ∀ i, x i ≤ y i) : mean w x ≤ mean w y :=
  sum_le_sum (fun i _ => mul_le_mul_of_nonneg_left (h i) (w.nonnegative i))

theorem meanStrict (w : Law V) {x y : V → ℝ} (h : ∀ i, x i ≤ y i)
    {i : V} (hi : 0 < w.weight i) (he : x i < y i) : mean w x < mean w y :=
  sum_lt_sum (fun j _ => mul_le_mul_of_nonneg_left (h j) (w.nonnegative j))
    ⟨i, mem_univ _, mul_lt_mul_of_pos_left he hi⟩

theorem meanPositive (w : Law V) {x : V → ℝ} (h : ∀ i, 0 ≤ x i)
    {i : V} (hi : 0 < w.weight i) (he : 0 < x i) : 0 < mean w x :=
  (meanConst w 0).symm.trans_lt (meanStrict w (x := fun _ => 0) h hi he)

theorem meanAffine (w : Law V) (x : V → ℝ) (a b : ℝ) :
    mean w (fun i => a + x i * b) = a + mean w x * b := by
  simp only [mean, mul_add, sum_add_distrib, ← mul_assoc, ← sum_mul, w.total, one_mul]

def Covers (G : SimpleGraph V) (A : V → Law V) : Prop :=
  ∀ i j, G.Adj i j → 0 < (A i).weight j

def SelfWeight (A : V → Law V) : Prop := ∀ i, 0 < (A i).weight i

/-- One synchronous clock tick reads the entire preceding configuration. -/
def run (A : V → Law V) (x : V → ℝ) : ℕ → V → ℝ
  | 0 => x
  | n+1 => fun i => mean (A i) (run A x n)

def Consensus (A : V → Law V) (x : V → ℝ) : Prop :=
  ∃ L : ℝ, ∀ i, Tendsto (fun n => run A x n i) atTop (𝓝 L)

theorem runConst (A : V → Law V) (c : ℝ) (n : ℕ) : run A (fun _ => c) n = fun _ => c := by
  induction n with
  | zero => rfl
  | succ n ih => funext i; rw [run, ih]; exact meanConst _ _

theorem runMono (A : V → Law V) {x y : V → ℝ} (h : ∀ i, x i ≤ y i) (n : ℕ) :
    ∀ i, run A x n i ≤ run A y n i := by
  induction n with
  | zero => exact h
  | succ n ih => exact fun i => meanMono (A i) ih

theorem runShift (A : V → Law V) (x : V → ℝ) (n k : ℕ) :
    run A x (n + k) = run A (run A x n) k := by
  induction k with
  | zero => rfl
  | succ k ih => funext i; exact congrArg (mean (A i)) ih

theorem runAffine (A : V → Law V) (x : V → ℝ) (a b : ℝ) (n : ℕ) :
    run A (fun i => a + x i * b) n = fun i => a + run A x n i * b := by
  induction n with
  | zero => rfl
  | succ n ih => funext i; rw [run, ih]; exact meanAffine _ _ _ _

section Deterministic
variable [DecidableEq V] {G : SimpleGraph V} {A : V → Law V}

def pulse (i j : V) : ℝ := if j = i then 1 else 0

theorem pulseNonnegative (A : V → Law V) (i : V) (n : ℕ) :
    ∀ j, 0 ≤ run A (pulse i) n j := by
  have h := runMono A (x := fun _ => 0) (y := pulse i)
    (fun _ => by unfold pulse; split <;> simp) n
  rw [runConst] at h
  exact h

/-- A vertex's influence persists by self-weight and moves along each graph edge. -/
theorem influence (edges : Covers G A) (self : SelfWeight A) {i j : V} (p : G.Walk j i) :
    ∃ k, ∀ n ≥ k, 0 < run A (pulse i) n j := by
  induction p with
  | @nil i =>
    refine ⟨0, fun n _ => ?_⟩
    induction n with
    | zero => simp [run, pulse]
    | succ n ih => exact meanPositive (A i) (pulseNonnegative A i n) (self i) (ih (Nat.zero_le n))
  | @cons j v i adj _ ih =>
    obtain ⟨k, h⟩ := ih
    refine ⟨k + 1, ?_⟩
    rintro (_ | n) hn
    · exact (Nat.not_succ_le_zero _ hn).elim
    · exact meanPositive (A j) (pulseNonnegative A i n) (edges j v adj)
        (h n (Nat.le_of_succ_le_succ hn))

variable [Nonempty V]

def leastValue (x : V → ℝ) : ℝ :=
  x (Classical.choose (exists_min_image univ x univ_nonempty))

omit [DecidableEq V] in
theorem leastLe (x : V → ℝ) (i : V) : leastValue x ≤ x i :=
  (Classical.choose_spec (exists_min_image univ x univ_nonempty)).2 i (mem_univ _)

omit [DecidableEq V] in
theorem leLeast {x : V → ℝ} {a : ℝ} (h : ∀ i, a ≤ x i) : a ≤ leastValue x :=
  h _

theorem influenceAll (hc : G.Connected) (edges : Covers G A) (self : SelfWeight A) (i : V) :
    ∃ k, 0 < leastValue (run A (pulse i) k) := by
  have he : ∀ j, ∀ᶠ n in atTop, 0 < run A (pulse i) n j := by
    intro j
    obtain ⟨p⟩ := hc.preconnected j i
    exact eventually_atTop.2 (influence edges self p)
  obtain ⟨k, hk⟩ := (eventually_all.2 he).exists
  exact ⟨k, hk _⟩

omit [DecidableEq V] in
theorem leastIncreasing (A : V → Law V) (x : V → ℝ) :
    Monotone (fun n => leastValue (run A x n)) := by
  apply monotone_nat_of_le_succ
  intro n
  apply leLeast
  intro i
  exact (meanConst (A i) _).symm.trans_le (meanMono (A i) (leastLe (run A x n)))

omit [DecidableEq V] in
theorem leastBounded (A : V → Law V) (x : V → ℝ) :
    BddAbove (Set.range (fun n => leastValue (run A x n))) := by
  obtain ⟨i, _, hi⟩ := exists_max_image univ x univ_nonempty
  refine ⟨x i, ?_⟩
  rintro _ ⟨n, rfl⟩
  have h := runMono A (y := fun _ => x i) (fun j => hi j (mem_univ _)) n i
  rw [runConst] at h
  exact (leastLe _ i).trans h

theorem raisedFloor (A : V → Law V) (x : V → ℝ) (i : V) (n k : ℕ) :
    leastValue (run A x n) +
      leastValue (run A (pulse i) k) * (run A x n i - leastValue (run A x n)) ≤
      leastValue (run A x (n+k)) := by
  let a := leastValue (run A x n)
  let b := run A x n i - a
  have h : ∀ j, a + pulse i j * b ≤ run A x n j := by
    intro j
    by_cases e : j = i
    · subst j
      simp [pulse, b]
    · simpa [pulse, e] using (leastLe (run A x n) j)
  have hh := runMono A h k
  rw [runAffine, ← runShift] at hh
  exact leLeast (fun j => (add_le_add_right
    (mul_le_mul_of_nonneg_right (leastLe _ j) (sub_nonneg.mpr (leastLe _ i))) _).trans (hh j))

/-- Every coordinate is squeezed between the current minimum and a bound
obtained from one later minimum. There is no deadline in the conclusion. -/
theorem averagingConsensus (hc : G.Connected) (edges : Covers G A)
    (self : SelfWeight A) (x : V → ℝ) : Consensus A x := by
  let l := fun n => leastValue (run A x n)
  let L := ⨆ n, l n
  have hl : Tendsto l atTop (𝓝 L) := tendsto_atTop_ciSup (leastIncreasing A x) (leastBounded A x)
  refine ⟨L, fun i => ?_⟩
  obtain ⟨k, hk⟩ := influenceAll hc edges self i
  let c := leastValue (run A (pulse i) k)
  have hl' : Tendsto (fun n => l (n+k)) atTop (𝓝 L) := hl.comp (tendsto_add_atTop_nat k)
  have hu : Tendsto (fun n => l n + (l (n+k) - l n) / c) atTop (𝓝 L) := by
    simpa only [sub_self, zero_div, add_zero] using hl.add ((hl'.sub hl).div_const c)
  refine tendsto_of_tendsto_of_tendsto_of_le_of_le hl hu (fun n => leastLe _ i) ?_
  intro n
  change run A x n i ≤ l n + (l (n+k) - l n) / c
  have bound : l n + c * (run A x n i - l n) ≤ l (n+k) := raisedFloor A x i n k
  have h : run A x n i - l n ≤ (l (n+k) - l n) / c := by
    rw [le_div_iff₀ hk, mul_comm]
    exact le_sub_iff_add_le'.mpr bound
  exact sub_le_iff_le_add'.mp h

end Deterministic

/-- Detailed balance relates a row law to a positive vertex measure. -/
structure Balanced (A : V → Law V) (m : V → ℝ) : Prop where
  positive : ∀ i, 0 < m i
  balance : ∀ i j, m i * (A i).weight j = m j * (A j).weight i

section Neighborhoods
variable [DecidableEq V] (G : SimpleGraph V) [DecidableRel G.Adj]

def neighborhood (i : V) : Finset V := univ.filter (fun j => i = j ∨ G.Adj i j)

def volume (i : V) : ℝ := (neighborhood G i).card

theorem volumePositive (i : V) : 0 < volume G i := by
  have h : 0 < (neighborhood G i).card := card_pos.mpr ⟨i, by simp [neighborhood]⟩
  unfold volume
  exact_mod_cast h

/-- The vertex itself and each of its neighbors receive equal weight. -/
def uniform (i : V) : Law V where
  weight j := if j ∈ neighborhood G i then (volume G i)⁻¹ else 0
  nonnegative _ := by split; exact (inv_pos.mpr (volumePositive G i)).le; exact le_rfl
  total := by
    rw [← sum_filter]
    simp only [filter_mem_eq_inter, univ_inter, sum_const, nsmul_eq_mul]
    exact mul_inv_cancel₀ (volumePositive G i).ne'

theorem uniformStep (x : V → ℝ) (n : ℕ) (i : V) :
    run (uniform G) x (n+1) i =
      (∑ j ∈ neighborhood G i, run (uniform G) x n j) / volume G i := by
  change (∑ j, (if j ∈ neighborhood G i then (volume G i)⁻¹ else 0) *
    run (uniform G) x n j) = _
  simp only [ite_mul, zero_mul, ← sum_filter, filter_mem_eq_inter, univ_inter, ← mul_sum]
  rw [div_eq_mul_inv, mul_comm]

theorem uniformSelf : SelfWeight (uniform G) := by
  intro i
  simpa [uniform, neighborhood] using volumePositive G i

theorem uniformEdges : Covers G (uniform G) := by
  intro i j hij
  simpa [uniform, neighborhood, hij] using volumePositive G i

theorem uniformBalanced : Balanced (uniform G) (volume G) := by
  refine ⟨volumePositive G, fun i j => ?_⟩
  have he : j ∈ neighborhood G i ↔ i ∈ neighborhood G j := by
    simp only [neighborhood, mem_filter, mem_univ, true_and]
    exact or_congr eq_comm (G.adj_comm i j)
  by_cases h : j ∈ neighborhood G i
  · simp only [uniform, ite_eq_left h, ite_eq_left (he.mp h),
      mul_inv_cancel₀ (volumePositive G i).ne', mul_inv_cancel₀ (volumePositive G j).ne']
  · simp [uniform, h, mt he.mpr h]

theorem uniformConsensus [Nonempty V] (hc : G.Connected) (x : V → ℝ) :
    Consensus (uniform G) x :=
  averagingConsensus hc (uniformEdges G) (uniformSelf G) x

end Neighborhoods

def swap (i : Bool) : Law Bool where
  weight j := if i = j then 0 else 1
  nonnegative _ := by split <;> simp
  total := by cases i <;> simp

/-- A connected two-vertex network can oscillate if self-weight is dropped. -/
theorem oscillation : (SimpleGraph.completeGraph Bool).Connected ∧
    Covers (SimpleGraph.completeGraph Bool) swap ∧ ¬ SelfWeight swap ∧
    ¬ Consensus swap (pulse true) := by
  refine ⟨SimpleGraph.connected_top, ?_, ?_, ?_⟩
  · intro i j hij
    have ne : i ≠ j := hij.ne
    simp [swap, ne]
  · exact fun h => (lt_irrefl (0 : ℝ)) (by simpa [swap] using h true)
  · rintro ⟨L, h⟩
    have sep (n : ℕ) : |run swap (pulse true) n true - run swap (pulse true) n false| = 1 := by
      induction n with
      | zero => simp [run, pulse]
      | succ n ih =>
        rw [abs_sub_comm]
        simpa only [run, mean, swap, Fintype.sum_bool, ite_true, Bool.false_eq_true,
          Bool.true_eq_false, ite_false, zero_mul, one_mul, add_zero, zero_add] using ih
    have lim := ((h true).sub (h false)).abs
    have eq : (1 : ℝ) = 0 := by
      simpa using (tendsto_nhds_unique
        (show Tendsto (fun _ : ℕ => (1 : ℝ)) atTop (𝓝 1) from tendsto_const_nhds)
        (show Tendsto (fun _ : ℕ => (1 : ℝ)) atTop (𝓝 |L - L|) by simpa only [sep] using lim))
    exact one_ne_zero eq

theorem meanSub (w : Law V) (x y : V → ℝ) :
    mean w (fun i => x i - y i) = mean w x - mean w y := by
  simp only [mean, mul_sub, sum_sub_distrib]

theorem meanDiv (w : Law V) (x : V → ℝ) (c : ℝ) :
    mean w (fun i => x i / c) = mean w x / c := by
  simp only [mean, ← mul_div_assoc, sum_div]

theorem meanSum {B : Type*} [Fintype B] (w : Law V) (f : B → V → ℝ) :
    mean w (fun i => ∑ b, f b i) = ∑ b, mean w (f b) := by
  simp only [mean, mul_sum]
  exact sum_comm

theorem meanLimit (w : Law V) {x : ℕ → V → ℝ} {y : V → ℝ}
    (h : ∀ i, Tendsto (fun n => x n i) atTop (𝓝 (y i))) :
    Tendsto (fun n => mean w (x n)) atTop (𝓝 (mean w y)) := by
  unfold mean
  exact tendsto_finsetSum _ (fun i _ => tendsto_const_nhds.mul (h i))

section Sampling
variable [Nonempty V]

/-- One listener is uniform. Its row samples the speaker, including any self-loop. -/
def meeting (A : V → Law V) : Law (V × V) where
  weight e := (A e.1).weight e.2 / Fintype.card V
  nonnegative e := div_nonneg ((A e.1).nonnegative e.2) (by positivity)
  total := by
    rw [Fintype.sum_prod_type]
    simp only [← sum_div, Law.total, sum_const, card_univ, nsmul_eq_mul, mul_one]
    exact div_self (by positivity)

theorem meetingPositive {A : V → Law V} {i j : V} (h : 0 < (A i).weight j) :
    0 < (meeting A).weight (i,j) :=
  div_pos h (by positivity)

end Sampling

section Voting

variable {B : Type*} [DecidableEq B] {A : V → Law V} {m : V → ℝ}

def mark (b y : B) : ℝ := if y = b then 1 else 0

def score (m : V → ℝ) (b : B) (x : V → B) : ℝ := ∑ i, m i * mark b (x i)

def share (m : V → ℝ) (b : B) (x : V → B) : ℝ := score m b x / ∑ i, m i

variable [DecidableEq V]

/-- A single ordered meeting changes only the listener, the first coordinate. -/
def copy (x : V → B) (e : V × V) : V → B := Function.update x e.1 (x e.2)

theorem scoreChange (m : V → ℝ) (b : B) (x : V → B) (i j : V) :
    score m b (copy x (i,j)) = score m b x + m i * (mark b (x j) - mark b (x i)) := by
  unfold score
  calc
    _ = ∑ k, (m k * mark b (x k) + if k = i then
        m i * (mark b (x j) - mark b (x i)) else 0) := by
      apply sum_congr rfl
      intro k _
      by_cases e : k = i
      · subst k; simp [copy]; ring
      · simp [copy, e]
    _ = _ := by simp [sum_add_distrib]

variable [Nonempty V]

theorem scoreMean (bal : Balanced A m) (b : B) (x : V → B) :
    mean (meeting A) (fun e => score m b (copy x e)) = score m b x := by
  let delta := fun e : V × V => m e.1 * (mark b (x e.2) - mark b (x e.1))
  have anti : ∀ i j, (meeting A).weight (i,j) * delta (i,j) =
      -((meeting A).weight (j,i) * delta (j,i)) := by
    intro i j
    simp only [meeting, delta]
    calc
      _ = (m i * (A i).weight j) * (mark b (x j) - mark b (x i)) / Fintype.card V := by ring
      _ = _ := by rw [bal.balance i j]; ring
  have zero : mean (meeting A) delta = 0 := by
    have h : mean (meeting A) delta = -mean (meeting A) delta := by
      simp only [mean, Fintype.sum_prod_type, ← sum_neg_distrib]
      rw [sum_comm]
      exact sum_congr rfl (fun i _ => sum_congr rfl (fun j _ => anti j i))
    linarith
  have e : (fun e => score m b (copy x e)) = fun e => score m b x + delta e := by
    funext ⟨i,j⟩
    exact scoreChange m b x i j
  rw [e]
  simpa only [mul_one, zero, add_zero] using (meanAffine (meeting A) delta (score m b x) 1)

theorem shareMean (bal : Balanced A m) (b : B) (x : V → B) :
    mean (meeting A) (fun e => share m b (copy x e)) = share m b x := by
  unfold share
  rw [meanDiv, scoreMean bal]

omit [DecidableEq V] [Nonempty V] in
theorem shareNonnegative (bal : Balanced A m) (b : B) (x : V → B) :
    0 ≤ share m b x := by
  unfold share score
  exact div_nonneg (sum_nonneg (fun i _ =>
    mul_nonneg (bal.positive i).le (by unfold mark; split <;> simp)))
    (sum_nonneg (fun i _ => (bal.positive i).le))

omit [DecidableEq V] in
theorem shareAll (bal : Balanced A m) {b : B} {x : V → B} (h : ∀ i, x i = b) :
    share m b x = 1 := by
  have pos : 0 < ∑ i, m i := sum_pos (fun i _ => bal.positive i) univ_nonempty
  simpa [share, score, mark, h] using div_self pos.ne'

/-- Independent draws with replacement. Unanimity is absorbing, so this endpoint
probability also counts agreement on b by the stated deadline. -/
def deadline (A : V → Law V) (b : B) : ℕ → (V → B) → ℝ
  | 0, x => if ∀ i, x i = b then 1 else 0
  | n+1, x => mean (meeting A) (fun e => deadline A b n (copy x e))

omit [Fintype V] [DecidableEq B] [Nonempty V] in
theorem copyUnanimous {b : B} {x : V → B} (h : ∀ i, x i = b) (e : V × V) :
    ∀ i, copy x e i = b := by
  intro i
  by_cases hi : i = e.1
  · subst i; simp [copy, h]
  · simp [copy, hi, h]

theorem absorbing (A : V → Law V) {b : B} {x : V → B} (h : ∀ i, x i = b) (n : ℕ) :
    deadline A b n x = 1 := by
  induction n generalizing x with
  | zero => simp [deadline, h]
  | succ n ih =>
    have e : (fun e => deadline A b n (copy x e)) = fun _ => 1 :=
      funext (fun e => ih (copyUnanimous h e))
    rw [deadline, e, meanConst]

theorem deadlineNonnegative (A : V → Law V) (b : B) (n : ℕ) (x : V → B) :
    0 ≤ deadline A b n x := by
  induction n generalizing x with
  | zero => rw [deadline]; split <;> simp
  | succ n ih =>
    exact (meanConst (meeting A) 0).symm.trans_le
      (meanMono (meeting A) (x := fun _ => 0) (fun e => ih (copy x e)))

theorem deadlineMono (A : V → Law V) (b : B) (x : V → B) :
    Monotone (fun n => deadline A b n x) := by
  apply monotone_nat_of_le_succ
  intro n
  induction n generalizing x with
  | zero =>
    by_cases h : ∀ i, x i = b
    · rw [absorbing A h, absorbing A h]
    · simpa only [deadline, ite_eq_right h] using deadlineNonnegative A b 1 x
  | succ n ih =>
    exact meanMono (meeting A) (x := fun e => deadline A b n (copy x e))
      (y := fun e => deadline A b (n+1) (copy x e)) (fun e => ih (copy x e))

theorem deadlineBound (bal : Balanced A m) (b : B) (n : ℕ) (x : V → B) :
    deadline A b n x ≤ share m b x := by
  induction n generalizing x with
  | zero =>
    rw [deadline]
    split
    · rename_i h
      exact (shareAll bal h).ge
    · exact shareNonnegative bal b x
  | succ n ih =>
    rw [deadline]
    exact (meanMono (meeting A) (x := fun e => deadline A b n (copy x e))
      (y := fun e => share m b (copy x e)) (fun e => ih (copy x e))).trans_eq
      (shareMean bal b x)

/-- The probability of the increasing union of all finite-deadline events. -/
def eventual (A : V → Law V) (b : B) (x : V → B) : ℝ := ⨆ n, deadline A b n x

theorem deadlineLimit (bal : Balanced A m) (b : B) (x : V → B) :
    Tendsto (fun n => deadline A b n x) atTop (𝓝 (eventual A b x)) := by
  apply tendsto_atTop_ciSup (deadlineMono A b x)
  refine ⟨share m b x, ?_⟩
  rintro _ ⟨n,rfl⟩
  exact deadlineBound bal b n x

theorem eventualMean (bal : Balanced A m) (b : B) (x : V → B) :
    mean (meeting A) (fun e => eventual A b (copy x e)) = eventual A b x := by
  have h := meanLimit (meeting A) (x := fun n e => deadline A b n (copy x e))
    (y := fun e => eventual A b (copy x e)) (fun e => deadlineLimit bal b (copy x e))
  exact tendsto_nhds_unique h ((deadlineLimit bal b x).comp (tendsto_add_atTop_nat 1))

end Voting

section Absorption

variable {B : Type*} {G : SimpleGraph V} {A : V → Law V} {m : V → ℝ}

omit [Fintype V] in
theorem alongWalk {x : V → B} {b : B}
    (h : ∀ i j, G.Adj i j → x j = b → x i = b) {i j : V} (p : G.Walk i j) :
    x j = b → x i = b := by
  induction p with
  | nil => exact id
  | @cons i k j edge _ ih => exact fun hj => h i k edge (ih hj)

variable [Nonempty V] [DecidableEq V] [Fintype B] [DecidableEq B]

/-- Among maximizers of a harmonic function, choose one with maximal mass
of opinion b. A positive meeting across a disagreement would increase that mass. -/
theorem boundaryMaximum (hc : G.Connected) (edges : Covers G A) (bal : Balanced A m)
    (b : B) (f : (V → B) → ℝ)
    (harmonic : ∀ x, mean (meeting A) (fun e => f (copy x e)) = f x)
    (all : ∀ x, (∀ i, x i = b) → f x ≤ 0)
    (absent : ∀ x, (∀ i, x i ≠ b) → f x ≤ 0) (x : V → B) : f x ≤ 0 := by
  classical
  let nonempty : Nonempty (V → B) := ⟨x⟩
  obtain ⟨z, _, hz⟩ := exists_max_image univ f univ_nonempty
  let best := univ.filter (fun y => f y = f z)
  obtain ⟨y, hy, hy'⟩ := exists_max_image best (score m b) ⟨z, by simp [best]⟩
  have eq : f y = f z := (mem_filter.mp hy).2
  have upper : ∀ w, f w ≤ f y := fun w => (hz w (mem_univ _)).trans_eq eq.symm
  have stays (e : V × V) (he : 0 < (meeting A).weight e) : f (copy y e) = f y := by
    refine le_antisymm (upper _) ?_
    by_contra! lt
    have strict := meanStrict (meeting A) (x := fun e => f (copy y e))
      (y := fun _ => f y) (fun _ => upper _) he lt
    rw [meanConst, harmonic] at strict
    exact strict.false
  have step : ∀ i j, G.Adj i j → y j = b → y i = b := by
    intro i j adj hj
    by_contra hi
    have e := stays (i,j) (meetingPositive (edges i j adj))
    have member : copy y (i,j) ∈ best := mem_filter.mpr ⟨mem_univ _, e.trans eq⟩
    have bound := hy' (copy y (i,j)) member
    rw [scoreChange] at bound
    simp only [mark, hj, ite_true, ite_eq_right hi, sub_zero, mul_one] at bound
    linarith [bal.positive i]
  refine (upper x).trans ?_
  by_cases hyb : ∃ j, y j = b
  · obtain ⟨j, hj⟩ := hyb
    apply all
    intro i
    obtain ⟨p⟩ := hc.preconnected i j
    exact alongWalk step p hj
  · exact absent y (fun i h => hyb ⟨i,h⟩)

/-- Exact probability of eventual agreement on b for the asynchronous voter chain. -/
theorem voterShare (hc : G.Connected) (edges : Covers G A) (bal : Balanced A m)
    (b : B) (x : V → B) : eventual A b x = share m b x := by
  refine le_antisymm
    (le_of_tendsto (deadlineLimit bal b x) (Eventually.of_forall (fun n => deadlineBound bal b n x)))
    (sub_nonpos.mp ?_)
  apply boundaryMaximum hc edges bal b (fun y => share m b y - eventual A b y) _ _ _ x
  · intro y
    rw [meanSub, shareMean bal, eventualMean bal]
  · intro y hy
    have one : eventual A b y = 1 := by
      apply tendsto_nhds_unique (deadlineLimit bal b y)
      simpa only [absorbing A hy] using
        (show Tendsto (fun _ : ℕ => (1 : ℝ)) atTop (𝓝 1) from tendsto_const_nhds)
    rw [one, shareAll bal hy, sub_self]
  · intro y hy
    have nonneg := ge_of_tendsto (deadlineLimit bal b y)
      (Eventually.of_forall (fun n => deadlineNonnegative A b n y))
    have zero : share m b y = 0 := by simp [share, score, mark, hy]
    exact sub_nonpos.mpr (zero.trans_le nonneg)

omit [DecidableEq V] [Nonempty V] in
theorem shareSum (m : V → ℝ) (x : V → B) (hm : 0 < ∑ i, m i) :
    ∑ b, share m b x = 1 := by
  simp only [share, score, ← sum_div]
  rw [sum_comm]
  simpa [mark] using div_self hm.ne'

/-- The total probability of having reached any unanimous state by time n. -/
def agreedBy (A : V → Law V) (x : V → B) (n : ℕ) : ℝ := ∑ b, deadline A b n x

theorem almostSureConsensus (hc : G.Connected) (edges : Covers G A) (bal : Balanced A m)
    (x : V → B) : Tendsto (agreedBy A x) atTop (𝓝 1) := by
  have total := shareSum m x (sum_pos (fun i _ => bal.positive i) univ_nonempty)
  rw [← total]
  apply tendsto_finsetSum
  intro b _
  rw [← voterShare hc edges bal b x]
  exact deadlineLimit bal b x

theorem deadlineStep (A : V → Law V) (x : V → B) (n : ℕ) :
    agreedBy A x (n+1) = mean (meeting A) (fun e => agreedBy A (copy x e) n) := by
  unfold agreedBy
  simp only [deadline, meanSum]

theorem agreedBound (bal : Balanced A m) (x : V → B) (n : ℕ) :
    agreedBy A x n ≤ 1 :=
  (sum_le_sum (fun b _ => deadlineBound bal b n x)).trans_eq
    (shareSum m x (sum_pos (fun i _ => bal.positive i) univ_nonempty))

/-- A mixed profile can still be mixed at any fixed deadline by sampling a self-loop. -/
theorem noSureDeadline (self : SelfWeight A) (bal : Balanced A m)
    (x : V → B) (mixed : ¬∃ b, ∀ i, x i = b) (n : ℕ) : agreedBy A x n < 1 := by
  induction n with
  | zero =>
    have e : ∀ b, ¬∀ i, x i = b := fun b h => mixed ⟨b,h⟩
    simp [agreedBy, deadline, e]
  | succ n ih =>
    obtain ⟨i⟩ := ‹Nonempty V›
    have same : copy x (i,i) = x := by simp [copy]
    rw [deadlineStep]
    exact (meanStrict (meeting A) (x := fun e => agreedBy A (copy x e) n) (y := fun _ => 1)
      (fun e => agreedBound bal _ n) (meetingPositive (self i))
      (by rw [same]; exact ih)).trans_eq (meanConst _ _)

theorem uniformVoter (G : SimpleGraph V) [DecidableRel G.Adj]
    (hc : G.Connected) (b : B) (x : V → B) :
    eventual (uniform G) b x = share (volume G) b x :=
  voterShare hc (uniformEdges G) (uniformBalanced G) b x

theorem asymptoticOnly (G : SimpleGraph V) [DecidableRel G.Adj]
    (hc : G.Connected) (x : V → B) (mixed : ¬∃ b, ∀ i, x i = b) :
    Tendsto (agreedBy (uniform G) x) atTop (𝓝 1) ∧
      ∀ n, agreedBy (uniform G) x n < 1 :=
  ⟨almostSureConsensus hc (uniformEdges G) (uniformBalanced G) x,
    noSureDeadline (uniformSelf G) (uniformBalanced G) x mixed⟩

end Absorption

section Joint
variable {G : SimpleGraph V} {A : V → Law V} {m : V → ℝ}

theorem conserved (bal : Balanced A m) (x : V → ℝ) (n : ℕ) :
    ∑ i, m i * run A x n i = ∑ i, m i * x i := by
  induction n with
  | zero => rfl
  | succ n ih =>
    refine Eq.trans ?_ ih
    simp only [run, mean, mul_sum, ← mul_assoc]
    rw [sum_comm]
    apply sum_congr rfl
    intro i _
    calc
      _ = ∑ j, m i * (A i).weight j * run A x n i :=
        sum_congr rfl (fun j _ => by rw [bal.balance j i])
      _ = _ := by rw [← sum_mul, ← mul_sum, Law.total, mul_one]

variable [DecidableEq V] [Nonempty V]

theorem weightedLimit (hc : G.Connected) (edges : Covers G A) (self : SelfWeight A)
    (bal : Balanced A m) (x : V → ℝ) (i : V) :
    Tendsto (fun n => run A x n i) atTop (𝓝 ((∑ j, m j * x j) / ∑ j, m j)) := by
  obtain ⟨L, h⟩ := averagingConsensus hc edges self x
  have sums : Tendsto (fun n => ∑ j, m j * run A x n j) atTop (𝓝 (∑ j, m j * L)) :=
    tendsto_finsetSum _ (fun j _ => tendsto_const_nhds.mul (h j))
  have eq : ∑ j, m j * x j = (∑ j, m j) * L := by
    rw [sum_mul]
    refine tendsto_nhds_unique ?_ sums
    simpa only [conserved bal] using
      (show Tendsto (fun _ : ℕ => ∑ j, m j * x j) atTop (𝓝 (∑ j, m j * x j))
        from tendsto_const_nhds)
  have pos : 0 < ∑ j, m j := sum_pos (fun j _ => bal.positive j) univ_nonempty
  rw [eq, mul_comm, mul_div_cancel_right₀ _ pos.ne']
  exact h i

/-- The two clocks yield the same number under a common balanced row law.
One limit is a real value and the other is a probability of an absorbing event. -/
theorem sharedLimit {B : Type*} [Fintype B] [DecidableEq B] (hc : G.Connected)
    (edges : Covers G A) (self : SelfWeight A) (bal : Balanced A m)
    (x : V → B) (b : B) (i : V) :
    Tendsto (fun n => run A (fun j => mark b (x j)) n i) atTop (𝓝 (eventual A b x)) := by
  rw [voterShare hc edges bal]
  exact weightedLimit hc edges self bal _ i

end Joint

section StandardVoter
variable (G : SimpleGraph V) [DecidableRel G.Adj]

theorem volumeDegree [DecidableEq V] (i : V) : volume G i = (G.degree i : ℝ) + 1 := by
  have he : neighborhood G i = insert i (G.neighborFinset i) := by
    ext j
    simp [neighborhood, eq_comm]
  rw [volume, he, card_insert_of_notMem (by simp), G.card_neighborFinset_eq_degree,
    Nat.cast_add, Nat.cast_one]

variable [Nontrivial V]

/-- The ordinary asynchronous node voter chooses a neighbor uniformly,
excluding the listener. A nontrivial connected graph has no isolated vertex. -/
def neighborVote (hc : G.Connected) (i : V) : Law V where
  weight j := if G.Adj i j then (G.degree i : ℝ)⁻¹ else 0
  nonnegative _ := by split <;> positivity
  total := by
    have he : univ.filter (G.Adj i) = G.neighborFinset i := by ext j; simp
    rw [← sum_filter, he, sum_const, G.card_neighborFinset_eq_degree, nsmul_eq_mul]
    have pos := hc.preconnected.degree_pos_of_nontrivial i
    exact mul_inv_cancel₀ (by positivity)

theorem neighborEdges (hc : G.Connected) : Covers G (neighborVote G hc) := by
  intro i j hij
  have pos := hc.preconnected.degree_pos_of_nontrivial i
  simp only [neighborVote, ite_eq_left hij]
  positivity

theorem degreeBalance (hc : G.Connected) :
    Balanced (neighborVote G hc) (fun i => (G.degree i : ℝ)) := by
  have pos (i : V) : 0 < (G.degree i : ℝ) := by exact_mod_cast hc.preconnected.degree_pos_of_nontrivial i
  refine ⟨pos, fun i j => ?_⟩
  by_cases e : G.Adj i j
  · simp only [neighborVote, ite_eq_left e, ite_eq_left e.symm, mul_inv_cancel₀ (pos i).ne',
      mul_inv_cancel₀ (pos j).ne']
  · simp [neighborVote, e, mt (G.adj_comm i j).mpr e]

theorem degreeWeightedVoter [DecidableEq V] {B : Type*} [Fintype B] [DecidableEq B]
    (hc : G.Connected) (b : B) (x : V → B) :
    eventual (neighborVote G hc) b x =
      (∑ i, (G.degree i : ℝ) * mark b (x i)) / ∑ i, (G.degree i : ℝ) :=
  voterShare hc (neighborEdges G hc) (degreeBalance G hc) b x

end StandardVoter

section PathEvents

open MeasureTheory

variable {Ω B : Type*} [MeasurableSpace Ω] [Nonempty V] [DecidableEq V]
  {A : V → Law V} {P : Measure Ω} {X : (V → B) → ℕ → Ω → (V → B)}

/-- An implementation on a probability space supplies the initial state, actual
copy updates, measurable cylinders and the first-step law for arbitrary state sets. -/
structure VoterPaths (A : V → Law V) (P : Measure Ω) (X : (V → B) → ℕ → Ω → (V → B)) :
    Prop where
  start : ∀ x ω, X x 0 ω = x
  step : ∀ x n ω, ∃ e, X x (n+1) ω = copy (X x n ω) e
  cylinder : ∀ x n (S : Set (V → B)), MeasurableSet {ω | X x n ω ∈ S}
  first : ∀ x n (S : Set (V → B)), P.real {ω | X x (n+1) ω ∈ S} =
    mean (meeting A) (fun e => P.real {ω | X (copy x e) n ω ∈ S})

theorem persists (law : VoterPaths A P X) (x : V → B) (ω : Ω) (n : ℕ) (b : B)
    (h : ∀ i, X x n ω i = b) : ∀ k ≥ n, ∀ i, X x k ω i = b := by
  intro k hk
  induction k, hk using Nat.le_induction with
  | base => exact h
  | succ k _ ih =>
    obtain ⟨e,he⟩ := law.step x k ω
    rw [he]
    exact copyUnanimous ih e

variable [IsProbabilityMeasure P] [DecidableEq B]

theorem chosenCylinder (law : VoterPaths A P X) (b : B) (x : V → B) (n : ℕ) :
    P.real {ω | ∀ i, X x n ω i = b} = deadline A b n x := by
  induction n generalizing x with
  | zero =>
    by_cases h : ∀ i, x i = b <;> simp [law.start, deadline, h, Measure.real]
  | succ n ih =>
    exact (law.first x n {y | ∀ i, y i = b}).trans
      (congrArg (mean (meeting A)) (funext (fun e => ih (copy x e))))

variable [Fintype B] {G : SimpleGraph V} {m : V → ℝ}

theorem chosenEvent (law : VoterPaths A P X) (hc : G.Connected) (edges : Covers G A)
    (bal : Balanced A m) (b : B) (x : V → B) :
    P.real {ω | ∃ n, ∀ i, X x n ω i = b} = share m b x := by
  let T := fun n => {ω | ∀ i, X x n ω i = b}
  have inc : Monotone T := monotone_nat_of_le_succ
    (fun n ω h => persists law x ω n b h (n+1) (Nat.le_succ n))
  have lim : Tendsto (fun n => P.real (T n)) atTop (𝓝 (P.real (⋃ n, T n))) :=
    (ENNReal.tendsto_toReal (measure_ne_top P _)).comp (tendsto_measure_iUnion_atTop inc)
  have un : {ω | ∃ n, ∀ i, X x n ω i = b} = ⋃ n, T n := by ext; simp [T]
  rw [un, ← voterShare hc edges bal]
  refine tendsto_nhds_unique lim ?_
  exact (deadlineLimit bal b x).congr'
    (Eventually.of_forall (fun n => (chosenCylinder law b x n).symm))

theorem unanimousCylinder (law : VoterPaths A P X) (x : V → B) (n : ℕ) :
    P.real {ω | ∃ b, ∀ i, X x n ω i = b} = agreedBy A x n := by
  induction n generalizing x with
  | zero =>
    by_cases mix : ∃ b, ∀ i, x i = b
    · obtain ⟨b,hb⟩ := mix
      simp [law.start, hb, agreedBy, deadline, Measure.real]
    · have h : ∀ b, ¬∀ i, x i = b := fun b h => mix ⟨b,h⟩
      simp [law.start, agreedBy, deadline, h, Measure.real]
  | succ n ih =>
    rw [deadlineStep]
    exact (law.first x n {y | ∃ b, ∀ i, y i = b}).trans
      (congrArg (mean (meeting A)) (funext (fun e => ih (copy x e))))

/-- The hitting time may depend on the sampled history. From that time on the
same opinion remains unanimous almost surely. -/
theorem permanentAgreement (law : VoterPaths A P X) (hc : G.Connected) (edges : Covers G A)
    (bal : Balanced A m) (x : V → B) :
    ∀ᵐ ω ∂P, ∃ (n : ℕ) (b : B), ∀ k ≥ n, ∀ i, X x k ω i = b := by
  let T := fun n => {ω | ∃ b, ∀ i, X x n ω i = b}
  have inc : Monotone T := by
    intro n k hk ω h
    obtain ⟨b,hb⟩ := h
    exact ⟨b,persists law x ω n b hb k hk⟩
  have lim : Tendsto (fun n => P.real (T n)) atTop (𝓝 (P.real (⋃ n, T n))) :=
    (ENNReal.tendsto_toReal (measure_ne_top P _)).comp (tendsto_measure_iUnion_atTop inc)
  have total : P.real (⋃ n, T n) = 1 := tendsto_nhds_unique lim
    ((almostSureConsensus hc edges bal x).congr'
      (Eventually.of_forall (fun n => (unanimousCylinder law x n).symm)))
  have ms : MeasurableSet (⋃ n, T n) :=
    MeasurableSet.iUnion (fun n => law.cylinder x n {y | ∃ b, ∀ i, y i = b})
  have hp : P (⋃ n, T n) = 1 := by
    rw [← ENNReal.ofReal_toReal (measure_ne_top P _)]
    exact (congrArg ENNReal.ofReal total).trans ENNReal.ofReal_one
  have hit : ∀ᵐ ω ∂P, ω ∈ ⋃ n, T n := (mem_ae_iff_prob_eq_one ms).mpr hp
  apply hit.mono
  intro ω h
  obtain ⟨n,b,hb⟩ := Set.mem_iUnion.mp h
  exact ⟨n,b,persists law x ω n b hb⟩

end PathEvents

theorem swapBalanced : Balanced swap (fun _ => 1) := by
  refine ⟨fun _ => zero_lt_one, fun i j => ?_⟩
  cases i <;> cases j <;> simp [swap]

/-- The identical swap rows give a periodic synchronous trajectory and
an asynchronous voter process with a fair winner. -/
theorem differentClocks : ¬ Consensus swap (pulse true) ∧
    eventual swap true (id : Bool → Bool) = 1 / 2 := by
  refine ⟨oscillation.2.2.2, ?_⟩
  rw [voterShare oscillation.1 oscillation.2.1 swapBalanced]
  norm_num [share, score, mark, Fintype.sum_bool]

theorem mixedPair :
    Tendsto (agreedBy (uniform (SimpleGraph.completeGraph Bool)) (id : Bool → Bool))
      atTop (𝓝 1) ∧
    ∀ n, agreedBy (uniform (SimpleGraph.completeGraph Bool)) (id : Bool → Bool) n < 1 := by
  apply asymptoticOnly _ SimpleGraph.connected_top
  rintro ⟨b,h⟩
  exact Bool.false_ne_true ((h false).trans (h true).symm)

section TwoSites
open MeasureTheory
open scoped ENNReal

/-- On two vertices without self-loops the first speaker fixes every future vote. -/
def coin : Measure Bool :=
  (2 : ℝ≥0∞)⁻¹ • (Measure.dirac true + Measure.dirac false)

theorem coinProbability : IsProbabilityMeasure coin := by
  constructor
  simp [coin, smul_eq_mul, ENNReal.inv_two_add_inv_two]

theorem coinEvent (S : Set Bool) :
    coin.real S = (S.indicator 1 true + S.indicator 1 false) / 2 := by
  classical
  by_cases h : true ∈ S <;> by_cases k : false ∈ S <;>
    norm_num [coin, Measure.real, smul_eq_mul,
      Set.indicator, h, k, ENNReal.toReal_add, div_eq_mul_inv]

def twoSitePath {B : Type*} (x : Bool → B) : ℕ → Bool → Bool → B
  | 0, _ => x
  | _+1, speaker => fun _ => x speaker

theorem twoSiteLaw {B : Type*} : VoterPaths swap coin (twoSitePath (B := B)) := by
  classical
  refine ⟨fun _ _ => rfl, ?_, ?_, ?_⟩
  · intro x n ω
    cases n with
    | zero =>
      refine ⟨(!ω,ω), ?_⟩
      funext j
      cases ω <;> cases j <;> simp [copy, twoSitePath]
    | succ n => exact ⟨(ω,ω), by simp [copy, twoSitePath]⟩
  · exact fun _ _ _ => MeasurableSet.of_discrete
  · intro x n S
    have left : copy x (true,false) = fun _ => x false := by
      funext i; cases i <;> simp [copy]
    have right : copy x (false,true) = fun _ => x true := by
      funext i; cases i <;> simp [copy]
    have stable (b : B) (ω : Bool) :
        twoSitePath (fun _ => b) n ω = fun _ => b := by cases n <;> rfl
    have evolves (ω : Bool) : twoSitePath x (n+1) ω = fun _ => x ω := rfl
    simp [coinEvent, mean, Fintype.sum_prod_type, meeting, swap, left, right, stable,
      evolves, Set.indicator]
    split_ifs <;> norm_num

theorem coinWinner :
    coin.real {ω | ∃ n, ∀ i, twoSitePath (id : Bool → Bool) n ω i = true} = 1 / 2 := by
  let prob : IsProbabilityMeasure coin := coinProbability
  rw [chosenEvent twoSiteLaw oscillation.1 oscillation.2.1 swapBalanced]
  norm_num [share, score, mark, Fintype.sum_bool]

end TwoSites

end
end NyeStack.Averaging
```
