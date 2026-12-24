import Restart
import AttemptBudget

/-!
Read-only advice at one externally approved snapshot. A query contains
all identifying arguments in order. A result includes a local version,
statement, term and ordered references. The receiving process assigns one
natural number per distinct opaque name and checks the field boundaries.
-/
namespace NyeStack.Schedule
set_option genInjectivity false
open Restart AttemptBudget

abbrev NameList := List Nat
abbrev Note := NameList × List NameList

structure Snapshot where
  grants : List NameList
  live : List NameList
  notes : List Note

def equal : NameList → NameList → Bool
  | [],[] => true
  | x::xs,y::ys => if decide (x=y) then equal xs ys else false
  | [],_::_ => false
  | _::_,[] => false

theorem identical (a b : NameList) : equal a b = true ↔ a = b := by
  induction a generalizing b with
  | nil =>
    cases b
    · exact ⟨fun _ => rfl,fun _ => rfl⟩
    · exact ⟨(fun h => nomatch h),fun h => nomatch h⟩
  | cons x xs ih =>
    cases b with
    | nil => exact ⟨(fun h => nomatch h),fun h => nomatch h⟩
    | cons y ys =>
      change (if decide (x=y) then equal xs ys else false) = true ↔ _
      split
      · rename_i h
        have e := of_decide_eq_true h
        cases e
        exact ⟨fun k => congrArg (List.cons x) ((ih ys).mp k),fun k => (ih ys).mpr (List.cons.inj k).2⟩
      · rename_i h
        exact ⟨(fun k => nomatch k),fun k => False.elim (h (decide_eq_true (List.cons.inj k).1))⟩

def member (a : NameList) : List NameList → Bool
  | [] => false
  | x :: xs => if equal a x then true else member a xs

theorem found (a : NameList) (xs : List NameList) : member a xs = true ↔ a ∈ xs := by
  induction xs with
  | nil => exact ⟨(fun h => nomatch h),fun h => nomatch h⟩
  | cons x xs ih =>
    rw [member]
    split
    · rename_i yes
      have e := (identical _ _).mp yes
      cases e
      exact ⟨fun _ => .head _,fun _ => rfl⟩
    · rename_i no
      constructor
      · exact fun h => .tail _ (ih.mp h)
      · intro h
        cases h with
        | head => exact False.elim (no ((identical _ _).mpr rfl))
        | tail _ h => exact ih.mpr h

def intact (live : List NameList) : List NameList → Bool
  | [] => true
  | x :: xs => if member x live then intact live xs else false

theorem allLive (live xs : List NameList) :
    intact live xs = true ↔ ∀ x, x ∈ xs → x ∈ live := by
  induction xs with
  | nil => exact ⟨(fun _ _ h => nomatch h),fun _ => rfl⟩
  | cons y ys ih =>
    rw [intact]
    split
    · rename_i yes
      constructor
      · intro h x m
        cases m with
        | head => exact (found _ _).mp yes
        | tail _ e => exact ih.mp h _ e
      · exact fun h => ih.mpr (fun x e => h x (.tail _ e))
    · rename_i no
      exact ⟨(fun h => nomatch h),fun h => False.elim (no ((found _ _).mpr (h y (.head _))))⟩

def lookup (a : NameList) : List Note → Option (List NameList)
  | [] => none
  | (k,rs)::ns => if equal a k then some rs else lookup a ns

def canOmit (s : Snapshot) (a : NameList) : Bool :=
  if member a s.grants then
    match lookup a s.notes with
    | none => false
    | some rows => intact s.live rows
  else false

def pageFor (s : Snapshot) : Page NameList NameList :=
  ⟨fun k => lookup k s.notes,fun k => k ∈ s.grants⟩

theorem exactDecision (s : Snapshot) (a : NameList) :
    canOmit s a = true ↔ Skip (pageFor s) (fun r => r ∈ s.live) a := by
  unfold canOmit
  change _ ↔ a ∈ s.grants ∧ Covers _ (lookup a s.notes)
  split
  · rename_i yes
    cases e : lookup a s.notes with
    | none => exact ⟨(fun h => nomatch h),fun h => False.elim (unknown _ h.2)⟩
    | some rs =>
      constructor
      · intro h
        exact ⟨(found _ _).mp yes,rs,rfl,(allLive _ _).mp h⟩
      · rintro ⟨_,rows,k,h⟩
        have eq := Option.some.inj k
        cases eq
        exact (allLive _ _).mpr h
  · rename_i no
    exact ⟨(fun h => nomatch h),fun h => False.elim (no ((found _ _).mpr h.1))⟩

/-- A position, even in a repeated call, names a distinct proposed attempt.
The position-to-key map and the price map are fixed throughout this proof. -/
def kept (s : Snapshot) (key : Nat → NameList) (order : List Nat) :=
  prune (fun i => canOmit s (key i)) order

def prior (n : Nat) : Book := ⟨[],n,0⟩
def charges (fee : Nat → Nat) : Policy := ⟨fee,fun _ => false⟩

def quote (fee : Nat → Nat) (spent : Nat) (ids : List Nat) :=
  (project (charges fee) (prior spent) ids).paid

theorem uniqueBill (fee : Nat → Nat) (spent : Nat) (ids : List Nat) :
    quote fee spent ids = spent + fresh fee [] ids := (account _ _ _).1

theorem affordable (fee : Nat → Nat) (spent cap : Nat) (ids : List Nat) :
    (∃ out, admit (charges fee) cap (prior spent) ids = some out) ↔ quote fee spent ids ≤ cap := by
  constructor
  · rintro ⟨o,h⟩
    obtain ⟨eq,ok⟩ := (AttemptBudget.exact _ _ _ _ _).mp h
    cases eq
    exact ok
  · intro ok
    exact ⟨_,(AttemptBudget.exact _ _ _ _ _).mpr ⟨rfl,ok⟩⟩

theorem soundPlan (s : Snapshot) (key : Nat → NameList) (work : NameList → List NameList)
    (correct : Sound (pageFor s) work) (ids : List Nat) (r : NameList) :
    Ready (fun x => x ∈ s.live) (fun i => work (key i)) ids r ↔
    Ready (fun x => x ∈ s.live) (fun i => work (key i)) (kept s key ids) r := by
  let p : Page Nat NameList := ⟨fun i => lookup (key i) s.notes,fun i => key i ∈ s.grants⟩
  have h : Sound p (fun i => work (key i)) := fun i => correct (key i)
  exact preserve h (fun i => canOmit s (key i)) (fun i e => (exactDecision _ _).mp e) ids r

def sample : Snapshot := ⟨[[1,3,3,4],[2]],[[7,8,9,5,5,6]],
  [([1,3,3,4],[[7,8,9,5,5,6]]),([2],[])]⟩

theorem recalled :
    Skip (pageFor sample) (fun x => x ∈ sample.live) [1,3,3,4] ∧
    Skip (pageFor sample) (fun x => x ∈ sample.live) [2] :=
  ⟨(exactDecision _ _).mp rfl,(exactDecision _ _).mp rfl⟩

theorem reordered :
    canOmit {sample with live := [[7,8,9,5,6,5]]} [1,3,3,4] = false ∧
    canOmit sample [1,3,4,3] = false :=
  ⟨rfl,rfl⟩

end NyeStack.Schedule
