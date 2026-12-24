/-! Synchronous stock balance. All amounts refer to one tick in one unit.
A packet in transit becomes available at the start of the next tick.
New arrivals enter transit, never the current stock. -/
namespace NyeStack.Transit
set_option genInjectivity false

structure Stock where
  ready : Nat
  moving : Nat

structure Ports where
  enter : Nat
  leave : Nat

def total (x : Stock) := x.ready + x.moving

def Legal (x : Stock) (p : Ports) (y : Stock) :=
  y.ready + p.leave = total x ∧ y.moving = p.enter

def rest : Nat → Nat → Nat
  | n,0 => n
  | n,b+1 => rest n.pred b

def advance (x : Stock) (p : Ports) : Stock := ⟨rest (total x) p.leave,p.enter⟩

theorem cancel (a b k : Nat) (e : a+k=b+k) : a=b := by
  induction k with
  | zero => exact e
  | succ k ih => exact ih (Nat.succ.inj e)

theorem remainder (a b : Nat) (ok : b ≤ a) : rest a b + b = a := by
  induction b generalizing a with
  | zero => rfl
  | succ b ih =>
    cases a with
    | zero => exact False.elim (Nat.not_succ_le_self b (Nat.le_trans ok (Nat.zero_le b)))
    | succ a =>
      exact congrArg Nat.succ (ih a (Nat.le_of_succ_le_succ ok))

theorem exactStep (x : Stock) (p : Ports) (y : Stock) :
    Legal x p y ↔ p.leave ≤ total x ∧ y = advance x p := by
  constructor
  · rintro ⟨e,s⟩
    have ok := Nat.le_trans (Nat.le_add_left p.leave y.ready) (Nat.le_of_eq e)
    refine ⟨ok,?_⟩
    have h := cancel y.ready (rest (total x) p.leave) p.leave (e.trans (remainder _ _ ok).symm)
    cases y with
    | mk a b =>
      change a = _ at h
      change b = _ at s
      rw [h,s]
      rfl
  · rintro ⟨ok,rfl⟩
    exact ⟨remainder _ _ ok,rfl⟩

theorem balance (x : Stock) (p : Ports) (y : Stock) (h : Legal x p y) :
    total y + p.leave = total x + p.enter := by
  unfold total
  rw [Nat.add_assoc,Nat.add_comm y.moving,← Nat.add_assoc,h.1,h.2]
  rfl

/-- A chain retains both ends. All inflows and outflows are counted. -/
inductive Chain : Stock → Stock → Nat → Nat → Prop where
  | hold (x) : Chain x x 0 0
  | step {x y z : Stock} {i o : Nat} (p : Ports) :
      Legal x p y → Chain y z i o → Chain x z (p.enter+i) (p.leave+o)

theorem ledger {x y : Stock} {i o : Nat} (h : Chain x y i o) :
    total y + o = total x + i := by
  induction h with
  | hold => rfl
  | step p h _ ih =>
    rw [Nat.add_comm p.leave,← Nat.add_assoc,ih,Nat.add_assoc,
      Nat.add_comm _ p.leave,← Nat.add_assoc,balance _ _ _ h,Nat.add_assoc]

theorem unique (x : Stock) (p : Ports) (ok : p.leave ≤ total x) :
    Legal x p (advance x p) ∧ ∀ y, Legal x p y → y = advance x p :=
  ⟨(exactStep _ _ _).mpr ⟨ok,rfl⟩,fun y h => ((exactStep _ _ y).mp h).2⟩

theorem delayed :
    Legal ⟨5,1⟩ ⟨3,2⟩ ⟨4,3⟩ ∧ total ⟨4,3⟩ + 2 = total ⟨5,1⟩ + 3 := by
  have h := (unique ⟨5,1⟩ ⟨3,2⟩ (show 2 ≤ 6 by decide)).1
  exact ⟨h,balance _ _ _ h⟩

theorem misplaced :
    total ⟨5,2⟩ + 2 = total ⟨5,1⟩ + 3 ∧ ¬Legal ⟨5,1⟩ ⟨3,2⟩ ⟨5,2⟩ :=
  ⟨rfl,fun h => (show 2 ≠ 3 by decide) h.2⟩

theorem overdraw : ¬∃ y, Legal ⟨0,0⟩ ⟨1,1⟩ y :=
  fun ⟨y,h⟩ => Nat.not_succ_le_self 0 ((exactStep _ _ y).mp h).1

end NyeStack.Transit
