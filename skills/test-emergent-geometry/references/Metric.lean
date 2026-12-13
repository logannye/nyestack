import Std

namespace Geometry

variable {V : Type}

structure IsMetric (d : V → V → Rat) : Prop where
  diag : ∀ i, d i i = 0
  symm : ∀ i j, d i j = d j i
  pos : ∀ i j, i ≠ j → 0 < d i j
  triangle : ∀ i j k, d i k ≤ d i j + d j k

theorem nonneg {d : V → V → Rat} (h : IsMetric d) (i j : V) : 0 ≤ d i j := by
  by_cases eq : i = j
  · rw [eq, h.diag]
    exact Rat.le_refl
  · exact Rat.le_of_lt (h.pos i j eq)

def insertEdge (d : V → V → Rat) (i j : V) (x : Rat) (u v : V) : Rat :=
  min (d u v) (min (d u i + x + d j v) (d u j + x + d i v))

theorem valid {d : V → V → Rat} (h : IsMetric d) (i j : V) (x : Rat) (hx : 0 < x) :
    IsMetric (insertEdge d i j x) := by
  constructor
  · intro u
    have := h.diag u
    have := nonneg h u i
    have := nonneg h i u
    have := nonneg h u j
    have := nonneg h j u
    unfold insertEdge
    grind
  · intro u v
    have := h.symm u v
    have := h.symm u i
    have := h.symm u j
    have := h.symm v i
    have := h.symm v j
    unfold insertEdge
    grind
  · intro u v ne
    have := h.pos u v ne
    have := nonneg h u i
    have := nonneg h u j
    have := nonneg h i v
    have := nonneg h j v
    unfold insertEdge
    grind
  · intro u w v
    have := h.triangle u w v
    have := h.triangle u w i
    have := h.triangle u w j
    have := h.triangle i w v
    have := h.triangle j w v
    have := h.triangle u i v
    have := h.triangle u j v
    have := nonneg h w i
    have := nonneg h w j
    have := nonneg h i w
    have := nonneg h j w
    unfold insertEdge
    grind

def Preserves (obs : V → V → Prop) (d m : V → V → Rat) : Prop :=
  ∀ u v, obs u v → m u v = d u v

theorem attainable {d : V → V → Rat} (h : IsMetric d) (obs : V → V → Prop)
    (i j : V) (ne : i ≠ j) (x : Rat) :
    (∃ m, IsMetric m ∧ Preserves obs d m ∧ (∀ u v, m u v ≤ d u v) ∧ m i j = x) ↔
    0 < x ∧ x ≤ d i j ∧
      (∀ u v, obs u v →
        d u v ≤ d u i + x + d j v ∧ d u v ≤ d u j + x + d i v) := by
  constructor
  · rintro ⟨m, hm, fit, upper, eq⟩
    refine ⟨eq ▸ hm.pos i j ne, eq ▸ upper i j, ?_⟩
    intro u v uv
    have := fit u v uv
    have := hm.triangle u i v
    have := hm.triangle i j v
    have := hm.triangle u j v
    have := hm.triangle j i v
    have := hm.symm i j
    have := upper u i
    have := upper u j
    have := upper j v
    have := upper i v
    grind
  · rintro ⟨pos, le, cuts⟩
    refine ⟨insertEdge d i j x, valid h i j x pos, ?_, ?_, ?_⟩
    · intro u v uv
      have := cuts u v uv
      unfold insertEdge
      grind
    · intro u v
      unfold insertEdge
      grind
    · have := h.diag i
      have := h.diag j
      unfold insertEdge
      grind

end Geometry
#print axioms Geometry.valid
#print axioms Geometry.attainable
