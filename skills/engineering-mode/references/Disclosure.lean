/-!
Run two response policies on the same rule update. A comparison
needs the same starting rule. At the first different response both
policies still face that rule. Preserve the denominators and retain
any missing audit on a rise.
-/
namespace NyeStack.Disclosure
set_option genInjectivity false

variable {R A : Type}
variable (update : R → A → R) (start : R)

def rule (policy : R → A) : Nat → R
  | 0 => start
  | n+1 => update (rule policy n) (policy (rule policy n))

def reply (policy : R → A) (n : Nat) := policy (rule update start policy n)

variable (left right : R → A)

def First (n : Nat) :=
  (∀ i, i < n → reply update start left i = reply update start right i) ∧
  reply update start left n ≠ reply update start right n

theorem parallelRules (n : Nat)
    (h : ∀ i, i < n → reply update start left i = reply update start right i) :
    rule update start left n = rule update start right n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change update (rule update start left n) (reply update start left n) =
           update (rule update start right n) (reply update start right n)
    rw [ih (fun i lt => h i (Nat.le.step lt)),h _ (Nat.lt_succ_self n)]

theorem sameRule (n : Nat) (h : First update start left right n) :
    (∀ i, i ≤ n → rule update start left i = rule update start right i) ∧
    left (rule update start left n) ≠ right (rule update start left n) := by
  refine ⟨fun i le => parallelRules update start left right i
    (fun j lt => h.1 j (Nat.lt_of_lt_of_le lt le)),?_⟩
  intro eq
  apply h.2
  exact eq.trans (congrArg right (parallelRules update start left right n h.1))

structure Mean where
  total : Nat
  count : Nat
  positive : 0 < count

def rise (a b : Mean) := a.total * b.count < b.total * a.count

def reversal (before after : Mean) (auditBefore auditAfter : Option Mean) :=
  rise before after ∧ ∃ x y, auditBefore = some x ∧ auditAfter = some y ∧ rise y x

theorem missing (a b : Mean) (x : Option Mean) : ¬reversal a b x none := by
  rintro ⟨_,_,_,_,h,_⟩
  cases h

def renewal (_ : Bool) (a : Bool) := !a
def hidden (_ : Bool) := false
def publicRule (b : Bool) := b

def display : Bool → Mean
  | false => ⟨20,10,by decide⟩
  | true => ⟨8,1,by decide⟩

def outcome : Bool → Mean
  | false => ⟨50,10,by decide⟩
  | true => ⟨10,10,by decide⟩

theorem divergence : First renewal false hidden publicRule 1 := by
  constructor
  · intro i lt
    have e := Nat.le_antisymm (Nat.le_of_succ_le_succ lt) (Nat.zero_le i)
    cases e
    rfl
  · exact fun h => Bool.noConfusion h

theorem matched :
    (∀ i, i ≤ 1 → rule renewal false hidden i = rule renewal false publicRule i) ∧
    hidden (rule renewal false hidden 1) ≠ publicRule (rule renewal false hidden 1) :=
  sameRule renewal false hidden publicRule 1 divergence

theorem cycle :
    rule renewal false hidden 2 = true ∧ rule renewal false publicRule 2 = false ∧
    rule renewal false publicRule 1 = true := ⟨rfl,rfl,rfl⟩

theorem selection :
    let a := reply renewal false hidden 1
    let b := reply renewal false publicRule 1
    reversal (display a) (display b) (some (outcome a)) (some (outcome b)) ∧
    (display b).total < (display a).total ∧
    (display b).count < (display a).count :=
  ⟨⟨by unfold rise; decide,⟨outcome false,outcome true,rfl,rfl,by unfold rise; decide⟩⟩,
   by decide,by decide⟩

end NyeStack.Disclosure
