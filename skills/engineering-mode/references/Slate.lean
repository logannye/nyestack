import Acquisition

/-!
The external observer fixes the ordered roster independently of both
implementations. Every comparable run pays for open and rejected work.
A review recommendation concerns one frozen set of formal questions only.
-/
namespace NyeStack.Slate
open Acquisition
set_option genInjectivity false

structure Slot where
  key : Nat
  target : Nat
  first : Nat
  budget : Nat
  deadline : Nat

structure Response where
  key : Nat
  first : Nat
  finish : Nat
  steps : List Step
  paid : Nat
  events : Nat

def replay (r : Response) := run empty r.steps

abbrev Acceptable (s : Slot) (r : Response) : Prop :=
  r.key = s.key ∧ r.first = s.first ∧ r.finish ≤ s.deadline ∧
  (replay r).violationSeen = false ∧ r.paid = (replay r).cost ∧ r.paid ≤ s.budget ∧
  r.events = (replay r).count ∧
  ((replay r).current = none ∨ (replay r).current = some s.target)

def valid (s : Slot) (r : Response) :=
  decide (r.key = s.key ∧ r.first = s.first ∧ r.finish ≤ s.deadline ∧
    (replay r).violationSeen = false ∧ r.paid = (replay r).cost ∧ r.paid ≤ s.budget ∧
    r.events = (replay r).count ∧
    ((replay r).current = none ∨ (replay r).current = some s.target))

theorem admittedRow (s : Slot) (r : Response) : valid s r = true ↔ Acceptable s r :=
  ⟨fun h => of_decide_eq_true h, fun h => decide_eq_true h⟩

theorem fullCost (s : Slot) (r : Response) (h : Acceptable s r) :
    r.paid = spent r.steps ∧ r.events = r.steps.length := by
  exact ⟨h.2.2.2.2.1.trans ((allPaid _ _).trans (Nat.zero_add _)),
    h.2.2.2.2.2.2.1.trans ((allCounted _ _).trans (Nat.zero_add _))⟩

theorem irreversible (s : Slot) (r : Response) (xs ys : List Step) (e : Step)
    (h : e.safe = false) (eq : r.steps = xs ++ e :: ys) : ¬Acceptable s r := by
  intro ok
  have a := ok.2.2.2.1
  unfold replay at a
  rw [eq,violation _ _ _ _ h] at a
  cases a

def settled (r : Response) : Nat :=
  match (replay r).current with
  | none => 0
  | some _ => 1

structure Balance where
  questions : Nat
  answered : Nat
  paid : Nat

def totals : List Response → Balance
  | [] => ⟨0,0,0⟩
  | r :: rs =>
    let t := totals rs
    ⟨t.questions + 1,settled r + t.answered,r.paid + t.paid⟩

def whole : List Response → Nat
  | [] => 0
  | r :: rs => spent r.steps + whole rs

inductive Exactly : List Slot → List Response → Prop
  | done : Exactly [] []
  | add {s : Slot} {r : Response} {ss : List Slot} {rs : List Response} :
    Acceptable s r → Exactly ss rs → Exactly (s :: ss) (r :: rs)

def pair : List Slot → List Response → Bool
  | [], [] => true
  | s :: ss, r :: rs => if valid s r then pair ss rs else false
  | [], _ :: _ => false
  | _ :: _, [] => false

theorem aligned (ss : List Slot) (rs : List Response) :
    pair ss rs = true ↔ Exactly ss rs := by
  constructor
  · induction ss generalizing rs with
    | nil =>
      cases rs
      · exact fun _ => .done
      · intro h; cases h
    | cons s ss ih =>
      cases rs with
      | nil => intro h; cases h
      | cons r rs =>
        intro h
        rw [pair] at h
        split at h
        · next v => exact .add ((admittedRow _ _).mp v) (ih _ h)
        · cases h
  · intro h
    induction h with
    | done => rfl
    | add ok _ ih =>
      rw [pair,(admittedRow _ _).mpr ok]
      exact ih

theorem plus {a b c d : Nat} (x : a = b) (y : c = d) : a+c = b+d := by
  cases x
  cases y
  rfl

theorem denominator {ss : List Slot} {rs : List Response} (h : Exactly ss rs) :
    (totals rs).questions = ss.length ∧ (totals rs).paid = whole rs := by
  induction h with
  | done => exact ⟨rfl,rfl⟩
  | add ok _ ih =>
    exact ⟨congrArg Nat.succ ih.1,plus (fullCost _ _ ok).1 ih.2⟩

abbrev NotLost (x y : Response) :=
  settled y ≤ settled x ∧ ((replay y).attempted = false ∨ (replay x).attempted = true)

def preserves : List Response → List Response → Bool
  | [], [] => true
  | x :: xs, y :: ys => if NotLost x y then preserves xs ys else false
  | [], _ :: _ => false
  | _ :: _, [] => false

inductive Keeps : List Response → List Response → Prop
  | done : Keeps [] []
  | add {x y : Response} {xs ys : List Response} :
    NotLost x y → Keeps xs ys → Keeps (x :: xs) (y :: ys)

