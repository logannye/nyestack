import Weighted
/-!
A finite binary path tree carries two nonnegative masses at each terminal.
Observing n bits stops early at a terminal. Each observed block has one
density, the ratio of its target and source masses. Null blocks get zero.
An event can inspect only the observed prefix. Equal positive totals make
the identity a change of probability law without any extra scale factor.
-/
namespace NyeStack.PrefixDensity
set_option genInjectivity false

inductive Tree where
  | leaf (source target : Nat)
  | node (left right : Tree)
open Tree

def source : Tree → Nat
  | leaf p _ => p
  | node l r => source l + source r

def target : Tree → Nat
  | leaf _ q => q
  | node l r => target l + target r

def supported : Tree → Prop
  | leaf p q => p=0 → q=0
  | node l r => supported l ∧ supported r

theorem absolute (t : Tree) (h : supported t) (z : source t = 0) : target t = 0 := by
  induction t with
  | leaf p q => exact h z
  | node l r hl hr =>
    have a : source l = 0 := Nat.eq_zero_of_le_zero (Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq z))
    have b : source r = 0 := Nat.eq_zero_of_le_zero (Nat.le_trans (Nat.le_add_left _ _) (Nat.le_of_eq z))
    rw [target,hl h.1 a,hr h.2 b]

abbrev Ratio := Nat × Nat
def density (t : Tree) : Ratio :=
  if source t = 0 then (0,1) else (target t,source t)

def Exact (v : Ratio) (q : Nat) := 0 < v.2 ∧ v.1 = q * v.2
def applyTo (d : Ratio) (p : Nat) : Ratio := (d.1*p,d.2)
def add (a b : Ratio) : Ratio := (a.1*b.2+b.1*a.2,a.2*b.2)
def zero : Ratio := (0,1)

theorem combine {a b : Ratio} {p q : Nat} (x : Exact a p) (y : Exact b q) :
    Exact (add a b) (p+q) := by
  refine ⟨Nat.mul_pos x.1 y.1,?_⟩
  change a.1*b.2 + b.1*a.2 = (p+q) * (a.2*b.2)
  rw [x.2,y.2,Weighted.regroup,Weighted.regroup q,Nat.mul_comm b.2 a.2,
    Nat.mul_comm (p+q),Nat.mul_add,Nat.mul_comm _ p,Nat.mul_comm _ q]

theorem block (t : Tree) (h : supported t) : Exact (applyTo (density t) (source t)) (target t) := by
  unfold density
  split
  · rename_i z
    rw [absolute _ h z,z]
    exact ⟨Nat.zero_lt_succ _,rfl⟩
  · rename_i u
    exact ⟨Nat.pos_of_ne_zero u,rfl⟩

abbrev Event := List Bool → Bool

def observe {X : Type} (sum : X → X → X) (read : Tree → X) :
    Nat → Tree → X → Event → X
  | 0,t,z,f => if f [] then read t else z
  | _+1,leaf p q,z,f => if f [] then read (leaf p q) else z
  | n+1,node l r,z,f =>
    sum (observe sum read n l z (fun w => f (false::w)))
        (observe sum read n r z (fun w => f (true::w)))

def projected (n : Nat) (t : Tree) (f : Event) :=
  observe add (fun b => applyTo (density b) (source b)) n t zero f

def mass (n : Nat) (t : Tree) (f : Event) :=
  observe Nat.add target n t 0 f

theorem transport (n : Nat) (t : Tree) (h : supported t) (f : Event) :
    Exact (projected n t f) (mass n t f) := by
  induction n generalizing t f with
  | zero =>
    cases e : f [] <;> rw [projected,mass,observe,observe,e]
    · exact ⟨Nat.zero_lt_succ _,rfl⟩
    · exact block t h
  | succ n ih =>
    cases t with
    | leaf p q =>
      cases e : f [] <;> rw [projected,mass,observe,observe,e]
      · exact ⟨Nat.zero_lt_succ _,rfl⟩
      · exact block _ h
    | node l r =>
      exact combine (ih l h.1 (fun w => f (false::w))) (ih r h.2 (fun w => f (true::w)))

theorem whole (n : Nat) (t : Tree) : mass n t (fun _ => true) = target t := by
  induction n generalizing t with
  | zero => rfl
  | succ n ih =>
    cases t with
    | leaf p q => rfl
    | node l r =>
      change mass n l (fun _ => true) + mass n r (fun _ => true) = target l + target r
      rw [ih l,ih r]

theorem unit (n : Nat) (t : Tree) (h : supported t) (same : target t = source t)
    (pos : 0 < source t) :
    0 < source t ∧ Exact (projected n t (fun _ => true)) (source t) :=
  ⟨pos,((whole n t).trans same) ▸ transport n t h (fun _ => true)⟩

def trial := node (node (leaf 0 0) (leaf 2 1)) (node (leaf 1 3) (leaf 1 0))
def leftmost : Event
  | [] => false
  | b :: _ => !b

theorem examplePrefix : density trial = (4,4) ∧ mass 1 trial leftmost = 1 ∧
    Exact (projected 1 trial leftmost) 1 :=
  ⟨rfl,rfl,transport 1 trial ⟨⟨fun _ => rfl,(fun h => nomatch h)⟩,
    ⟨(fun h => nomatch h),(fun _ => rfl)⟩⟩ leftmost⟩

theorem singular (d : Ratio) : ¬Exact (applyTo d 0) 1 := by
  rintro ⟨pos,h⟩
  change d.1*0 = 1*d.2 at h
  rw [Nat.mul_comm 1,Nat.mul_one] at h
  exact Nat.not_lt_of_le (Nat.le_of_eq h.symm) pos

end NyeStack.PrefixDensity
