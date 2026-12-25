import Std
import Capability

/-! A controller observes before acting. At the next tick it remembers its
    current branch but receives no private state or disturbance index. A
    terminal node without successors ends the run at the current safety check. -/
namespace NyeStack.Sensing
universe u
variable {X : Type u} {m k : Nat}

structure Game (X : Type u) (m k : Nat) where
  safe : X → Bool
  observe : X → Fin m
  moves : X → Fin (k+1) → List X

inductive Policy (m k : Nat) : Nat → Type where
  | stop : Policy m k 0
  | act {n} (choose : Fin m → Fin (k+1)) (next : Fin m → Policy m k n) : Policy m k (n+1)

namespace Game
variable (G : Game X m k)

/-- Direct semantics on individual runs, independent of belief updates. -/
def survives : {n : Nat} → Policy m k n → X → Prop
  | _,.stop,x => G.safe x = true
  | _,.act a p,x => G.safe x = true ∧
      ∀ y ∈ G.moves x (a (G.observe x)), survives (p (G.observe x)) y

def after (xs : List X) (o : Fin m) (a : Fin (k+1)) :=
  (xs.filter fun x => decide (G.observe x = o)).flatMap fun x => G.moves x a

theorem exactly (xs : List X) (o : Fin m) (a : Fin (k+1)) (y : X) :
    y ∈ G.after xs o a ↔ ∃ x ∈ xs, G.observe x = o ∧ y ∈ G.moves x a := by
  simp only [after,List.mem_flatMap,List.mem_filter,decide_eq_true_eq,and_assoc]

def possible : Nat → List X → Bool
  | 0,xs => xs.all G.safe
  | n+1,xs => xs.all G.safe && (List.finRange m).all fun o =>
      (List.finRange (k+1)).any fun a => possible n (G.after xs o a)

def pick (n : Nat) (xs : List X) (o : Fin m) :=
  ((List.finRange (k+1)).find? (fun a => G.possible n (G.after xs o a))).getD 0

def build : (n : Nat) → List X → Policy m k n
  | 0,_ => .stop
  | n+1,xs => .act (G.pick n xs) fun o => build n (G.after xs o (G.pick n xs o))

theorem splitInfo (n : Nat) (xs : List X) :
    G.possible (n+1) xs = true ↔
    (∀ x ∈ xs, G.safe x = true) ∧ ∀ o, ∃ a, G.possible n (G.after xs o a) = true := by
  simp [possible,List.all_eq_true,List.any_eq_true,List.mem_finRange]

theorem wins {n : Nat} {xs : List X} (h : G.possible n xs = true) :
    ∀ x ∈ xs, G.survives (G.build n xs) x := by
  induction n generalizing xs with
  | zero => exact List.all_eq_true.mp h
  | succ n ih =>
    obtain ⟨safe,all⟩ := (G.splitInfo n xs).mp h
    have pass (o : Fin m) : G.possible n (G.after xs o (G.pick n xs o)) = true := by
      unfold pick
      cases eq : (List.finRange (k+1)).find? (fun a => G.possible n (G.after xs o a)) with
      | some a =>
        have found := List.find?_some eq
        exact found
      | none =>
        obtain ⟨a,ha⟩ := all o
        exact (List.find?_eq_none.mp eq a (List.mem_finRange a) ha).elim
    intro x hx
    rw [build,survives]
    refine ⟨safe x hx,fun y hy => ih (pass (G.observe x)) y ?_⟩
    exact (G.exactly _ _ _ _).mpr ⟨x,hx,rfl,hy⟩

theorem necessary {n : Nat} (p : Policy m k n) {xs : List X}
    (h : ∀ x ∈ xs, G.survives p x) : G.possible n xs = true := by
  induction p generalizing xs with
  | stop => exact List.all_eq_true.mpr h
  | @act n a p ih =>
    apply (G.splitInfo n xs).mpr
    simp only [survives] at h
    refine ⟨fun x hx => (h x hx).1,fun o => ⟨a o,ih o ?_⟩⟩
    intro y hy
    obtain ⟨x,hx,rfl,hm⟩ := (G.exactly _ _ _ _).mp hy
    exact (h x hx).2 y hm

theorem obstruction {n : Nat} {xs : List X} (h : G.possible n xs = false)
    (p : Policy m k n) : ¬ ∀ x ∈ xs, G.survives p x :=
  fun good => by have e := G.necessary p good; rw [h] at e; cases e

def question : Spec where
  Input := Nat × List X
  pre _ := True
  Out z := Option (Policy m k z.1)
  post z p := match p with
    | some controller => ∀ x ∈ z.2, G.survives controller x
    | none => ∀ q : Policy m k z.1, ¬ ∀ x ∈ z.2, G.survives q x

def solve : G.question.Method := fun z =>
  match ok : G.possible z.val.1 z.val.2 with
  | true => ⟨some (G.build _ _),G.wins ok⟩
  | false => ⟨none,G.obstruction ok⟩
end Game
end NyeStack.Sensing


namespace NyeStack.Sensing.Trial

def dispatch (detail : Bool) : Game (Fin 6) 4 1 where
  safe x := x.val < 5
  observe x :=
    if x.val < 4 then
      if detail then (if x.val % 2 = 0 then 0 else 1)
      else if x.val < 2 then 0 else 1
    else if x.val = 4 then 2 else 3
  moves x a :=
    if x.val < 4 then [if x.val % 2 = a.val then 4 else 5] else [x]

theorem dispatchCheck :
    (dispatch false).possible 1 [0,1,2,3] = false ∧
    (dispatch true).possible 1 [0,1,2,3] = true := by decide +kernel

/-- State i rules out action i. Every pair leaves one choice. -/
def pairwise : Game (Fin 5) 1 2 where
  safe x := x.val < 4
  observe _ := 0
  moves x a := [if x.val = a.val then 4 else 3]

theorem noCommonAction :
    pairwise.possible 1 [0,1] = true ∧ pairwise.possible 1 [1,2] = true ∧
    pairwise.possible 1 [0,2] = true ∧ pairwise.possible 1 [0,1,2] = false := by decide +kernel

theorem allFail (p : Policy 1 2 1) :
    ¬ ∀ x ∈ [0,1,2], pairwise.survives p x := pairwise.obstruction noCommonAction.2.2.2 p

/-- An earlier signal selects a continuation even when the current signal
    has collapsed. Merging the histories at tick one destroys feasibility. -/
def earlySignal (early : Bool) : Game (Fin 6) 3 1 where
  safe x := x.val < 5
  observe x := if early && x.val < 2 then (if x.val = 0 then 0 else 1) else 2
  moves x a := match x.val with
    | 0 => [2,4]
    | 1 => [3,4]
    | 2 => [if a.val = 0 then 4 else 5]
    | 3 => [if a.val = 1 then 4 else 5]
    | _ => [x]

theorem remembered :
    (earlySignal true).possible 2 [0,1] = true ∧ (earlySignal true).possible 1 [2,3,4] = false ∧
    (earlySignal false).possible 1 [0,1] = true ∧ (earlySignal false).possible 2 [0,1] = false := by
  decide +kernel
end NyeStack.Sensing.Trial
