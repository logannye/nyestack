# Minimum spanning trees

A finite nonempty decidable vertex type and an undirected edge list, possibly with loops and repetitions. Trees are connected edge lists with no proper connected sublist. Weights belong to an ordered additive commutative group. There is no running-time claim.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Data.Fintype.Card
import Mathlib.Data.Fintype.Fin
import Mathlib.Data.List.Sort
import Mathlib.Algebra.Order.Group.Basic
import Mathlib.Algebra.Order.Group.Int
import Mathlib.Algebra.Order.BigOperators.Group.List
import Mathlib.Logic.Relation

/-!
# Kruskal's algorithm on finite undirected weighted graphs

Edge names carry endpoints and weights. The input list can repeat names, contain loops
or distinguish parallel edges. The output retains names, so provenance and total cost
can be checked in the original graph. Trees are inclusion-minimal connected sublists,
up to reordering.

At each weight threshold, merging two components decreases the number of remaining
edges required to span by exactly one. Every competing completion pays the next
weight increment at least that many times. The initial common cost cancels because
every spanning tree has the same length. Thus ties and negative weights are allowed.
-/

namespace NyeStack.Kruskal

variable {V E W : Type*} (ends : E → V × V)

/-- A finite walk can take an edge in either direction. -/
def Joins (edges : List E) : V → V → Prop :=
  Relation.EqvGen fun x y => ∃ e ∈ edges, ends e = (x, y)

def Connected (edges : List E) : Prop := ∀ x y, Joins ends edges x y

/-- The vertex type stays fixed. No proper sublist may still connect it. -/
def Tree (edges : List E) : Prop :=
  Connected ends edges ∧ ∀ t : List E, t.Sublist edges → Connected ends t → t = edges

def MinimumTree [AddCommGroup W] [LinearOrder W] (w : E → W) (edges tree : List E) : Prop :=
  tree ⊆ edges ∧ Tree ends tree ∧
    ∀ t : List E, t ⊆ edges → Tree ends t → (tree.map w).sum ≤ (t.map w).sum

/-- A cut that no listed edge crosses. -/
def Respects (edges : List E) (p : V → Prop) : Prop :=
  ∀ e ∈ edges, p (ends e).1 ↔ p (ends e).2

theorem walkIffCuts (edges : List E) (x y : V) :
    Joins ends edges x y ↔ ∀ p, Respects ends edges p → (p x ↔ p y) := by
  constructor
  · intro path p hp
    induction path with
    | rel a b h =>
      obtain ⟨e, he, h⟩ := h
      simpa only [h] using hp e he
    | refl => exact Iff.rfl
    | symm _ _ _ ih => exact ih.symm
    | trans _ _ _ _ _ ih₁ ih₂ => exact ih₁.trans ih₂
  · intro h
    have hp : Respects ends edges (Joins ends edges x) := by
      intro e he
      have edge : Joins ends edges (ends e).1 (ends e).2 := .rel _ _ ⟨e, he, rfl⟩
      exact ⟨fun a => .trans _ _ _ a edge, fun b => .trans _ _ _ b (.symm _ _ edge)⟩
    exact (h _ hp).mp (.refl _)

/-- A label map represents a partition. A compatible cut is a union of blocks. -/
def Compatible (f : V → V) (p : V → Prop) : Prop := ∀ x y, f x = f y → (p x ↔ p y)

/-- With vertices of equal label identified, these edges suffice to connect the graph. -/
def Spans (f : V → V) (edges : List E) : Prop :=
  ∀ p, Compatible f p → Respects ends edges p → ∀ x y, p x ↔ p y

theorem spansId (edges : List E) : Spans ends id edges ↔ Connected ends edges := by
  constructor
  · exact fun h x y => (walkIffCuts ends edges x y).mpr
      (fun p hp => h p (fun _ _ he => iff_of_eq (congrArg p he)) hp x y)
  · exact fun h p _ hp x y => (walkIffCuts ends edges x y).mp (h x y) p hp

variable [DecidableEq V]

