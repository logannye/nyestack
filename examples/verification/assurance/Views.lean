import Pilot

/-! The same factorization has opposite uses here. A public trace must
    factor through authorized inputs. A decoder that must distinguish two
    such inputs needs more information. -/
namespace NyeStack.Views
open Pilot
universe u v w z

structure Channel (X : Type u) (M : Type v) (Y : Type w) where
  permit : X → M
  report : M → Y

def Channel.view {X : Type u} {M : Type v} {Y : Type w} (c : Channel X M Y) :=
  fun x => c.report (c.permit x)

theorem noninterference {Recipient : Type z} {X : Type u} {M : Recipient → Type v}
    {Y : Recipient → Type w} (c : ∀ i, Channel X (M i) (Y i)) (i : Recipient)
    {x y : X} (same : (c i).permit x = (c i).permit y) :
    (c i).view x = (c i).view y := congrArg (c i).report same

/-- Ensure that the next state cannot reveal the previous private input on
    a later call. Equality of lists includes timing *only* if encoded in E. -/
structure Machine (S X E : Type) where
  next : S → X → S
  send : S → X → List E

namespace Machine
variable {S X E A B : Type} (m : Machine S X E)

def run : S → List X → List (List E)
  | _,[] => []
  | s,x::xs => m.send s x :: run (m.next s x) xs

theorem allCalls (saved : S → A) (allowed : X → B)
    (step : ∀ s t x y, saved s = saved t → allowed x = allowed y →
      m.send s x = m.send t y ∧ saved (m.next s x) = saved (m.next t y))
    {s t : S} {xs ys : List X} (start : saved s = saved t)
    (inputs : xs.map allowed = ys.map allowed) :
    m.run s xs = m.run t ys ∧ (m.run s xs).map List.length = (m.run t ys).map List.length := by
  suffices m.run s xs = m.run t ys from ⟨this,congrArg _ this⟩
  induction xs generalizing s t ys with
  | nil => cases ys <;> simp_all [run]
  | cons x xs ih =>
    cases ys with
    | nil => cases inputs
    | cons y ys =>
      obtain ⟨head,rest⟩ := List.cons.inj inputs
      obtain ⟨out,keep⟩ := step s t x y start head
      rw [run,run,out,ih keep rest]
end Machine

namespace Release
abbrev Data := Nat × Bool
abbrev Trace := Nat × List Nat
abbrev Allowed (reviewer : Bool) := if reviewer then Data else Nat

def publicView : Channel Data Nat Trace := ⟨Prod.fst,fun n => (n,[n])⟩
def privateView : Channel Data Data Trace :=
  ⟨id,fun x => (x.1,if x.2 then [x.1,1] else [x.1])⟩

def routes : ∀ i : Bool, Channel Data (Allowed i) Trace
  | true => privateView
  | false => publicView

theorem protectedView (n : Nat) (p q : Bool) :
    (routes false).view (n,p) = (routes false).view (n,q) :=
  noninterference (M := Allowed) (Y := fun _ => Trace) routes false rfl

theorem controls :
    (routes false).view (1,true) ≠ (routes false).view (2,true) ∧
    (routes true).view (1,true) ≠ (routes true).view (1,false) := by decide

def exposed : Problem Data Nat Trace := ⟨fun _ => True,Prod.fst,privateView.view⟩

theorem lengthLeak :
    (exposed.want (1,true)).1 = (exposed.want (1,false)).1 ∧
    (exposed.want (1,true)).2.length ≠ (exposed.want (1,false)).2.length ∧
    ¬ ∃ f, exposed.Works f :=
  ⟨rfl,by decide,exposed.denies (x := (1,true)) (y := (1,false))
    ⟨trivial,trivial,rfl,by decide⟩⟩
end Release

namespace Geometry
abbrev Point := Int × Int
abbrev Triangle := Point × Point × Point
abbrev Features := Nat × Nat × Nat × Option Bool

def bin (a b : Point) : Nat := ((a.1-b.1)^2+(a.2-b.2)^2).toNat / 4
def orientation (t : Triangle) : Bool :=
  decide ((t.2.1.1-t.1.1)*(t.2.2.2-t.1.2) > (t.2.1.2-t.1.2)*(t.2.2.1-t.1.1))

def decoder (skip : Bool) : Problem Triangle Features Bool where
  allowed _ := True
  see t := (bin t.1 t.2.1,bin t.2.1 t.2.2,bin t.2.2 t.1,
    if skip then some (orientation t) else none)
  want := orientation

instance (skip : Bool) : DecidablePred (decoder skip).allowed := fun _ => isTrue trivial

def up : Triangle := ((0,0),(2,0),(0,3))
def down : Triangle := ((0,0),(2,0),(0,-3))

theorem impossible : ¬ ∃ f, (decoder false).Works f :=
  (decoder false).denies (x := up) (y := down) ⟨trivial,trivial,by decide,by decide⟩

theorem invalidated :
    ((decoder false).checker.submit ⟨(),trivial⟩ () (up,down)).isSome = true ∧
    ((decoder true).checker.submit ⟨(),trivial⟩ () (up,down)).isSome = false := by decide

def withSignal : (decoder true).repaired.Method :=
  (decoder true).recover (fun x => x.2.2.2.getD false) (fun _ _ => rfl)
end Geometry
end NyeStack.Views
