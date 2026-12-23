import Capability
import Std

/-! A snapshot fixes the population before results arrive. Each identity includes
    its revision. Null is an explicit deletion. A retry is identical in all fields. -/
namespace NyeStack.Inventory

structure Key where
  tenant : Nat
  item : Nat
  revision : Nat
  deriving DecidableEq

structure Event where
  key : Key
  payload : Option (List UInt8)
  deriving DecidableEq

structure Batch where
  snapshot : Nat
  events : List Event

def copies (retry : Bool) (xs : List Event) (e : Event) : Nat :=
  if retry then min 1 (xs.count e) else xs.count e

def agrees (retry : Bool) (expected seen : Batch) :=
  expected.snapshot = seen.snapshot ∧ (expected.events.map Event.key).Nodup ∧
  ∀ e, expected.events.count e = copies retry seen.events e

def check (retry : Bool) (expected seen : Batch) : Bool :=
  decide (expected.snapshot = seen.snapshot ∧ (expected.events.map Event.key).Nodup) &&
    (expected.events ++ seen.events).all fun e =>
      decide (expected.events.count e = copies retry seen.events e)

theorem exactCheck (retry : Bool) (a b : Batch) : check retry a b = true ↔ agrees retry a b := by
  simp only [check,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true,List.mem_append]
  constructor
  · rintro ⟨⟨s,u⟩,matchRows⟩
    refine ⟨s,u,fun e => ?_⟩
    by_cases p : e ∈ a.events ∨ e ∈ b.events
    · exact matchRows e p
    · have x := List.count_eq_zero.mpr (fun h => p (.inl h))
      have y := List.count_eq_zero.mpr (fun h => p (.inr h))
      simp [x,y,copies]
  · exact fun h => ⟨⟨h.1,h.2.1⟩,fun e _ => h.2.2 e⟩

theorem presence {retry : Bool} {a b : Batch} (h : agrees retry a b) (e : Event) :
    e ∈ a.events ↔ e ∈ b.events := by
  rw [← List.count_pos_iff,← List.count_pos_iff,h.2.2]
  unfold copies
  split <;> omega

theorem unique {α β : Type} (f : α → β) {xs : List α} (d : (xs.map f).Nodup)
    {x y : α} (i : x ∈ xs) (j : y ∈ xs) (e : f x = f y) : x = y := by
  induction xs with
  | nil => cases i
  | cons a xs ih =>
    obtain ⟨absent,rest⟩ := List.nodup_cons.mp d
    rcases List.mem_cons.mp i with rfl | tail
    · rcases List.mem_cons.mp j with rfl | tail
      · rfl
      · exact (absent (List.mem_map.mpr ⟨_,tail,e.symm⟩)).elim
    · rcases List.mem_cons.mp j with rfl | tail'
      · exact (absent (List.mem_map.mpr ⟨_,tail,e⟩)).elim
      · exact ih rest tail tail'

theorem identical {retry : Bool} {a b : Batch} (h : check retry a b = true)
    {x y : Event} (i : x ∈ b.events) (j : y ∈ b.events) (same : x.key = y.key) : x = y := by
  have ok := (exactCheck _ _ _).mp h
  exact unique Event.key ok.2.1 ((presence ok x).mpr i) ((presence ok y).mpr j) same

def spec (retry : Bool) : Spec where
  Input := Batch
  pre _ := True
  Out _ := Batch
  post := agrees retry

def checker (retry : Bool) : (spec retry).Checker where
  Witness _ _ := Unit
  test a b _ := check retry a b
  sound a b _ _ := (exactCheck retry a b).mp

def update : Event := ⟨⟨1,3,1⟩,some [0]⟩
def deletion : Event := ⟨⟨1,3,2⟩,none⟩
def before : Batch := ⟨9,[update,deletion]⟩

theorem retryPolicy :
    check true before ⟨9,[deletion,update,update]⟩ = true ∧
    check false before ⟨9,[deletion,update,update]⟩ = false ∧
    check false before ⟨9,[deletion,update]⟩ = true ∧ check true ⟨9,[]⟩ ⟨9,[]⟩ = true := by
  decide +kernel

theorem missingDeletion :
    check true before ⟨9,[update,update]⟩ = false ∧
    check true before ⟨9,[update,{deletion with payload := some []}]⟩ = false ∧
    check true before ⟨9,[update,deletion,{update with payload := some [1]}]⟩ = false ∧
    check true before ⟨10,before.events⟩ = false ∧
    check true ⟨9,[update,update]⟩ ⟨9,[update]⟩ = false := by decide +kernel

end NyeStack.Inventory
