# Closed actions on attainable readings

Optional Mathlib client for [discovery](discovery.md). The lattice operations specify existence. Effective iteration and real-world validity require separate evidence.

```lean
import DiscoveryRoute
import Mathlib.Order.FixedPoints

namespace NyeStack.Discovery
noncomputable section
universe u v w
variable {X : Type u} {Y : Type v} {A : Type w} [CompleteLattice A]
variable (obs : X → Y → Prop) (lower upper : X → A) (step : Reach obs → A →o A)

def extend (y : Reach obs) : A →o A where
  toFun z := (⨆ x, ⨆ _ : obs x y.val, lower x) ⊔ step y z
  monotone' := fun _ _ h => sup_le_sup le_rfl ((step y).monotone h)

/-- The least closed majorant is computed in the lattice, with closure allowed
    to depend on the observed reading. No executable iteration is assumed. -/
theorem fits_iff :
    (∃ act : Reach obs → A, (∀ y, step y (act y) ≤ act y) ∧
      ∀ (y : Reach obs) x, obs x y.val → lower x ≤ act y ∧ act y ≤ upper x) ↔
    ∀ y : Reach obs, (extend obs lower step y).lfp ≤ ⨅ x, ⨅ _ : obs x y.val, upper x := by
  let f := extend obs lower step
  have fixed (y : Reach obs) :
      (⨆ x, ⨆ _ : obs x y.val, lower x) ⊔ step y (f y).lfp ≤ (f y).lfp :=
    (f y).isLeast_lfp.1.le
  have closed (y) : step y (f y).lfp ≤ (f y).lfp := le_sup_right.trans (fixed y)
  have covers (y : Reach obs) (x) (h : obs x y.val) : lower x ≤ (f y).lfp :=
    (le_iSup_of_le x (le_iSup (fun _ : obs x y.val => lower x) h)).trans (le_sup_left.trans (fixed y))
  have minimal (y : Reach obs) (a : A) (valid : step y a ≤ a)
      (lo : ∀ x, obs x y.val → lower x ≤ a) : (f y).lfp ≤ a :=
    (f y).lfp_le (sup_le (iSup_le fun x => iSup_le (lo x)) valid)
  refine (feasible_iff obs (· ≤ ·) (fun y a => step y a ≤ a) lower upper
    (fun y => (f y).lfp) (fun h k => h.trans k) closed covers minimal).trans ?_
  exact ⟨fun fit y => le_iInf fun x => le_iInf (fit y x),
    fun fit y x h => (fit y).trans (iInf_le_of_le x (iInf_le_of_le h le_rfl))⟩

theorem intervals :
    (∃ act : Reach obs → A, ∀ (y : Reach obs) x, obs x y.val →
      lower x ≤ act y ∧ act y ≤ upper x) ↔
    ∀ x z m, obs x m → obs z m → lower x ≤ upper z := by
  constructor
  · rintro ⟨act, h⟩ x z m hx hz
    let y : Reach obs := ⟨m, x, hx⟩
    exact (h y x hx).1.trans (h y z hz).2
  · intro h
    have fit := (fits_iff obs lower upper (fun _ => OrderHom.id)).mpr (by
      intro y
      apply OrderHom.lfp_le
      exact sup_le (iSup_le fun x => iSup_le fun hx => le_iInf fun z => le_iInf (h x z y.val hx))
        le_rfl)
    obtain ⟨act, _, ok⟩ := fit
    exact ⟨act, ok⟩

/-- Two simultaneously required permissions can entail a forbidden third one. -/
theorem separated :
    let lo := fun b : Bool => (b = true, b = false, False)
    let hi := fun _ : Bool => (True, True, False)
    let both : (Prop × Prop × Prop) →o (Prop × Prop × Prop) :=
      ⟨fun a => (False, False, a.1 ∧ a.2.1),
        fun _ _ h => ⟨le_rfl, le_rfl, fun k => ⟨h.1 k.1, h.2.1 k.2⟩⟩⟩
    (∀ x z, lo x ≤ hi z) ∧
      ¬ ∃ a, both a ≤ a ∧ ∀ x, lo x ≤ a ∧ a ≤ hi x := by
  intro lo hi both
  refine ⟨fun _ _ => ⟨fun _ => trivial, fun _ => trivial, le_rfl⟩, ?_⟩
  rintro ⟨a, closed, bounds⟩
  exact (bounds true).2.2.2 (closed.2.2 ⟨(bounds true).1.1 rfl, (bounds false).1.2.1 rfl⟩)

end
end NyeStack.Discovery
```
