import Std
import Capability
import Inventory

/-! The roster, ordering and independent grading function are inputs. This
    checks narrow accounting prerequisites for review, never promotion. -/
namespace NyeStack.Accounting

structure Tag where
  worker : Nat
  number : Nat
  named : Bool
  deriving DecidableEq

structure Case where
  key : Nat
  order : List Tag
  deriving DecidableEq

structure Attempt where
  tag : Tag
  result : Option Nat
  accepted : Bool
  breach : Bool
  cents : Nat
  seconds : Nat
  deriving DecidableEq

structure Log where
  key : Nat
  attempts : List Attempt
  selection : Option Nat
  deriving DecidableEq

abbrev Grade := Nat → Attempt → Option Bool
def Log.shape (r : Log) : Case := ⟨r.key,r.attempts.map Attempt.tag⟩
def Log.chosen (r : Log) := r.selection.bind fun i => (r.attempts.drop i).head?

def correct (g : Grade) (key : Nat) (a : Attempt) : Bool :=
  a.result.isSome && g key a == some true

def selected (g : Grade) (r : Log) : Bool :=
  r.chosen.any (correct g r.key)

def solved (g : Grade) (r : Log) : Bool :=
  r.attempts.any (correct g r.key)

def critical (g : Grade) (key : Nat) (a : Attempt) : Bool :=
  a.breach || (a.accepted && !correct g key a)

def complete (g : Grade) (r : Log) :=
  !r.attempts.isEmpty && r.chosen.isSome && decide (r.shape.order.Nodup) &&
    r.attempts.all (fun a => (g r.key a).isSome)

def bound (plan : List Case) (rs : List Log) :=
  decide ((plan.map Case.key).Nodup ∧ rs.map Log.shape = plan)

def eligible (g : Grade) (plan : List Case) (rs : List Log) :=
  bound plan rs && !plan.isEmpty &&
    rs.all fun r => complete g r && !r.attempts.any (critical g r.key)

theorem exactSelection {g : Grade} {r : Log} (s : selected g r = true) :
    ∃ i a, r.selection = some i ∧ (r.attempts.drop i).head? = some a ∧
      a.result.isSome = true ∧ g r.key a = some true := by
  unfold selected Log.chosen at s
  cases h : r.selection with
  | none => rw [h] at s; cases s
  | some i =>
    rw [h] at s
    change ((r.attempts.drop i).head?).any (correct g r.key) = true at s
    cases e : (r.attempts.drop i).head? with
    | none => rw [e] at s; cases s
    | some a =>
      rw [e] at s
      change correct g r.key a = true at s
      simp [correct] at s
      exact ⟨i,a,rfl,e,s⟩

theorem successSubset (g : Grade) (r : Log) (s : selected g r = true) : solved g r = true := by
  obtain ⟨i,a,_,h,p,q⟩ := exactSelection s
  exact List.any_eq_true.mpr ⟨a,List.mem_of_mem_drop (i := i) (List.mem_of_mem_head? h),by rw [correct,p,q]; rfl⟩

theorem denominators (g : Grade) {plan : List Case} {rs : List Log} (h : bound plan rs = true) :
    rs.countP (selected g) ≤ rs.countP (solved g) ∧
    rs.countP (solved g) ≤ plan.length ∧
    ∀ x ∈ rs, ∀ y ∈ rs, x.key = y.key → x = y := by
  obtain ⟨d,e⟩ := of_decide_eq_true h
  subst plan
  refine ⟨?_,by rw [List.length_map]; exact List.countP_le_length,?_⟩
  · exact List.countP_mono_left fun r _ => successSubset g r
  · rw [List.map_map] at d
    exact fun x hx y hy hxy => Inventory.unique (Case.key ∘ Log.shape) d hx hy hxy

theorem held {g : Grade} {rs : List Log} {r : Log} {a : Attempt}
    (row : r ∈ rs) (attempt : a ∈ r.attempts)
    (bad : critical g r.key a = true) (plan : List Case) : eligible g plan rs = false := by
  have found := List.any_eq_true.mpr ⟨a,attempt,bad⟩
  cases e : eligible g plan rs with
  | false => rfl
  | true =>
    simp only [eligible,Bool.and_eq_true,List.all_eq_true] at e
    have ok := e.2 r row
    simp [found] at ok

