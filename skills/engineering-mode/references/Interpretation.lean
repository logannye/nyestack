/-!
An environment denotes a model with an assignment. Statements travel
forward, environments travel backward. A proof translation is additional
data. Satisfaction alone cannot manufacture a term in another kernel.
-/
namespace NyeStack.Interpretation
set_option genInjectivity false

structure Theory where
  Ctx : Type
  Sentence : Ctx → Type
  Env : Ctx → Type
  Sub : Ctx → Ctx → Type
  inst : {i j : Ctx} → Sub i j → Sentence i → Sentence j
  pull : {i j : Ctx} → Sub i j → Env j → Env i
  sat : {i : Ctx} → Env i → Sentence i → Prop
  subst : ∀ {i j} (s : Sub i j) (x : Env j) (p : Sentence i),
    sat x (inst s p) ↔ sat (pull s x) p
  Proof : {i : Ctx} → Sentence i → Type
  sound : ∀ {i} {p : Sentence i}, Proof p → ∀ x, sat x p

variable {A B C : Theory}

def Valid (T : Theory) {i : T.Ctx} (p : T.Sentence i) := ∀ x, T.sat x p

def Entails (T : Theory) {i : T.Ctx} (h p : T.Sentence i) :=
  ∀ x, T.sat x h → T.sat x p

structure Map (A B : Theory) where
  ctx : A.Ctx → B.Ctx
  say : {i : A.Ctx} → A.Sentence i → B.Sentence (ctx i)
  read : {i : A.Ctx} → B.Env (ctx i) → A.Env i
  sub : {i j : A.Ctx} → A.Sub i j → B.Sub (ctx i) (ctx j)
  terms : ∀ {i j} (s : A.Sub i j) (p : A.Sentence i),
    say (A.inst s p) = B.inst (sub s) (say p)
  environments : ∀ {i j} (s : A.Sub i j) (x : B.Env (ctx j)),
    read (B.pull (sub s) x) = A.pull s (read x)
  satisfaction : ∀ {i} (x : B.Env (ctx i)) (p : A.Sentence i),
    B.sat x (say p) ↔ A.sat (read x) p

def identity (T : Theory) : Map T T where
  ctx := id
  say := id
  read := id
  sub := id
  terms _ _ := rfl
  environments _ _ := rfl
  satisfaction _ _ := Iff.rfl

def thenMap (f : Map A B) (g : Map B C) : Map A C where
  ctx i := g.ctx (f.ctx i)
  say p := g.say (f.say p)
  read x := f.read (g.read x)
  sub s := g.sub (f.sub s)
  terms s p := (congrArg g.say (f.terms s p)).trans (g.terms _ _)
  environments s x :=
    (congrArg f.read (g.environments (f.sub s) x)).trans (f.environments s (g.read x))
  satisfaction x p := (g.satisfaction x (f.say p)).trans (f.satisfaction (g.read x) p)

theorem commuting (f : Map A B) {i j : A.Ctx} (s : A.Sub i j)
    (x : B.Env (f.ctx j)) (p : A.Sentence i) :
    B.sat x (B.inst (f.sub s) (f.say p)) ↔ A.sat (A.pull s (f.read x)) p := by
  rw [← f.terms]
  exact (f.satisfaction _ _).trans (A.subst _ _ _)

theorem consequence (f : Map A B) {i : A.Ctx} (h p : A.Sentence i)
    (ok : Entails A h p) : Entails B (f.say h) (f.say p) :=
  fun x hyp => (f.satisfaction x p).mpr (ok _ ((f.satisfaction x h).mp hyp))

def Covers (f : Map A B) :=
  ∀ (i : A.Ctx) (x : A.Env i), ∃ y : B.Env (f.ctx i), f.read y = x

theorem coverage (f : Map A B) (g : Map B C) (l : Covers f) (r : Covers g) :
    Covers (thenMap f g) := by
  intro i x
  obtain ⟨y,h⟩ := l i x
  obtain ⟨z,k⟩ := r (f.ctx i) y
  exact ⟨z,(congrArg f.read k).trans h⟩

