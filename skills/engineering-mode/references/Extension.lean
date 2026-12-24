import Interpretation
import Synthesis

/-!
Every original model can be expanded. An extension of syntax can still
express a genuinely new predicate. Old consequences and definability
are different questions, each relative to the specified language.
-/
namespace NyeStack.Extension
set_option genInjectivity false
open NyeStack.Interpretation NyeStack.Synthesis NyeStack.Semantics

variable {A B C : Theory}

structure Expansion (A B : Theory) extends Bridge A B where
  lift : {i : A.Ctx} → A.Env i → B.Env (ctx i)
  retract : ∀ {i : A.Ctx} (x : A.Env i), read (lift x) = x

def extend (f : Expansion A B) (g : Expansion B C) : Expansion A C where
  toBridge := compose f.toBridge g.toBridge
  lift x := g.lift (f.lift x)
  retract x := (congrArg f.read (g.retract (f.lift x))).trans (f.retract x)

theorem covered (f : Expansion A B) : Covers f.toMap :=
  fun _ x => ⟨f.lift x,f.retract x⟩

theorem conservative (f : Expansion A B) {i : A.Ctx} (h p : A.Sentence i) :
    Entails B (f.say h) (f.say p) ↔ Entails A h p := by
  refine ⟨?_,consequence f.toMap h p⟩
  intro t x a
  have l := f.satisfaction (f.lift x) h
  have r := f.satisfaction (f.lift x) p
  rw [f.retract] at l r
  exact r.mp (t _ (l.mpr a))

def Expresses (f : Map A B) {i : A.Ctx} (q : B.Sentence (f.ctx i)) :=
  ∃ p : A.Sentence i, ∀ x : B.Env (f.ctx i), B.sat x (f.say p) ↔ B.sat x q

def equations (E : Type) (run : E → Nat → Nat) : Theory where
  Ctx := Unit
  Sentence _ := E × E
  Env _ := Nat
  Sub _ _ := Unit
  inst _ := id
  pull _ := id
  sat x p := run p.1 x = run p.2 x
  subst _ _ _ := Iff.rfl
  Proof p := {_id : Nat // ∀ x, run p.1 x = run p.2 x}
  sound t := t.property

def linear := equations Line value
def programs := equations Term (fun t x => eval x t)

def arithmetic : Expansion linear programs where
  ctx := id
  say p := (term p.1,term p.2)
  read := id
  sub := id
  terms _ _ := rfl
  environments _ _ := rfl
  satisfaction _ _ := Iff.rfl
  translate t := t
  lift := id
  retract _ := rfl

def double : Term × Term := (.bin .add .input .input,.lit 4)
def square : Term × Term := (.bin .mul .input .input,.input)

theorem abbreviation : Expresses arithmetic.toMap (i := ()) double := by
  refine ⟨((2,0),(0,4)),?_⟩
  change ∀ x : Nat, 2*x + 0 = 0*x + 4 ↔ x + x = 4
  intro x
  have twice : x*2 = x+x := congrArg (· + x) (Nat.zero_add _)
  rw [Nat.mul_comm 2,twice,Nat.zero_mul]
  exact Iff.rfl

theorem gain : ¬Expresses arithmetic.toMap (i := ()) square := by
  intro h
  obtain ⟨p,same⟩ := h
  change Line × Line at p
  change ∀ x : Nat, value p.1 x = value p.2 x ↔ x*x = x at same
  have eq := points p.1 p.2 ((same 0).mpr rfl) ((same 1).mpr rfl)
  have impossible : 4 = 2 := (same 2).mp (congrArg (fun l => value l 2) eq)
  exact (show (4 : Nat) ≠ 2 by decide) impossible

theorem extensionLimit : ¬ ∃ s : Expansion (language Bool id) (language Unit (fun _ => true)),
    s.toMap = alwaysOn.toMap := by
  intro h
  obtain ⟨s,e⟩ := h
  exact missingModel (e ▸ covered s)

end NyeStack.Extension
