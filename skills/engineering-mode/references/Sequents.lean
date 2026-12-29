import Deduction

/-! Two-sided classical propositional sequent calculus on the formulas of Deduction.
    Left formulas carry false and right formulas true. Structural inclusion allows
    weakening, exchange and contraction. A refutation makes every left formula true
    and every right formula false under the same valuation. -/
namespace NyeStack.Sequents
set_option genInjectivity false
open Deduction
abbrev F := Formula Nat
abbrev Mark := Bool × F
abbrev Context := List Mark
abbrev Val := Nat → Bool

def L (p : F) : Mark := (false,p)
def R (p : F) : Mark := (true,p)

def Has (m : Mark) : Context → Prop
  | [] => False
  | x :: xs => m = x ∨ Has m xs

def Lies (v : Val) : Mark → Prop
  | (false,p) => Holds v p
  | (true,p) => ¬Holds v p

def Block (v : Val) (g : Context) := ∀ m, Has m g → Lies v m
def Valid (g : Context) := ∀ v, Block v g → False

inductive LK (allow : Bool) : Context → Prop where
  | ax {g p} : Has (L p) g → Has (R p) g → LK allow g
  | structural {g d} : (∀ m, Has m g → Has m d) → LK allow g → LK allow d
  | absurd : LK allow (L .void :: g)
  | andL : LK allow (L p :: L q :: g) → LK allow (L (.both p q) :: g)
  | andR : LK allow (R p :: g) → LK allow (R q :: g) → LK allow (R (.both p q) :: g)
  | orL : LK allow (L p :: g) → LK allow (L q :: g) → LK allow (L (.either p q) :: g)
  | orR : LK allow (R p :: R q :: g) → LK allow (R (.either p q) :: g)
  | impL : LK allow (R p :: g) → LK allow (L q :: g) → LK allow (L (.imp p q) :: g)
  | impR : LK allow (L p :: R q :: g) → LK allow (R (.imp p q) :: g)
  | cut : allow = true → LK allow (L p :: g) → LK allow (R p :: g) → LK allow g

variable {v : Val} {g d : Context} {m : Mark}

private theorem cons (a : Lies v m) (t : Block v g) : Block v (m :: g) :=
  fun i h => Or.elim h (fun e => e.symm ▸ a) (t i)

private theorem top (h : Block v (m :: g)) : Lies v m :=
  h m (Or.inl rfl)

private theorem rest (h : Block v (m :: g)) : Block v g :=
  fun i w => h i (Or.inr w)

theorem sound {allow : Bool} (pr : LK allow g) : Valid g := by
  induction pr with
  | ax a b => exact fun v h => (h _ b : ¬Holds v _) (h _ a)
  | structural inc _ ih => exact fun v h => ih v (fun m w => h _ (inc m w))
  | absurd => exact fun _ h => top h
  | andL _ ih => exact fun v h => ih v (cons (top h).1 (cons (top h).2 (rest h)))
  | @andR p _ _ _ _ ih jh =>
    intro v h
    cases boolean v p with
    | inl a => exact jh v (cons (fun b => top h ⟨a,b⟩) (rest h))
    | inr a => exact ih v (cons a (rest h))
  | orL _ _ ih jh =>
    intro v h
    exact Or.elim (top h) (fun a => ih v (cons a (rest h))) (fun b => jh v (cons b (rest h)))
  | orR _ ih =>
    exact fun v h => ih v (cons (fun a => top h (.inl a)) (cons (fun b => top h (.inr b)) (rest h)))
  | @impL p _ _ _ _ ih jh =>
    intro v h
    cases boolean v p with
    | inl a => exact jh v (cons (top h a) (rest h))
    | inr a => exact ih v (cons a (rest h))
  | @impR p _ _ _ ih =>
    intro v h
    cases boolean v p with
    | inl a => exact ih v (cons a (cons (fun b => top h (fun _ => b)) (rest h)))
    | inr a => exact top h (fun c => (a c).elim)
  | @cut p _ _ _ _ ih jh =>
    intro v h
    cases boolean v p with
    | inl a => exact ih v (cons a h)
    | inr a => exact jh v (cons a h)

/-- A partial valuation records the literals that remain on an open branch. -/
abbrev Store := List (Bool × Nat)

def literal (s : Bool × Nat) : Mark := (s.1, .atom s.2)
def leftOver : Store → Context
  | [] => []
  | a :: t => literal a :: leftOver t

def occurs (s : Bool × Nat) : Store → Bool
  | [] => false
  | t :: xs => if s = t then true else occurs s xs

