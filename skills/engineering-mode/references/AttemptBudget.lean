/-!
A complete order of controller reservations selected for accounting.
The immutable tariff and terminal projection are keyed by attempt ID.
A retry has a distinct ID. A repeated delivery has the original ID.
-/
namespace NyeStack.AttemptBudget
set_option genInjectivity false

structure Policy where
  price : Nat → Nat
  completed : Nat → Bool

def charge (p : Policy) (id : Nat) := p.price id
def credit (p : Policy) (id : Nat) : Nat := if p.completed id then 1 else 0

structure Book where
  seen : List Nat
  paid : Nat
  settled : Nat

def empty : Book := ⟨[],0,0⟩

def billed (id : Nat) : List Nat → Bool
  | [] => false
  | k :: ks => if decide (id = k) then true else billed id ks

theorem seen (id : Nat) (ks : List Nat) : billed id ks = true ↔ id ∈ ks := by
  induction ks with
  | nil => exact ⟨(fun h => nomatch h),fun h => nomatch h⟩
  | cons k ks ih =>
    rw [billed]
    cases e : decide (id = k) with
    | true =>
      have h := of_decide_eq_true e
      cases h
      exact ⟨fun _ => .head _,fun _ => rfl⟩
    | false =>
      constructor
      · exact fun h => .tail _ (ih.mp h)
      · intro h
        cases h with
        | head => exact Bool.noConfusion (e.symm.trans (decide_eq_true rfl))
        | tail _ m => exact ih.mpr m

/-- A previously billed identity stays billed even if it yielded no answer. -/
def step (p : Policy) (s : Book) (id : Nat) : Book :=
  if billed id s.seen then s
  else ⟨id::s.seen,s.paid+charge p id,s.settled+credit p id⟩

def fresh (f : Nat → Nat) (already : List Nat) : List Nat → Nat
  | [] => 0
  | k::ks => if billed k already then fresh f already ks
             else f k + fresh f (k::already) ks

def project (p : Policy) (s : Book) : List Nat → Book
  | [] => s
  | k::ks => project p (step p s k) ks

theorem account (p : Policy) (s : Book) (ks : List Nat) :
    (project p s ks).paid = s.paid + fresh (charge p) s.seen ks ∧
    (project p s ks).settled = s.settled + fresh (credit p) s.seen ks := by
  induction ks generalizing s with
  | nil => exact ⟨rfl,rfl⟩
  | cons k ks ih =>
    have both := ih (step p s k)
    rw [project,both.1,both.2,fresh,fresh]
    unfold step
    split
    · exact ⟨rfl,rfl⟩
    · exact ⟨Nat.add_assoc _ _ _,Nat.add_assoc _ _ _⟩

theorem repeatId (p : Policy) (s : Book) (k : Nat) (ks : List Nat) :
    project p s (k::k::ks) = project p s (k::ks) := by
  have prior : billed k (step p s k).seen = true := by
    unfold step
    split
    · assumption
    · exact (seen _ _).mpr (.head _)
  have same : step p (step p s k) k = step p s k := by
    generalize e : step p s k = t at *
    unfold step
    split
    · rfl
    · rename_i h
      exact False.elim (h prior)
  rw [project,project,same]
  rfl

def admit (p : Policy) (cap : Nat) (s : Book) : List Nat → Option Book
  | [] => if s.paid ≤ cap then some s else none
  | k::ks => if s.paid ≤ cap then admit p cap (step p s k) ks else none

theorem monotone (p : Policy) (s : Book) (ks : List Nat) :
    s.paid ≤ (project p s ks).paid := by
  rw [(account p s ks).1]
  exact Nat.le_add_right _ _

theorem exact (p : Policy) (cap : Nat) (s out : Book) (ks : List Nat) :
    admit p cap s ks = some out ↔ project p s ks = out ∧ out.paid ≤ cap := by
  induction ks generalizing s with
  | nil =>
    rw [admit,project]
    split
    · rename_i h
      exact ⟨fun e => ⟨Option.some.inj e,(Option.some.inj e) ▸ h⟩,fun m => congrArg some m.1⟩
    · rename_i h
      exact ⟨(fun e => nomatch e),fun m => False.elim (h (m.1.symm ▸ m.2))⟩
  | cons k ks ih =>
    rw [admit]
    split
    · exact ih _
    · rename_i h
      constructor
      · intro e; cases e
      · rintro ⟨e,b⟩
        have prev := monotone p s (k::ks)
        rw [e] at prev
        exact False.elim (h (Nat.le_trans prev b))

theorem restart (p : Policy) (cap : Nat) (s out : Book) (ks : List Nat)
    (ok : admit p cap s ks = some out) :
    out.paid = s.paid + fresh (charge p) s.seen ks ∧
    out.settled = s.settled + fresh (credit p) s.seen ks ∧ out.paid ≤ cap := by
  obtain ⟨h,b⟩ := (exact p cap s out ks).mp ok
  cases h
  exact ⟨(account _ _ _).1,(account _ _ _).2,b⟩

def policy : Policy := ⟨fun _ => 2,fun id => Nat.beq id 1⟩

theorem retry :
    (project policy empty [0,1,1]).paid = 4 ∧
    (project policy empty [0,1,1]).settled = 1 ∧
    admit policy 3 empty [0,1,1] = none :=
  ⟨rfl,rfl,rfl⟩

theorem noReset : admit policy 3 (step policy empty 0) [1] ≠ some (step policy empty 1) :=
  fun h => nomatch h

end NyeStack.AttemptBudget