/-- Replace the second endpoint's component label by the first endpoint's label. -/
def merge (f : V → V) (a b : V) : V → V :=
  let u := f a
  let v := f b
  fun x => let c := f x; if c = v then u else c

theorem mergeSame (f : V → V) (a b : V) (h : f a = f b) : merge f a b = f := by
  funext x
  simp only [merge, h]
  split
  · exact (by assumption : f x = f b).symm
  · rfl

theorem compatibleMerge (f : V → V) (a b : V) (p : V → Prop) :
    Compatible (merge f a b) p ↔ Compatible f p ∧ (p a ↔ p b) := by
  constructor
  · intro h
    refine ⟨fun x y hxy => h x y (by simp only [merge, hxy]), h a b ?_⟩
    simp [merge]
  · rintro ⟨h, hab⟩ x y hxy
    simp only [merge] at hxy
    split_ifs at hxy with hx hy hz
    · exact h x y (hx.trans hy.symm)
    · exact (h x b hx).trans (hab.symm.trans (h a y hxy))
    · exact (h x a hxy).trans (hab.trans (h b y hz.symm))
    · exact h x y hxy

theorem spansCons (f : V → V) (e : E) (es : List E) :
    Spans ends f (e :: es) ↔ Spans ends (merge f (ends e).1 (ends e).2) es := by
  constructor
  · intro h p hcomp hrest
    obtain ⟨hf, he⟩ := (compatibleMerge _ _ _ p).mp hcomp
    apply h p hf
    intro d hd
    rcases List.mem_cons.mp hd with rfl | hd
    · exact he
    · exact hrest d hd
  · intro h p hf hrest
    exact h p ((compatibleMerge _ _ _ p).mpr ⟨hf, hrest e (by simp)⟩)
      (fun d hd => hrest d (List.mem_cons_of_mem _ hd))

/-- Greedy scan. Each accepted edge joins two previously distinct blocks. -/
def scan (f : V → V) : List E → List E
  | [] => []
  | e :: es =>
    if f (ends e).1 = f (ends e).2 then scan f es
    else e :: scan (merge f (ends e).1 (ends e).2) es

theorem scanSublist (f : V → V) (edges : List E) : (scan ends f edges).Sublist edges := by
  induction edges generalizing f with
  | nil => exact .refl _
  | cons e es ih =>
    rw [scan]
    split
    · exact .cons e (ih f)
    · exact .cons_cons e (ih _)

theorem scanSpans (f : V → V) (edges : List E) :
    Spans ends f (scan ends f edges) ↔ Spans ends f edges := by
  induction edges generalizing f with
  | nil => rfl
  | cons e es ih =>
    rw [scan, spansCons]
    split
    · rename_i he
      rw [mergeSame _ _ _ he, ih]
    · rw [spansCons, ih]

/-- Exact rejection criterion relative to an initial partition. -/
theorem skipIffCuts (f : V → V) (es : List E) (e : E) :
    scan ends f (es ++ [e]) = scan ends f es ↔
    ∀ p, Compatible f p → Respects ends (scan ends f es) p → (p (ends e).1 ↔ p (ends e).2) := by
  induction es generalizing f with
  | nil =>
    simp only [List.nil_append, scan]
    split
    · rename_i same
      exact ⟨fun _ _ hc _ => hc _ _ same, fun _ => rfl⟩
    · rename_i diff
      refine ⟨by simp, fun h => ?_⟩
      have cut := h (fun x => f (ends e).1 = f x)
        (by intro i j hij; simp only [hij]) (by intro d hd; cases hd)
      exact (diff (cut.mp rfl)).elim
  | cons d ds ih =>
    simp only [List.cons_append, scan]
    split
    · exact ih f
    · simp only [List.cons.injEq, true_and]
      rw [ih]
      constructor
      · intro h p hf hp
        exact h p ((compatibleMerge _ _ _ p).mpr ⟨hf, hp d (by simp)⟩)
          (fun a ha => hp a (List.mem_cons_of_mem _ ha))
      · intro h p hcomp hp
        obtain ⟨hf, hd⟩ := (compatibleMerge _ _ _ p).mp hcomp
        apply h p hf
        intro a ha
        rcases List.mem_cons.mp ha with rfl | ha
        · exact hd
        · exact hp a ha

