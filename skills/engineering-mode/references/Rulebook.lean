import Erasure

/-!
Decision rules on fully extracted events. Inputs name the exact files,
syntax positions, dependency graph, wire codes and public observations.
Any completeness or parser assumption belongs to the receiving adapter.
-/
namespace NyeStack.Rulebook
open Erasure
set_option genInjectivity false

/- An idempotent edit on entries, each including its effect receipt. -/
variable {A : Type}

def sweep (edit : A → A) : List A → List A
  | [] => []
  | x :: xs => edit x :: sweep edit xs

theorem splitWork (edit : A → A) (xs ys : List A) :
    sweep edit (xs ++ ys) = sweep edit xs ++ sweep edit ys := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    change edit x :: sweep edit (xs ++ ys) = edit x :: (sweep edit xs ++ sweep edit ys)
    rw [ih]

theorem again (edit : A → A) (fixes : ∀ x, edit (edit x) = edit x) (xs : List A) :
    sweep edit (sweep edit xs) = sweep edit xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    change edit (edit x) :: sweep edit (sweep edit xs) = edit x :: sweep edit xs
    rw [fixes,ih]

theorem resume (edit : A → A) (fixes : ∀ x, edit (edit x) = edit x) (done todo : List A) :
    sweep edit (sweep edit done ++ todo) = sweep edit (done ++ todo) :=
  (splitWork _ _ _).trans ((congrArg (· ++ sweep edit todo) (again _ fixes done)).trans
    (splitWork _ _ _).symm)

def mark (s : Bool × Nat) : Bool × Nat :=
  if s.1 then s else (true,s.2 + 1)

theorem once (s : Bool × Nat) : mark (mark s) = mark s := by
  obtain ⟨a,b⟩ := s
  cases a <;> rfl

theorem notice :
    sweep mark (sweep mark [(false,0)] ++ [(true,4)]) = [(true,1),(true,4)] :=
  resume mark once [(false,0)] [(true,4)]

def repeatNotice (s : Bool × Nat) : Bool × Nat := (true,s.2 + 1)

theorem duplicateNotice :
    (repeatNotice (repeatNotice (false,0))).1 = (repeatNotice (false,0)).1 ∧
    (repeatNotice (repeatNotice (false,0))).2 ≠ (repeatNotice (false,0)).2 :=
  ⟨rfl,by decide⟩

/- A path witness for indirect imports, under an explicit completeness flag. -/
inductive Path (roots : List Nat) (edges : List Edge) : List Nat → Nat → Prop
  | first {v : Nat} : v ∈ roots → Path roots edges [v] v
  | step {u v : Nat} {xs : List Nat} :
    Path roots edges xs u → (u,v) ∈ edges → Path roots edges (v :: xs) v

theorem witness {rs : List Nat} {es : List Edge} {v : Nat} :
    Affected rs es v ↔ ∃ backwards, Path rs es backwards v := by
  constructor
  · intro a
    induction a with
    | initial m => exact ⟨_,.first m⟩
    | through _ m ih =>
      obtain ⟨_,w⟩ := ih
      exact ⟨_,.step w m⟩
  · rintro ⟨_,w⟩
    induction w with
    | first h => exact .initial h
    | step _ m ih => exact .through ih m

def indirect (complete : Bool) (roots : List Nat) (es trail : List Edge) (target : Nat) :=
  if complete then
    if certify roots es trail then some (has target (finish roots trail)) else none
  else none

theorem reachability (rs : List Nat) (es trail : List Edge) (ok : certify rs es trail = true)
    (v : Nat) : indirect true rs es trail v = some true ↔ ∃ backwards, Path rs es backwards v := by
  unfold indirect
  rw [ok]
  change some (has v (finish rs trail)) = some true ↔ _
  exact Iff.trans ⟨fun h => Option.some.inj h,fun h => congrArg some h⟩
    ((found _ _).trans ((correct rs es trail ok v).trans witness))

theorem reexport : ∃ xs, Path [1] [(1,2),(2,3)] xs 3 :=
  (reachability [1] [(1,2),(2,3)] [(1,2),(2,3)] rfl 3).mp rfl

theorem incomplete :
    indirect false [1] [(1,2)] [(1,2)] 3 = none ∧
    indirect true [1] [(1,2),(2,3)] [(1,2)] 3 = none := ⟨rfl,rfl⟩

/- Preserve each bare handler's source location. A parser failure
cannot count as a successful scan with no findings. -/
abbrev Location := Nat × Nat
inductive Handler where
  | bare (atPos : Location)
  | typed (atPos : Location)

def violations : List Handler → List Location
  | [] => []
  | .typed _ :: rest => violations rest
  | .bare pos :: rest => pos :: violations rest

def scan : Option (List Handler) → Option (List Location)
  | none => none
  | some xs => some (violations xs)

