import Hole
import Residue
/-! Exact messages with side information. A channel with d binary
positions has 2^d labels. Cases where the encoder can see the pair
and where only the decoder sees it are treated separately. -/
namespace NyeStack.BitChannel
set_option genInjectivity false
variable {u v d n : Nat} {a b : Bool}

def bit (a : Bool) := if a then 1 else 0
def push (u : Nat) (a : Bool) := u+u+bit a

theorem room (u : Nat) (a : Bool) :
    u+u ≤ push u a ∧ push u a ≤ u+u+1 :=
  ⟨Nat.le_add_right _ _,Nat.add_le_add_left (by cases a <;> decide : bit a ≤ 1) _⟩

theorem less (l : u < v) (a b : Bool) : push u a < push v b := by
  have z : u+u+1 < v+v := by
    have h := Nat.add_le_add l l
    rw [Nat.succ_add] at h
    exact h
  exact Nat.lt_of_le_of_lt (room u a).2 (Nat.lt_of_lt_of_le z (room v b).1)

theorem both (h : push u a = push v b) : u=v ∧ a=b := by
  have e := Nat.le_antisymm
    (Nat.le_of_not_lt (fun l => Nat.ne_of_lt (less l b a) h.symm))
    (Nat.le_of_not_lt (fun l => Nat.ne_of_lt (less l a b) h))
  refine ⟨e,?_⟩
  rw [e] at h
  have w : bit a = bit b := Residue.cancel _ _ _ h
  cases a <;> cases b <;> first | rfl | cases w

theorem fits (l : u < 2^d) (a : Bool) : push u a < 2^(d+1) := by
  rw [Nat.pow_succ,Nat.mul_succ,Nat.mul_one]
  exact less l a false

abbrev Pair := Nat × Nat
def Support (n x : Nat) (s : Pair) :=
  s.1 < n ∧ s.2 < n ∧ s.1 ≠ s.2 ∧ (x=s.1 ∨ x=s.2)
def Code (n d : Nat) (encode : Nat → Pair → Nat) (decode : Nat → Pair → Nat) :=
  ∀ x s, Support n x s → encode x s < 2^d ∧ decode (encode x s) s = x
def Blind (n d : Nat) := ∃ e : Nat → Nat, ∃ f, Code n d (fun x _ => e x) f

theorem confused {f : Nat → Pair → Nat} {e : Nat → Pair → Nat}
    (c : Code n d e f) (s : Pair) (h : Support n u s) (k : Support n v s)
    (w : e u s = e v s) : u=v :=
  (c u s h).2.symm.trans ((congrArg (fun a => f a s) w).trans (c v s k).2)

theorem twoInputs (l : 2 ≤ n) (x : Nat) (p : x < n) : ∃ s, Support n x s := by
  cases Nat.eq_zero_or_pos x with
  | inl z => exact ⟨(x,1),p,l,by rw [z]; decide,.inl rfl⟩
  | inr z => exact ⟨(x,0),p,Nat.lt_trans (Nat.zero_lt_succ _) l,
      fun e => Nat.ne_of_lt z e.symm,.inl rfl⟩

theorem alphabet (l : 2 ≤ n) (d : Nat) : Blind n d ↔ n ≤ 2^d := by
  constructor
  · rintro ⟨e,f,h⟩
    apply Hole.bound _ _ e
    · intro x a
      obtain ⟨s,q⟩ := twoInputs l x a
      exact (h _ _ q).1
    · intro i j a b t
      cases Nat.decEq i j with
      | isTrue w => exact w
      | isFalse w =>
        exact confused h (i,j) ⟨a,b,w,.inl rfl⟩ ⟨a,b,w,.inr rfl⟩ t
  · intro w
    refine ⟨fun x => x,fun x _ => x,?_⟩
    rintro x s ⟨a,b,_,h⟩
    exact ⟨Nat.lt_of_lt_of_le (by rcases h with rfl|rfl; exact a; exact b) w,rfl⟩

def select (x : Nat) (s : Pair) := if x = s.1 then 0 else 1
def read (i : Nat) (s : Pair) := if i=0 then s.1 else s.2

theorem informed (l : 2 ≤ n) (d : Nat) : (∃ e f, Code n d e f) ↔ 1 ≤ d := by
  constructor
  · rintro ⟨e,f,h⟩
    cases d with
    | succ d => exact Nat.succ_le_succ (Nat.zero_le _)
    | zero =>
      have a : Support n 0 (0,1) := ⟨Nat.lt_trans (Nat.zero_lt_succ _) l,l,by decide,.inl rfl⟩
      have b : Support n 1 (0,1) := ⟨a.1,l,by decide,.inr rfl⟩
      have z : ∀ i, i < 2^0 → i=0 := fun _ w => Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ w)
      exact False.elim (Nat.ne_of_lt (Nat.zero_lt_succ _) (confused h _ a b
        ((z _ (h _ _ a).1).trans (z _ (h _ _ b).1).symm)))
  · intro p
    cases d with
    | zero => exact False.elim (Nat.lt_irrefl _ p)
    | succ d =>
      refine ⟨select,read,?_⟩
      intro x s h
      have size : 2 ≤ 2^(d+1) := by
        rw [Nat.pow_succ]
        exact Nat.le_mul_of_pos_left _ (Nat.pow_pos (by decide))
      unfold select
      split
      · next q => exact ⟨Nat.lt_trans (Nat.zero_lt_succ _) size,q.symm⟩
      · next q => exact ⟨size,(h.2.2.2.resolve_left q).symm⟩

theorem triangle :
    Blind 3 2 ∧ ¬Blind 3 1 ∧ ¬Blind 3 0 ∧
    (∃ e f, Code 3 1 e f) ∧ ¬(∃ e f, Code 3 0 e f) :=
  ⟨(alphabet (by decide : 2 ≤ 3) 2).mpr (by decide),
    fun h => (by decide : ¬3 ≤ 2^1) ((alphabet (by decide : 2 ≤ 3) 1).mp h),
    fun h => (by decide : ¬3 ≤ 2^0) ((alphabet (by decide : 2 ≤ 3) 0).mp h),
    (informed (by decide : 2 ≤ 3) 1).mpr (by decide),
    fun h => (by decide : ¬1 ≤ 0) ((informed (by decide : 2 ≤ 3) 0).mp h)⟩

end NyeStack.BitChannel