/-- The scan discards precisely those edges whose endpoints are already connected
by accepted edges, regardless of the order or the graph's connectivity. -/
theorem skipIffConnected (es : List E) (e : E) :
    scan ends id (es ++ [e]) = scan ends id es ↔
      Joins ends (scan ends id es) (ends e).1 (ends e).2 := by
  rw [skipIffCuts, walkIffCuts]
  exact ⟨fun h p => h p (fun _ _ he => iff_of_eq (congrArg p he)), fun h p _ => h p⟩

variable [Fintype V]

def blocks (f : V → V) : ℕ := (Finset.univ.image f).card

/-- Pairwise distinct component names make a merge lose exactly one block. -/
theorem blocksMerge (f : V → V) (a b : V) (h : f a ≠ f b) :
    blocks (merge f a b) + 1 = blocks f := by
  have img : Finset.univ.image (merge f a b) = (Finset.univ.image f).erase (f b) := by
    ext z
    simp only [Finset.mem_erase, Finset.mem_image, Finset.mem_univ, true_and]
    constructor
    · rintro ⟨x, rfl⟩
      simp only [merge]
      split
      · exact ⟨h, a, rfl⟩
      · exact ⟨by assumption, x, rfl⟩
    · rintro ⟨hne, x, rfl⟩
      exact ⟨x, by simp [merge, hne]⟩
  unfold blocks
  rw [img]
  exact Finset.card_erase_add_one (Finset.mem_image_of_mem f (Finset.mem_univ b))

variable [Nonempty V]

/-- In every order the scan uses exactly one fewer edge than the number of
initial blocks whenever completion is possible. -/
theorem scanLength (f : V → V) (edges : List E) (h : Spans ends f edges) :
    (scan ends f edges).length + 1 = blocks f := by
  induction edges generalizing f with
  | nil =>
    obtain ⟨a⟩ := ‹Nonempty V›
    have hc : ∀ x, f a = f x := fun x =>
      (h (fun v => f a = f v) (by intro i j hij; simp only [hij])
        (by intro e he; cases he) a x).mp rfl
    have img : Finset.univ.image f = {f a} := by
      ext z
      simp only [Finset.mem_image, Finset.mem_univ, true_and, Finset.mem_singleton]
      exact ⟨by rintro ⟨x, rfl⟩; exact (hc x).symm, fun hz => ⟨a, hz.symm⟩⟩
    simp [scan, blocks, img]
  | cons e es ih =>
    have ht := (spansCons ends f e es).mp h
    rw [scan]
    split
    · rename_i he
      rw [mergeSame _ _ _ he] at ht
      exact ih f ht
    · rename_i he
      rw [List.length_cons, ih _ ht, blocksMerge _ _ _ he]

theorem completionBound (f : V → V) (t : List E) (h : Spans ends f t) :
    blocks f ≤ t.length + 1 := by
  rw [← scanLength ends f t h]
  exact Nat.succ_le_succ (scanSublist ends f t).length_le

theorem scanTree (edges : List E) (h : Connected ends edges) :
    Tree ends (scan ends id edges) := by
  have hs := (spansId ends edges).mpr h
  refine ⟨(spansId ends _).mp ((scanSpans ends id edges).mpr hs), ?_⟩
  intro t hsub ht
  apply hsub.eq_of_length_le
  apply Nat.le_of_succ_le_succ
  change (scan ends id edges).length + 1 ≤ t.length + 1
  rw [scanLength ends id edges hs]
  exact completionBound ends id t ((spansId ends t).mpr ht)

theorem treeLength (t : List E) (h : Tree ends t) : t.length + 1 = Fintype.card V := by
  have ht := scanLength ends id t ((spansId ends _).mpr h.1)
  rw [h.2 _ (scanSublist ends id t) (scanTree ends t h.1).1] at ht
  simpa [blocks] using ht

variable [AddCommGroup W] (w : E → W)

/-- Cost above a common baseline per edge. -/
def excess (z : W) (es : List E) : W := (es.map fun e => w e - z).sum

