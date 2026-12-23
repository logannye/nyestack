import Enclosures

/-! A comparison estimate with explicit analytic obligations. It suffices
    to supply a second-order expansion from each point to each endpoint.
    For quadratics this identity is purely algebraic. -/
namespace NyeStack.Dirichlet
open Std Lean.Grind Bounds
universe u
variable {R : Type u} [Field R] [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R]
  [OrderedRing R]

def within (B y : R) := -B ≤ y ∧ y ≤ B

def expansion (a b : R) (e slope r : R → R) :=
  ∀ x, a ≤ x → x ≤ b → ∀ y, y = a ∨ y = b →
    ∃ z, a ≤ z ∧ z ≤ b ∧
      2*e y = 2*e x + 2*slope x*(y-x) - r z*(y-x)*(y-x)

theorem interpolate {a b x B M left right p q value slope : R}
    (ab : a < b) (ax : a ≤ x) (xb : x ≤ b)
    (u : left ≤ B) (v : right ≤ B) (h : p ≤ M) (k : q ≤ M)
    (l : 2*left = 2*value + 2*slope*(a-x) - p*(a-x)*(a-x))
    (r : 2*right = 2*value + 2*slope*(b-x) - q*(b-x)*(b-x)) :
    2*value ≤ 2*B + M*(x-a)*(b-x) := by
  have i : 2*value + 2*slope*(a-x) ≤ 2*B + M*(a-x)*(a-x) := by
    have := OrderedRing.mul_le_mul_of_nonneg_right h (OrderedRing.sq_nonneg (a := a-x))
    grind
  have j : 2*value + 2*slope*(b-x) ≤ 2*B + M*(b-x)*(b-x) := by
    have := OrderedRing.mul_le_mul_of_nonneg_right k (OrderedRing.sq_nonneg (a := b-x))
    grind
  have := OrderedRing.mul_le_mul_of_nonneg_right i (show 0 ≤ b-x by grind)
  have := OrderedRing.mul_le_mul_of_nonneg_right j (show 0 ≤ x-a by grind)
  apply (Field.IsOrdered.mul_le_mul_iff_of_pos_right (show 0 < b-a by grind)).mp
  grind

def allowance (a b B M : R) := B + M*(b-a)*(b-a)/8

theorem eighth {a b x B M t : R} (hm : 0 ≤ M)
    (h : 2*t ≤ 2*B + M*(x-a)*(b-x)) : t ≤ allowance a b B M := by
  have k : 4*(x-a)*(b-x) ≤ (b-a)*(b-a) := by
    have := OrderedRing.sq_nonneg (a := 2*x-a-b)
    grind
  have := OrderedRing.mul_le_mul_of_nonneg_left k hm
  have : M*(b-a)*(b-a)/8*8 = M*(b-a)*(b-a) := Field.div_mul_cancel (by grind)
  unfold allowance
  grind

theorem uniformError {a b B M : R} {e slope r : R → R}
    (ab : a < b) (hm : 0 ≤ M) (ha : within B (e a)) (hb : within B (e b))
    (model : expansion a b e slope r) (res : ∀ x, a ≤ x → x ≤ b → within M (r x))
    (x : R) (hx : a ≤ x) (hy : x ≤ b) : within (allowance a b B M) (e x) := by
  obtain ⟨s,hs,ks,l⟩ := model x hx hy a (.inl rfl)
  obtain ⟨t,ht,kt,k⟩ := model x hx hy b (.inr rfl)
  obtain ⟨sl,su⟩ := res s hs ks
  obtain ⟨tl,tu⟩ := res t ht kt
  obtain ⟨al,au⟩ := ha
  obtain ⟨bl,bu⟩ := hb
  have neg : -e x ≤ allowance a b B M := by
    apply eighth hm
    exact interpolate (slope := -slope x) (p := -r s) (q := -r t) (left := -e a)
      (right := -e b) ab hx hy (by grind) (by grind) (by grind) (by grind) (by grind) (by grind)
  exact ⟨by grind,eighth hm (interpolate ab hx hy au bu su tu l k)⟩

