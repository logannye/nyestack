import RaceClock
/-!
Two possible events with the same integrated marks. Scaling both
rates preserves the event. Changing just one changes its identity.
-/
namespace NyeStack.JumpUse
set_option genInjectivity false
open RaceClock Weighted

def select (left right : Nat) : Bool → Nat
  | false => left
  | true => right

def race (a b x y : Nat) (ha : 0 < a) (hb : 0 < b) (pick : Bool)
    (wins : ∀ w, pick ≠ w → select x y pick < select x y w) : Race Bool Bool Unit where
  same := fun a b => inferInstanceAs (Decidable (a = b))
  rate _ := select a b
  positive _ w := by cases w; exact ha; exact hb
  wait _ _ := select x y
  take _ _ := pick
  unique _ _ := wins

def baseline := race 2 3 30 20 (by decide) (by decide) true
  (by intro w; cases w <;> decide)
def fast := race 20 30 3 2 (by decide) (by decide) true
  (by intro w; cases w <;> decide)
def partialRise := race 20 3 3 20 (by decide) (by decide) false
  (by intro w; cases w <;> decide)

theorem sameMarks : Matched baseline fast 10 :=
  ⟨by decide,by intro x w; cases w <;> rfl,by intro x e w; cases w <;> rfl⟩

def jump (_ a : Bool) := a
def tapes : Law (Bool × List Unit) :=
  ⟨[((false,[()]),2),((false,[]),1),((true,[]),1)],by decide⟩

def byTwenty : Option Nat → Nat
  | none => 0
  | some t => score (decide (t ≤ 20))

theorem transported :
    expectation (mix tapes (deterministic (fun z => arrival jump id baseline z.1 z.2))) byTwenty =
      (3,4) := by
  rw [law jump id sameMarks]
  rfl

theorem elapsed :
    arrival jump id baseline false [()] = some 20 ∧
    arrival jump id fast false [()] = some 2 ∧
    arrival jump id fast true [] = some 0 ∧
    arrival jump id fast false [] = none :=
  ⟨passage jump id sameMarks false [()],rfl,rfl,rfl⟩

theorem changed :
    (∀ x e w, baseline.rate x w * baseline.wait x e w =
               partialRise.rate x w * partialRise.wait x e w) ∧
    arrival jump id partialRise false [()] = none ∧
    ¬ ∃ c, Matched baseline partialRise c := by
  refine ⟨by intro x e w; cases w <;> rfl,rfl,?_⟩
  rintro ⟨c,h⟩
  have bad : true = false := winner h false ()
  cases bad

/-- For the separate two-state chain, compare the two directions. -/
theorem directionRates :
    (2:Nat)*30 = 3*20 ∧ (3:Nat)*50 = 30*5 ∧ (2:Nat)*10 = 20 ∧
    (2:Nat)*3 ≠ 3*20 ∧ (3:Nat)*23 ≠ 3*5 :=
  ⟨rfl,rfl,rfl,by decide,by decide⟩

end NyeStack.JumpUse
