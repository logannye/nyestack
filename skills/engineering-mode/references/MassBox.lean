import LinearMass
import Transit
import Residual
/-!
Masses in a common tick unit. Every feasible vector has the same total
as the deployed vector. The certificate uses one of two bounds per
subset and one feasible vector attaining the claimed discrepancy.
-/
namespace NyeStack.MassBox
set_option genInjectivity false
open LinearMass

abbrev V := Nat → Nat
abbrev Mask := Nat → Bool
def sum (n : Nat) (v : V) := total counts n v
def part (n : Nat) (v : V) (m : Mask) := sum n (fun i => if m i then v i else 0)
def other (m : Mask) : Mask := fun i => !m i
def take (p x : V) : Mask := fun i => if x i ≤ p i then true else false
def excess (p x : V) : V := fun i => if x i ≤ p i then Transit.rest (p i) (x i) else 0
def distance (n : Nat) (p x : V) := sum n (fun i => excess p x i + excess x p i)

theorem partition (n : Nat) (v : V) (m : Mask) : part n v m + part n v (other m) = sum n v := by
  unfold part sum
  apply Eq.trans (add counts n _ _).symm
  apply agree
  intro i _
  change (if m i then v i else 0) + (if !m i then v i else 0) = v i
  cases m i
  · exact Nat.zero_add _
  · rfl

theorem ordered {n : Nat} {v w : V} (h : ∀ i, i < n → v i ≤ w i) (m : Mask) :
    part n v m ≤ part n w m := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    apply Nat.add_le_add (ih (fun i k => h i (Nat.le.step k)))
    change (if m n then v n else 0) ≤ (if m n then w n else 0)
    cases m n
    · exact Nat.le_refl _
    · exact h n (Nat.le_refl _)

theorem triangle (p x : V) (i : Nat) : p i + excess x p i = x i + excess p x i := by
  unfold excess
  split
  · rename_i h
    split
    · rename_i k
      rw [Nat.le_antisymm h k]
    · rw [Nat.add_comm (p i)]
      exact Transit.remainder _ _ h
  · rename_i h
    split
    · rename_i k
      rw [Nat.add_comm (x i)]
      exact (Transit.remainder _ _ k).symm
    · rename_i k
      exact False.elim ((Nat.le_total (p i) (x i)).elim h k)

theorem twice {n : Nat} {p x : V} (same : sum n p = sum n x) :
    distance n p x = sum n (excess p x) + sum n (excess p x) := by
  have h : sum n p + sum n (excess x p) = sum n x + sum n (excess p x) := by
    unfold sum
    apply Eq.trans (add counts n _ _).symm
    apply Eq.trans _ (add counts n _ _)
    exact agree _ _ _ _ (fun i _ => triangle p x i)
  rw [same,Nat.add_comm (sum n x),Nat.add_comm (sum n x)] at h
  have z := Transit.cancel _ _ _ h
  exact (add counts n (excess p x) (excess x p)).trans (congrArg (sum n (excess p x) + ·) z)

theorem maximizing (n : Nat) (p x : V) :
    part n p (take p x) = part n x (take p x) + sum n (excess p x) := by
  unfold part sum
  apply Eq.trans _ (add counts n _ _)
  apply agree
  intro i _
  change (if take p x i then p i else 0) =
    (if take p x i then x i else 0) + excess p x i
  unfold take excess
  split
  · rename_i h
    exact (Nat.add_comm _ _ |>.trans (Transit.remainder _ _ h)).symm
  · rfl

def Box (n : Nat) (p l u x : V) :=
  sum n p = sum n x ∧ ∀ i, i < n → l i ≤ x i ∧ x i ≤ u i

def Caps (n : Nat) (p l u : V) (k : Nat) :=
  ∀ m, part n p m ≤ part n l m + k ∨
    part n p m + part n u (other m) ≤ sum n p + k

theorem subset {n : Nat} {p l u x : V} {k : Nat} (h : Caps n p l u k)
    (ok : Box n p l u x) (m : Mask) : part n p m ≤ part n x m + k := by
  cases h m with
  | inl lo => exact Nat.le_trans lo (Nat.add_le_add_right (ordered (fun i a => (ok.2 i a).1) m) k)
  | inr hi =>
    have a := Nat.le_trans (Nat.add_le_add_left (ordered (fun i v => (ok.2 i v).2) (other m)) (part n p m)) hi
    rw [ok.1,← partition n x m,Nat.add_comm (part n p m),
        Nat.add_comm (part n x m),Nat.add_assoc] at a
    exact Residual.cancel _ a

theorem limit {n : Nat} {p l u : V} {k : Nat} (h : Caps n p l u k)
    (x : V) (ok : Box n p l u x) : distance n p x ≤ k+k := by
  have a := subset h ok (take p x)
  rw [maximizing] at a
  have e := Residual.cancel _ a
  rw [twice ok.1]
  exact Nat.add_le_add e e

theorem optimal {n : Nat} {p l u : V} {k : Nat} (h : Caps n p l u k)
    (w : V) (ok : Box n p l u w) (eq : distance n p w = k+k) :
    Box n p l u w ∧ distance n p w = k+k ∧
      ∀ x, Box n p l u x → distance n p x ≤ distance n p w :=
  ⟨ok,eq,fun x e => Nat.le_trans (limit h x e) (Nat.le_of_eq eq.symm)⟩

end NyeStack.MassBox
