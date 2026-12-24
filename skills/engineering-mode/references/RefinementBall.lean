import Contraction
/-!
A complete ball in which one correction determines the first
coordinate and a second determines the omitted coordinate.
-/
namespace NyeStack.RefinementBall
set_option genInjectivity false
open Contraction

abbrev State := Bool × Bool

def agree : Nat → State → State → Prop
  | 0,_,_ => True
  | 1,x,y => x.1 = y.1
  | _+2,x,y => x = y

theorem all (x : State) (n : Nat) : agree n x x := by
  cases n with
  | zero => exact True.intro
  | succ n => cases n <;> rfl

def space : Ball State where
  has _ := True
  near := agree
  loss := 0
  coarse _ _ _ _ := True.intro
  lower := by
    intro n x y h
    cases n with
    | zero => exact True.intro
    | succ n =>
      change x = y at h
      rw [h]
      exact all _ _
  join := by
    intro n x y z h g
    cases n with
    | zero => exact True.intro
    | succ n =>
      cases n with
      | zero =>
        change x.1 = y.1 at h
        exact h.symm.trans g
      | succ n =>
        change x = y at h
        exact h.symm.trans g
  separate _ _ h := h 2
  complete := by
    intro f _ h
    obtain ⟨k,z⟩ := h 2
    refine ⟨f k,True.intro,fun n => ⟨k,?_⟩⟩
    intro i g
    have e : f i = f k := z i k g (Nat.le_refl _)
    rw [e]
    exact all _ _

def model : Problem State where
  ball := space
  center := (false,false)
  base := True.intro
  step x := (true,x.1)
  solves x := x.1 = true ∧ x.2 = x.1
  invariant _ _ := True.intro
  closer := by
    intro n x y _ _ h
    cases n with
    | zero => rfl
    | succ n =>
      have a : x.1 = y.1 := by
        cases n with
        | zero => exact h
        | succ n => exact congrArg Prod.fst (show x = y from h)
      exact congrArg (fun p => (true,p)) a
  original := by
    intro x _
    constructor
    · intro h
      exact ⟨congrArg Prod.fst h.symm,congrArg Prod.snd h.symm⟩
    · intro h
      exact (congrArg (fun b => (b,x.1)) h.1.symm).trans
        (congrArg (fun b => (x.1,b)) h.2.symm)

theorem corrected :
    (∃ x, model.solves x ∧ ∀ y, model.solves y → y = x) ∧
    (iter model 1).1 = true ∧ ¬ model.solves (iter model 1) ∧ model.solves (iter model 2) := by
  obtain ⟨x,_,s,_,u⟩ := localSolution model
  exact ⟨⟨x,s,fun y h => u y True.intro h⟩,rfl,
    fun h => Bool.noConfusion h.2,⟨rfl,rfl⟩⟩

end NyeStack.RefinementBall
