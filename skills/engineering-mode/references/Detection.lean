import Weighted

/-! A finite one-output response including a distinguished loss outcome.
All weights have an explicit denominator. A background count belongs to
the observation bin after the response has been applied. -/
namespace NyeStack.Detection
open Weighted
set_option genInjectivity false

variable {X Y : Type}

def present : Option Y → Nat
  | none => 0
  | some _ => 1

def lost : Option Y → Nat
  | none => 1
  | some _ => 0

def bin (choose : Y → Bool) : Option Y → Nat
  | none => 0
  | some y => if choose y then 1 else 0

theorem separate (rows : Rows (Option Y)) :
    integral present rows + integral lost rows = mass rows := by
  induction rows with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨y,w⟩ := a
    cases y with
    | none =>
      change 0 + integral present xs + (w*1 + integral lost xs) = w*1 + mass xs
      rw [Nat.zero_add,Nat.add_left_comm,ih]
    | some y =>
      change w*1 + integral present xs + (0 + integral lost xs) = w*1 + mass xs
      rw [Nat.zero_add,Nat.add_assoc,ih]

theorem retained (p : Law X) (k : Kernel X (Option Y)) :
    integral present (mix p k).rows + integral lost (mix p k).rows =
    k.denominator * mass p.rows :=
  (separate _).trans (normalization p k)

def expose (n b : Nat) (fraction : Nat × Nat) : Nat × Nat :=
  (n * fraction.1 + b * fraction.2,fraction.2)

def recorded (p : Law X) (k : Kernel X (Option Y)) (choose : Y → Bool) (n b : Nat) :=
  expose n b (expectation (mix p k) (bin choose))

theorem response (p : Law X) (k : Kernel X (Option Y)) (choose : Y → Bool) (n b : Nat) :
    recorded p k choose n b =
      (n * integral (fun x => integral (bin choose) (k.atRow x).rows) p.rows +
        b * (k.denominator * mass p.rows),k.denominator * mass p.rows) := by
  unfold recorded
  rw [expectationMix]
  rfl

def half : Kernel Bool (Option Bool) where
  atRow t := ⟨[(some t,1),(none,1)],Nat.succ_pos 1⟩
  denominator := 2
  nonzero := Nat.succ_pos _
  common _ := rfl

def selection : Kernel Bool (Option Bool) where
  atRow
    | true => ⟨[(some true,4)],by decide⟩
    | false => ⟨[(some false,1),(none,3)],by decide⟩
  denominator := 4
  nonzero := Nat.succ_pos _
  common t := by cases t <;> rfl

theorem counts :
    recorded fair selection id 8 0 = (32,8) ∧
    recorded fair selection (fun y => !y) 8 0 = (8,8) ∧
    recorded fair selection id 8 1 = (40,8) := by
  rw [response,response,response]
  exact ⟨rfl,rfl,rfl⟩

theorem lostThree :
    integral lost (mix fair selection).rows = 3 ∧
    integral present (mix fair selection).rows + integral lost (mix fair selection).rows = 8 :=
  ⟨rfl,retained fair selection⟩

theorem twice :
    recorded fair half (fun _ => true) 4 0 ≠ recorded fair half (fun _ => true) 2 0 :=
  fun h => (show 8 ≠ 4 by decide) (congrArg Prod.fst h)

end NyeStack.Detection
