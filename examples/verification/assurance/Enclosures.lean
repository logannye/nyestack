import FiniteSums
import Capability

/-! Closed subdivisions and signed rational-function certificates. Every
    representation identity is about the original numerator and denominator. -/
namespace NyeStack.Bounds
open Std Lean.Grind Finite
universe u v

inductive Decision where
  | accept | reject | refine
  deriving DecidableEq

variable {R : Type u}

def verdict [LE R] [DecidableLE R] (lo hi t : R) : Decision :=
  if t ≤ lo then .accept else if t ≤ hi then .refine else .reject

theorem threshold [LE R] [IsLinearOrder R] [DecidableLE R] {lo hi x : R}
    (a : lo ≤ x) (b : x ≤ hi) (t : R) :
    (verdict lo hi t = .accept → t ≤ x) ∧
    (verdict lo hi t = .reject → ¬ t ≤ x) := by
  unfold verdict
  split
  · exact ⟨fun _ => le_trans ‹_› a,fun e => by cases e⟩
  · split
    · exact ⟨fun e => (by cases e),fun e => by cases e⟩
    · exact ⟨fun e => (by cases e),fun _ h => ‹¬ t ≤ hi› (le_trans h b)⟩

section
-- Construct closed rational literals with denominator one and a checked reduction proof.
local instance literal499 : OfNat Rat 499 := ⟨{num := 499}⟩
local instance literal500 : OfNat Rat 500 := ⟨{num := 500}⟩

theorem rounding :
    verdict (499:Rat) 500 500 = .refine ∧ verdict (499:Rat) 499 500 = .reject ∧
    verdict (500:Rat) 500 500 = .accept := by decide +kernel
end

/-- The split point is shared by construction. Both incident checks include it. -/
inductive Cover [LT R] (Cell : R → R → Type v) : R → R → Type (max u v) where
  | leaf {a b} (row : Cell a b) : Cover Cell a b
  | fork {a b} (c : R) (inside : a < c ∧ c < b) (l : Cover Cell a c) (r : Cover Cell c b) : Cover Cell a b

namespace Cover
variable [LT R] {Cell : R → R → Type v} {a b : R}

def check (verify : ∀ l h, Cell l h → Bool) : {l h : R} → Cover Cell l h → Bool
  | l,h,.leaf row => verify l h row
  | _,_,.fork _ _ left right => check verify left && check verify right

theorem covers [LE R] [IsLinearOrder R] (P : R → Prop) (verify : ∀ l h, Cell l h → Bool)
    (localProof : ∀ l h row, verify l h row = true → ∀ x, l ≤ x → x ≤ h → P x)
    (tree : Cover Cell a b) (ok : tree.check verify = true) :
    ∀ x, a ≤ x → x ≤ b → P x := by
  induction tree with
  | leaf row => exact localProof _ _ row ok
  | fork c _ _ _ i j =>
    rw [check,Bool.and_eq_true] at ok
    intro x hx hy
    cases (show x ≤ c ∨ c ≤ x from le_total) with
    | inl k => exact i ok.1 x hx k
    | inr k => exact j ok.2 x k hy
end Cover

variable [Field R] [LE R] [LT R] [LawfulOrderLT R] [IsLinearOrder R] [OrderedRing R]

/-- Weights need not be Bernstein polynomials. The receiver must establish
    the two exact expansion identities. Fitted samples are insufficient. -/
structure Row (P Q : R → R) (a b : R) where
  size : Nat
  p : Fin size → R
  q : Fin size → R
  weight : R → Fin size → R
  signs : ∀ x, a ≤ x → x ≤ b → ∀ i, 0 ≤ weight x i
  active : ∀ x, a ≤ x → x ≤ b → ∃ i, 0 < weight x i
  numerator : ∀ x, a ≤ x → x ≤ b →
    P x = sum (List.finRange size) (fun i => weight x i * p i)
  denominator : ∀ x, a ≤ x → x ≤ b →
    Q x = sum (List.finRange size) (fun i => weight x i * q i)

variable {P Q : R → R} {a b : R}

def supports [DecidableLE R] [DecidableLT R] (l h : R) (a b : R)
    (r : Row P Q a b) : Bool :=
  decide ((∀ i, 0 < r.q i ∧ l * r.q i ≤ r.p i ∧ r.p i ≤ h * r.q i) ∨
    (∀ i, r.q i < 0 ∧ h * r.q i ≤ r.p i ∧ r.p i ≤ l * r.q i))

def encloses (P Q : R → R) (l h x : R) := Q x ≠ 0 ∧ l ≤ P x / Q x ∧ P x / Q x ≤ h

theorem compare (r : Row P Q a b) {l h x : R}
    (u : a ≤ x) (v : x ≤ b)
    (bounds : ∀ i, l*r.q i ≤ r.p i ∧ r.p i ≤ h*r.q i) :
    l*Q x ≤ P x ∧ P x ≤ h*Q x := by
  rw [r.numerator x u v,r.denominator x u v,← mul,← mul]
  constructor
  · apply mono
    intro i _
    have := OrderedRing.mul_le_mul_of_nonneg_left (bounds i).1 (r.signs x u v i)
    grind
  · apply mono
    intro i _
    have := OrderedRing.mul_le_mul_of_nonneg_left (bounds i).2 (r.signs x u v i)
    grind

