import LinearMass
import Residual
/-!
A finite mixture has fixed total weight. To certify a worst case,
choose a common reference for the excess loss. The proposed maximizer
can shift no more weight to a site above that reference or away from
a site below it. At equality no restriction on its weight is needed.
-/
namespace NyeStack.Mixture
set_option genInjectivity false
open LinearMass

abbrev Row := Nat → Nat
def totalWeight (n : Nat) (x : Row) := total counts n x
def loss (n : Nat) (a x : Row) := total counts n (fun i => x i * a i)

def AtTop (a b x y : Nat) :=
  a = b ∨ (∃ u, a=b+u ∧ x≤y) ∨ (∃ u, b=a+u ∧ y≤x)

theorem localBound (a b x y : Nat) (top : AtTop a b x y) :
    x*a + y*b ≤ y*a + x*b := by
  rcases top with rfl|⟨u,rfl,h⟩|⟨u,rfl,h⟩
  · exact Nat.le_of_eq (Nat.add_comm _ _)
  · rw [Nat.mul_add,Nat.mul_add,Nat.add_comm _ (y*b),Nat.add_comm _ (x*b),← Nat.add_assoc,
        ← Nat.add_assoc,Nat.add_comm (y*b)]
    exact Nat.add_le_add_left (Nat.mul_le_mul_right u h) _
  · rw [Nat.mul_add,Nat.mul_add,← Nat.add_assoc,← Nat.add_assoc,Nat.add_comm (y*a) (x*a)]
    exact Nat.add_le_add_left (Nat.mul_le_mul_right u h) _

theorem offset (n : Nat) (a x : Row) (c : Nat) :
    loss n (fun i => a i + c) x = loss n a x + c * totalWeight n x := by
  unfold loss totalWeight
  refine Eq.trans ?_ ((LinearMass.add counts n (fun i => x i * a i) (fun i => c*x i)).trans
    (congrArg (fun d => total counts n (fun i => x i * a i) + d)
      (LinearMass.times counts n c x).symm))
  apply LinearMass.agree
  intro i _
  exact (Nat.mul_add _ _ _).trans (congrArg (fun z => x i * a i + z) (Nat.mul_comm _ _))

theorem sumBound (n : Nat) (a b x y : Row)
    (top : ∀ i, i<n → AtTop (a i) (b i) (x i) (y i)) :
    loss n a x + loss n b y ≤ loss n a y + loss n b x := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    change (loss n a x + x n*a n) + (loss n b y + y n*b n) ≤
           (loss n a y + y n*a n) + (loss n b x + x n*b n)
    have pair (u v w z : Nat) : u+v+(w+z) = u+w+(v+z) := LinearMass.cross counts _ _ _ _
    rw [pair,pair (loss n a y) (y n*a n)]
    exact Nat.add_le_add (ih (fun i lt => top i (Nat.le.step lt)))
      (localBound _ _ _ _ (top n (Nat.le_refl _)))

theorem compare (n : Nat) (a b x y : Row) (p q : Nat)
    (same : totalWeight n x = totalWeight n y)
    (top : ∀ i, i<n → AtTop (a i+p) (b i+q) (x i) (y i)) :
    loss n a x + loss n b y ≤ loss n a y + loss n b x := by
  have z := sumBound n (fun i => a i+p) (fun i => b i+q) x y top
  have pair (u v w r : Nat) : u+v+(w+r) = v+r+(u+w) :=
    (LinearMass.cross counts u v w r).trans (Nat.add_comm _ _)
  rw [offset,offset,offset,offset,same,pair,pair (loss n a y) (p * totalWeight n y)] at z
  exact Residual.cancel _ z

theorem bracket (n : Nat) (a b : Row) (feasible : Row → Prop) (low high : Row)
    (l : feasible low) (h : feasible high)
    (total : ∀ x y, feasible x → feasible y → totalWeight n x = totalWeight n y)
    (p q r s : Nat)
    (below : ∀ x, feasible x → ∀ i, i<n → AtTop (a i+p) (b i+q) (low i) (x i))
    (above : ∀ x, feasible x → ∀ i, i<n → AtTop (a i+r) (b i+s) (x i) (high i)) :
    feasible low ∧ feasible high ∧ ∀ x, feasible x →
      loss n a low + loss n b x ≤ loss n a x + loss n b low ∧
      loss n a x + loss n b high ≤ loss n a high + loss n b x :=
  ⟨l,h,fun x hx => ⟨compare n a b low x p q (total _ _ l hx) (below x hx),
    compare n a b x high r s (total _ _ hx h) (above x hx)⟩⟩

def two (a b : Nat) : Row
  | 0 => a
  | _+1 => b
def newLoss := two 1 4
def oldLoss := two 2 1

theorem endpoints (lo hi : Row)
    (total : totalWeight 2 lo = totalWeight 2 hi)
    (le : lo 1 ≤ hi 1) :
    let allowed := fun x : Row => totalWeight 2 x = totalWeight 2 lo ∧ lo 1 ≤ x 1 ∧ x 1 ≤ hi 1
    allowed lo ∧ allowed hi ∧ ∀ x, allowed x →
      loss 2 newLoss lo + loss 2 oldLoss x ≤ loss 2 newLoss x + loss 2 oldLoss lo ∧
      loss 2 newLoss x + loss 2 oldLoss hi ≤ loss 2 newLoss hi + loss 2 oldLoss x := by
  intro allowed
  have head (x y : Row) (ok : x 1 ≤ y 1) (i : Nat) (lt : i<2) :
      AtTop (newLoss i+1) (oldLoss i+0) (x i) (y i) := by
    cases i with
    | zero => exact Or.inl rfl
    | succ i =>
      have e := Nat.le_antisymm (Nat.le_of_succ_le_succ (Nat.le_of_succ_le_succ lt)) (Nat.zero_le _)
      cases e
      exact Or.inr (Or.inl ⟨4,rfl,ok⟩)
  exact bracket 2 newLoss oldLoss allowed lo hi ⟨rfl,Nat.le_refl _,le⟩ ⟨total.symm,le,Nat.le_refl _⟩
    (fun _ _ l r => l.1.trans r.1.symm) 1 0 1 0 (fun x e => head lo x e.2.1)
    (fun x e => head x hi e.2.2)

theorem reversal :
    loss 2 newLoss (two 9 1) < loss 2 oldLoss (two 9 1) ∧
    loss 2 newLoss (two 3 1) = loss 2 oldLoss (two 3 1) ∧
    loss 2 oldLoss (two 1 1) < loss 2 newLoss (two 1 1) :=
  ⟨by decide,rfl,by decide⟩

theorem omitted :
    let a := loss 2 newLoss (two 81 9)
    let b := loss 2 oldLoss (two 81 9)
    a + 154 = b + 100 ∧ b + 46 = a + 100 ∧ a < b ∧ b < a + 100 :=
  ⟨rfl,rfl,by decide,by decide⟩

end NyeStack.Mixture
