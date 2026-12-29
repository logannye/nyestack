# Greedy shortest paths

Directed finite graphs with nonnegative weights in a linearly ordered additive commutative monoid with monotone addition. The distance specification requires an attaining walk, a lower bound over all walks and an exact account of unreachable vertices. The procedure returns labels.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Algebra.Order.Group.Int
import Mathlib.Algebra.Order.Monoid.WithTop
import Mathlib.Data.Fintype.Card
import Mathlib.Data.List.MinMax

namespace NyeStack.Shortest

variable {V W : Type*} [AddCommMonoid W]

/-- A directed edge has its finite cost or ⊤ for absence. A walk can revisit a vertex. -/
inductive Walk (g : V → V → WithTop W) (s : V) : V → W → Prop
  | start : Walk g s s 0
  | extend {x y : V} {a w : W} : Walk g s x a → g x y = ↑w → Walk g s y (a + w)

variable [LinearOrder W] {g : V → V → WithTop W} {s : V}

def Nonnegative (g : V → V → WithTop W) : Prop :=
  ∀ x y (w : W), g x y = ↑w → 0 ≤ w

/-- Each finite answer must be attained and globally minimal. -/
def Distances (g : V → V → WithTop W) (s : V) (d : V → WithTop W) : Prop :=
  ∀ v, (d v = ⊤ ↔ ¬ ∃ a, Walk g s v a) ∧
    ∀ a : W, d v = ↑a ↔ Walk g s v a ∧ ∀ b, Walk g s v b → a ≤ b

/-- The unsettled list is allowed to contain duplicates. -/
structure Frontier (g : V → V → WithTop W) (s : V)
    (pending : List V) (d : V → WithTop W) : Prop where
  realized : ∀ v (a : W), d v = ↑a → Walk g s v a
  source : d s ≤ ↑(0 : W)
  settled : ∀ v, v ∉ pending → ∀ a, Walk g s v a → d v ≤ ↑a
  crossing : ∀ x, x ∉ pending → ∀ y, y ∈ pending → ∀ w : W, g x y = ↑w → d y ≤ d x + ↑w

variable {pending : List V} {d : V → WithTop W} {u : V}

/-- A finite candidate obtained through an edge also has a witness. -/
theorem extendLabel (h : Frontier g s pending d) {v : V} {a : W}
    (ha : d u + g u v = ↑a) : Walk g s v a := by
  cases hu : d u using WithTop.recTopCoe with
  | top => rw [hu, WithTop.top_add] at ha; exact (WithTop.top_ne_coe ha).elim
  | coe b =>
    cases hw : g u v using WithTop.recTopCoe with
    | top => rw [hw, WithTop.add_top] at ha; exact (WithTop.top_ne_coe ha).elim
    | coe w =>
      rw [hu, hw, ← WithTop.coe_add, WithTop.coe_inj] at ha
      exact ha ▸ Walk.extend (h.realized u b hu) hw

/-- Induction follows the walk to its last edge. An unsettled predecessor suffices
by nonnegativity. A settled one already supplied a candidate across the cut. -/
theorem selectedBound [IsOrderedAddMonoid W] (hg : Nonnegative g)
    (h : Frontier g s pending d) (pick : u ∈ pending.argmin d)
    {v : V} {a : W} (p : Walk g s v a) : v ∈ pending → d u ≤ ↑a := by
  induction p with
  | start => exact fun hs => (List.le_of_mem_argmin hs pick).trans h.source
  | @extend x y a w q e ih =>
    intro hy
    by_cases hx : x ∈ pending
    · exact (ih hx).trans (WithTop.coe_le_coe.mpr (le_add_of_nonneg_right (hg x y w e)))
    · rw [WithTop.coe_add]
      exact (List.le_of_mem_argmin hy pick).trans
        ((h.crossing x hx y hy w e).trans (add_le_add (h.settled x hx a q) le_rfl))

theorem finish (h : Frontier g s [] d) : Distances g s d := by
  intro v
  have lower := h.settled v (by simp)
  refine ⟨⟨?_, ?_⟩, fun a => ⟨?_, ?_⟩⟩
  · rintro ht ⟨a, p⟩
    exact (WithTop.coe_lt_top a).not_ge (ht ▸ lower a p)
  · intro noWalk
    by_contra ht
    obtain ⟨a, ha⟩ := WithTop.ne_top_iff_exists.mp ht
    exact noWalk ⟨a, h.realized v a ha.symm⟩
  · intro ha
    refine ⟨h.realized v a ha, fun b p => WithTop.coe_le_coe.mp ?_⟩
    exact ha ▸ lower b p
  · rintro ⟨p, least⟩
    refine le_antisymm (lower a p) ?_
    have ht := (lt_of_le_of_lt (lower a p) (WithTop.coe_lt_top a)).ne
    obtain ⟨b, hb⟩ := WithTop.ne_top_iff_exists.mp ht
    rw [← hb]
    exact WithTop.coe_le_coe.mpr (least b (h.realized v b hb.symm))

