import Capability
import BooleanProblem

/-! A second path to the very same CNF proposition. Recount each leaf
    against its own prefix. Counting the lengths of the shards is insufficient. -/
namespace NyeStack.Cube
abbrev Bits := List Bool

def words : Nat → List Bits
  | 0 => [[]]
  | n+1 => (words n).map (false :: ·) ++ (words n).map (true :: ·)

theorem member (xs : Bits) (n : Nat) : xs ∈ words n ↔ xs.length = n := by
  induction n generalizing xs with
  | zero => simp [words]
  | succ n ih =>
    cases xs with
    | nil => simp [words]
    | cons b xs => cases b <;> simp [words,ih]

theorem injectiveMap {X Y : Type} {xs : List X} (f : X → Y) (inj : Function.Injective f)
    (h : xs.Nodup) : (xs.map f).Nodup := by
  induction xs with
  | nil => exact .nil
  | cons x xs ih =>
    rw [List.map_cons,List.nodup_cons]
    refine ⟨?_,ih (List.nodup_cons.mp h).2⟩
    intro m
    obtain ⟨y,hy,e⟩ := List.mem_map.mp m
    exact (List.nodup_cons.mp h).1 (inj e ▸ hy)

theorem distinct (n : Nat) : (words n).Nodup := by
  induction n with
  | zero => simp [words]
  | succ n ih =>
    rw [words,List.nodup_append]
    refine ⟨injectiveMap _ (fun _ _ h => (List.cons.inj h).2) ih,
      injectiveMap _ (fun _ _ h => (List.cons.inj h).2) ih,?_⟩
    intro a x b y
    obtain ⟨_,_,rfl⟩ := List.mem_map.mp x
    obtain ⟨_,_,rfl⟩ := List.mem_map.mp y
    simp

def cell (p : Bits) (n : Nat) := (words n).map (p ++ ·)
theorem split (p : Bits) (n : Nat) :
    cell p (n+1) = cell (p ++ [false]) n ++ cell (p ++ [true]) n := by
  simp [cell,words,List.map_append,List.map_map,Function.comp_def]

inductive Report where
  | leaf (bits : Bits) (value : Nat)
  | branch (left right : Report)

def Report.total : Report → Nat
  | .leaf _ k => k
  | .branch l r => l.total + r.total

def Report.assigned : Report → Nat → List Bits
  | .leaf p _,n => cell p n
  | .branch _ _,0 => []
  | .branch l r,n+1 => l.assigned n ++ r.assigned n

def check (test : Bits → Bool) (p : Bits) : Nat → Report → Bool
  | n,.leaf a k => decide (a = p) && decide (k = (cell p n).countP test)
  | 0,.branch _ _ => false
  | n+1,.branch l r =>
    check test (p ++ [false]) n l && check test (p ++ [true]) n r

theorem partition (test : Bits → Bool) (p : Bits) (n : Nat) (r : Report)
    (h : check test p n r = true) :
    r.assigned n = cell p n ∧ r.total = (cell p n).countP test := by
  induction r generalizing p n with
  | leaf a k =>
    simp only [check,Bool.and_eq_true,decide_eq_true_eq] at h
    exact ⟨by rw [Report.assigned,h.1],h.2⟩
  | branch l r i j =>
    cases n with
    | zero => cases h
    | succ n =>
      rw [check,Bool.and_eq_true] at h
      obtain ⟨a,b⟩ := i _ _ h.1
      obtain ⟨c,d⟩ := j _ _ h.2
      rw [Report.assigned,Report.total,a,b,c,d,split,List.countP_append]
      exact ⟨rfl,rfl⟩

theorem exactlyOnce {test : Bits → Bool} {n : Nat} {r : Report}
    (h : check test [] n r = true) :
    (r.assigned n).Nodup ∧ (∀ x, x ∈ r.assigned n ↔ x.length = n) ∧
    r.total = (words n).countP test := by
  have a := partition _ _ _ _ h
  have e : cell [] n = words n := by simp [cell]
  rw [e] at a
  rw [a.1]
  exact ⟨distinct n,fun x => member x n,a.2⟩

def countSpec (test : Bits → Bool) : Spec where
  Input := Nat
  pre _ := True
  Out _ := Nat
  post n k := k = (words n).countP test

def checker (test : Bits → Bool) : (countSpec test).Checker where
  Witness _ _ := Report
  test n k r := decide ((show Nat from k) = r.total) && check test [] n r
  sound _ _ _ _ h := by
    rw [Bool.and_eq_true] at h
    exact (of_decide_eq_true h.1).trans (exactlyOnce h.2).2.2

namespace Trial
open CNF CNF.Triangle

def evaluate (xs : Bits) := test (fun i => (xs.drop (i-1)).head?.getD false) formula
def shards : Report := .branch (.leaf [false] 0)
  (.branch (.leaf [true,false] 0) (.leaf [true,true] 0))

theorem accepted : check evaluate [] 3 shards = true := by decide
theorem count : (words 3).countP evaluate = 0 := (exactlyOnce accepted).2.2.symm

/-- Arbitrary assignments agree with their three-bit projection on every
    variable used by the original six clauses. -/
theorem projection (v : Assignment) : evaluate [v 1,v 2,v 3] = test v formula := rfl

theorem contradiction : Unsat formula := by
  intro v sat
  have m := (member [v 1,v 2,v 3] 3).mpr rfl
  apply (List.countP_eq_zero.mp count) _ m
  exact (projection v).trans ((test_iff v formula).mpr sat)

theorem independentSet : ∀ x, ¬ legal x :=
  exclude legal encode (fun x => (exactEncoding x).mpr) contradiction

def duplicate : Report := .branch (.leaf [false] 0)
  (.branch (.leaf [true,false] 0) (.leaf [true,false] 0))
theorem controls :
    check evaluate [] 3 duplicate = false ∧ check evaluate [] 3 (.leaf [] 0) = true ∧
    check (fun b => b.headD false) [] 3 (.branch (.leaf [false] 4) (.leaf [true] 0)) = false ∧
    check (fun b => b.headD false) [] 3 (.branch (.leaf [false] 0) (.leaf [true] 4)) = true :=
  by decide
end Trial
end NyeStack.Cube
