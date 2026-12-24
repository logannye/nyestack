import Transit
import LinearMass
/-!
A row carries the joint stationary mass on one ordered pair.
Labels act on *both* entries. Balance of a two-label projection can
therefore conceal a nonzero microscopic current.
-/
namespace NyeStack.FlowImage
set_option genInjectivity false
open Weighted
variable {X Y : Type}

def across (e : Bool × Bool) := score (e.1 && !e.2)
def back (e : Bool × Bool) := score (!e.1 && e.2)
def both (e : Bool × Bool) := score (e.1 && e.2)

def relabel (f : X → Y) (e : X × X) := (f e.1,f e.2)
def observed (p : Law (X × X)) (f : X → Y) := mix p (deterministic (relabel f))

theorem reader (p : Law (X × X)) (f : X → Y) (g : Y × Y → Nat) :
    expectation (observed p f) g = expectation p (fun e => g (f e.1,f e.2)) :=
  image p (relabel f) g

def Stationary (p : Law (X × X)) := ∀ f : X → Bool,
  integral (fun e => score (f e.1)) p.rows = integral (fun e => score (f e.2)) p.rows

theorem sum (f g h : X → Nat) (law : ∀ x, f x = g x + h x) (xs : Rows X) :
    integral f xs = integral g xs + integral h xs := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨x,w⟩ := a
    change w * f x + integral f xs = (w*g x + integral g xs) + (w*h x + integral h xs)
    rw [law,ih,Nat.mul_add]
    exact LinearMass.cross LinearMass.counts _ _ _ _

theorem binary (p : Law (X × X)) (h : Stationary p) (f : X → Bool) :
    expectation (observed p f) across = expectation (observed p f) back := by
  rw [reader,reader]
  have a (x y : Bool) : score x = across (x,y) + both (x,y) := by
    cases x <;> cases y <;> rfl
  have b (x y : Bool) : score y = back (x,y) + both (x,y) := by
    cases x <;> cases y <;> rfl
  have eq := h f
  have front := sum (fun e : X × X => score (f e.1))
    (fun e => across (f e.1,f e.2)) (fun e => both (f e.1,f e.2)) (fun _ => a _ _) p.rows
  have rear := sum (fun e : X × X => score (f e.2))
    (fun e => back (f e.1,f e.2)) (fun e => both (f e.1,f e.2)) (fun _ => b _ _) p.rows
  rw [front,rear] at eq
  exact congrArg (fun t => (t,mass p.rows)) (Transit.cancel _ _ _ eq)

inductive Node | first | second | third
open Node
def triangle : Law (Node × Node) :=
  ⟨[((first,second),3),((first,third),1),((second,third),3),
    ((second,first),1),((third,first),3),((third,second),1)],by decide⟩

theorem stable : Stationary triangle := by
  have all (a b c : Bool) :
      3*score a+(1*score a+(3*score b+(1*score b+(3*score c+(1*score c+0))))) =
      3*score b+(1*score c+(3*score c+(1*score a+(3*score a+(1*score b+0))))) := by
    cases a <;> cases b <;> cases c <;> rfl
  exact fun f => all (f first) (f second) (f third)

def visible : Node → Bool
  | first => false
  | second => true
  | third => true
def isFirst : Node → Bool
  | first => true
  | second => false
  | third => false
def isSecond : Node → Bool
  | first => false
  | second => true
  | third => false
def arrow (e : Node × Node) := score (isFirst e.1 && isSecond e.2)

theorem hidden :
    expectation (observed triangle visible) across = (4,12) ∧
    expectation (observed triangle visible) back = (4,12) ∧
    expectation triangle arrow = (3,12) ∧
    expectation triangle (fun e => arrow (e.2,e.1)) = (1,12) ∧
    expectation triangle arrow ≠ expectation triangle (fun e => arrow (e.2,e.1)) :=
  ⟨(reader triangle visible across).trans rfl,
    (binary triangle stable visible).symm.trans ((reader triangle visible across).trans rfl),
    rfl,rfl,fun h => (by decide : (3:Nat) ≠ 1) (congrArg Prod.fst h)⟩

end NyeStack.FlowImage
