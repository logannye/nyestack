/-!
An abelian presentation with relations 2e = 0 and a e + 2f = 0.
The carrier is given in normal coordinates. Its operation has a carry
into the kernel. The quotient projection forgets the kernel coordinate.
-/
namespace NyeStack.TwoExtension
set_option genInjectivity false

def odd : Nat → Bool
  | 0 => false
  | n+1 => !(odd n)

def magnitude : Int → Nat
  | .ofNat n => n
  | .negSucc n => n+1

def Even (a : Int) := ∃ k : Nat, magnitude a = k+k
def twist (a : Int) := odd (magnitude a)

theorem double (k : Nat) : odd (k+k) = false := by
  induction k with
  | zero => rfl
  | succ k ih =>
    rw [Nat.succ_add,Nat.add_succ]
    change (!(!(odd (k+k)))) = false
    rw [ih]
    rfl

theorem pairs (n : Nat) : odd n = false → ∃ k, n = k+k := by
  have decomp : ∃ k, n = k+k+(if odd n then 1 else 0) := by
    induction n with
    | zero => exact ⟨0,rfl⟩
    | succ n ih =>
      obtain ⟨k,h⟩ := ih
      change ∃ t, n+1 = t+t+(if !(odd n) then 1 else 0)
      cases eq : odd n with
      | false =>
        rw [eq] at h
        exact ⟨k,congrArg Nat.succ h⟩
      | true =>
        rw [eq] at h
        refine ⟨k+1,?_⟩
        rw [Nat.succ_add,Nat.add_succ]
        exact congrArg Nat.succ h
  intro t
  obtain ⟨k,h⟩ := decomp
  rw [t] at h
  exact ⟨k,h⟩

theorem parity (a : Int) : twist a = false ↔ Even a := by
  constructor
  · exact pairs _
  · rintro ⟨k,h⟩
    unfold twist
    rw [h,double]

abbrev Rep := Bool × Bool
def O : Rep := (false,false)
def E : Rep := (true,false)
def F : Rep := (false,true)
def add (t : Bool) (x y : Rep) :=
  (Bool.xor (Bool.xor x.1 y.1) (t && x.2 && y.2),Bool.xor x.2 y.2)

structure Group (X : Type) where
  zero : X
  op : X → X → X
  neg : X → X
  unit : ∀ x, op zero x = x
  inv : ∀ x, op (neg x) x = zero
  comm : ∀ x y, op x y = op y x
  assoc : ∀ x y z, op (op x y) z = op x (op y z)

def group (t : Bool) : Group Rep where
  zero := O
  op := add t
  neg x := (Bool.xor x.1 (t && x.2),x.2)
  unit := by rintro ⟨a,b⟩; cases t <;> cases a <;> cases b <;> rfl
  inv := by rintro ⟨a,b⟩; cases t <;> cases a <;> cases b <;> rfl
  comm := by
    rintro ⟨a,b⟩ ⟨c,d⟩
    cases t <;> cases a <;> cases b <;> cases c <;> cases d <;> rfl
  assoc := by
    rintro ⟨a,b⟩ ⟨c,d⟩ ⟨e,f⟩
    cases t <;> cases a <;> cases b <;> cases c <;> cases d <;>
      cases e <;> cases f <;> rfl

def Section (t : Bool) (s : Bool → Rep) :=
  s false = O ∧ (∀ b, (s b).2 = b) ∧
  ∀ x y, s (Bool.xor x y) = add t (s x) (s y)

theorem kernel (t : Bool) :
    (∀ x y, (add t x y).2 = Bool.xor x.2 y.2) ∧
    (∀ x : Rep, x.2 = false ↔ x = O ∨ x = E) ∧
    (∀ b, ∃ x : Rep, x.2 = b) := by
  refine ⟨fun _ _ => rfl,?_,fun b => ⟨(false,b),rfl⟩⟩
  rintro ⟨x,y⟩
  constructor
  · intro h
    change y = false at h
    rw [h]
    cases x with
    | false => exact .inl rfl
    | true => exact .inr rfl
  · intro h
    cases h with
    | inl h => exact congrArg Prod.snd h
    | inr h => exact congrArg Prod.snd h

theorem lift (t x : Bool) : add t (x,true) (x,true) = (t,false) := by
  cases x <;> cases t <;> rfl

theorem splits (a : Int) : (∃ s, Section (twist a) s) ↔ Even a := by
  apply Iff.trans _ (parity a)
  constructor
  · rintro ⟨s,z,p,h⟩
    have u := h true true
    change s false = _ at u
    have eq : s true = ((s true).1,true) := congrArg (fun b => ((s true).1,b)) (p true)
    rw [z,eq,lift] at u
    exact congrArg Prod.fst u.symm
  · intro h
    rw [h]
    exact ⟨fun b => (false,b),rfl,fun _ => rfl,fun x y => by cases x <;> cases y <;> rfl⟩

theorem nonsplit :
    (∃ s, Section (twist 0) s) ∧ ¬(∃ s, Section (twist 1) s) ∧
    ¬(∃ s, Section (twist (.negSucc 2)) s) := by
  have test (a : Int) := (splits a).trans (parity a).symm
  exact ⟨(test 0).mpr rfl,
    fun h => Bool.noConfusion ((test 1).mp h),
    fun h => Bool.noConfusion ((test (.negSucc 2)).mp h)⟩

end NyeStack.TwoExtension