theorem certificate [DecidableLE R] [DecidableLT R] {a b B M : R} {e slope r : R → R}
    (ab : a < b) (hm : 0 ≤ M) (ha : within B (e a)) (hb : within B (e b))
    (model : expansion a b e slope r)
    (cells : Cover (Row r (fun _ => 1)) a b)
    (ok : cells.check (supports (-M) M) = true) :
    ∀ x, a ≤ x → x ≤ b → within (allowance a b B M) (e x) := by
  apply uniformError ab hm ha hb model
  intro x hx hy
  have h := (uniform cells ok x hx hy).2
  have one : r x / 1 * 1 = r x := Field.div_mul_cancel (by grind)
  rw [show r x / 1 = r x by grind] at h
  exact h

omit [LT R] [LawfulOrderLT R] [IsLinearOrder R] [OrderedRing R] in
theorem quadratic (a b c d f : R) :
    expansion a b (fun x => c*x*x + d*x + f) (fun x => 2*c*x + d) (fun _ => -2*c) := by
  intro x hx hy y _
  exact ⟨x,hx,hy,by grind⟩

end NyeStack.Dirichlet


namespace NyeStack.Dirichlet.Trial
open Std Lean.Grind Bounds
universe u
variable {R : Type u} [Field R] [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R]
  [OrderedRing R]

def exactValue (x : R) := x*(1-x)
def approximation (x : R) := 9/10*x - 9/10*x*x
def errorAt (x : R) := exactValue x - approximation x
def defect (R : Type u) [Field R] : R := 2 - 2*(9/10)

def cells (R : Type u) [Field R] [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R]
    [OrderedRing R] : Cover (Row (fun _ => defect R) (fun _ => 1)) 0 1 :=
  .leaf {
    size := 1
    p := fun _ => defect R
    q := fun _ => 1
    weight := fun _ _ => 1
    signs := by intros; grind
    active := by intros; exact ⟨0,by grind⟩
    numerator := by intros; change defect R = 1*defect R + 0; grind
    denominator := by intros; change (1:R) = 1*1 + 0; grind
  }

theorem manufactured [DecidableLE R] [DecidableLT R] (x : R) (hx : 0 ≤ x) (hy : x ≤ 1) :
    within (1/40) (exactValue x - approximation x) := by
  have nine : (9:R)/10*10 = 9 := Field.div_mul_cancel (by grind)
  have one : (1:R)/5*5 = 1 := Field.div_mul_cancel (by grind)
  have forty : (1:R)/40*40 = 1 := Field.div_mul_cancel (by grind)
  have d : defect R = 1/5 := by unfold defect; grind
  have pay : allowance (0:R) 1 0 (1/5) = 1/40 := by
    have : (1:R)/5*(1-0)*(1-0)/8*8 = 1/5*(1-0)*(1-0) := Field.div_mul_cancel (by grind)
    unfold allowance
    grind
  rw [← pay]
  apply certificate (e := errorAt) (slope := fun y => (1 - 9/10)*(1 - 2*y))
    (by grind) (by grind) _ _ _ (cells R) _ x hx hy
  · unfold within errorAt exactValue approximation
    grind
  · unfold within errorAt exactValue approximation
    grind
  · intro z hz ki y _
    refine ⟨z,hz,ki,?_⟩
    unfold errorAt exactValue approximation defect
    grind
  · unfold cells
    rw [Cover.check]
    simp only [supports,decide_eq_true_eq]
    left
    intro i
    change 0 < (1:R) ∧ -(1/5)*1 ≤ defect R ∧ defect R ≤ 1/5*1
    rw [d]
    have h : (0:R) ≤ 1/5 := by grind
    exact ⟨by grind,by grind,by grind⟩

theorem attained : errorAt (1/2:Rat) = 1/40 ∧ ¬ within (1/41) (errorAt (1/2:Rat)) := by
  unfold within
  decide +kernel

theorem boundary :
    expansion (0:Rat) 1 (fun _ => 1) (fun _ => 0) (fun _ => 0) ∧
    ¬ within (allowance (0:Rat) 1 0 0) 1 := by
  constructor
  · intro x hx hy y _
    exact ⟨x,hx,hy,by grind⟩
  · unfold within
    decide +kernel
end NyeStack.Dirichlet.Trial
