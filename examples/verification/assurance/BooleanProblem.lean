/-! The common statement for two independent refutations. The vocabulary is
    unbounded positive variable IDs. An assignment need not mention a solver. -/
namespace NyeStack.CNF

abbrev Literal := Nat × Bool
abbrev Clause := List Literal
abbrev Formula := List Clause
abbrev Assignment := Nat → Bool

def holds (v : Assignment) (c : Clause) : Prop := ∃ p ∈ c, v p.1 = p.2
def satisfies (v : Assignment) (f : Formula) : Prop := ∀ c ∈ f, holds v c
def Unsat (f : Formula) : Prop := ∀ v, ¬ satisfies v f

def test (v : Assignment) (f : Formula) : Bool :=
  f.all fun c => c.any fun p => decide (v p.1 = p.2)

theorem test_iff (v : Assignment) (f : Formula) : test v f = true ↔ satisfies v f := by
  simp only [test,List.all_eq_true,List.any_eq_true,decide_eq_true_eq,satisfies,holds]

theorem exclude {X : Type} {f : Formula} (legal : X → Prop) (encode : X → Assignment)
    (total : ∀ x, legal x → satisfies (encode x) f) (h : Unsat f) :
    ∀ x, ¬ legal x := fun x hx => h _ (total x hx)

namespace Triangle
def pos (n : Nat) : Literal := (n,true)
def neg (n : Nat) : Literal := (n,false)

def formula : Formula :=
  [[pos 1,pos 2],[neg 1,neg 2],[pos 2,pos 3],[neg 2,neg 3],[pos 1,pos 3],[neg 1,neg 3]]

def relaxed : Formula :=
  [[pos 1,pos 2],[neg 1,neg 2],[pos 2,pos 3],[neg 2,neg 3],[pos 1,pos 3],[pos 1,pos 3]]

/-- The graph is a three-cycle, with the requested cardinality at least two. -/
structure Choice where
  a : Bool
  b : Bool
  c : Bool

def legal (x : Choice) :=
  2 ≤ x.a.toNat + x.b.toNat + x.c.toNat ∧
    !(x.a && x.b || x.b && x.c || x.c && x.a) = true

def encode (x : Choice) : Assignment
  | 1 => x.a
  | 2 => x.b
  | 3 => x.c
  | _ => false

theorem assignment (v : Assignment) :
    satisfies v formula ↔ legal ⟨v 1,v 2,v 3⟩ := by
  rw [← test_iff]
  unfold test formula
  simp only [List.all_cons,List.any_cons,List.any_nil,List.all_nil,pos,neg]
  unfold legal
  cases v 1 <;> cases v 2 <;> cases v 3 <;> decide

theorem exactEncoding (x : Choice) : satisfies (encode x) formula ↔ legal x :=
  assignment (encode x)

theorem weakened : satisfies (encode ⟨true,false,true⟩) relaxed :=
  (test_iff _ _).mp (by decide)
end Triangle
end NyeStack.CNF
