import Observation

/-! Sufficiency relative to allowed states and a whole family of observable questions. -/
namespace NyeStack.Sufficiency
set_option genInjectivity false
open NyeStack.Observation
variable {X M N I U : Type}

def Refines (D : X → Prop) (p : X → M) (q : X → N) :=
  ∀ x y, D x → D y → p x = p y → q x = q y

def Enough (D : X → Prop) (p : X → M) (ask : I → X → U) :=
  ∀ i, Refines D p (ask i)

def Minimal (D : X → Prop) (p : X → M) (ask : I → X → U) :=
  Enough D p ask ∧ ∀ x y, D x → D y → (∀ i, ask i x = ask i y) → p x = p y

variable (D : X → Prop) (p : X → M) (q : X → N) (ask : I → X → U)

theorem coarsest (m : Minimal D p ask) :
    Enough D q ask ↔ Refines D q p :=
  ⟨fun h x y a b e => m.2 x y a b (fun i => h i x y a b e),
   fun h i x y a b e => m.1 i x y a b (h x y a b e)⟩

theorem unique (m : Minimal D p ask) (n : Minimal D q ask) (x y : X) (a : D x) (b : D y) :
    p x = p y ↔ q x = q y :=
  ⟨(coarsest D q p ask n).mp m.1 x y a b,(coarsest D p q ask m).mp n.1 x y a b⟩

/-- Give a representative only for reachable readings. An arbitrary output
    on other inputs never licenses the use of that input. -/
structure Representatives where
  pick : M → Option X
  image : ∀ x, D x → ∃ y, pick (p x) = some y ∧ D y ∧ p y = p x

def recover (r : Representatives D p) (want : X → U) (fallback : U)
    (ok : Refines D p want) : Decoder (exactTask D p want) where
  run m := match r.pick m with
    | some x => want x
    | none => fallback
  valid x h := by
    obtain ⟨y,e,a,b⟩ := r.image x h
    change (match r.pick (p x) with | some z => want z | none => fallback) = want x
    rw [e]
    exact ok y x a h b

theorem necessary (want : X → U) (r : Decoder (exactTask D p want)) :
    Refines D p want :=
  fun x y a b e => (r.valid x a).symm.trans ((congrArg r.run e).trans (r.valid y b))

theorem factor (r : Representatives D p) (fallback : U) :
    Enough D p ask ↔ Nonempty (∀ i, Decoder (exactTask D p (ask i))) :=
  ⟨fun h => ⟨fun i => recover D p r (ask i) fallback (h i)⟩,
   fun ⟨f⟩ i => necessary D p _ (f i)⟩

theorem inverse (m : Minimal D p ask) (n : Minimal D q ask)
    (r : Representatives D p) (s : Representatives D q) (a : M) (b : N) :
    ∃ f : M → N, ∃ g : N → M, ∀ x, D x →
      f (p x) = q x ∧ g (q x) = p x ∧ g (f (p x)) = p x ∧ f (g (q x)) = q x := by
  let f := recover D p r q b ((coarsest D q p ask n).mp m.1)
  let g := recover D q s p a ((coarsest D p q ask m).mp n.1)
  refine ⟨f.run,g.run,?_⟩
  intro x hx
  have l : f.run (p x) = q x := f.valid x hx
  have h : g.run (q x) = p x := g.valid x hx
  exact ⟨l,h,(congrArg g.run l).trans h,(congrArg f.run h).trans l⟩

abbrev State := Nat × Bool × Bool
def visible (x : State) := x.2
def question : Bool → State → Bool
  | false, x => x.2.1
  | true, x => x.2.2

theorem twoBits : Minimal (fun _ => True) visible question := by
  constructor
  · intro i x y _ _ e
    cases i with
    | false => exact congrArg Prod.fst e
    | true => exact congrArg Prod.snd e
  · intro x y _ _ eq
    exact Prod.ext (eq false) (eq true)

def replay : Representatives (fun _ => True) visible where
  pick m := some (0,m)
  image x _ := ⟨(0,x.2),rfl,True.intro,rfl⟩

def decoder (i : Bool) := recover (fun _ => True) visible replay (question i) false (twoBits.1 i)

theorem future :
    Works (exactTask (fun _ => True) (question false) (question false)) id ∧
    ¬ ∃ r, Works (exactTask (fun _ => True) (question false) (question true)) r :=
  ⟨fun _ _ => rfl,separate (0,false,false) (0,false,true)
    True.intro True.intro rfl Bool.false_ne_true⟩

end NyeStack.Sufficiency
