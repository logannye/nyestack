import Sufficiency

/-! Predictive partitions for coherent, fixed-denominator binary cylinder weights.
No stationary distribution, hidden-state identification or data fit is assumed. -/
namespace NyeStack.Forecast
set_option genInjectivity false
open Sufficiency

abbrev Word := List Bool
structure Source (H : Type) where
  scale : Nat
  positive : 0 < scale
  mass : Word → H → Nat
  whole : ∀ h, mass [] h = scale
  split : ∀ w h, mass (w ++ [false]) h + mass (w ++ [true]) h = mass w h

variable {H S U : Type} (p : Source H) (D : H → Prop) (state : H → S)

def Same (x y : H) := ∀ w, p.mass w x = p.mass w y

theorem classes :
    Minimal D state p.mass ↔
    ∀ x y, D x → D y → (state x = state y ↔ Same p x y) := by
  constructor
  · intro m x y a b
    exact ⟨fun e w => m.1 w x y a b e,m.2 x y a b⟩
  · intro h
    exact ⟨fun w x y a b e => (h x y a b).mp e w,
      fun x y a b e => (h x y a b).mpr e⟩

theorem enough (q : H → U) (m : ∀ x y, D x → D y → (state x = state y ↔ Same p x y)) :
    Enough D q p.mass ↔ Refines D q state :=
  coarsest D state q p.mass ((classes p D state).mpr m)

theorem bound (w : Word) (b : Bool) (h : H) :
    p.mass (w ++ [b]) h ≤ p.mass w h := by
  have t := p.split w h
  cases b
  · exact Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq t)
  · exact Nat.le_trans (Nat.le_add_left _ _) (Nat.le_of_eq t)

abbrev Stream := Nat → Bool
def hits : Word → Stream → Nat
  | [],_ => 1
  | b::bs,f => if b == f 0 then hits bs (fun i => f (i+1)) else 0

theorem fork (w : Word) (f : Stream) :
    hits (w ++ [false]) f + hits (w ++ [true]) f = hits w f := by
  induction w generalizing f with
  | nil =>
    change (if false == f 0 then 1 else 0) + (if true == f 0 then 1 else 0) = 1
    cases f 0 <;> rfl
  | cons b bs ih =>
    change hits (b::(bs ++ [false])) f + hits (b::(bs ++ [true])) f = hits (b::bs) f
    rw [hits,hits,hits]
    split
    · exact ih _
    · rfl

def delay (h : Bool) : Stream
  | 0 => false
  | 1 => h
  | _+2 => false

def source : Source Bool where
  scale := 1
  positive := Nat.le_refl _
  mass w h := hits w (delay h)
  whole _ := rfl
  split w h := fork w (delay h)

theorem exactClass (x y : Bool) :
    x = y ↔ Same source x y := by
  constructor
  · intro h w
    cases h
    rfl
  · intro h
    have two := h [false,true]
    cases x <;> cases y <;> first | rfl | cases two

theorem classify (q : Bool → U) :
    Enough (fun _ => True) q source.mass ↔ Refines (fun _ => True) q id :=
  enough source (fun _ => True) id q (fun x y _ _ => exactClass x y)

theorem adjacent :
    (∀ b, source.mass [b] false = source.mass [b] true) ∧ ¬Same source false true :=
  ⟨fun b => by cases b <;> rfl,fun h => Bool.noConfusion ((exactClass _ _).mpr h)⟩

theorem insufficient : ¬Enough (fun _ => True) (fun _ => ()) source.mass :=
  fun h => Bool.noConfusion (((classify _).mp h) false true trivial trivial rfl)

end NyeStack.Forecast
