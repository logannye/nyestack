import Interpretation
/-!
Guarded consequence for languages whose models can themselves contain
types. A guard can restrict a class of interpretations, or require a
separate certificate that does so. Consequence preserves the guard
until the receiver supplies evidence for its own model.
-/
namespace NyeStack.ConditionalMap
set_option genInjectivity false
universe u v

structure Frame where
  Claim : Type u
  Model : Type v
  holds : Model → Claim → Prop

structure Transport (A B : Frame.{u,v}) where
  send : A.Claim → B.Claim
  read : B.Model → A.Model
  agree : ∀ y p, B.holds y (send p) ↔ A.holds (read y) p

structure Task (A : Frame.{u,v}) where
  slot : Type
  need : slot → A.Claim
  want : A.Claim

variable {A B C : Frame.{u,v}}

def Ready (q : Task A) (x : A.Model) := ∀ i, A.holds x (q.need i)
def Valid (q : Task A) (g : A.Model → Prop) :=
  ∀ x, g x → Ready q x → A.holds x q.want

def chain (f : Transport A B) (h : Transport B C) : Transport A C :=
  ⟨fun p => h.send (f.send p),fun z => f.read (h.read z),
   fun z p => (h.agree z _).trans (f.agree _ p)⟩

def place (f : Transport A B) (q : Task A) : Task B :=
  ⟨q.slot,fun i => f.send (q.need i),f.send q.want⟩

theorem transport (f : Transport A B) (q : Task A) (g : A.Model → Prop)
    (proof : Valid q g) : Valid (place f q) (fun y => g (f.read y)) :=
  fun y guard given => (f.agree y _).mpr
    (proof _ guard fun i => (f.agree y _).mp (given i))

theorem adapt (f : Transport A B) (q : Task A) (r : Task B)
    (g : A.Model → Prop) (h : B.Model → Prop)
    (proof : Valid q g) (guard : ∀ y, h y → g (f.read y))
    (facts : ∀ y, Ready r y → Ready (place f q) y)
    (goal : ∀ y, B.holds y (f.send q.want) → B.holds y r.want) :
    Valid r h :=
  fun y permitted input =>
    goal y (transport f q g proof y (guard y permitted) (facts y input))

theorem discharge (q r s : Task A) (g h : A.Model → Prop)
    (first : Valid q g) (second : Valid r h)
    (base : ∀ x, Ready s x → Ready q x)
    (supply : ∀ x, A.holds x q.want → Ready s x → Ready r x)
    (target : ∀ x, A.holds x r.want → A.holds x s.want) :
    Valid s (fun x => g x ∧ h x) :=
  fun x both input => target x
    (second x both.2 (supply x (first x both.1 (base x input)) input))

theorem chained (f : Transport A B) (h : Transport B C)
    (q : Task A) (g : A.Model → Prop) (proof : Valid q g) :
    Valid (place h (place f q)) (fun z => g (f.read (h.read z))) :=
  transport (chain f h) q g proof

/-- Recover the indexed small theory at one chosen context. -/
def atContext (a : Interpretation.Theory) (i : a.Ctx) : Frame :=
  ⟨a.Sentence i,a.Env i,a.sat⟩

def restrict {a b : Interpretation.Theory} (f : Interpretation.Map a b) (i : a.Ctx) :
    Transport (atContext a i) (atContext b (f.ctx i)) :=
  ⟨f.say,f.read,f.satisfaction⟩

theorem oldRule {a b : Interpretation.Theory} (f : Interpretation.Map a b)
    (i : a.Ctx) (p q : a.Sentence i) (proof : Interpretation.Entails a p q) :
    Interpretation.Entails b (f.say p) (f.say q) := by
  let ask : Task (atContext a i) := ⟨Unit,fun _ => p,q⟩
  have rule : Valid ask (fun _ => True) := fun x _ given => proof x (given ())
  exact fun y hyp => transport (restrict f i) ask _ rule y True.intro (fun _ => hyp)

/-- An equality on the diagonal has no unconstrained two-point reading. -/
def pairs : Frame := ⟨Unit,Bool × Bool,fun xy _ => xy.1 = xy.2⟩
def diagonal : Task pairs := ⟨Empty,Empty.elim,()⟩
def equal (xy : Bool × Bool) := xy.1 = xy.2

theorem restricted : Valid diagonal equal := fun _ eq _ => eq

theorem lost : ¬Valid diagonal (fun _ => True) := by
  intro h
  have bad : false = true := h (false,true) True.intro (fun i => nomatch i)
  cases bad

end NyeStack.ConditionalMap
