import Capability
import Std

/-! Common-denominator stochastic control. A move has d+1 equally likely
    tickets, possibly with repeated destinations. Every policy sees the
    history of states, current state and remaining horizon before each draw. -/
namespace NyeStack.Hitting
universe u
variable {X : Type u} {d : Nat}

structure Model (X : Type u) (d : Nat) where
  target : X → Bool
  alternatives : X → Nat
  next : (x : X) → Fin (alternatives x + 1) → Fin (d+1) → X

def Tape (d : Nat) : Nat → Type
  | 0 => Unit
  | n+1 => Fin (d+1) × Tape d n

def addOver (m : Nat) (f : Fin m → Nat) := ((List.finRange m).map f).sum

theorem constant (m a : Nat) : addOver m (fun _ => a) = m*a := by
  unfold addOver
  rw [show (fun _ : Fin m => a) = Function.const _ a from rfl,List.map_const,
    List.sum_replicate_nat,List.length_finRange]

theorem mono {m : Nat} {f g : Fin m → Nat} (h : ∀ i, f i ≤ g i) :
    addOver m f ≤ addOver m g := by
  unfold addOver
  induction List.finRange m with
  | nil => exact Nat.le_refl 0
  | cons i t ih => simp only [List.map_cons,List.sum_cons]; exact Nat.add_le_add (h i) ih

/-- Count every length-n ticket vector, even after an early hit. -/
def count {d : Nat} : (n : Nat) → (Tape d n → Bool) → Nat
  | 0,p => if p () then 1 else 0
  | n+1,p => addOver (d+1) (fun i => count (d := d) n fun t => p (i,t))

theorem total (n : Nat) : count (d := d) n (fun _ => true) = (d+1)^n := by
  induction n with
  | zero => rfl
  | succ n ih => simp only [count,ih,constant,Nat.pow_succ,Nat.mul_comm]

theorem bounded (n : Nat) (p : Tape d n → Bool) : count n p ≤ (d+1)^n := by
  induction n with
  | zero => simp only [count,Nat.pow_zero]; split <;> decide
  | succ n ih =>
    rw [count,Nat.pow_succ,Nat.mul_comm,← constant]
    exact mono fun _ => ih _

namespace Model
variable (M : Model X d)
abbrev Action (x : X) := Fin (M.alternatives x + 1)
abbrev Policy := Nat → List X → (x : X) → M.Action x

def hits (π : M.Policy) : (n : Nat) → List X → X → Tape d n → Bool
  | 0,_,x,_ => M.target x
  | n+1,past,x,(i,t) =>
    M.target x || hits π n (x::past) (M.next x (π (n+1) past x) i) t

def score (π : M.Policy) (n : Nat) (past : List X) (x : X) :=
  count n (M.hits π n past x)

def branch (v : X → Nat) (x : X) (a : M.Action x) :=
  addOver (d+1) fun i => v (M.next x a i)

def choose (v : X → Nat) (x : X) : M.Action x :=
  (List.finRange (M.alternatives x+1)).maxOn (M.branch v x) (List.ne_nil_of_mem (List.mem_finRange 0))

def value : Nat → X → Nat
  | 0,x => if M.target x then 1 else 0
  | n+1,x => if M.target x then (d+1)^(n+1)
      else M.branch (value n) x (M.choose (value n) x)

def greedy : M.Policy
  | 0,_,_ => 0
  | n+1,_,x => M.choose (M.value n) x

theorem step (π : M.Policy) (n : Nat) (past : List X) (x : X) :
    M.score π (n+1) past x = if M.target x then (d+1)^(n+1)
      else M.branch (M.score π n (x::past)) x (π (n+1) past x) := by
  cases h : M.target x with
  | true =>
    have eq : M.hits π (n+1) past x = fun _ => true := by
      funext t
      cases (show Fin (d+1) × Tape d n from t)
      simp [hits,h]
    simp only [score,eq,total,↓reduceIte]
  | false =>
    simp only [score,count,hits,h,Bool.false_or,Bool.false_eq_true,↓reduceIte,branch]

