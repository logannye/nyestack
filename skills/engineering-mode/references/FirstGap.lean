/-!
A finite policy tree carries joint target weights at its leaves.
A stop identifies an action outside the support of the logging law.
Its bounds include earned reward and the remaining discounted reward
on each completion. Deeper gaps do not receive the same mass again.
-/
namespace NyeStack.FirstGap
set_option genInjectivity false

inductive Plan where
  | leaf (reach amount : Nat)
  | split (l r : Plan)
  | gap (low high : Nat) (rest : Plan)
open Plan

def mass : Plan → Nat
  | leaf p _ => p
  | split l r => mass l + mass r
  | gap _ _ t => mass t

def paid : Plan → Nat
  | leaf p a => p*a
  | split l r => paid l + paid r
  | gap _ _ t => paid t

def known : Plan → Nat
  | leaf p _ => p
  | split l r => known l + known r
  | gap _ _ _ => 0

def missing : Plan → Nat
  | leaf _ _ => 0
  | split l r => missing l + missing r
  | gap _ _ t => mass t

def quote (upper : Bool) : Plan → Nat
  | leaf p a => p*a
  | split l r => quote upper l + quote upper r
  | gap lo hi t => mass t * (if upper then hi else lo)

def Within (lo hi : Nat) : Plan → Prop
  | leaf _ a => lo ≤ a ∧ a ≤ hi
  | split l r => Within lo hi l ∧ Within lo hi r
  | gap _ _ t => Within lo hi t

def Valid : Plan → Prop
  | leaf _ _ => True
  | split l r => Valid l ∧ Valid r
  | gap lo hi t => Within lo hi t

theorem partition (t : Plan) : known t + missing t = mass t := by
  induction t with
  | leaf => rfl
  | gap lo hi t _ => exact Nat.zero_add _
  | split l r a b =>
    change (known l + known r) + (missing l + missing r) = mass l + mass r
    rw [Nat.add_assoc,← Nat.add_assoc (known r),Nat.add_comm (known r),Nat.add_assoc _ (known r),
      ← Nat.add_assoc,a,b]

theorem spread (lo hi : Nat) (t : Plan) (h : Within lo hi t) :
    mass t * lo ≤ paid t ∧ paid t ≤ mass t * hi := by
  induction t with
  | leaf p a => exact ⟨Nat.mul_le_mul_left p h.1,Nat.mul_le_mul_left p h.2⟩
  | gap _ _ _ ih => exact ih h
  | split l r a b =>
    change (mass l+mass r)*lo ≤ paid l+paid r ∧ paid l+paid r ≤ (mass l+mass r)*hi
    have mul (p q z : Nat) : (p+q)*z=p*z+q*z := by
      rw [Nat.mul_comm,Nat.mul_add,Nat.mul_comm z p,Nat.mul_comm z q]
    rw [mul,mul]
    exact ⟨Nat.add_le_add (a h.1).1 (b h.2).1,Nat.add_le_add (a h.1).2 (b h.2).2⟩

theorem interval (t : Plan) (h : Valid t) :
    quote false t ≤ paid t ∧ paid t ≤ quote true t := by
  induction t with
  | leaf => exact ⟨Nat.le_refl _,Nat.le_refl _⟩
  | gap lo hi t _ => exact spread lo hi t h
  | split _ _ a b =>
    exact ⟨Nat.add_le_add (a h.1).1 (b h.2).1,Nat.add_le_add (a h.1).2 (b h.2).2⟩

/-- Reward ticks in tenths. Deduct the fixed inspection cost of one
    tick on each of four tickets after computing this gross interval. -/
def inspect (reward : Nat) := split (leaf 3 8) (gap 0 10 (gap 0 10 (leaf 1 reward)))

theorem range (r : Nat) (ok : r ≤ 10) :
    24 ≤ paid (inspect r) ∧ paid (inspect r) ≤ 34 :=
  interval (inspect r) ⟨trivial,Nat.zero_le _,ok⟩

theorem sharp :
    known (inspect 10) = 3 ∧ missing (inspect 10) = 1 ∧ mass (inspect 10) = 4 ∧
    paid (inspect 0) = 24 ∧ paid (inspect 10) = 34 ∧
    24 - 4 < (22:Nat) ∧ (22:Nat) < 34 - 4 :=
  ⟨rfl,rfl,rfl,rfl,rfl,by decide,by decide⟩

theorem dropped :
    quote false (inspect 0) = 24 ∧ known (inspect 0) = 3 ∧
    quote false (inspect 0) * 4 ≠ paid (inspect 0) * known (inspect 0) :=
  ⟨rfl,rfl,by decide⟩

end NyeStack.FirstGap
