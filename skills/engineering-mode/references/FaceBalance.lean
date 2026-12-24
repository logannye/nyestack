import Transit
/-!
Fixed one-dimensional mesh and integrated nonnegative ticks. Each
oriented face carries a pair of amounts, one in each direction. A cell
lists its initial content, final content, source and sink. A shared face
is one value and appears on opposite sides of the adjacent equations.
-/
namespace NyeStack.FaceBalance
set_option genInjectivity false

structure Cell where
  initial : Nat
  final : Nat
  source : Nat
  sink : Nat

structure Face where
  forward : Nat
  backward : Nat

def input (x : Cell) := x.initial + x.source
def output (x : Cell) := x.final + x.sink
def balance (l r : Face) (i o : Nat) :=
  o + (l.backward + r.forward) = i + (l.forward + r.backward)

def Local (x : Cell) (l r : Face) := balance l r (input x) (output x)

def total (f : Cell → Nat) : List Cell → Nat
  | [] => 0
  | x :: xs => f x + total f xs

inductive Mesh : Face → List Cell → Face → Prop where
  | empty (f : Face) : Mesh f [] f
  | insert {l f r x xs} : Local x l f → Mesh f xs r → Mesh l (x::xs) r

theorem cross (a b c d : Nat) : a+b+(c+d) = a+c+(b+d) := by
  rw [Nat.add_assoc,← Nat.add_assoc b,Nat.add_comm b c,Nat.add_assoc c,Nat.add_assoc]

theorem join (a b c d e f : Nat) : a+(b+c)+(d+(e+f)) = (a+d)+(b+f)+(c+e) := by
  rw [cross a (b+c),Nat.add_comm e f,cross b c, Nat.add_assoc (a+d)]

theorem cancelFace {l m r : Face} {i o j p : Nat} (x : balance l m i o) (y : balance m r j p) :
    balance l r (i+j) (o+p) := by
  unfold balance at *
  have h : o+(l.backward+m.forward)+(p+(m.backward+r.forward)) =
      i+(l.forward+m.backward)+(j+(m.forward+r.backward)) :=
    (congrArg (· + (p+(m.backward+r.forward))) x).trans
    (congrArg (i+(l.forward+m.backward) + ·) y)
  rw [join,join i,Nat.add_comm m.backward m.forward] at h
  exact Transit.cancel _ _ _ h

theorem assemble {l r : Face} {xs : List Cell} (m : Mesh l xs r) :
    balance l r (total input xs) (total output xs) := by
  induction m with
  | empty f => exact congrArg (0 + ·) (Nat.add_comm _ _)
  | insert h _ ih => exact cancelFace h ih

def one : Face := ⟨1,0⟩
def two : Face := ⟨2,0⟩
def a : Cell := ⟨3,2,0,0⟩
def b : Cell := ⟨1,2,0,0⟩

theorem cells : Mesh one [a,b] one :=
  .insert (f:=two) rfl (.insert (f:=one) rfl (.empty _))

theorem balanced : balance one one (total input [a,b]) (total output [a,b]) :=
  assemble cells

theorem opposite :
    balance one one 4 4 ∧ ¬Local ⟨3,3,0,0⟩ one two ∧ ¬Local ⟨1,1,0,0⟩ two one :=
  ⟨rfl,fun h => (show 5 ≠ 4 by decide) h,fun h => (show 2 ≠ 3 by decide) h⟩

theorem mismatched :
    Local a one two ∧ Local ⟨2,2,0,0⟩ one one ∧ Local b two one ∧
    balance one one 6 6 ∧ two ≠ one :=
  ⟨rfl,rfl,rfl,rfl,fun h => (show 2 ≠ 1 by decide) (congrArg Face.forward h)⟩

end NyeStack.FaceBalance
