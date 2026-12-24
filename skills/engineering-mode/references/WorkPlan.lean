import EngineRead

/-!
A finite, local plan. The receiver supplies a snapshot of visible offers and
interns whole scope records injectively. A shape is prefix notation over the
receiver's typed signature. Substitution splices a complete argument at each
occurrence. This is a search filter. Only a typed application can answer a goal.
-/
namespace NyeStack.WorkPlan
set_option genInjectivity false
attribute [local instance high] EngineRead.member

abbrev Shape := List Nat
abbrev Env := Nat → Shape

inductive Part where
  | symbol (id : Nat)
  | argument (id : Nat)

abbrev Pattern := List Part

def fill (env : Env) : Pattern → Shape
  | [] => []
  | .symbol n :: rest => n :: fill env rest
  | .argument n :: rest => env n ++ fill env rest

theorem assoc (x y z : Shape) : (x ++ y) ++ z = x ++ (y ++ z) := by
  induction x with
  | nil => rfl
  | cons a _ ih => exact congrArg (List.cons a) ih

theorem concat (env : Env) (a b : Pattern) :
    fill env (a ++ b) = fill env a ++ fill env b := by
  induction a with
  | nil => rfl
  | cons x xs ih =>
    cases x with
    | symbol n => exact congrArg (List.cons n) ih
    | argument n =>
      change env n ++ fill env (xs ++ b) = (env n ++ fill env xs) ++ fill env b
      rw [ih, assoc]

theorem shared (env : Env) (id : Nat) (mid rest : Pattern) :
    fill env (.argument id :: (mid ++ .argument id :: rest)) =
      env id ++ (fill env mid ++ (env id ++ fill env rest)) :=
  congrArg (List.append (env id)) (concat env mid (.argument id :: rest))

/-- The version includes its provenance and the checked application, not just the answer. -/
structure Fact where
  scope : Nat
  question : Shape
  version : Nat
  deriving DecidableEq

structure Port where
  request : Pattern
  chosen : Option Nat

def supported (s : Nat) (env : Env) (rows : List Fact) (p : Port) : Bool :=
  match p.chosen with
  | none => false
  | some v => decide (Fact.mk s (fill env p.request) v ∈ rows)

def Support (s : Nat) (env : Env) (rows : List Fact) (p : Port) :=
  ∃ v, p.chosen = some v ∧ Fact.mk s (fill env p.request) v ∈ rows

theorem supported_iff (s : Nat) (env : Env) (rows : List Fact) (p : Port) :
    supported s env rows p = true ↔ Support s env rows p := by
  obtain ⟨q, _ | v⟩ := p
  · exact ⟨(fun h => nomatch h), (fun ⟨_, h, _⟩ => nomatch h)⟩
  · constructor
    · exact fun h => ⟨v, rfl, of_decide_eq_true h⟩
    · rintro ⟨w, eq, present⟩
      change some v = some w at eq
      cases eq
      exact decide_eq_true present

theorem noFallback (s : Nat) (env : Env) (rows : List Fact) (q : Pattern) (v : Nat)
    (gone : Fact.mk s (fill env q) v ∉ rows) :
    supported s env rows ⟨q, some v⟩ = false := decide_eq_false gone

def select (test : Port → Bool) : List Port → List Port
  | [] => []
  | p :: ps => if test p then p :: select test ps else select test ps

theorem included (test : Port → Bool) (ps : List Port) (p : Port) :
    p ∈ select test ps ↔ p ∈ ps ∧ test p = true := by
  induction ps with
  | nil => exact ⟨(fun h => nomatch h), (fun h => nomatch h.1)⟩
  | cons a rest ih =>
    rw [select]
    split
    · next ha =>
      constructor
      · intro h
        cases h with
        | head => exact ⟨.head _,ha⟩
        | tail _ h => exact ⟨.tail _ (ih.mp h).1,(ih.mp h).2⟩
      · rintro ⟨mem,ok⟩
        cases mem with
        | head => exact .head _
        | tail _ h => exact .tail _ (ih.mpr ⟨h,ok⟩)
    · next ha =>
      constructor
      · intro h
        exact ⟨.tail _ (ih.mp h).1,(ih.mp h).2⟩
      · rintro ⟨mem,ok⟩
        cases mem with
        | head => exact False.elim (ha ok)
        | tail _ h => exact ih.mpr ⟨h,ok⟩

def residual (s : Nat) (env : Env) (rows : List Fact) (ps : List Port) : List Port :=
  select (fun p => !(supported s env rows p)) ps

theorem missing (s : Nat) (env : Env) (rows : List Fact) (ps : List Port) (p : Port) :
    p ∈ residual s env rows ps ↔ p ∈ ps ∧ ¬Support s env rows p := by
  constructor
  · intro h
    obtain ⟨mem, failed⟩ := (included _ _ _).mp h
    refine ⟨mem, ?_⟩
    intro ok
    rw [(supported_iff s env rows p).mpr ok] at failed
    cases failed
  · rintro ⟨mem, bad⟩
    apply (included _ _ _).mpr
    refine ⟨mem, ?_⟩
    cases h : supported s env rows p with
    | false => rfl
    | true => exact False.elim (bad ((supported_iff _ _ _ _).mp h))

def wake (s : Nat) (env : Env) (before after : List Fact) (ps : List Port) :=
  select (fun p => supported s env before p != supported s env after p) ps