theorem shift (z v : W) (es : List E) :
    excess w z es = excess w v es + es.length • (v - z) := by
  induction es with
  | nil => simp [excess]
  | cons e es ih =>
    simp only [excess, List.map_cons, List.sum_cons, List.length_cons, succ_nsmul] at ih ⊢
    rw [ih, ← sub_add_sub_cancel (w e) v z]
    ac_rfl

theorem eraseFree [DecidableEq E] (e : E) (t : List E) :
    excess w (w e) (t.filter fun d => decide (d ≠ e)) = excess w (w e) t := by
  induction t with
  | nil => rfl
  | cons d ds ih =>
    by_cases h : d = e
    · subst d
      simpa [excess] using ih
    · simp [excess] at ih
      simp [excess, h, ih]

variable [LinearOrder W] [IsOrderedAddMonoid W]

/-- Even an arbitrary spanning completion cannot beat the greedy cost measured
above a common lower bound. Extra edges can only increase this shifted cost. -/
theorem scanBound (edges : List E) (f : V → V) (z : W) (t : List E)
    (sorted : edges.Pairwise fun a b => w a ≤ w b) (lower : ∀ e ∈ edges, z ≤ w e)
    (sub : t ⊆ edges) (ht : Spans ends f t) :
    excess w z (scan ends f edges) ≤ excess w z t := by
  classical
  induction edges generalizing f z t with
  | nil =>
    have empty : t = [] := List.eq_nil_of_subset_nil sub
    simp [empty, scan]
  | cons e es ih =>
    have hall : Spans ends f (e :: es) :=
      fun p hf hp => ht p hf (fun d hd => hp d (sub hd))
    have count : (scan ends f (e :: es)).length ≤ t.length := by
      have bound := completionBound ends f t ht
      rw [← scanLength ends f (e :: es) hall] at bound
      exact Nat.le_of_succ_le_succ bound
    rw [shift w z (w e), shift w z (w e) t]
    refine add_le_add ?_ (nsmul_le_nsmul_left (sub_nonneg.mpr (lower e (by simp))) count)
    -- The head has zero excess at the new baseline. Remove every copy of it
    -- from the competitor after contracting its endpoints.
    let rest := t.filter fun d => decide (d ≠ e)
    have hsub : rest ⊆ es := by
      intro d hd
      obtain ⟨hd, hne⟩ := List.mem_filter.mp hd
      exact (List.mem_cons.mp (sub hd)).resolve_left (of_decide_eq_true hne)
    have htail : Spans ends (merge f (ends e).1 (ends e).2) rest := by
      intro p hcomp hp
      obtain ⟨hf, he⟩ := (compatibleMerge _ _ _ p).mp hcomp
      apply ht p hf
      intro d hd
      by_cases same : d = e
      · subst d
        exact he
      · exact hp d (List.mem_filter.mpr ⟨hd, decide_eq_true same⟩)
    obtain ⟨lo, order⟩ := List.pairwise_cons.mp sorted
    have step := ih _ (w e) rest order lo hsub htail
    unfold rest at step
    rw [eraseFree] at step
    rw [scan]
    split
    · rename_i he
      rw [mergeSame _ _ _ he] at step
      exact step
    · simpa [excess] using step

theorem scanMinimum (edges : List E) (h : Connected ends edges)
    (sorted : edges.Pairwise fun a b => w a ≤ w b) :
    MinimumTree ends w edges (scan ends id edges) := by
  have tree := scanTree ends edges h
  refine ⟨(scanSublist ends id edges).subset, tree, ?_⟩
  intro t sub ht
  have same := Nat.succ.inj ((treeLength ends _ tree).trans (treeLength ends _ ht).symm)
  obtain ⟨z, lower⟩ : ∃ z, ∀ e ∈ edges, z ≤ w e := by
    cases edges with
    | nil => exact ⟨0, by simp⟩
    | cons e es =>
      refine ⟨w e, ?_⟩
      intro d hd
      rcases List.mem_cons.mp hd with rfl | hd
      · exact le_rfl
      · exact (List.pairwise_cons.mp sorted).1 d hd
  have total : ∀ l : List E, (l.map w).sum = excess w z l + l.length • z := by
    intro l
    simpa [excess] using shift w 0 z l
  rw [total, total t, same]
  exact add_le_add (scanBound ends w edges id z t sorted lower sub ((spansId ends t).mpr ht.1))
    le_rfl