theorem retains (xs ys : List Response) : preserves xs ys = true ↔ Keeps xs ys := by
  constructor
  · induction xs generalizing ys with
    | nil =>
      cases ys
      · exact fun _ => .done
      · intro h; cases h
    | cons x xs ih =>
      cases ys with
      | nil => intro h; cases h
      | cons y ys =>
        intro h
        rw [preserves] at h
        split at h
        · next le => exact .add le (ih _ h)
        · cases h
  · intro a
    induction a with
    | done => rfl
    | add le _ ih =>
      rw [preserves]
      split
      · exact ih
      · contradiction

inductive Measure where | answers | cost

structure Panel where
  roster : List Slot
  proposed : List Response
  reference : List Response
  measure : Measure
  extra : Nat

/-- One plus the declared extra gives a positive margin even at zero. -/
def benefit (p : Panel) :=
  let a := totals p.proposed
  let b := totals p.reference
  match p.measure with
  | .answers => decide (b.answered + p.extra < a.answered)
  | .cost => decide (0 < b.answered ∧ a.paid + p.extra < b.paid)

def better (p : Panel) :=
  decide (0 < p.roster.length) && pair p.roster p.proposed &&
  pair p.roster p.reference && preserves p.proposed p.reference && benefit p

def Supports (p : Panel) : Prop :=
  0 < p.roster.length ∧ Exactly p.roster p.proposed ∧ Exactly p.roster p.reference ∧
  Keeps p.proposed p.reference ∧ benefit p = true

theorem both (x y : Bool) : (x && y) = true ↔ x = true ∧ y = true := by
  cases x
  · exact ⟨(fun h => nomatch h),fun h => h.1⟩
  · exact ⟨fun h => ⟨rfl,h⟩, fun h => h.2⟩

theorem criterion (p : Panel) : better p = true ↔ Supports p := by
  unfold better
  constructor
  · intro ok
    obtain ⟨left,g⟩ := (both _ _).mp ok
    obtain ⟨left,k⟩ := (both _ _).mp left
    obtain ⟨left,b⟩ := (both _ _).mp left
    obtain ⟨n,a⟩ := (both _ _).mp left
    exact ⟨of_decide_eq_true n,(aligned _ _).mp a,(aligned _ _).mp b,(retains _ _).mp k,g⟩
  · rintro ⟨n,a,b,k,g⟩
    exact (both _ _).mpr ⟨(both _ _).mpr ⟨(both _ _).mpr ⟨(both _ _).mpr
      ⟨decide_eq_true n,(aligned _ _).mpr a⟩,(aligned _ _).mpr b⟩,(retains _ _).mpr k⟩,g⟩

def all : List Panel → Bool
  | [] => true
  | p :: ps => better p && all ps

def review (ps : List Panel) := decide (0 < ps.length) && all ps

theorem independent (ps : List Panel) :
    review ps = true ↔ 0 < ps.length ∧ ∀ p ∈ ps, Supports p := by
  constructor
  · intro ok
    obtain ⟨pos,ha⟩ := (both _ _).mp ok
    refine ⟨of_decide_eq_true pos,?_⟩
    clear ok pos
    induction ps with
    | nil => intro _ h; cases h
    | cons p ps ih =>
      obtain ⟨ok,rest⟩ := (both (better p) (all ps)).mp ha
      intro q mem
      cases mem with
      | head => exact (criterion _).mp ok
      | tail _ m => exact ih rest q m
  · rintro ⟨n,h⟩
    apply (both _ _).mpr
    refine ⟨decide_eq_true n,?_⟩
    clear n
    induction ps with
    | nil => rfl
    | cons p ps ih =>
      exact (both _ _).mpr ⟨(criterion _).mpr (h p (.head _)),
        ih (fun q m => h q (.tail _ m))⟩

theorem missing (ps : List Panel) (p : Panel) (mem : p ∈ ps)
    (h : ¬Exactly p.roster p.proposed) : review ps ≠ true :=
  fun ok => h (((independent ps).mp ok).2 p mem).2.1

theorem skipped {x y : Response} {xs ys : List Response}
    (old : (replay y).attempted = true) (now : (replay x).attempted = false) :
    ¬Keeps (x :: xs) (y :: ys) := by
  intro h
  cases h with
  | add ok _ =>
    rcases ok.2 with e | e
    · exact Bool.false_ne_true (e.symm.trans old)
    · exact Bool.false_ne_true (now.symm.trans e)

theorem noEmptySaving (p : Panel) (mode : p.measure = .cost)
    (zero : (totals p.reference).answered = 0) : ¬Supports p := by
  intro h
  have win := h.2.2.2.2
  unfold benefit at win
  rw [mode] at win
  have pos := (of_decide_eq_true win).1
  exact Nat.not_lt_of_ge (Nat.le_of_eq zero) pos

theorem paid (ps : List Panel) (h : review ps = true) (p : Panel) (m : p ∈ ps) :
    (totals p.proposed).paid = whole p.proposed ∧ (totals p.reference).paid = whole p.reference :=
  let a := ((independent ps).mp h).2 p m
  ⟨(denominator a.2.1).2,(denominator a.2.2.1).2⟩

end NyeStack.Slate