variable [DecidableEq V]

def remaining (pending : List V) (u : V) : List V :=
  pending.filter (fun v => decide (v ≠ u))

theorem memRemaining {v : V} : v ∈ remaining pending u ↔ v ∈ pending ∧ v ≠ u := by
  simp [remaining]

def relax (g : V → V → WithTop W) (rest : List V) (d : V → WithTop W) (u : V) :
    V → WithTop W :=
  let du := d u
  fun v => if v ∈ rest then min (d v) (du + g u v) else d v

def rounds (g : V → V → WithTop W) : ℕ → List V → (V → WithTop W) → V → WithTop W
  | 0, _, d => d
  | n + 1, todo, d =>
    match todo.argmin d with
    | none => d
    | some u =>
      let rest := remaining todo u
      rounds g n rest (relax g rest d u)

/-- The first minimum in the enumeration wins ties. Settle at most one vertex per round. -/
def dijkstra (g : V → V → WithTop W) (s : V) (vertices : List V) : V → WithTop W :=
  rounds g vertices.length vertices (fun v => if v = s then ↑(0 : W) else ⊤)

theorem relaxLe (g : V → V → WithTop W) (rest : List V) (d : V → WithTop W) (u v : V) :
    relax g rest d u v ≤ d v := by
  by_cases hv : v ∈ rest
  · simpa only [relax, ite_eq_left hv] using (min_le_left (d v) (d u + g u v))
  · simp [relax, hv]

theorem advance [IsOrderedAddMonoid W] (hg : Nonnegative g)
    (h : Frontier g s pending d) (pick : u ∈ pending.argmin d) :
    Frontier g s (remaining pending u) (relax g (remaining pending u) d u) := by
  refine ⟨?_, (relaxLe _ _ _ _ _).trans h.source, ?_, ?_⟩
  · intro v a hv
    by_cases hr : v ∈ remaining pending u
    · simp only [relax, ite_eq_left hr] at hv
      rcases min_choice (d v) (d u + g u v) with hl | hl
      · exact h.realized v a (hl.symm.trans hv)
      · exact extendLabel h (hl.symm.trans hv)
    · exact h.realized v a (by simpa [relax, hr] using hv)
  · intro v hv a p
    refine (relaxLe _ _ _ _ _).trans ?_
    by_cases hp : v ∈ pending
    · have e : v = u := by
        by_contra ne
        exact hv (memRemaining.mpr ⟨hp, ne⟩)
      rw [e]
      exact selectedBound hg h pick p hp
    · exact h.settled v hp a p
  · intro x hx y hy w e
    have keep : relax g (remaining pending u) d u x = d x := by simp [relax, hx]
    rw [keep]
    by_cases he : x = u
    · subst x
      simp only [relax, ite_eq_left hy, e]
      exact min_le_right _ _
    · have old : x ∉ pending := fun hp => hx (memRemaining.mpr ⟨hp, he⟩)
      exact (relaxLe _ _ _ _ _).trans (h.crossing x old y (memRemaining.mp hy).1 w e)

theorem roundsCorrect [IsOrderedAddMonoid W] (hg : Nonnegative g) (n : ℕ)
    (fuel : pending.length ≤ n) (h : Frontier g s pending d) :
    Distances g s (rounds g n pending d) := by
  induction n generalizing pending d with
  | zero =>
    have he : pending = [] := List.length_eq_zero_iff.mp (Nat.eq_zero_of_le_zero fuel)
    subst pending
    exact finish h
  | succ n ih =>
    cases hp : pending.argmin d with
    | none =>
      have he : pending = [] := List.argmin_eq_none.mp hp
      rw [rounds, hp]
      exact finish (he ▸ h)
    | some u =>
      have pick : u ∈ pending.argmin d := hp
      have dec : (remaining pending u).length < pending.length :=
        List.length_filter_lt_length_iff_exists.mpr ⟨u, List.argmin_mem pick, by simp⟩
      rw [rounds, hp]
      exact ih (Nat.le_of_lt_succ (dec.trans_le fuel)) (advance hg h pick)