theorem defined [DecidableLE R] [DecidableLT R] (l h : R) (r : Row P Q a b)
    (ok : supports l h a b r = true) (x : R) (u : a ≤ x) (v : x ≤ b) :
    encloses P Q l h x := by
  obtain ⟨j,w⟩ := r.active x u v
  simp only [supports,decide_eq_true_eq] at ok
  cases ok with
  | inl pos =>
    have d : 0 < Q x := by
      rw [r.denominator x u v]
      exact positive (fun i _ => OrderedRing.mul_nonneg (r.signs x u v i) (le_of_lt (pos i).1))
        (List.mem_finRange j) (OrderedRing.mul_pos w (pos j).1)
    obtain ⟨low,high⟩ := compare r u v (fun i => (pos i).2)
    have ne : Q x ≠ 0 := by grind
    refine ⟨ne,(Field.IsOrdered.mul_le_mul_iff_of_pos_right d).mp ?_,
      (Field.IsOrdered.mul_le_mul_iff_of_pos_right d).mp ?_⟩
    · rw [Field.div_mul_cancel ne]; exact low
    · rw [Field.div_mul_cancel ne]; exact high
  | inr neg =>
    have d : Q x < 0 := by
      have p : 0 < sum (List.finRange r.size) (fun i => (-1 : R) * (r.weight x i * r.q i)) := by
        apply positive _ (List.mem_finRange j)
        · have := OrderedRing.mul_neg_of_pos_of_neg w (neg j).1
          grind
        · intro i _
          have := OrderedRing.mul_nonpos_of_nonneg_of_nonpos (r.signs x u v i) (le_of_lt (neg i).1)
          grind
      rw [mul,← r.denominator x u v] at p
      grind
    obtain ⟨high,low⟩ := compare r u v (fun i => (neg i).2)
    have ne : Q x ≠ 0 := by grind
    refine ⟨ne,(Field.IsOrdered.mul_le_mul_iff_of_neg_right d).mp ?_,
      (Field.IsOrdered.mul_le_mul_iff_of_neg_right d).mp ?_⟩
    · rw [Field.div_mul_cancel ne]; exact low
    · rw [Field.div_mul_cancel ne]; exact high

theorem uniform [DecidableLE R] [DecidableLT R] {l h : R} (c : Cover (Row P Q) a b)
    (pass : c.check (supports l h) = true) :
    ∀ x, a ≤ x → x ≤ b → encloses P Q l h x :=
  Cover.covers _ _ (fun _ _ r => defined l h r) c pass

theorem canceled [DecidableLE R] [DecidableLT R] {l h : R}
    (c : Cover (Row P Q) a b) {x : R} (u : a ≤ x) (v : x ≤ b) (pole : Q x = 0) :
    c.check (supports l h) ≠ true :=
  fun pass => (uniform c pass x u v).1 pole
end NyeStack.Bounds

namespace NyeStack.Bounds.Parabola
open Std Lean.Grind Finite

def area (x : Rat) := x * (1 - x)
def w (x : Rat) (i : Fin 2) :=
  if i.val = 0 then (1-2*x)*(1-2*x) else 4*x*(1-x)

def row {a b : Rat} (lo : 0 ≤ a) (hi : b ≤ 1) : Row area (fun _ => 1) a b where
  size := 2
  p i := if i.val = 0 then 0 else 1/4
  q _ := 1
  weight := w
  signs := by
    intro x hx hy i
    unfold w
    split
    · have := OrderedRing.sq_nonneg (a := 1-2*x)
      grind
    · exact OrderedRing.mul_nonneg (by grind) (by grind)
  active := by
    intro x hx hy
    have s : w x 0 + w x 1 = 1 := by
      change (1-2*x)*(1-2*x)+4*x*(1-x) = 1
      grind
    by_cases h : 0 < w x 0
    · exact ⟨0,h⟩
    · exact ⟨1,by grind⟩
  numerator := by
    intro x hx hy
    change x * (1-x) = (1-2*x)*(1-2*x)*0 + (4*x*(1-x)*(1/4)+0)
    grind
  denominator := by
    intro x hx hy
    change 1 = (1-2*x)*(1-2*x)*1 + (4*x*(1-x)*1+0)
    grind

def halves : Cover (Row area (fun _ => 1)) 0 1 :=
  .fork (1/2) (by decide +kernel) (.leaf (row (by decide +kernel) (by decide +kernel)))
    (.leaf (row (by decide +kernel) (by decide +kernel)))

theorem certified (x : Rat) (hx : 0 ≤ x) (hy : x ≤ 1) :
    encloses area (fun _ => 1) 0 (1/4) x :=
  uniform halves (by decide +kernel) x hx hy

theorem tight : halves.check (supports 0 (1/5)) = false ∧ area (1/2) = 1/4 := by
  decide +kernel

theorem sharedZero (l h : Rat) (c : Cover (Row id id) (-1 : Rat) 1) :
    c.check (supports l h) ≠ true :=
  canceled (x := 0) c (by decide +kernel) (by decide +kernel) rfl
end NyeStack.Bounds.Parabola