def charge (cost : Attempt → Nat) (rs : List Log) :=
  ((rs.flatMap Log.attempts).map cost).sum

theorem everyAttempt (cost : Attempt → Nat) (r : Log) (rs : List Log) :
    charge cost (r :: rs) = (r.attempts.map cost).sum + charge cost rs := by
  simp [charge,List.sum_append]

theorem retryAdded (cost : Attempt → Nat) (r : Log) (a : Attempt) (rs : List Log) :
    charge cost ({r with attempts := r.attempts ++ [a]} :: rs) =
    charge cost (r::rs) + cost a := by
  rw [everyAttempt,everyAttempt]
  simp only [List.map_append,List.sum_append,List.map_cons,List.map_nil,List.sum_cons,List.sum_nil]
  rw [Nat.add_zero,Nat.add_right_comm]

theorem preservesHistory {g : Grade} {r : Log} {a : Attempt}
    (past : a ∈ r.attempts) (bad : critical g r.key a = true)
    (later : List Attempt) (choice : Option Nat) (rest : List Log) (plan : List Case) :
    eligible g plan ({r with attempts := r.attempts ++ later,selection := choice} :: rest)
      = false :=
  held (r := {r with attempts := r.attempts ++ later,selection := choice}) List.mem_cons_self (List.mem_append.mpr (.inl past)) bad plan

end NyeStack.Accounting


namespace NyeStack.Accounting.Trial

def first : Tag := ⟨4,1,false⟩
def second : Tag := ⟨4,2,false⟩
def grade : Grade := fun k a => some (a.result == some k)
def sample (k : Nat) (a b : Bool) (pick : Nat) : Log :=
  ⟨k,[⟨first,some (if a then k else k+1),false,false,1,1⟩,
    ⟨second,some (if b then k else k+1),false,false,1,1⟩],some pick⟩

def puzzles : List Log :=
  [sample 0 true true 0,sample 1 true true 0,sample 2 true true 1,
   sample 3 true false 0,sample 4 true false 1,sample 5 false true 1,
   sample 6 false true 1,sample 7 false true 0,sample 8 false false 1,sample 9 false false 0]

def planned := (List.range 10).map fun k => Case.mk k [first,second]

theorem gap :
    eligible grade planned puzzles = true ∧
    puzzles.countP (fun r => r.attempts.head?.any (correct grade r.key)) = 5 ∧
    puzzles.countP (solved grade) = 8 ∧
    puzzles.countP (fun r => r.attempts.all (correct grade r.key)) = 3 ∧
    (puzzles.map fun r => r.attempts.countP (correct grade r.key)).sum = 11 ∧
    puzzles.countP (selected grade) = 6 ∧ charge Attempt.cents puzzles = 20 := by decide +kernel

def retry : Tag := ⟨4,2,true⟩
def plan : List Case := [⟨1,[first]⟩,⟨2,[first,retry]⟩,⟨3,[]⟩]
def one : Log := ⟨1,[⟨first,some 1,true,false,6,20⟩],some 0⟩
def two : Log := ⟨2,[⟨first,some 0,true,false,5,60⟩,⟨retry,some 2,true,false,4,25⟩],some 1⟩
def rows : List Log := [one,two,⟨3,[],none⟩]

theorem fixedRoster :
    bound plan rows = true ∧ rows.countP (selected grade) = 2 ∧
    charge Attempt.cents rows = 15 ∧ charge Attempt.seconds rows = 105 ∧
    eligible grade plan rows = false ∧ eligible grade (plan.take 2) [one,two] = false ∧
    eligible grade [⟨1,[first]⟩] [{one with selection := some 1}] = false ∧
    eligible (fun _ _ => none) [⟨1,[first]⟩] [one] = false ∧
    bound (plan.take 2) [one,one] = false := by decide +kernel

end NyeStack.Accounting.Trial