theorem reflect (f : Map A B) (all : Covers f) {i : A.Ctx} (p : A.Sentence i) :
    Valid B (f.say p) ↔ Valid A p := by
  constructor
  · intro h x
    obtain ⟨y,e⟩ := all i x
    rw [← e]
    exact (f.satisfaction y p).mp (h y)
  · exact fun h y => (f.satisfaction y p).mpr (h _)

structure Bridge (A B : Theory) extends Map A B where
  translate : ∀ {i} {p : A.Sentence i}, A.Proof p → B.Proof (say p)

def compose (f : Bridge A B) (g : Bridge B C) : Bridge A C where
  toMap := thenMap f.toMap g.toMap
  translate t := g.translate (f.translate t)

theorem transfer (f : Bridge A B) (g : Bridge B C) {i : A.Ctx} (p : A.Sentence i)
    (t : A.Proof p) (z : C.Env (g.ctx (f.ctx i))) :
    C.sat z (g.say (f.say p)) ∧ A.sat (f.read (g.read z)) p :=
  let ok := C.sound ((compose f g).translate t) z
  ⟨ok,((thenMap f.toMap g.toMap).satisfaction z p).mp ok⟩

/- Boolean predicates with arbitrary finite free-variable contexts. -/
abbrev Assignment (n : Nat) := Fin n → Bool
abbrev Formula (n : Nat) := Bool → Assignment n → Bool

def language (X : Type) (observe : X → Bool) : Theory where
  Ctx := Nat
  Sentence := Formula
  Env n := X × Assignment n
  Sub i j := Fin i → Fin j
  inst s p a ρ := p a (fun k => ρ (s k))
  pull s x := (x.1,fun k => x.2 (s k))
  sat x p := p (observe x.1) x.2 = true
  subst _ _ _ := Iff.rfl
  Proof p := {_token : Nat // ∀ x ρ, p (observe x) ρ = true}
  sound t x := t.property x.1 x.2

def restrict {X Y : Type} (b : X → Bool) (view : Y → X) :
    Bridge (language X b) (language Y (fun y => b (view y))) where
  ctx := id
  say := id
  read y := (view y.1,y.2)
  sub := id
  terms _ _ := rfl
  environments _ _ := rfl
  satisfaction _ _ := Iff.rfl
  translate t := ⟨t.val,fun y ρ => t.property (view y) ρ⟩

def expose : Formula 0 := fun b _ => b
def alwaysOn := restrict (X := Bool) (Y := Unit) id (fun _ => true)

theorem restricted :
    Valid (language Unit (fun _ => true)) (alwaysOn.say (i := (0:Nat)) expose) ∧
    ¬Valid (language Bool id) (i := (0:Nat)) expose := by
  refine ⟨fun _ => rfl,fun h => ?_⟩
  exact Bool.false_ne_true (h (false,Fin.elim0))

theorem missingModel : ¬Covers alwaysOn.toMap :=
  fun h => restricted.2 ((reflect _ h expose).mp restricted.1)

def swap : Fin 2 → Fin 2 := fun i => if i.val = 0 then ⟨1,by decide⟩ else ⟨0,by decide⟩
def probe : Formula 2 := fun _ ρ => ρ ⟨0,by decide⟩
def leftOnly : Assignment 2 := fun i => decide (i.val = 0)

theorem renamed :
    (language Unit (fun _ => true)).sat (i := (2:Nat)) ((),leftOnly) (alwaysOn.say (i := (2:Nat)) probe) ∧
    ¬(language Unit (fun _ => true)).sat (i := (2:Nat)) ((),leftOnly)
      (alwaysOn.say (i := (2:Nat)) ((language Bool id).inst (i := (2:Nat)) (j := (2:Nat)) swap probe)) :=
  ⟨rfl,fun h => Bool.false_ne_true h⟩

end NyeStack.Interpretation