theorem reopened (s : Nat) (env : Env) (before after : List Fact) (ps : List Port)
    (p : Port) (mem : p ∈ ps) (old : Support s env before p) (lost : ¬Support s env after p) :
    p ∈ wake s env before after ps ∧ p ∈ residual s env after ps := by
  refine ⟨(included _ _ _).mpr ⟨mem, ?_⟩, (missing _ _ _ _ _).mpr ⟨mem, lost⟩⟩
  rw [(supported_iff _ _ _ _).mpr old]
  cases h : supported s env after p with
  | false => rfl
  | true => exact False.elim (lost ((supported_iff _ _ _ _).mp h))

theorem resumed (s : Nat) (env : Env) (before after : List Fact) (ps : List Port)
    (p : Port) (mem : p ∈ ps) (wait : ¬Support s env before p) (now : Support s env after p) :
    p ∈ wake s env before after ps ∧ p ∉ residual s env after ps := by
  refine ⟨(included _ _ _).mpr ⟨mem, ?_⟩, fun h => ((missing _ _ _ _ _).mp h).2 now⟩
  rw [(supported_iff _ _ _ _).mpr now]
  cases h : supported s env before p with
  | false => rfl
  | true => exact False.elim (wait ((supported_iff _ _ _ _).mp h))

structure Offer where
  expected : Shape
  conclusion : Pattern
  ports : List Port
  required : List Nat
  proposed : List Nat
  spent : Nat
  cost : Nat
  limit : Nat
  deadline : Nat

def Permitted (t : Nat) (o : Offer) (env : Env) :=
  fill env o.conclusion = o.expected ∧ o.spent + o.cost ≤ o.limit ∧ t < o.deadline ∧
  ∀ n ∈ o.required, n ∈ o.proposed

theorem both {a b : Bool} : (a && b) = true ↔ a = true ∧ b = true := by
  cases a
  · exact ⟨(fun h => nomatch h), (fun h => nomatch h.1)⟩
  · exact ⟨fun h => ⟨rfl,h⟩,fun h => h.2⟩

def canOffer (t : Nat) (o : Offer) (env : Env) : Bool :=
  decide (fill env o.conclusion = o.expected ∧ o.spent + o.cost ≤ o.limit ∧ t < o.deadline) &&
    EngineRead.ready o.proposed o.required

theorem authorized (t : Nat) (o : Offer) (env : Env) :
    canOffer t o env = true ↔ Permitted t o env := by
  constructor
  · intro ok
    obtain ⟨a,b⟩ := both.mp ok
    obtain ⟨eq,le,lt⟩ := of_decide_eq_true a
    exact ⟨eq,le,lt,(EngineRead.ready_iff _ _).mp b⟩
  · rintro ⟨eq,le,lt,coverage⟩
    exact both.mpr ⟨decide_eq_true ⟨eq,le,lt⟩,
      (EngineRead.ready_iff _ _).mpr coverage⟩

def every (test : Port → Bool) : List Port → Bool
  | [] => true
  | p :: ps => test p && every test ps

theorem every_iff (test : Port → Bool) (ps : List Port) :
    every test ps = true ↔ ∀ p ∈ ps, test p = true := by
  induction ps with
  | nil => exact ⟨(fun _ _ h => nomatch h),fun _ => rfl⟩
  | cons a xs ih =>
    constructor
    · intro h p mem
      cases mem with
      | head => exact (both.mp h).1
      | tail _ k => exact ih.mp (both.mp h).2 _ k
    · intro h
      exact both.mpr ⟨h a (.head _),ih.mpr (fun p hp => h p (.tail _ hp))⟩

def ready (s t : Nat) (env : Env) (rows : List Fact) (o : Offer) : Bool :=
  canOffer t o env && every (supported s env rows) o.ports

theorem allPorts (s t : Nat) (env : Env) (rows : List Fact) (o : Offer) :
    ready s t env rows o = true ↔
      Permitted t o env ∧ ∀ p ∈ o.ports, Support s env rows p := by
  constructor
  · intro h
    obtain ⟨a,b⟩ := both.mp h
    exact ⟨(authorized _ _ _).mp a, fun p hp => (supported_iff _ _ _ _).mp ((every_iff _ _).mp b p hp)⟩
  · rintro ⟨h,ok⟩
    exact both.mpr ⟨(authorized _ _ _).mpr h,
      (every_iff _ _).mpr (fun p hp => (supported_iff _ _ _ _).mpr (ok p hp))⟩

/-- Every edge survives a join, including duplicate occurrences and separate
clients with different budgets. The request owner decides the admissible scope. -/
def clients (ask : Shape) : List (Shape × Nat) → List Nat
  | [] => []
  | (q,c) :: xs => if q = ask then c :: clients ask xs else clients ask xs

theorem retained (ask : Shape) (links : List (Shape × Nat)) (client : Nat) :
    client ∈ clients ask links ↔ (ask,client) ∈ links := by
  induction links with
  | nil => exact ⟨(fun h => nomatch h), (fun h => nomatch h)⟩
  | cons a xs ih =>
    obtain ⟨q,c⟩ := a
    rw [clients]
    split
    · next same =>
      cases same
      constructor
      · intro h
        cases h with
        | head => exact .head _
        | tail _ m => exact .tail _ (ih.mp m)
      · intro h
        cases h with
        | head => exact .head _
        | tail _ m => exact .tail _ (ih.mpr m)
    · next diff =>
      constructor
      · exact fun h => .tail _ (ih.mp h)
      · intro h
        cases h with
        | head => exact False.elim (diff rfl)
        | tail _ m => exact ih.mpr m

end NyeStack.WorkPlan