def decode (db : Store) (a : Nat) := occurs (false,a) db
def Stable (db : Store) := ∀ a, occurs (false,a) db = true → occurs (true,a) db = true → False

private theorem lookup {db : Store} {s : Bool × Nat} (h : occurs s db = true) :
    Has (literal s) (leftOver db) := by
  induction db with
  | nil => exact (Bool.false_ne_true h).elim
  | cons t xs ih =>
    by_cases e : s = t
    · exact Or.inl (congrArg literal e)
    · exact Or.inr (ih ((ite_eq_right e).symm.trans h))

private theorem read {db : Store} {m : Mark} (h : Has m (leftOver db)) :
    ∃ s, m = literal s ∧ occurs s db = true := by
  induction db with
  | nil => exact False.elim h
  | cons t xs ih =>
    cases h with
    | inl e => exact ⟨t,e,ite_eq_left rfl⟩
    | inr h =>
      obtain ⟨s,e,b⟩ := ih h
      refine ⟨s,e,?_⟩
      by_cases c : s = t
      · exact ite_eq_left c
      · exact (ite_eq_right c).trans b

private theorem decoded {db : Store} (k : Stable db) : Block (decode db) (leftOver db) := by
  intro m h
  obtain ⟨⟨b,a⟩,rfl,q⟩ := read h
  cases b with
  | false => exact q
  | true => exact fun yes => k a yes q

private theorem insert {db : Store} {b : Bool} {a : Nat}
    (ok : Stable db) (room : occurs (!b,a) db ≠ true) : Stable ((b,a) :: db) := by
  intro i f t
  by_cases e : i = a
  · subst i
    cases b with
    | false => exact room ((ite_eq_right (by intro z; nomatch z : (true,a) ≠ (false,a))).symm.trans t)
    | true => exact room ((ite_eq_right (by intro z; nomatch z : (false,a) ≠ (true,a))).symm.trans f)
  · have different (s : Bool) : (s,i) ≠ (b,a) := fun c => e (congrArg Prod.snd c)
    exact ok i ((ite_eq_right (different false)).symm.trans f)
      ((ite_eq_right (different true)).symm.trans t)

/-- A closed tableau returns none. An open one supplies a valuation on all atoms. -/
abbrev Search := Store → Option Val

def Result (g : Context) : Option Val → Prop
  | none => LK false g
  | some v => Block v g

def Correct (g : Context) (k : Search) :=
  ∀ db, Stable db → Result (g ++ leftOver db) (k db)

def pick (u w : Option Val) : Option Val :=
  match u with
  | some v => some v
  | none => w

def first (l r : Search) : Search := fun db => pick (l db) (r db)

def literalStep (b : Bool) (a : Nat) (k : Search) : Search := fun db =>
  if occurs (!b,a) db = true then none else k ((b,a) :: db)

def expand : F → Bool → Search → Search
  | .atom a, b, k => literalStep b a k
  | .void, false, _ => fun _ => none
  | .void, true, k => k
  | .both p q, false, k => expand p false (expand q false k)
  | .both p q, true, k => first (expand p true k) (expand q true k)
  | .either p q, false, k => first (expand p false k) (expand q false k)
  | .either p q, true, k => expand p true (expand q true k)
  | .imp p q, false, k => first (expand p true k) (expand q false k)
  | .imp p q, true, k => expand p false (expand q true k)

def solve : Context → Search
  | [] => fun db => some (decode db)
  | (b,x) :: t => expand x b (solve t)

private theorem back (g : Context) (h : Has m d) : Has m (g ++ d) := by
  induction g with
  | nil => exact h
  | cons _ _ ih => exact Or.inr ih

private theorem move (g : Context) (x : Mark) :
    Has m (g ++ x :: d) ↔ Has m (x :: (g ++ d)) := by
  induction g with
  | nil => exact Iff.rfl
  | cons _ _ ih =>
    constructor
    · intro h
      exact Or.elim h (fun a => Or.inr (Or.inl a))
        (fun a => Or.elim (ih.mp a) Or.inl (fun t => Or.inr (Or.inr t)))
    · intro h
      exact Or.elim h (fun a => Or.inr (ih.mpr (Or.inl a)))
        (fun a => Or.elim a Or.inl (fun t => Or.inr (ih.mpr (Or.inr t))))

private theorem unary {u : Option Val} (r : Result g u)
    (prove : LK false g → LK false d)
    (openBranch : ∀ v, Block v g → Block v d) : Result d u := by
  cases u with
  | none => exact prove r
  | some v => exact openBranch v r

