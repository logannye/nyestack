import Extraction

/-!
The grammar is an ordered finite list. A verifier supplies either a
proof valid on every input or an actual counterexample. The search
retains all rejected candidates up to the first success, in order.
-/
namespace NyeStack.Synthesis
set_option genInjectivity false
open NyeStack.Semantics NyeStack.Extraction

variable {C : Type} (build : C → Term) (want : Nat → Nat)
def Good (c : C) := ∀ x, eval x (build c) = want x
def Bad (c : C) (x : Nat) := eval x (build c) ≠ want x

inductive Verdict (c : C) where
  | accept (h : Good build want c)
  | reject (x : Nat) (h : Bad build want c x)

abbrev Judge := ∀ c, Verdict build want c
abbrev Trail (C : Type) := List (C × Nat)

inductive Walk : List C → Trail C → Option C → Prop where
  | empty : Walk [] [] none
  | found (c : C) (cs : List C) : Good build want c → Walk (c :: cs) [] (some c)
  | skip {c : C} {cs : List C} {xs : Trail C} {result : Option C} {x : Nat} :
    Bad build want c x → Walk cs xs result → Walk (c :: cs) ((c,x) :: xs) result

structure Result (cs : List C) where
  log : Trail C
  choice : Option C
  history : Walk build want cs log choice

def search (judge : Judge build want) : (cs : List C) → Result build want cs
  | [] => ⟨[],none,.empty⟩
  | c :: cs => match judge c with
    | .accept h => ⟨[],some c,.found c cs h⟩
    | .reject x h =>
      let r := search judge cs
      ⟨(c,x) :: r.log,r.choice,.skip h r.history⟩

theorem audit {cs : List C} {xs : Trail C} {out : Option C} (w : Walk build want cs xs out)
    {p : C × Nat} (entry : p ∈ xs) : Bad build want p.1 p.2 := by
  induction w with
  | empty => nomatch entry
  | found => nomatch entry
  | skip h _ ih =>
    cases entry with
    | head => exact h
    | tail _ m => exact ih m

theorem chosen {cs : List C} {xs : Trail C} {out : Option C} (w : Walk build want cs xs out)
    {c : C} (ok : out = some c) : c ∈ cs ∧ Good build want c := by
  induction w with
  | empty => cases ok
  | found _ _ h =>
    cases ok
    exact ⟨.head _,h⟩
  | skip _ _ ih =>
    obtain ⟨m,a⟩ := ih ok
    exact ⟨.tail _ m,a⟩

theorem excluded {cs : List C} {xs : Trail C} {out : Option C} (w : Walk build want cs xs out)
    (no : out = none) {c : C} (m : c ∈ cs) : ∃ x, (c,x) ∈ xs ∧ Bad build want c x := by
  induction w with
  | empty => nomatch m
  | found => cases no
  | skip h _ ih =>
    cases m with
    | head => exact ⟨_,.head _,h⟩
    | tail _ t =>
      obtain ⟨x,k,b⟩ := ih no t
      exact ⟨x,.tail _ k,b⟩

theorem complete (cs : List C) (r : Result build want cs) :
    r.choice = none ↔ ∀ c ∈ cs, ¬ Good build want c := by
  constructor
  · intro e c m yes
    obtain ⟨x,_,h⟩ := excluded build want r.history e m
    exact h (yes x)
  · intro h
    cases e : r.choice with
    | none => rfl
    | some c =>
      obtain ⟨m,b⟩ := chosen build want r.history e
      exact False.elim (h c m b)

theorem delivered (cs : List C) (r : Result build want cs) {c : C} (ok : r.choice = some c)
    (x : Nat) : execute x (compile (build c)) = some (want x) :=
  (executeCompiled x _).trans (congrArg some ((chosen build want r.history ok).2 x))

abbrev Line := Nat × Nat
def term (p : Line) : Term := .bin .add (.bin .mul (.lit p.1) .input) (.lit p.2)
def value (p : Line) (x : Nat) := p.1 * x + p.2

theorem points (p q : Line) (z : value p 0 = value q 0) (o : value p 1 = value q 1) : p = q := by
  have zero (r : Line) : value r 0 = r.2 := Nat.zero_add _
  have one (r : Line) : value r 1 = r.1 + r.2 := congrArg (· + r.2) (Nat.zero_add _)
  rw [zero,zero] at z
  rw [one,one,z] at o
  have cancel (a b k : Nat) (h : a + k = b + k) : a = b := by
    induction k with
    | zero => exact h
    | succ _ ih => exact ih (Nat.succ.inj h)
  have e := cancel _ _ _ o
  cases p
  cases q
  cases e
  cases z
  rfl

def checkLine (q : Line) : Judge term (value q) := fun p =>
  if z : value p 0 = value q 0 then
    if o : value p 1 = value q 1 then
      .accept (fun x => congrArg (fun r => value r x) (points p q z o))
    else .reject 1 o
  else .reject 0 z

def solve (q : Line) (cs : List Line) := search term (value q) (checkLine q) cs

theorem concrete :
    (solve (2,1) [(3,0),(1,1),(2,1),(5,5)]).log = [((3,0),0),((1,1),1)] ∧
    ∀ x, execute x [7,0,2,6,1] = some (2*x + 1) :=
  ⟨rfl,delivered term (value (2,1)) _ (solve (2,1) [(3,0),(1,1),(2,1),(5,5)])
    (c := (2,1)) rfl⟩

theorem incomplete :
    (solve (2,1) [(3,0),(1,1)]).choice = none ∧
    ∃ t, ∀ x, eval x t = value (2,1) x :=
  ⟨rfl,term (2,1),fun _ => rfl⟩

end NyeStack.Synthesis
