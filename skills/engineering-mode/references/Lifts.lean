import CommonFactor
/-!
Division by a common factor must change the modulus. A unit in the
reduced problem leaves a whole interval of lift indices. We recover
all representatives and prove that no index is counted twice.
-/
namespace NyeStack.Lifts
set_option genInjectivity false
open Weighted Residue CommonFactor
variable {a b m g x y : Nat}

theorem timesCancel (g : Nat) (p : 0 < g) (h : g*x = g*y) : x = y :=
  Nat.le_antisymm (Nat.le_of_mul_le_mul_left (Nat.le_of_eq h) p)
    (Nat.le_of_mul_le_mul_left (Nat.le_of_eq h.symm) p)

theorem unscale (p : 0 < g) :
    Same (g*m) (g*x) (g*y) ↔ Same m x y := by
  constructor
  · rintro ⟨i,j,h⟩
    rw [regroup,regroup,← Nat.mul_add,← Nat.mul_add] at h
    exact ⟨i,j,timesCancel _ p h⟩
  · rintro ⟨i,j,h⟩
    refine ⟨i,j,?_⟩
    rw [regroup,regroup,← Nat.mul_add,← Nat.mul_add,h]

theorem positive (h : Divides a m) (p : 0 < m) : 0 < a ∧ a ≤ m := by
  obtain ⟨i,e⟩ := h
  rw [e] at p
  have u : 0 < i := Nat.lt_of_not_ge (fun z => by
    rw [Nat.eq_zero_of_le_zero z,Nat.mul_zero] at p
    exact Nat.lt_irrefl _ p)
  have v : 0 < a := Nat.lt_of_not_ge (fun z => by
    rw [Nat.eq_zero_of_le_zero z,Nat.zero_mul] at p
    exact Nat.lt_irrefl _ p)
  exact ⟨v,by rw [e]; exact Nat.le_mul_of_pos_right _ u⟩

theorem only (h : Divides a 1) : a = 1 := by
  have p := positive h (Nat.zero_lt_succ 0)
  exact Nat.le_antisymm p.2 p.1

theorem together (g : Nat) (h : Divides a b) : Divides (g*a) (g*b) := by
  obtain ⟨k,rfl⟩ := h
  exact ⟨k,(regroup _ _ _).symm⟩

theorem reduced (p : 0 < g) (h : Greatest g (g*a) (g*m)) : Coprime a m := by
  intro k v w
  obtain ⟨i,s⟩ := h.2.2 _ (together g v) (together g w)
  rw [regroup] at s
  exact only ⟨i,timesCancel g p ((Nat.mul_one _).trans s)⟩

theorem necessary (ha : Divides g a) (hm : Divides g m) (z : Same m (a*x) b) :
    Divides g b := by
  have t := scale x (dvdZero ha)
  rw [Nat.zero_mul] at t
  exact zeroDvd (chain (flip (restrict hm z)) t)

theorem solution (b : Nat) (p : 0 < m) (u : UnitAt a m) :
    ∃ r, r < m ∧ Same m (a*r) b := by
  obtain ⟨i,s⟩ := u
  have z := scale b s
  rw [Nat.one_mul,regroup] at z
  exact ⟨residue m (i*b),(division p _).1,chain (byLeft a (flip (reduce p _))) z⟩

def Indexing (g m r : Nat) (ok : Nat → Prop) :=
  (∀ x, x < g*m → (ok x ↔ ∃ j, j < g ∧ x = r+m*j)) ∧
  (∀ j, j < g → r+m*j < g*m) ∧
  (∀ i j, r+m*i = r+m*j → i = j)

theorem indices (r : Nat) (p : 0 < m) (g : Nat) (h : r < m) :
    Indexing g m r (fun x => Same m x r) := by
  refine ⟨?_,?_,?_⟩
  · intro x lt
    constructor
    · intro z
      obtain ⟨v,j,t⟩ := division p x
      have e := unique v h (chain (flip (reduce p x)) z)
      rw [e] at t
      refine ⟨j,Nat.lt_of_not_ge ?_,t⟩
      intro c
      rw [t,Nat.mul_comm g] at lt
      exact Nat.not_lt_of_le (Nat.le_trans (Nat.mul_le_mul_left _ c) (Nat.le_add_left _ _)) lt
    · rintro ⟨j,_,t⟩
      rw [t]
      exact drop _ _ _
  · intro j lt
    rw [Nat.mul_comm g,Nat.add_comm]
    apply Nat.lt_of_lt_of_le (Nat.add_lt_add_left h (m*j))
    rw [← Nat.mul_succ]
    exact Nat.mul_le_mul_left _ lt
  · intro i j e
    exact timesCancel _ p (cancel _ _ _ e)

theorem enumerate (b : Nat) (p : 0 < g) (q : 0 < m) (h : Greatest g (g*a) (g*m)) :
    ∃ r, r < m ∧ Indexing g m r (fun x => Same (g*m) (g*a*x) (g*b)) := by
  have u := inverse q (reduced p h)
  obtain ⟨r,lt,z⟩ := solution b q u
  obtain ⟨idx,size,one⟩ := indices r q g lt
  refine ⟨r,lt,?_,size,one⟩
  intro x small
  apply Iff.trans _ (idx x small)
  change Same (g*m) (g*a*x) (g*b) ↔ Same m x r
  rw [regroup]
  apply Iff.trans (unscale p)
  exact ⟨fun e => remove u (chain e (flip z)),fun e => chain (byLeft a e) z⟩

theorem fifteen : Indexing 3 5 4 (fun x => Same 15 (6*x) 9) := by
  have u : UnitAt 2 5 := ⟨3,0,1,rfl⟩
  have s : Same 5 (2*4) 3 := ⟨0,1,rfl⟩
  obtain ⟨idx,size,one⟩ := indices 4 (by decide : 0 < 5) 3 (by decide)
  refine ⟨?_,size,one⟩
  intro x small
  apply Iff.trans _ (idx x small)
  change Same (3*5) (3*2*x) (3*3) ↔ _
  rw [regroup]
  apply Iff.trans (unscale (by decide : 0 < 3))
  exact ⟨fun e => remove u (chain e (flip s)),fun e => chain (byLeft 2 e) s⟩

theorem dropped :
    Same 15 (6*4) 9 ∧ Same 15 (6*14) 9 ∧
    ¬Same 15 (2*4) 3 ∧ ¬Same 15 (2*14) 3 ∧ Same 15 (2*9) 3 :=
  ⟨(fifteen.1 4 (by decide)).mpr ⟨0,by decide,rfl⟩,
   (fifteen.1 14 (by decide)).mpr ⟨2,by decide,rfl⟩,
   fun h => (by decide : residue 15 (2*4) ≠ residue 15 3) ((exactly (by decide : 0 < 15)).mp h),
   fun h => (by decide : residue 15 (2*14) ≠ residue 15 3) ((exactly (by decide : 0 < 15)).mp h),
   ⟨0,1,rfl⟩⟩

end NyeStack.Lifts