theorem dijkstraCorrect [IsOrderedAddMonoid W] (hg : Nonnegative g) (s : V)
    (vertices : List V) (cover : ∀ v, v ∈ vertices) :
    Distances g s (dijkstra g s vertices) := by
  apply roundsCorrect hg _ le_rfl
  refine ⟨?_, by simp, ?_, ?_⟩
  · intro v a ha
    by_cases hv : v = s
    · subst v
      rw [ite_eq_left rfl, WithTop.coe_inj] at ha
      exact ha ▸ Walk.start
    · simp [hv] at ha
  · exact fun v hv => (hv (cover v)).elim
  · exact fun v hv => (hv (cover v)).elim

theorem finiteCorrect [Fintype V] [IsOrderedAddMonoid W] (hg : Nonnegative g) (s : V) :
    Distances g s (dijkstra g s Finset.univ.toList) :=
  dijkstraCorrect hg s _ (fun v => Finset.mem_toList.mpr (Finset.mem_univ v))

/-- Changing enumeration and tie order leaves all distances invariant. -/
theorem enumerationIndependent [IsOrderedAddMonoid W] (hg : Nonnegative g) (s : V)
    {xs ys : List V} (hx : ∀ v, v ∈ xs) (hy : ∀ v, v ∈ ys) :
    dijkstra g s xs = dijkstra g s ys := by
  funext v
  have x := dijkstraCorrect hg s xs hx v
  have y := dijkstraCorrect hg s ys hy v
  cases hv : dijkstra g s xs v using WithTop.recTopCoe with
  | top => exact (y.1.mpr (x.1.mp hv)).symm
  | coe a => exact ((y.2 a).mpr ((x.2 a).mp hv)).symm

/-- Two ways from 0 to 1, directly or via 2. Vertex 3 is isolated. -/
def fork (a b w : ℤ) (x y : Fin 4) : WithTop ℤ :=
  if x = 0 ∧ y = 1 then ↑a
  else if x = 0 ∧ y = 2 then ↑b
  else if x = 2 ∧ y = 1 then ↑w
  else ⊤

theorem exampleNonnegative : Nonnegative (fork 3 1 0) := by
  intro x y w e
  unfold fork at e
  split_ifs at e <;> simp only [WithTop.coe_inj, WithTop.top_ne_coe] at e
  all_goals subst w; decide

/-- The route via 2 improves a direct edge. The duplicate 2 contributes no extra round. -/
theorem exampleRun :
    dijkstra (fork 3 1 0) 0 [1,2,2,3,0] 1 = ↑(1 : ℤ) ∧
    dijkstra (fork 3 1 0) 0 [1,2,2,3,0] 3 = ⊤ := by decide

theorem exampleMinimum :
    (Walk (fork 3 1 0) 0 1 1 ∧ ∀ b, Walk (fork 3 1 0) 0 1 b → 1 ≤ b) ∧
    ¬ ∃ a, Walk (fork 3 1 0) 0 3 a := by
  have h := dijkstraCorrect exampleNonnegative 0 [1,2,2,3,0] (by decide)
  exact ⟨((h 1).2 1).mp exampleRun.1, (h 3).1.mp exampleRun.2⟩

theorem tiedRun :
    dijkstra (fork 1 1 0) 0 [0,1,2,3] 1 = ↑(1 : ℤ) ∧
    dijkstra (fork 1 1 0) 0 [0,2,1,3] 1 = ↑(1 : ℤ) := by decide

/-- A negative edge can improve a vertex after it has been settled, even in an acyclic graph. -/
theorem negativeEdge :
    dijkstra (fork 1 2 (-2)) 0 [0,1,2,3] 1 = ↑(1 : ℤ) ∧
    Walk (fork 1 2 (-2)) 0 1 0 ∧
    ¬ Distances (fork 1 2 (-2)) 0 (dijkstra (fork 1 2 (-2)) 0 [0,1,2,3]) := by
  have wrong : dijkstra (fork 1 2 (-2)) 0 [0,1,2,3] 1 = ↑(1 : ℤ) := by decide
  have step : Walk (fork 1 2 (-2)) 0 2 (0 + 2) :=
    Walk.extend Walk.start (by decide)
  have cheaper : Walk (fork 1 2 (-2)) 0 1 (0 + 2 + (-2)) :=
    Walk.extend step (by decide)
  refine ⟨wrong, cheaper, fun h => ?_⟩
  exact (by decide : ¬(1 : ℤ) ≤ 0) ((((h 1).2 1).mp wrong).2 0 cheaper)

end NyeStack.Shortest
```
