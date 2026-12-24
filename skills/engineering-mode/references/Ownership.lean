/-!
Exact observations on finite histories. Counters are mathematical naturals.
A caller supplies the serialization, immutable snapshot, memory orders and
recorded actions. The theorems cannot recover unobserved interleavings.
-/
namespace NyeStack.Ownership
set_option genInjectivity false

structure Receipt where
  request : Nat
  granted : Bool

def charge (r : Receipt) := if r.granted then r.request else 0

def process (cap start : Nat) : List Nat → List Receipt
  | [] => []
  | n :: ns =>
    if start + n ≤ cap then ⟨n,true⟩ :: process cap (start + n) ns
    else ⟨n,false⟩ :: process cap start ns

def balance (s : Nat) : List Receipt → Nat
  | [] => s
  | r :: rs => balance (s + charge r) rs

/-- One externally visible outcome per operation in the linearization order. -/
inductive Committed (cap : Nat) : Nat → List Nat → List Receipt → Prop
  | endAt {s : Nat} : s ≤ cap → Committed cap s [] []
  | admit {s n : Nat} {ns : List Nat} {rs : List Receipt} :
    s + n ≤ cap → Committed cap (s+n) ns rs → Committed cap s (n :: ns) (⟨n,true⟩ :: rs)
  | deny {s n : Nat} {ns : List Nat} {rs : List Receipt} :
    cap < s + n → Committed cap s ns rs → Committed cap s (n :: ns) (⟨n,false⟩ :: rs)

theorem decisions (cap start : Nat) (ns : List Nat) (h : start ≤ cap) :
    Committed cap start ns (process cap start ns) := by
  induction ns generalizing start with
  | nil => exact .endAt h
  | cons n ns ih =>
    rw [process]
    split
    · next ok => exact .admit ok (ih _ ok)
    · next no => exact .deny (Nat.lt_of_not_ge no) (ih _ h)

theorem reconcile {cap start : Nat} {ns : List Nat} {rs : List Receipt}
    (h : Committed cap start ns rs) :
    balance start rs ≤ cap ∧ rs = process cap start ns := by
  induction h with
  | endAt ok => exact ⟨ok,rfl⟩
  | admit ok _ ih =>
    refine ⟨ih.1,?_⟩
    rw [process]
    split
    · rw [ih.2]
    · contradiction
  | deny full _ ih =>
    refine ⟨ih.1,?_⟩
    rw [process]
    split
    · next fits => exact False.elim (Nat.not_lt_of_ge fits full)
    · rw [ih.2]

theorem lastUnit :
    process 3 2 [1,1] = [⟨1,true⟩,⟨1,false⟩] ∧
    balance 2 (process 3 2 [1,1]) = 3 := ⟨rfl,rfl⟩

theorem lostUpdate : ¬Committed 3 2 [1,1] [⟨1,true⟩,⟨1,true⟩] := by
  intro h
  exact Nat.not_lt_of_ge (reconcile h).1 (by decide)

/- Keyset pages. The key includes the final tie breaker. -/
variable {Row : Type}

def after (key : Row → Nat) (last : Nat) : List Row → List Row
  | [] => []
  | x :: xs =>
    if last < key x then x :: after key last xs else after key last xs

theorem tailPage (key : Row → Nat) (k : Nat) (xs : List Row)
    (h : ∀ x ∈ xs, k < key x) : after key k xs = xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rw [after]
    split
    · rw [ih (fun y m => h y (.tail x m))]
    · next no => exact False.elim (no (h _ (.head _)))

theorem jump (key : Row → Nat) (k : Nat) (xs ys : List Row)
    (a : ∀ x ∈ xs, key x ≤ k) (b : ∀ y ∈ ys, k < key y) :
    after key k (xs ++ ys) = ys := by
  induction xs with
  | nil => exact tailPage _ _ _ b
  | cons x xs ih =>
    change after key k (x :: (xs ++ ys)) = ys
    rw [after]
    split
    · next lt => exact False.elim (Nat.not_lt_of_ge (a _ (.head _)) lt)
    · exact ih (fun y m => a y (.tail x m))

def flatten : List (List Row) → List Row
  | [] => []
  | page :: rest => page ++ flatten rest

inductive Pages (key : Row → Nat) : List Row → List (List Row) → Prop
  | done : Pages key [] []
  | next {page tail : List Row} {rest : List (List Row)} {last : Row} :
    last ∈ page → (∀ x ∈ page, key x ≤ key last) → (∀ x ∈ tail, key last < key x) →
    Pages key (after key (key last) (page ++ tail)) rest →
    Pages key (page ++ tail) (page :: rest)

theorem pagination {key : Row → Nat} {snapshot : List Row} {chunks : List (List Row)}
    (p : Pages key snapshot chunks) : flatten chunks = snapshot := by
  induction p with
  | done => rfl
  | next _ a b _ ih => rw [flatten,ih,jump _ _ _ _ a b]

def stamp (x : Nat × Nat) := x.1
def tieKey (x : Nat × Nat) := 10 * x.1 + x.2

theorem twoRows : Pages tieKey [(7,0),(7,1)] [[(7,0)],[(7,1)]] := by
  have one : Pages tieKey [(7,1)] [[(7,1)]] := by
    refine .next (key := tieKey) (page := [(7,1)]) (last := (7,1)) (tail := [])
      (rest := []) (.head _) ?_ ?_ .done
    · intro y m
      cases m with
      | head => exact Nat.le_refl _
      | tail _ m => cases m
    · intro y m; cases m
  refine .next (key := tieKey) (page := [(7,0)]) (last := (7,0)) (tail := [(7,1)])
    (rest := [[(7,1)]]) (.head _) ?_ ?_ one
  · intro y m
    cases m with
    | head => exact Nat.le_refl _
    | tail _ m => cases m
  · intro y m
    cases m with
    | head => decide
    | tail _ m => cases m

