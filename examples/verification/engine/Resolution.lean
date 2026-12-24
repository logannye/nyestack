import WordTransport
import Observation

/-! Two formal receivers. The first keeps sectors and discards parity.
The second undercounts a stream. Neither has an empirical premise. -/
namespace NyeStack.Resolution
open WordTransport Observation
set_option genInjectivity false

inductive Scale where | count | pair
open Scale

inductive Input where | flip | phase

def fineStep : Input → Bool × Bool → Bool × Bool
  | .flip, (s,p) => (!s,p)
  | .phase, (s,p) => (s,!p)

def fine : Machine := ⟨Unit,fun _ => Bool × Bool, fun _ _ => Input, fun e x => fineStep e x⟩

def sectors : Machine := ⟨Unit,fun _ => Bool, fun _ _ => Unit, fun _ x => !x⟩

def translate : Input → Word sectors () ()
  | .flip => .more () .nil
  | .phase => .nil

def route : Route fine sectors where
  atSort _ := ()
  carry _ x := x.1
  emit e := translate e
  law := by
    intro i j e x
    change Input at e
    change Bool × Bool at x
    cases e <;> cases x <;> rfl

def bit : Bool → Nat
  | false => 0
  | true => 1

def value (x : Bool × Bool) : Reading count := ⟨2 * bit x.1 + bit x.2⟩

def bins (x : Bool) : Reading pair := ⟨bit x⟩

def convert (m : Reading pair) : Reading count := ⟨2 * m.value⟩

def low (z : Bool) := convert (bins z)

theorem typed (w : Word fine () ()) (x : Bool × Bool) :
    run (compile route w) x.1 = (run w x).1 :=
  commute route w x

theorem quantified (w : Word fine () ()) (x : Bool × Bool) :
    Lower (value (run w x)) (low (run (compile route w) x.1)) 1 := by
  apply read route w x value low (fun _ => True) trivial 1
  intro z _
  change Bool × Bool at z
  refine ⟨bit z.2,rfl,?_⟩
  cases z.2 <;> first | exact Nat.le_refl _ | exact Nat.zero_le _

theorem calibrated (w : Word fine () ()) (x : Bool × Bool) (h : (run w x).2 = false) :
    (value (run w x)).value = (low (run (compile route w) x.1)).value := by
  rw [typed]
  change 2 * bit (run w x).1 + bit (run w x).2 = _
  rw [h]
  rfl

theorem oneNecessary :
    ¬ ∃ d : Bool → Reading count, ∀ x, Lower (value x) (d x.1) 0 := by
  rintro ⟨d,h⟩
  have z := (sharp _ _).mp (h (false,false))
  have o := (sharp _ _).mp (h (false,true))
  have bad : (0:Nat) = 1 := z.trans o.symm
  cases bad

theorem noReverse :
    ¬ Lower (low false) (value (false,true)) 1 := by
  rintro ⟨n,e,_⟩
  have bad : 0 = 1 + n := e
  rw [Nat.add_comm] at bad
  cases bad

theorem changed :
    ¬ ∃ d, Works (exactTask (fun _ : Bool × Bool => True) Prod.fst Prod.snd) d :=
  separate (false,false) (false,true) trivial trivial rfl Bool.false_ne_true

theorem noSection : ¬ ∃ recover : Bool → Bool × Bool,
    ∀ x : Bool × Bool, recover (route.carry () x) = x := by
  rintro ⟨d,h⟩
  exact changed ⟨fun b => (d b).2, fun x _ => congrArg Prod.snd (h x)⟩

/-- The permission to use a zero bound is lost after a silent phase change. -/
theorem offDomain :
    let w : Word fine () () := .more Input.phase .nil
    (run w (false,false)).2 = true ∧
    (value (run w (false,false))).value ≠ (low (run (compile route w) false)).value :=
  ⟨rfl,fun h => nomatch h⟩

abbrev clock (increment : Nat) : Machine :=
  ⟨Unit,fun _ => Nat,fun _ _ => Unit,fun _ n => n + increment⟩

def cumulative : Approximation (clock 1) (clock 0) where
  atSort _ := ()
  emit _ := .nil
  related _ n x y := Lower (u:=count) ⟨x⟩ ⟨y⟩ n
  propagate _ n := n + 1
  law := by
    intro s t e n x y h
    obtain ⟨i,h,le⟩ := h
    change Nat at x y
    change x = y + i at h
    refine ⟨i + 1,?_,Nat.succ_le_succ le⟩
    exact (congrArg Nat.succ h).trans (Nat.add_assoc y i 1)

def ticks (n : Nat) : Word (clock 1) () () :=
  Nat.rec .nil (fun _ t => .more () t) n

theorem countSteps (n b : Nat) : cost cumulative (ticks n) b = b + n := by
  induction n generalizing b with
  | zero => rfl
  | succ n ih =>
    change cost cumulative (ticks n) (b + 1) = b + (n + 1)
    exact (ih _).trans ((Nat.add_assoc _ _ _).trans (congrArg (b + ·) (Nat.add_comm 1 n)))

theorem horizon (n x : Nat) :
    Lower (u:=count) ⟨run (ticks n) x⟩ ⟨run (plan cumulative (ticks n)) x⟩ n :=
  estimate cumulative (ticks n) 0 x x ⟨0,rfl,Nat.le_refl _⟩
    (fun z => (⟨z⟩ : Reading count)) (fun z => ⟨z⟩) (fun _ _ _ h => h) n
    (Nat.le_of_eq ((countSteps n 0).trans (Nat.zero_add _)))

theorem secondTick :
    ¬ Lower (u:=count) ⟨run (ticks 2) (0 : Nat)⟩ ⟨run (plan cumulative (ticks 2)) (0 : Nat)⟩ 1 := by
  rintro ⟨i,e,le⟩
  have eq : 2 = 0 + i := e
  exact Nat.not_succ_le_self 1 (Nat.le_trans (Nat.le_of_eq (eq.trans (Nat.zero_add _))) le)

end NyeStack.Resolution
