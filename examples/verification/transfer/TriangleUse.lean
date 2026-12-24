import DistanceCut

/-! Unit segments a--b--c. The unobserved side can have length 1 or 2.
The path upper bound is sharp and still does not identify that length. -/
namespace NyeStack.TriangleUse
set_option genInjectivity false
open DistanceCut

inductive Point where
  | a | b | c

open Point
def chain : Table Point
  | a,a | b,b | c,c => 0
  | a,c | c,a => 2
  | a,b | b,a | b,c | c,b => 1

def edges (p q : Point) := chain p q = 1

theorem distances : Metric chain where
  diagonal p := by cases p <;> rfl
  flip p q := by cases p <;> cases q <;> rfl
  positive p q h := by cases p <;> cases q <;> first | exact False.elim (h rfl) | decide
  triangle p q r := by cases p <;> cases q <;> cases r <;> decide

theorem paths (p q : Point) : Path edges chain p q (chain p q) := by
  cases p <;> cases q
  · exact .here _
  · exact .step (d := chain) (show edges a b from rfl) (.here b)
  · exact .step (d := chain) (show edges a b from rfl) (.step (d := chain) (show edges b c from rfl) (.here c))
  · exact .step (d := chain) (show edges b a from rfl) (.here a)
  · exact .here b
  · exact .step (d := chain) (show edges b c from rfl) (.here c)
  · exact .step (d := chain) (show edges c b from rfl) (.step (d := chain) (show edges b a from rfl) (.here a))
  · exact .step (d := chain) (show edges c b from rfl) (.here b)
  · exact .here _

def Realizes (n : Nat) := ∃ m, Metric m ∧ Fits edges chain m ∧ m a c = n

theorem interval (n : Nat) : Realizes n ↔ 0 < n ∧ n ≤ 2 := by
  have test := attain chain a c n edges distances (fun e => nomatch e) paths
  constructor
  · intro h
    have ok := test.mp h
    exact ⟨ok.1,ok.2.1⟩
  · rintro ⟨pos,top⟩
    apply test.mpr
    refine ⟨pos,top,?_⟩
    intro u v h
    have one : chain u v = 1 := h
    rw [one]
    exact ⟨Nat.le_trans pos (floorVia _ _ _ _ _ _),Nat.le_trans pos (floorVia _ _ _ _ _ _)⟩

theorem endpoint : Realizes 2 := (interval _).mpr ⟨by decide,by decide⟩

theorem openEnd : ¬Realizes 0 := fun h => Nat.not_succ_le_self 0 ((interval _).mp h).1

theorem nonunique : ¬(∀ n, Realizes n → n = chain a c) :=
  fun h => (show 1 ≠ 2 by decide) (h 1 ((interval _).mpr ⟨by decide,by decide⟩))

theorem shorter (m : Table Point) (metric : Metric m) (fit : Fits edges chain m) :
    m a c ≠ 3 :=
  fun h => (show ¬3 ≤ 2 by decide) ((interval _).mp ⟨m,metric,fit,h⟩).2

end NyeStack.TriangleUse