theorem fullCursor : flatten [[(7,0)],[(7,1)]] = [(7,0),(7,1)] :=
  pagination twoRows

theorem timestampCollision :
    after stamp 7 [(7,0),(7,1)] = [] ∧ after tieKey 70 [(7,0),(7,1)] = [(7,1)] :=
  ⟨rfl,rfl⟩

/- One publication of two atomic objects. No other writer or reuse.
Within each participating thread the payload access is ordered with
the flag. A relaxed flag alone supplies no cross-thread edge. -/
inductive Event where
  | writePayload | publish | readFlag (thread : Nat) | readPayload (thread : Nat)
open Event

structure Orders where
  release : Bool
  acquire : Nat → Bool
  sawPublication : Nat → Bool

inductive HB (o : Orders) : Event → Event → Prop
  | writer : HB o writePayload publish
  | reader (t : Nat) : HB o (readFlag t) (readPayload t)
  | sync {t : Nat} : o.release = true → o.acquire t = true → o.sawPublication t = true →
      HB o publish (readFlag t)
  | trans {a b c : Event} : HB o a b → HB o b c → HB o a c

abbrev Coherent (o : Orders) (seen : Nat → Bool) :=
  ∀ i, HB o writePayload (readPayload i) → seen i = true

theorem publication (o : Orders) (seen : Nat → Bool) (legal : Coherent o seen)
    (t : Nat) (rel : o.release = true) (acq : o.acquire t = true)
    (read : o.sawPublication t = true) : seen t = true :=
  legal t (.trans .writer (.trans (.sync rel acq read) (.reader t)))

theorem readers (seen : Nat → Bool) (h : Coherent ⟨true,fun _ => true,fun _ => true⟩ seen) :
    seen 0 = true ∧ seen 1 = true :=
  ⟨publication _ seen h 0 rfl rfl rfl,publication _ seen h 1 rfl rfl rfl⟩

def localWriter : Event → Bool
  | writePayload => true
  | publish => true
  | readFlag _ => false
  | readPayload _ => false

theorem separated {o : Orders} {a b : Event} (h : HB o a b)
    (relaxed : o.release = false) : localWriter a = localWriter b := by
  induction h with
  | writer => rfl
  | reader => rfl
  | sync rel _ _ => exact False.elim (Bool.false_ne_true (relaxed.symm.trans rel))
  | trans _ _ ih jk => exact ih.trans jk

theorem relaxedStale :
    Coherent ⟨false,fun _ => true,fun _ => true⟩ (fun _ => false) := by
  intro i h
  exact False.elim (Bool.false_ne_true (separated h rfl).symm)

/- Preserve the identity of a violation when reducing a stateful test. -/
variable {State Action : Type}

def run (step : State → Action → Option State) (s : State) : List Action → Option State
  | [] => some s
  | a :: xs =>
    match step s a with
    | none => none
    | some t => run step t xs

inductive Enabled (step : State → Action → Option State) : State → List Action → State → Prop
  | stop (s : State) : Enabled step s [] s
  | go {s t u : State} {a : Action} {xs : List Action} :
    step s a = some t → Enabled step t xs u → Enabled step s (a :: xs) u

theorem replay (step : State → Action → Option State) (s t : State) (xs : List Action) :
    run step s xs = some t ↔ Enabled step s xs t := by
  constructor
  · induction xs generalizing s with
    | nil => intro h; cases h; exact .stop _
    | cons a xs ih =>
      rw [run]
      cases e : step s a with
      | none => intro h; cases h
      | some u => intro h; exact .go e (ih u h)
  · intro h
    induction h with
    | stop => rfl
    | go leg _ ih => rw [run,leg]; exact ih

def fails (step : State → Action → Option State) (issue : State → Option Nat)
    (s : State) (xs : List Action) (code : Nat) :=
  match run step s xs with
  | none => false
  | some t => decide (issue t = some code)

theorem reduction (step : State → Action → Option State) (issue : State → Option Nat)
    (s : State) (xs : List Action) (code : Nat) :
    fails step issue s xs code = true ↔ ∃ t, Enabled step s xs t ∧ issue t = some code := by
  unfold fails
  constructor
  · cases e : run step s xs with
    | none => intro h; cases h
    | some t => intro h; exact ⟨t,(replay _ _ _ _).mp e,of_decide_eq_true h⟩
  · rintro ⟨t,h,k⟩
    rw [(replay _ _ _ _).mpr h]
    exact decide_eq_true k

def importStep (s : Nat) (newItem : Bool) : Option Nat :=
  if newItem then some 1 else if s = 0 then none else some (s+1)

def duplicate (s : Nat) : Option Nat := if 2 < s then some 9 else none

theorem smaller :
    (∃ t, Enabled importStep 0 [true,false,false] t ∧ duplicate t = some 9) :=
  (reduction importStep duplicate 0 [true,false,false] 9).mp rfl

theorem absent :
    fails importStep duplicate 0 [false,false] 9 = false ∧
    fails importStep duplicate 0 [true,false,false] 8 = false := ⟨rfl,rfl⟩

end NyeStack.Ownership
