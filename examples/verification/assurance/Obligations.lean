import Capability
import Square

/-! Four separate operations on evidence. Propose a statement, decide its exact
    instance, discharge a shared assumption, or pull back a contradiction. -/
namespace NyeStack
universe u v w i

structure Question (X : Type u) where
  domain : X → Prop
  premise : X → Prop
  conclusion : X → Prop

namespace Question
variable {X : Type u} (q : Question X)

abbrev Applies (x : X) := q.domain x ∧ q.premise x
abbrev Claim := ∀ x, q.Applies x → q.conclusion x

structure Exception where
  input : X
  legal : q.Applies input
  fails : ¬ q.conclusion input

/-- Prevent empty support from being counted as a discovered law. -/
inductive Decision where
  | confirmed (active : {x // q.Applies x}) (proof : q.Claim)
  | refuted (witness : q.Exception)

theorem excludes (ex : q.Exception) : ¬ q.Claim :=
  fun proof => ex.fails (proof _ ex.legal)

def refutation : Spec where
  Input := X
  pre _ := True
  Out _ := Unit
  post x _ := q.Applies x ∧ ¬ q.Claim

def challenge (domain : DecidablePred q.domain) (premise : DecidablePred q.premise)
    (conclusion : DecidablePred q.conclusion) : q.refutation.Checker where
  Witness _ _ := Unit
  test x _ _ := by
    letI := domain x
    letI := premise x
    letI := conclusion x
    exact decide (q.domain x ∧ q.premise x ∧ ¬ q.conclusion x)
  sound x _ _ _ ok := by
    letI := domain x
    letI := premise x
    letI := conclusion x
    obtain ⟨d,p,bad⟩ := of_decide_eq_true ok
    exact ⟨⟨d,p⟩,q.excludes ⟨x,⟨d,p⟩,bad⟩⟩

theorem noSupport (h : ∀ x, ¬ q.Applies x) : q.Decision → False
  | .confirmed x _ => h x.val x.property
  | .refuted w => h w.input w.legal

def square : Question Nat :=
  ⟨fun _ => True,fun n => n % 2 = 1 ∧ n % 3 ≠ 0,fun n => n*n % 24 = 1⟩
def shortcut : Question Nat := {square with premise := fun n => n % 10 = 7}
def squareDecision : square.Decision :=
  .confirmed ⟨5,trivial,by change 5 % 2 = 1 ∧ 5 % 3 ≠ 0; decide⟩ fun x h => (Square.square_one_iff x).mpr h.2

def counter : shortcut.Exception :=
  ⟨27,⟨trivial,Square.shortcut_fails.1⟩,Square.shortcut_fails.2⟩
theorem rejected : ¬ shortcut.Claim := shortcut.excludes counter
theorem changedDomain : ¬ ({shortcut with domain := fun n => n < 20}).Applies counter.input :=
  fun x => (by decide : ¬ counter.input < 20) x.1
end Question

/-- The shared index includes the subject, units, conventions and revision
    needed by the recipient. Each source can use its own indexing scheme. -/
structure Contribution {I : Type u} (P : I → Type v) where
  index : I
  proof : P index

namespace Contribution
variable {I : Type u} {P : I → Type v} {Q : I → Type w} {R : I → Type i}

/-- The receiver fixes both the index and the operation. A partial application
    still requires evidence at that index. -/
def join (goal : I) (assemble : P goal → Q goal → R goal)
    (left : Contribution P) (h : left.index = goal)
    (right : Contribution Q) (k : right.index = goal) : R goal :=
  assemble (h ▸ left.proof) (k ▸ right.proof)

def tryJoin [DecidableEq I] (goal : I) (assemble : P goal → Q goal → R goal)
    (left : Contribution P) (right : Contribution Q) : Option (R goal) :=
  if h : left.index = goal then
    if k : right.index = goal then some (join goal assemble left h right k) else none
  else none

theorem joint_iff [DecidableEq I] (goal : I) (assemble : P goal → Q goal → R goal)
    (left : Contribution P) (right : Contribution Q) :
    (tryJoin goal assemble left right).isSome = true ↔
      left.index = goal ∧ right.index = goal := by
  unfold tryJoin
  split <;> simp_all

structure Sample where
  specimen : Nat
  unit : Nat
  revision : Nat
  deriving DecidableEq

def measurement (i : Sample) := {n : Nat // n ≤ i.specimen}
def paired (i : Sample) := measurement i × measurement i
def combine (i : Sample) (a b : measurement i) : paired i := (a,b)
def sample : Sample := ⟨5,0,1⟩
def reading (i : Sample) : Contribution measurement := ⟨i,⟨0,Nat.zero_le _⟩⟩
def pair (i : Sample) := tryJoin (R := paired) sample (combine sample) (reading sample) (reading i)
theorem mismatched : (pair sample).isSome = true ∧ (pair ⟨5,1,1⟩).isSome = false ∧
    (pair ⟨6,0,1⟩).isSome = false ∧ (pair ⟨5,0,2⟩).isSome = false := by decide
end Contribution

namespace Relative
/-- Consistency is the absence of an object-level contradiction derivation.
    The metatheory is Lean. No assumption of model existence is used. -/
structure Calculus where
  Sentence : Type u
  Derivation : Sentence → Type v
  bottom : Sentence

def Consistent (C : Calculus) := C.Derivation C.bottom → False

structure Translation (T : Calculus.{u,v}) (B : Calculus.{w,i}) where
  image : T.Sentence → B.Sentence
  translate : ∀ p, T.Derivation p → B.Derivation (image p)
  reflectsBottom : B.Derivation (image T.bottom) → B.Derivation B.bottom

variable {T B : Calculus}

def pull (f : Translation T B) : T.Derivation T.bottom → B.Derivation B.bottom :=
  fun d => f.reflectsBottom (f.translate T.bottom d)

theorem transfer (f : Translation T B) (base : Consistent B) : Consistent T :=
  fun d => base (pull f d)

def safe : Calculus := ⟨Bool,fun b => if b then Unit else Empty,false⟩
def absurd : Calculus := ⟨Bool,fun _ => Unit,false⟩
theorem safeConsistent : Consistent safe := fun d => Empty.elim d
theorem noTransfer : Translation absurd safe → False :=
  fun f => transfer f safeConsistent ()
theorem mapAlone :
    Nonempty ((p : absurd.Sentence) → absurd.Derivation p → safe.Derivation true) :=
  ⟨fun _ _ => ()⟩
end Relative
end NyeStack
