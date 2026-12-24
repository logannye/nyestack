import LinearMass
/-!
Each census uses its own denominator. The observation scale k is
a common positive multiple of every census size. Keep signed changes
as a pair of natural totals on that scale. Each child contributes
once even if the same parent occurs more than once.
-/
namespace NyeStack.Lineage
set_option genInjectivity false
open LinearMass

structure Census (k : Nat) where
  size : Nat
  mult : Nat
  scale : size * mult = k
  positive : 0 < k
  trait : Nat → Nat

variable {k : Nat}
structure Links (x y : Census k) where
  parent : Nat → Nat
  present : ∀ j, j < y.size → parent j < x.size

def mean (x : Census k) := x.mult * total counts x.size x.trait

theorem nonempty (x : Census k) : 0 < x.size := by
  have h := x.positive
  rw [← x.scale] at h
  cases e : x.size with
  | zero => rw [e,Nat.zero_mul] at h; exact h
  | succ => exact Nat.zero_lt_succ _

theorem normalized (x : Census k) :
    x.size * mean x = k * total counts x.size x.trait := by
  unfold mean
  rw [← Weighted.regroup,x.scale]

variable {x y z : Census k}
def parentMean (a : Links x y) :=
  y.mult * total counts y.size (fun j => x.trait (a.parent j))

structure Difference where
  gain : Nat
  loss : Nat

def between (a : Links x y) : Difference := ⟨parentMean a,mean x⟩
def withinFamily (a : Links x y) : Difference := ⟨mean y,parentMean a⟩
def add (a b : Difference) : Difference := ⟨a.gain + b.gain,a.loss + b.loss⟩
def delta (a : Links x y) := add (between a) (withinFamily a)
def Moves (u v : Census k) (d : Difference) := mean u + d.gain = mean v + d.loss

theorem combine (a b : Difference) (ha : Moves x y a) (hb : Moves y z b) :
    Moves x z (add a b) := by
  change mean x + (a.gain + b.gain) = mean z + (a.loss + b.loss)
  rw [← Nat.add_assoc,ha,Nat.add_assoc,Nat.add_comm a.loss,← Nat.add_assoc,hb,
    Nat.add_assoc,Nat.add_comm b.loss]

theorem price (a : Links x y) : Moves x y (delta a) := by
  change mean x + (parentMean a + mean y) = mean y + (mean x + parentMean a)
  rw [← Nat.add_assoc,Nat.add_comm (_ + _)]

inductive Series : Census k → Census k → Difference → Type
  | beginAt (first : Census k) : Series first first ⟨0,0⟩
  | next {a b c : Census k} {d : Difference} :
      Series a b d → (l : Links b c) → Series a c (add d (delta l))

theorem telescope (d : Difference) (s : Series x y d) : Moves x y d := by
  induction s with
  | beginAt => rfl
  | next _ l ih => exact combine _ _ ih (price l)

def original : Census 2 := ⟨2,1,rfl,by decide,fun i => if i = 0 then 6 else 4⟩
def children : Census 2 := ⟨2,1,rfl,by decide,fun i => if i = 0 then 2 else 0⟩
def last : Census 2 := ⟨1,2,rfl,by decide,fun _ => 3⟩
def fromSecond : Links original children := ⟨fun _ => 1,fun _ _ => (by decide : 1 < original.size)⟩
def fromFirst : Links children last := ⟨fun _ => 0,fun _ _ => (by decide : 0 < children.size)⟩

theorem twoSteps :
    Moves original last (add (delta fromSecond) (delta fromFirst)) ∧
    mean original = 10 ∧ parentMean fromSecond = 8 ∧ mean children = 2 ∧ mean last = 6 :=
  ⟨telescope _ (.next (.next (.beginAt _) fromSecond) fromFirst),rfl,rfl,rfl,rfl⟩

theorem extinct :
    (∀ j, fromSecond.parent j ≠ 0) ∧
    (between fromSecond).gain + 2 = (between fromSecond).loss ∧
    (withinFamily fromSecond).gain + 6 = (withinFamily fromSecond).loss ∧
    mean original ≠ 2 * original.trait 1 :=
  ⟨fun _ => (by decide : (1:Nat) ≠ 0),rfl,rfl,by decide⟩

end NyeStack.Lineage
