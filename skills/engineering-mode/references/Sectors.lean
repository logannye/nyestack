import Weighted
/-!
Communicating classes are certified by two obligations. Positive steps
keep a label, and every pair with the same label has a path. Neither
condition follows from stationarity or a constant energy readout.
-/
namespace NyeStack.Sectors
set_option genInjectivity false
open Weighted
variable {X C : Type}

inductive Supported (x : X) : Rows X → Prop
  | here (w : Nat) (xs : Rows X) (positive : 0 < w) : Supported x ((x,w)::xs)
  | later (r : X × Nat) (xs : Rows X) (h : Supported x xs) : Supported x (r::xs)

variable (k : Kernel X X)

inductive Path (x : X) : X → Prop
  | start : Path x x
  | step {y z : X} : Path x y → Supported z (k.atRow y).rows → Path x z

variable (label : X → C)
def Closed := ∀ x y, Supported y (k.atRow x).rows → label x = label y
def Connected := ∀ x y, label x = label y → Path k x y

theorem classify (h : Closed k label) (c : Connected k label) (x y : X) :
    Path k x y ↔ label x = label y := by
  constructor
  · intro p
    induction p with
    | start => rfl
    | step _ s ih => exact ih.trans (h _ _ s)
  · exact c x y

def Stationary (p : Law X) :=
  ∀ f : X → Nat, expectation (mix p k) f = (k.denominator * integral f p.rows,
    k.denominator * mass p.rows)

abbrev State := Bool × Bool
def flip (x : State) : State := (x.1,!x.2)
def move := deterministic flip
def target : Law State :=
  ⟨[((true,false),1),((true,true),1),((false,false),1),((false,true),1)],by decide⟩
def trapped : Law State := ⟨[((true,false),1),((true,true),1)],by decide⟩

theorem closed : Closed move Prod.fst := by
  intro x y h
  change Supported y [(flip x,1)] at h
  cases h with
  | here => rfl
  | later _ _ bad => cases bad

theorem complete : Connected move Prod.fst := by
  rintro ⟨a,b⟩ ⟨c,d⟩ e
  change a = c at e
  cases e
  have step (x : State) : Path move x (flip x) :=
    .step .start (.here 1 [] (Nat.zero_lt_succ _))
  cases b <;> cases d
  · exact .start
  · exact step (a,false)
  · exact step (a,true)
  · exact .start

theorem classes (x y : State) : Path move x y ↔ x.1 = y.1 :=
  classify move Prod.fst closed complete x y

theorem balanced : Stationary move target := by
  intro f
  unfold move
  rw [image]
  have swap (a b c d : Nat) :
      1*b+(1*a+(1*d+(1*c+0))) = 1*(1*a+(1*b+(1*c+(1*d+0)))) := by
    rw [Nat.one_mul (_ + _),Nat.add_zero,Nat.add_zero,← Nat.add_assoc,← Nat.add_assoc (1*a),
      Nat.add_comm (1*b) (1*a),Nat.add_comm (1*d) (1*c)]
  exact congrArg (fun w => (w,4)) (swap (f (true,false)) (f (true,true))
    (f (false,false)) (f (false,true)))

def energy (_ : State) := 3
def up (x : State) := score x.1

theorem missing :
    ¬Path move (true,false) (false,true) ∧
    expectation trapped energy = (6,2) ∧ expectation target energy = (12,4) ∧
    expectation trapped up = (2,2) ∧ expectation target up = (2,4) ∧
    (2:Nat)*4 ≠ 2*2 :=
  ⟨fun h => Bool.noConfusion ((classes _ _).mp h),rfl,rfl,rfl,rfl,by decide⟩

end NyeStack.Sectors