/-- Sort all occurrences by weight and scan from the discrete partition. -/
def kruskal (edges : List E) : List E :=
  scan ends id (edges.mergeSort fun a b => decide (w a ≤ w b))

theorem minimumSpanningTree (edges : List E) (h : Connected ends edges) :
    MinimumTree ends w edges (kruskal ends w edges) := by
  let cmp := fun a b => decide (w a ≤ w b)
  have sorted : (edges.mergeSort cmp).Pairwise fun a b => w a ≤ w b := by
    have trans : ∀ a b c, cmp a b → cmp b c → cmp a c := by
      simpa [cmp] using (show ∀ a b c, w a ≤ w b → w b ≤ w c → w a ≤ w c from
        fun _ _ _ => le_trans)
    have total : ∀ a b, (cmp a b || cmp b a) = true := by
      intro a b
      simpa [cmp] using le_total (w a) (w b)
    simpa [cmp] using List.pairwise_mergeSort trans total edges
  have perm := List.mergeSort_perm edges cmp
  have hc : Connected ends (edges.mergeSort cmp) := by
    apply (spansId ends _).mp
    exact fun p hf hp => (spansId ends edges).mpr h p hf
      (fun d hd => hp d (perm.mem_iff.mpr hd))
  obtain ⟨sub, tree, best⟩ := scanMinimum ends w _ hc sorted
  exact ⟨fun _ he => perm.mem_iff.mp (sub he), tree,
    fun t ht => best t (fun _ hd => perm.mem_iff.mpr (ht hd))⟩

/-- The first edge costs four. Both other edges cost minus two. -/
def triangle (e : Fin 3) : Fin 3 × Fin 3 :=
  if e = 0 then (0, 1) else if e = 1 then (1, 2) else (2, 0)

def price (e : Fin 3) : ℤ := if e = 0 then 4 else -2

theorem triangleConnected : Connected triangle [0, 1, 2] := by
  apply (spansId triangle _).mp
  intro p _ hp x y
  have h01 : p 0 ↔ p 1 := hp 0 (by simp)
  have h12 : p 1 ↔ p 2 := hp 1 (by simp)
  have all : ∀ z : Fin 3, p z ↔ p 1 := by
    intro z
    have cases : z = 0 ∨ z = 1 ∨ z = 2 := by omega
    rcases cases with rfl | rfl | rfl
    · exact h01
    · rfl
    · exact h12.symm
  exact (all x).trans (all y).symm

theorem triangleMinimum :
    kruskal triangle price [0, 1, 2] = [1, 2] ∧
    MinimumTree triangle price [0, 1, 2] [1, 2] ∧ ([1, 2].map price).sum = -4 := by
  have result : kruskal triangle price [0, 1, 2] = [1, 2] := by
    rw [kruskal, show ([0, 1, 2] : List (Fin 3)) = [0, 1] ++ [2] from rfl,
      List.mergeSort_append _ _ (by decide) (by decide), List.mergeSort_pair,
      List.mergeSort_singleton]
    simp [price]
    decide
  have best := minimumSpanningTree triangle price _ triangleConnected
  rw [result] at best
  exact ⟨result, best, by decide⟩

/-- Dropping sorting preserves the tree property but can lose optimality. -/
theorem unsortedFails :
    let t := scan triangle id [0, 1, 2]
    Tree triangle t ∧ (t.map price).sum = 2 ∧ ¬ MinimumTree triangle price [0, 1, 2] t := by
  refine ⟨(scanTree triangle _ triangleConnected), by decide, ?_⟩
  intro bad
  have good := triangleMinimum.2.1
  exact (by decide : ¬ ((scan triangle id [0, 1, 2]).map price).sum ≤ ([1, 2].map price).sum)
    (bad.2.2 _ good.1 good.2.1)

end NyeStack.Kruskal
```
