/-! Local simulation with exact finite traces and a separate materialization bill. -/
namespace NyeStack.Execution
set_option genInjectivity false

variable {X Y I A : Type}

inductive Steps (next : X → Option X) : X → Nat → X → Prop
  | done (x) : Steps next x 0 x
  | tick {x t y n} : next x = some t → Steps next t n y → Steps next x (n+1) y

theorem append {next : X → Option X} {x y z : X} {m n : Nat}
    (p : Steps next x m y) (q : Steps next y n z) : Steps next x (m+n) z := by
  induction p with
  | done => rw [Nat.zero_add]; exact q
  | tick step _ ih =>
    rw [Nat.succ_add]
    exact .tick step (ih q)

structure Bridge (X Y : Type) where
  source : X → Option X
  target : Y → Option Y
  related : X → Y → Prop
  allowance : Nat
  advance : ∀ x y z, related x y → source x = some z →
    ∃ k t, Steps target y k t ∧ k ≤ allowance ∧ related z t
  halt : ∀ x y, related x y → (source x = none ↔ target y = none)

theorem iterate (m : Bridge X Y) (x z : X) (n : Nat) (p : Steps m.source x n z)
    (y : Y) (r : m.related x y) :
    ∃ k t, Steps m.target y k t ∧ k ≤ m.allowance*n ∧ m.related z t := by
  induction p generalizing y with
  | done => exact ⟨0,y,.done _,Nat.le_refl _,r⟩
  | @tick x u w i h _ ih =>
    obtain ⟨j,t,a,b,c⟩ := m.advance x y u r h
    obtain ⟨k,v,d,e,f⟩ := ih t c
    exact ⟨j+k,v,append a d,by
      rw [Nat.mul_succ,Nat.add_comm j]
      exact Nat.add_le_add e b,f⟩

/-- The output in this cost model is a fully materialized word.
Writing at least one unit per symbol is an explicit premise. -/
structure Interface (m : Bridge X Y) (I A : Type) where
  enter : I → X
  setup : I → Y × Nat
  answer : X → List A
  emit : Y → List A × Nat
  init : ∀ i, m.related (enter i) (setup i).1
  agree : ∀ x y, m.related x y → m.source x = none → (emit y).1 = answer x
  paid : ∀ y, m.target y = none → (emit y).1.length ≤ (emit y).2

theorem transfer (m : Bridge X Y) (c : Interface m I A) (i : I) (n : Nat) (x : X)
    (p : Steps m.source (c.enter i) n x) (h : m.source x = none) :
    ∃ k y, Steps m.target (c.setup i).1 k y ∧ m.target y = none ∧
      (c.emit y).1 = c.answer x ∧
      (c.answer x).length ≤ (c.setup i).2 + k + (c.emit y).2 ∧
      (c.setup i).2 + k + (c.emit y).2 ≤ (c.setup i).2 + m.allowance*n + (c.emit y).2 := by
  obtain ⟨k,y,s,b,r⟩ := iterate m _ _ _ p _ (c.init i)
  have endAt := (m.halt x y r).mp h
  have eq := c.agree x y r h
  refine ⟨k,y,s,endAt,eq,?_,Nat.add_le_add (Nat.add_le_add (Nat.le_refl _) b) (Nat.le_refl _)⟩
  rw [← eq]
  exact Nat.le_trans (c.paid y endAt) (Nat.le_add_left _ _)

def tick : Nat → Option Nat
  | 0 => none
  | n+1 => some n

def twice : Bridge Nat Nat where
  source := tick
  target := tick
  related x y := y = 2*x
  allowance := 2
  advance x y z r h := by
    cases x with
    | zero => cases h
    | succ n =>
      have e : n = z := Option.some.inj h
      subst z
      rw [r,Nat.mul_succ]
      exact ⟨2,2*n,.tick rfl (.tick rfl (.done _)),Nat.le_refl _,rfl⟩
  halt x y r := by
    rw [r]
    cases x with
    | zero => exact Iff.rfl
    | succ n => rw [Nat.mul_succ]; exact ⟨(fun h => nomatch h),(fun h => nomatch h)⟩

def three : Interface twice Nat Bool where
  enter n := n
  setup n := (2*n,1)
  answer _ := [true,false,true]
  emit _ := ([true,false,true],3)
  init _ := rfl
  agree _ _ _ _ := rfl
  paid _ _ := Nat.le_refl _

theorem costs :
    ∃ k y, Steps tick 4 k y ∧ tick y = none ∧
      (three.emit y).1 = [true,false,true] ∧
      3 ≤ 1+k+(three.emit y).2 ∧ 1+k+(three.emit y).2 ≤ 8 :=
  transfer twice three 2 2 0 (.tick rfl (.tick rfl (.done _))) rfl

theorem compact :
    (three.emit 0).1 = [true,false,true] ∧ ¬ (three.emit 0).1.length ≤ (three.setup 0).2 :=
  ⟨rfl,show ¬ 3 ≤ 1 by decide⟩

end NyeStack.Execution