theorem located (xs : List Handler) (p : Location) :
    p ∈ violations xs ↔ Handler.bare p ∈ xs := by
  induction xs with
  | nil => exact ⟨(fun h => nomatch h),fun h => nomatch h⟩
  | cons h xs ih =>
    cases h with
    | typed q =>
      constructor
      · exact fun m => .tail _ (ih.mp m)
      · intro m
        cases m with
        | tail _ v => exact ih.mpr v
    | bare q =>
      change p ∈ q :: violations xs ↔ _
      constructor
      · intro m
        cases m with
        | head => exact .head _
        | tail _ v => exact .tail _ (ih.mp v)
      · intro m
        cases m with
        | head => exact .head _
        | tail _ v => exact .tail _ (ih.mpr v)

theorem sourceLines : Handler.bare (4,1) ∈ [.typed (2,1),.bare (4,1)] :=
  (located [.typed (2,1),.bare (4,1)] (4,1)).mp (.head _)

theorem noSilentSuccess :
    scan none ≠ some [] ∧ scan (some [.typed (2,1)]) = some [] ∧
      scan (some [.bare (4,1),.bare (4,1)]) = some [(4,1),(4,1)] :=
  ⟨(fun h => nomatch h),rfl,rfl⟩

/- A single settlement state, including a live reversal. -/
inductive Phase where
  | fresh | declined | captured | reversing | reversed
inductive Action where
  | reject | capture | ask | finish

def decode : Nat → Option Action
  | 0 => some .reject
  | 1 => some .capture
  | 2 => some .ask
  | 3 => some .finish
  | _ + 4 => none

def applyAction : Phase → Action → Option Phase
  | .fresh, .reject => some .declined
  | .fresh, .capture => some .captured
  | .fresh, .ask => none
  | .fresh, .finish => none
  | .captured, .ask => some .reversing
  | .captured, .reject => none
  | .captured, .capture => none
  | .captured, .finish => none
  | .reversing, .finish => some .reversed
  | .reversing, .reject => none
  | .reversing, .capture => none
  | .reversing, .ask => none
  | .declined, _ => none
  | .reversed, _ => none

def receive (p : Phase) (n : Nat) := (decode n).bind (applyAction p)

def charged : Phase → Bool
  | .captured | .reversing => true
  | .fresh | .declined | .reversed => false

def closed : Phase → Bool
  | .declined | .reversed => true
  | .fresh | .captured | .reversing => false

theorem settlement (s : Phase) (n : Nat) (t : Phase) (ok : receive s n = some t) :
    (charged t = true → closed t = false) ∧
    (t = .reversing → s = .captured ∧ n = 2) := by
  constructor
  · cases t <;> intro h <;> first | rfl | contradiction
  · intro eq
    cases eq
    obtain _ | _ | _ | _ | k := n <;> cases s <;> first | exact ⟨rfl,rfl⟩ | cases ok

theorem pending :
    receive .captured 2 = some .reversing ∧
    (charged .reversing = true → closed .reversing = false) :=
  ⟨rfl,(settlement .captured 2 .reversing rfl).1⟩

theorem unknown (s : Phase) (k : Nat) : receive s (k + 4) = none := rfl

/- Only an observed failure of the selected public assertion can kill a mutant. -/
inductive Outcome where
  | pass | buildFailure | failed (assertion : Nat)

def killed : Nat → Outcome → Outcome → Outcome → Bool
  | a, .pass, .pass, .failed b => decide (a = b)
  | _, .pass, .pass, .pass => false
  | _, .pass, .pass, .buildFailure => false
  | _, .pass, .failed _, _ => false
  | _, .pass, .buildFailure, _ => false
  | _, .failed _, _, _ => false
  | _, .buildFailure, _, _ => false

theorem detection (a : Nat) (base legal mutant : Outcome) :
    killed a base legal mutant = true ↔ base = .pass ∧ legal = .pass ∧ mutant = .failed a := by
  constructor
  · cases base <;> cases legal <;> cases mutant <;> intro h <;> try cases h
    next b =>
      refine ⟨rfl,rfl,?_⟩
      exact congrArg Outcome.failed (of_decide_eq_true h).symm
  · rintro ⟨rfl,rfl,rfl⟩
    exact decide_eq_true (Eq.refl _)

theorem publicAssertion : killed 9 .pass .pass (.failed 9) = true :=
  (detection _ _ _ _).mpr ⟨rfl,rfl,rfl⟩

theorem accidental :
    killed 9 .pass .pass .buildFailure = false ∧
    killed 9 .pass .pass (.failed 10) = false ∧
    killed 9 .pass (.failed 9) (.failed 9) = false := ⟨rfl,rfl,rfl⟩

end NyeStack.Rulebook