theorem upper (π : M.Policy) (n : Nat) (past : List X) (x : X) :
    M.score π n past x ≤ M.value n x := by
  induction n generalizing x past with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    rw [step,value]
    split
    · exact Nat.le_refl _
    · apply Nat.le_trans (m := M.branch (M.value n) x (π (n+1) past x))
      · exact mono (fun _ => ih _ _)
      · exact List.le_apply_maxOn_of_mem (f := M.branch (M.value n) x) (List.mem_finRange _)

theorem attains (n : Nat) (past : List X) (x : X) :
    M.score M.greedy n past x = M.value n x := by
  induction n generalizing past x with
  | zero => rfl
  | succ n ih =>
    rw [step,value,show M.score M.greedy n (x::past) = M.value n from funext (ih _)]
    rfl

theorem maximum (n : Nat) (x : X) :
    0 < (d+1)^n ∧ M.value n x ≤ (d+1)^n ∧
    M.score M.greedy n [] x = M.value n x ∧ ∀ π, M.score π n [] x ≤ M.value n x := by
  refine ⟨Nat.pow_pos (Nat.succ_pos _),?_,M.attains _ _ _,fun π => M.upper π _ _ _⟩
  rw [← M.attains n [] x]
  exact bounded _ _

end Model
end NyeStack.Hitting


namespace NyeStack.Hitting.Model
universe u
variable {X : Type u} {d : Nat} (M : Model X d)

def ceiling (n : Nat) (x : X) (p q : Nat) : Bool :=
  decide (0 < q ∧ M.value n x * q ≤ p * (d+1)^n)

theorem exactCeiling (n : Nat) (x : X) (p q : Nat) :
    M.ceiling n x p q = true ↔
    0 < q ∧ ∀ policy, M.score policy n [] x * q ≤ p * (d+1)^n := by
  simp only [ceiling,decide_eq_true_eq]
  constructor
  · exact fun h => ⟨h.1,fun π => Nat.le_trans
      (Nat.mul_le_mul_right _ (M.upper π n [] x)) h.2⟩
  · intro h
    exact ⟨h.1,by rw [← M.attains n [] x]; exact h.2 M.greedy⟩

def problem : Spec where
  Input := Nat × X
  pre _ := True
  Out _ := M.Policy × Nat
  post z a := M.score a.1 z.1 [] z.2 = a.2 ∧ ∀ π, M.score π z.1 [] z.2 ≤ a.2

def solve : M.problem.Method :=
  fun z => ⟨(M.greedy,M.value z.val.1 z.val.2), (M.maximum z.val.1 z.val.2).2.2⟩
end NyeStack.Hitting.Model

namespace NyeStack.Hitting.Trial

def chain : Model (Fin 4) 3 where
  target x := decide (x = 2)
  alternatives x := if x.val = 0 then 1 else 0
  next x a i :=
    match x.val with
    | 0 => if a.val = 1 then 1 else if i.val = 0 then 2 else 3
    | 1 => if i.val < 3 then 2 else 3
    | _ => 3

theorem horizons :
    chain.value 0 2 = 1 ∧ chain.value 1 0 = 1 ∧ chain.value 2 0 = 12 ∧
    (chain.greedy 1 [] 0).val = 0 ∧ (chain.greedy 2 [] 0).val = 1 ∧
    chain.ceiling 2 0 3 4 = true ∧ chain.ceiling 2 0 2 4 = false ∧
    chain.ceiling 2 0 2 0 = false := by decide +kernel

theorem recovery :
    chain.hits (fun _ _ _ => 0) 2 [] 0 (0,0,()) = true ∧
    chain.target (chain.next (chain.next 0 0 0) 0 0) = false := by decide +kernel
end NyeStack.Hitting.Trial
