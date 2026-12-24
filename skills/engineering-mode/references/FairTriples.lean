/-!
Three fair bits with independent pairs. A common mass unit is four
quarters. At any admissible split of a quarter the two parity classes
give exactly the required pair margins. No divisibility or finite
precision is required of the scalar type.
-/
namespace NyeStack.FairTriples
set_option genInjectivity false
variable {X : Type}

/-- Nonnegative masses ordered by additive extension. -/
structure Scale (X : Type) where
  plus : X → X → X
  le : X → X → Prop
  commute : ∀ a b, plus a b = plus b a
  order : ∀ a b, le a b ↔ ∃ c, plus a c = b
  cancel : ∀ a b c, plus a b = plus a c → b = c
  quarter : X
  unit : X
  norm : plus (plus quarter quarter) (plus quarter quarter) = unit

abbrev Cube (X : Type) := Bool → Bool → Bool → X
variable (s : Scale X)

structure Pairs (m : Cube X) : Prop where
  first : ∀ b c, s.plus (m false b c) (m true b c) = s.quarter
  second : ∀ a c, s.plus (m a false c) (m a true c) = s.quarter
  third : ∀ a b, s.plus (m a b false) (m a b true) = s.quarter

def marginal (m : Cube X) (a : Bool) :=
  s.plus (s.plus (m a false false) (m a false true))
         (s.plus (m a true false) (m a true true))

theorem fair (m : Cube X) (h : Pairs s m) (a : Bool) :
    marginal s m a = s.plus s.quarter s.quarter := by
  rw [marginal,h.third,h.third]

theorem normalized (m : Cube X) (h : Pairs s m) :
    s.plus (marginal s m false) (marginal s m true) = s.unit := by
  rw [fair s m h,fair s m h]
  exact s.norm

def parity (t r : X) : Cube X := fun a b c =>
  if (a ^^ b ^^ c) then r else t

theorem fill {t r : X} (h : s.plus t r = s.quarter) : Pairs s (parity t r) := by
  have k := (s.commute r t).trans h
  constructor <;> intro a b <;> cases a <;> cases b <;> first | exact h | exact k

theorem range (t : X) : (∃ m, Pairs s m ∧ m false false false = t) ↔ s.le t s.quarter := by
  constructor
  · rintro ⟨m,h,rfl⟩
    exact (s.order _ _).mpr ⟨_,h.third false false⟩
  · intro v
    obtain ⟨r,e⟩ := (s.order _ _).mp v
    exact ⟨parity t r,fill s e,rfl⟩

theorem oneFreedom (m p : Cube X) (h : Pairs s m) (k : Pairs s p)
    (anchor : m false false false = p false false false) (a b c : Bool) : m a b c = p a b c := by
  have third : m false false true = p false false true := by
    apply s.cancel (m false false false)
    rw [h.third,anchor,k.third]
  have line (z : Bool) : m false false z = p false false z := by
    cases z
    · exact anchor
    · exact third
  have face (y z : Bool) : m false y z = p false y z := by
    cases y with
    | false => exact line z
    | true =>
      apply s.cancel (m false false z)
      rw [h.second,line,k.second]
  cases a with
  | false => exact face b c
  | true =>
    apply s.cancel (m false b c)
    rw [h.first,face,k.first]

theorem cancel (a b c : Nat) (h : a+b=a+c) : b=c := by
  induction a with
  | zero => rw [Nat.zero_add,Nat.zero_add] at h; exact h
  | succ a ih =>
    rw [Nat.succ_add,Nat.succ_add] at h
    exact ih (Nat.succ.inj h)

def ticks (d : Nat) : Scale Nat where
  plus := Nat.add
  le := Nat.le
  commute := Nat.add_comm
  order a _ := ⟨Nat.le.dest,fun ⟨c,h⟩ => h ▸ Nat.le_add_right a c⟩
  cancel := cancel
  quarter := d
  unit := (d+d)+(d+d)
  norm := rfl

theorem eighths (t : Nat) :
    (∃ m, Pairs (ticks 2) m ∧ m false false false = t) ↔ t ≤ 2 := range (ticks 2) t

theorem notProduct :
    Pairs (ticks 2) (parity 0 2) ∧ Pairs (ticks 2) (parity 2 0) ∧
    parity 0 2 false false false ≠ (1:Nat) ∧ parity 2 0 false false false ≠ (1:Nat) :=
  ⟨fill _ rfl,fill _ rfl,by decide,by decide⟩

end NyeStack.FairTriples
