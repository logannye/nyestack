import Residue

/-!
A subtraction argument gives a common divisor belonging to every
difference-closed family containing the two inputs. Two applications
recover a modular inverse and the greatest-divisor property.
-/
namespace NyeStack.CommonFactor
set_option genInjectivity false
open Weighted Residue
variable {a b c m d : Nat}

def Common (a b : Nat) := ∃ d, 0 < d ∧ Divides d a ∧ Divides d b ∧
  ∀ P : Nat → Prop, P a → P b → (∀ x y, P x → P (x+y) → P y) → P d

theorem self (a : Nat) : Divides a a := ⟨1,(Nat.mul_one _).symm⟩
theorem empty (a : Nat) : Divides a 0 := ⟨0,rfl⟩

theorem sum (u : Divides d a) (v : Divides d b) : Divides d (a+b) := by
  obtain ⟨i,rfl⟩ := u
  obtain ⟨j,rfl⟩ := v
  exact ⟨i+j,(Nat.mul_add _ _ _).symm⟩

theorem factor (u : Divides d a) (v : Divides a b) : Divides d b := by
  obtain ⟨i,rfl⟩ := u
  obtain ⟨j,rfl⟩ := v
  exact ⟨i*j,regroup _ _ _⟩

theorem cut (u : Divides d a) (v : Divides d (a+b)) : Divides d b := by
  have q : Same d (a+b) (a+0) := chain (dvdZero v) (flip (dvdZero u))
  exact zeroDvd (left q)

theorem comm (g : Common a b) : Common b a := by
  obtain ⟨k,p,h,t,z⟩ := g
  exact ⟨k,p,t,h,fun P x y f => z P y x f⟩

theorem grow (g : Common a b) : Common a (a+b) := by
  obtain ⟨k,p,h,t,z⟩ := g
  exact ⟨k,p,h,sum h t,fun P x y f => z P x (f _ _ x y) f⟩

theorem start (p : 0 < a) : Common a 0 :=
  ⟨a,p,self a,empty a,fun _ ha _ _ => ha⟩

theorem descent (a b : Nat) (pos : 0 < a+b) : Common a b := by
  suffices ∀ n x y, x+y ≤ n → 0 < x+y → Common x y from
    this _ _ _ (Nat.le_refl _) pos
  intro n
  induction n with
  | zero =>
    intro x y h p
    exact False.elim (Nat.not_lt_of_le h p)
  | succ n ih =>
    have next (x y : Nat) (p : 0 < x) (l : x ≤ y) (h : x+y ≤ n+1) : Common x y := by
      obtain ⟨k,e⟩ := Nat.le.dest l
      have lt : x+k < x+y := by
        rw [e]
        have z := Nat.add_lt_add_right p y
        rw [Nat.zero_add] at z
        exact z
      have q := ih x k (Nat.le_of_succ_le_succ (Nat.le_trans lt h))
        (Nat.lt_of_lt_of_le p (Nat.le_add_right _ _))
      rw [← e]
      exact grow q
    intro x y h p
    cases x with
    | zero =>
      rw [Nat.zero_add] at p
      exact comm (start p)
    | succ x =>
      cases y with
      | zero => exact start (Nat.zero_lt_succ _)
      | succ y =>
        cases Nat.le_total (x+1) (y+1) with
        | inl l => exact next _ _ (Nat.zero_lt_succ _) l h
        | inr l =>
          rw [Nat.add_comm] at h
          exact comm (next _ _ (Nat.zero_lt_succ _) l h)

def Greatest (d a b : Nat) :=
  Divides d a ∧ Divides d b ∧ ∀ k, Divides k a → Divides k b → Divides k d
def Coprime (a b : Nat) := ∀ k, Divides k a → Divides k b → k = 1
def UnitAt (a m : Nat) := ∃ t, Same m (a*t) 1

theorem greatest (a b : Nat) (p : 0 < a+b) : ∃ d, 0 < d ∧ Greatest d a b := by
  obtain ⟨k,h,u,v,z⟩ := descent a b p
  exact ⟨k,h,u,v,fun t x y => z (Divides t) x y (fun _ _ => cut)⟩

theorem negative (k x : Nat) : Same (k+1) (x+x*k) 0 := by
  have z : x+x*k = (k+1)*x := by rw [Nat.mul_comm (k+1),Nat.mul_succ,Nat.add_comm]
  rw [z]
  exact multiple _ _

theorem attainable (a k x y : Nat) (u : ∃ t, Same (k+1) (a*t) x)
    (v : ∃ t, Same (k+1) (a*t) (x+y)) : ∃ t, Same (k+1) (a*t) y := by
  obtain ⟨i,h⟩ := u
  obtain ⟨j,q⟩ := v
  refine ⟨i*k+j,left (c:=x) ?_⟩
  rw [Nat.mul_add,← regroup]
  have t := add (refl (k+1) x) (add (scale k h) q)
  apply chain t
  rw [← Nat.add_assoc]
  have f := add (negative k x) (refl (k+1) (x+y))
  rw [Nat.zero_add] at f
  exact f

theorem inverse (p : 0 < m) (cop : Coprime a m) : UnitAt a m := by
  cases m with
  | zero => exact False.elim (Nat.lt_irrefl _ p)
  | succ k =>
    obtain ⟨d,_,da,dm,v⟩ := descent a (k+1) (Nat.lt_of_lt_of_le p (Nat.le_add_left _ _))
    have u := v (fun x => ∃ t, Same (k+1) (a*t) x)
      ⟨1,fromEq _ (Nat.mul_one _)⟩ ⟨0,flip (dvdZero (self _))⟩ (attainable a k)
    have e := cop d da dm
    cases e
    exact u

theorem unitProduct (u : UnitAt a m) (v : UnitAt b m) : UnitAt (a*b) m := by
  obtain ⟨i,h⟩ := u
  obtain ⟨j,q⟩ := v
  refine ⟨i*j,?_⟩
  rw [times]
  exact mul h q

theorem remove (u : UnitAt a m) (h : Same m (a*b) (a*c)) : Same m b c := by
  obtain ⟨i,v⟩ := u
  have p (x : Nat) : Same m (a*x*i) x := by
    rw [swap]
    have y := scale x v
    rw [Nat.one_mul] at y
    exact y
  exact chain (flip (p b)) (chain (scale i h) (p c))

theorem combine (u : UnitAt a b) (x y : Nat) :
    ∃ z, Same a z x ∧ Same b z y := by
  obtain ⟨i,h⟩ := u
  cases b with
  | zero =>
    obtain ⟨j,k,e⟩ := h
    rw [Nat.zero_mul,Nat.zero_mul] at e
    have small := dvdZero (show Divides a 1 from ⟨i,e.symm⟩)
    have vanish (n : Nat) : Same a n 0 := by
      have r := scale n small
      rw [Nat.one_mul,Nat.zero_mul] at r
      exact r
    exact ⟨y,chain (vanish y) (flip (vanish x)),refl _ _⟩
  | succ k =>
    refine ⟨x + a*(i*(x*k+y)),drop _ _ _,?_⟩
    rw [← regroup]
    have t := scale (x*k+y) h
    rw [Nat.one_mul] at t
    apply chain (add (refl _ x) t)
    rw [← Nat.add_assoc]
    have f := add (negative k x) (refl (k+1) y)
    rw [Nat.zero_add] at f
    exact f

end NyeStack.CommonFactor
