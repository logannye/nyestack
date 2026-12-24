/-!
First-order formulas in a relational signature with equality, named
parameters, arbitrary finite relation arities and de Bruijn variables.
No finite bound is placed on the underlying set or formula depth.
-/
namespace NyeStack.Definability
set_option genInjectivity false

structure Language where
  Rel : Type
  arity : Rel → Nat
  Param : Type

structure Model (L : Language) (X : Type) where
  value : L.Param → X
  holds : (r : L.Rel) → (Fin (L.arity r) → X) → Prop

variable {L : Language} {X : Type}

structure Auto (m : Model L X) where
  run : X → X
  injective : ∀ a b, run a = run b → a = b
  onto : ∀ y, ∃ x, run x = y
  fixes : ∀ c, run (m.value c) = m.value c
  respects : ∀ r as bs, (∀ i, run (as i) = bs i) → (m.holds r as ↔ m.holds r bs)

inductive Term (L : Language) where
  | index (k : Nat)
  | name (c : L.Param)

inductive Formula (L : Language) where
  | rel (r : L.Rel) (args : Fin (L.arity r) → Term L)
  | eq (a b : Term L)
  | neg (p : Formula L)
  | both (p q : Formula L)
  | all (p : Formula L)

abbrev Env (X : Type) := Nat → X
def bind (v : X) (e : Env X) : Env X
  | 0 => v
  | k+1 => e k

variable (m : Model L X)
def read (e : Env X) : Term L → X
  | .index k => e k
  | .name c => m.value c

def sat (e : Env X) : Formula L → Prop
  | .rel r ts => m.holds r (fun j => read m e (ts j))
  | .eq a b => read m e a = read m e b
  | .neg p => ¬sat e p
  | .both p q => sat e p ∧ sat e q
  | .all p => ∀ v, sat (bind v e) p

variable (f : Auto m)

theorem denotes (e d : Env X) (h : ∀ k, f.run (e k) = d k) (t : Term L) :
    f.run (read m e t) = read m d t := by
  cases t with
  | index k => exact h k
  | name c => exact f.fixes c

theorem invariant (p : Formula L) (e d : Env X) (h : ∀ k, f.run (e k) = d k) :
    sat m e p ↔ sat m d p := by
  induction p generalizing e d with
  | rel r ts => exact f.respects r _ _ (fun j => denotes m f e d h (ts j))
  | eq a b =>
    have l := denotes m f e d h a
    have r := denotes m f e d h b
    exact ⟨fun same => l.symm.trans ((congrArg f.run same).trans r),
      fun same => f.injective _ _ (l.trans (same.trans r.symm))⟩
  | neg _ ih =>
    exact ⟨fun n yes => n ((ih e d h).mpr yes),fun n yes => n ((ih e d h).mp yes)⟩
  | both _ _ a b =>
    exact ⟨fun z => ⟨(a e d h).mp z.1,(b e d h).mp z.2⟩,
      fun z => ⟨(a e d h).mpr z.1,(b e d h).mpr z.2⟩⟩
  | all p ih =>
    have extended (x : X) : sat m (bind x e) p ↔ sat m (bind (f.run x) d) p := by
      refine ih _ _ ?_
      intro k
      cases k with
      | zero => rfl
      | succ k => exact h k
    constructor
    · intro a y
      obtain ⟨x,ex⟩ := f.onto y
      cases ex
      exact (extended x).mp (a x)
    · exact fun a x => (extended x).mpr (a (f.run x))

def Defines (p : Formula L) (target : X → Prop) :=
  ∀ x, sat m (fun _ => x) p ↔ target x

theorem obstruction (f : Auto m) (target : X → Prop) (x : X)
    (yes : target x) (no : ¬target (f.run x)) : ¬ ∃ p, Defines m p target := by
  intro h
  obtain ⟨p,d⟩ := h
  exact no ((d _).mp ((invariant m f p (fun _ => x) (fun _ => f.run x)
    (fun _ => rfl)).mp ((d x).mpr yes)))

def plain : Language := ⟨Empty,fun _ => 0,Empty⟩
def two : Model plain Bool := ⟨Empty.elim,fun _ _ => False⟩
def swap : Auto two where
  run := Bool.not
  injective x y h := by cases x <;> cases y <;> first | rfl | cases h
  onto x := ⟨!x,by cases x <;> rfl⟩
  fixes c := nomatch c
  respects _ _ _ _ := Iff.rfl

def named : Language := ⟨Empty,fun _ => 0,Unit⟩
def distinguished : Model named Bool := ⟨fun _ => false,fun _ _ => False⟩
def pointsTo : Formula named := .eq (.index 0) (.name ())

theorem separates :
    (¬ ∃ p, Defines two p (fun x => x = false)) ∧
    Defines distinguished pointsTo (fun x => x = false) :=
  ⟨obstruction two swap _ false rfl (fun e => nomatch e),fun _ => Iff.rfl⟩

theorem moving :
    sat distinguished (fun _ => false) pointsTo ∧
    ¬sat distinguished (fun _ => true) pointsTo ∧
    ¬ ∃ f : Auto distinguished, f.run false = true :=
  ⟨rfl,(fun e => nomatch e),fun ⟨f,h⟩ => Bool.false_ne_true ((f.fixes ()).symm.trans h)⟩

end NyeStack.Definability
