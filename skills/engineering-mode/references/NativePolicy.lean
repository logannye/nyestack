/-!
Evaluate the joint state including memory and topology. An outside
action can rewrite the policy coordinate. Its first disagreement must
be checked on the common prefix, before any divergences can accumulate.
-/
namespace NyeStack.NativePolicy
set_option genInjectivity false
variable {X P : Type}

structure Policy (X P : Type) where
  update : X → X
  read : X → P
  set : X → P → X
  setRead : ∀ x p, read (set x p) = p
  unchanged : ∀ x, set x (read x) = x

variable (p : Policy X P) (x : X) (action : Nat → P)

def native : Nat → X
  | 0 => x
  | n+1 => p.update (native n)

def imposed : Nat → X
  | 0 => x
  | n+1 => p.set (p.update (imposed n)) (action n)

def Follows (n : Nat) := ∀ i, i < n → p.read (native p x (i+1)) = action i

theorem agree (n : Nat) (h : Follows p x action n) :
    imposed p x action n = native p x n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change p.set (p.update (imposed p x action n)) (action n) = _
    rw [ih (fun i lt => h i (Nat.le.step lt)),← h n (Nat.lt_succ_self n)]
    exact p.unchanged _

theorem prefixRule (n : Nat) :
    Follows p x action n ↔ ∀ i, i ≤ n → imposed p x action i = native p x i := by
  constructor
  · intro h i le
    exact agree p x action i (fun j lt => h j (Nat.lt_of_lt_of_le lt le))
  · intro h i lt
    rw [← h (i+1) lt]
    exact p.setRead _ _

theorem first (n : Nat) (h : Follows p x action n)
    (bad : p.read (p.update (imposed p x action n)) ≠ action n) :
    (∀ i, i ≤ n → imposed p x action i = native p x i) ∧
    imposed p x action (n+1) ≠ native p x (n+1) ∧ ¬ Follows p x action (n+1) := by
  have diff : p.read (native p x (n+1)) ≠ action n := by
    rw [agree p x action n h] at bad
    exact bad
  refine ⟨(prefixRule p x action n).mp h,?_,fun a => diff (a n (Nat.lt_succ_self _))⟩
  intro same
  apply diff
  rw [← same]
  exact p.setRead _ _

abbrev Joint := Bool × Bool × Unit × Bool

def model : Policy Joint Bool where
  update y := (xor y.2.1 y.2.2.2,!y.2.1,y.2.2.1,!y.2.2.2)
  read y := y.2.1
  set y z := (y.1,z,y.2.2.1,y.2.2.2)
  setRead _ _ := rfl
  unchanged _ := rfl

def start : Joint := (false,false,(),false)
def hold (_ : Nat) := true

theorem returnAfterTwo : native model start 2 = start ∧ native model start 1 ≠ start :=
  ⟨rfl,fun h => Bool.noConfusion (congrArg (fun y : Joint => y.2.1) h)⟩

theorem impossible :
    (∀ i, i ≤ 1 → imposed model start hold i = native model start i) ∧
    imposed model start hold 2 ≠ native model start 2 ∧ ¬ Follows model start hold 2 := by
  apply first
  · intro i lt
    have e := Nat.le_antisymm (Nat.le_of_succ_le_succ lt) (Nat.zero_le i)
    cases e
    rfl
  · exact fun h => Bool.noConfusion h

theorem effect :
    (imposed model start hold 3).1 = true ∧ (native model start 3).1 = false := ⟨rfl,rfl⟩

end NyeStack.NativePolicy