private theorem binary {u w : Option Val} {t : Context}
    (r : Result g u) (s : Result t w)
    (prove : LK false g → LK false t → LK false d)
    (left : ∀ v, Block v g → Block v d)
    (right : ∀ v, Block v t → Block v d) : Result d (pick u w) := by
  cases u with
  | some v => exact left v r
  | none => exact unary s (prove r) right

private theorem scan {k : Search} (c : Correct g k) (b : Bool) (a : Nat) :
    Correct ((b,.atom a) :: g) (literalStep b a k) := by
  intro db ok
  unfold literalStep
  by_cases e : occurs (!b,a) db = true
  · rw [ite_eq_left e]
    have tail := back g (lookup e)
    cases b with
    | false => exact LK.ax (p := .atom a) (Or.inl rfl) (Or.inr tail)
    | true => exact LK.ax (p := .atom a) (Or.inr tail) (Or.inl rfl)
  · rw [ite_eq_right e]
    have r := c ((b,a) :: db) (insert ok e)
    exact unary r
      (fun pr => .structural (fun _ w => (move g _).mp w) pr)
      (fun _ t _ w => t _ ((move g _).mpr w))

private theorem expandCorrect (p : F) (b : Bool) {k : Search} (c : Correct g k) :
    Correct ((b,p) :: g) (expand p b k) := by
  induction p generalizing b g k with
  | atom a => exact scan c b a
  | void =>
    cases b with
    | false => exact fun _ _ => LK.absurd
    | true =>
      intro db ok
      exact unary (c db ok) (fun pr => .structural (fun _ w => Or.inr w) pr)
        (fun _ h => cons (fun a => a) h)
  | both p q ih jh =>
    intro db ok
    cases b with
    | false =>
      exact unary (ih false (jh false c) db ok) LK.andL
        (fun _ h => cons (And.intro (top h) (top (rest h))) (rest (rest h)))
    | true =>
      exact binary (ih true c db ok) (jh true c db ok) LK.andR
        (fun _ h => cons (fun t => top h t.1) (rest h))
        (fun _ h => cons (fun t => top h t.2) (rest h))
  | either p q ih jh =>
    intro db ok
    cases b with
    | false =>
      exact binary (ih false c db ok) (jh false c db ok) LK.orL
        (fun _ h => cons (Or.inl (top h)) (rest h))
        (fun _ h => cons (Or.inr (top h)) (rest h))
    | true =>
      exact unary (ih true (jh true c) db ok) LK.orR
        (fun _ h => cons (fun t => Or.elim t (top h) (top (rest h))) (rest (rest h)))
  | imp p q ih jh =>
    intro db ok
    cases b with
    | false =>
      exact binary (ih true c db ok) (jh false c db ok) LK.impL
        (fun _ h => cons (fun t => False.elim (top h t)) (rest h))
        (fun _ h => cons (fun _ => top h) (rest h))
    | true =>
      exact unary (ih false (jh true c) db ok) LK.impR
        (fun _ h => cons (fun t => top (rest h) (t (top h))) (rest (rest h)))

private theorem solveCorrect (g : Context) : Correct g (solve g) := by
  induction g with
  | nil => exact fun _ ok => decoded ok
  | cons m _ ih =>
    cases m with
    | mk b p => exact expandCorrect p b ih

/-- The executable decision supplies a cut-free derivation or a refuting assignment. -/
theorem verdict (g : Context) : Result g (solve g []) := by
  have e : g ++ leftOver [] = g := by
    induction g with
    | nil => rfl
    | cons m _ ih => exact congrArg (List.cons m) ih
  have h := solveCorrect g [] (fun _ h => False.elim (Bool.false_ne_true h))
  rw [e] at h
  exact h

theorem complete (h : Valid g) : LK false g := by
  have r := verdict g
  cases e : solve g [] with
  | none => exact (show Result g none from e ▸ r)
  | some v => exact (h v (show Result g (some v) from e ▸ r)).elim

theorem removeCut (h : LK true g) : LK false g := complete (sound h)

theorem admissible {p : F} (l : LK true (L p :: g)) (r : LK true (R p :: g)) :
    LK false g := removeCut (.cut rfl l r)

theorem closed {p : F} (pr : Derive (fun _ => False) p) : LK false [R p] :=
  complete (fun v h => top h (valid p pr v))

theorem badPair : ¬ LK true [L (.atom 0), R (.atom 1)] := by
  intro pr
  have h := sound pr
  have r := verdict [L (.atom 0), R (.atom 1)]
  exact h (decode [(true,1),(false,0)]) r

end NyeStack.Sequents
