/-! Extensional obligations of a checked registry. File decoding, disjointness
checks and the authorization of input bytes are separate implementation steps. -/
namespace NyeStack.Partition
set_option genInjectivity false
variable {K A : Type}

abbrev Map (K A : Type) := K → Option A
def emptyMap : Map K A := fun _ => none
def merge (p q : Map K A) : Map K A := fun k =>
  match p k with
  | some a => some a
  | none => q k

def Apart (p q : Map K A) := ∀ k a b, p k = some a → q k = some b → False
def Keeps (p q : Map K A) := ∀ k a, p k = some a → q k = some a
def Accept (r : K → A → Prop) (p : Map K A) := ∀ k a, p k = some a → r k a

theorem both (p q : Map K A) (d : Apart p q) :
    Keeps p (merge p q) ∧ Keeps q (merge p q) := by
  constructor
  · intro k a h
    unfold merge
    rw [h]
  · intro k a h
    unfold merge
    cases e : p k with
    | none => exact h
    | some b => exact False.elim (d k b a e h)

theorem checkParts (p q : Map K A) (r : K → A → Prop) (d : Apart p q) :
    Accept r (merge p q) ↔ Accept r p ∧ Accept r q := by
  obtain ⟨l,t⟩ := both p q d
  constructor
  · intro h
    exact ⟨fun k a e => h k a (l k a e),fun k a e => h k a (t k a e)⟩
  · intro h k a e
    unfold merge at e
    cases eq : p k with
    | none => rw [eq] at e; exact h.2 k a e
    | some b =>
      rw [eq] at e
      have same : some b = some a := e
      exact h.1 k a (eq.trans same)

def collect : List (Map K A) → Map K A
  | [] => emptyMap
  | h :: t => merge h (collect t)

def Separated : List (Map K A) → Prop
  | [] => True
  | h :: t => Apart h (collect t) ∧ Separated t

def PerPart (r : K → A → Prop) : List (Map K A) → Prop
  | [] => True
  | h :: t => Accept r h ∧ PerPart r t

theorem complete (xs : List (Map K A)) (r : K → A → Prop) (d : Separated xs) :
    Accept r (collect xs) ↔ PerPart r xs := by
  induction xs with
  | nil => exact ⟨fun _ => trivial,fun _ _ _ e => nomatch e⟩
  | cons p xs ih =>
    have step := checkParts p (collect xs) r d.1
    exact ⟨fun h => ⟨(step.mp h).1,(ih d.2).mp (step.mp h).2⟩,
      fun h => step.mpr ⟨h.1,(ih d.2).mpr h.2⟩⟩

theorem preserves {p q : Map K A} {r : K → A → Prop} (k : Keeps p q)
    (a : Accept r q) : Accept r p :=
  fun i v h => a i v (k i v h)

theorem release (old : Map K A) (xs : List (Map K A)) (r : K → A → Prop)
    (d : Separated xs) (keep : Keeps old (collect xs)) (checks : PerPart r xs) :
    Accept r old := preserves keep ((complete xs r d).mpr checks)

theorem shadow :
    ∃ p q : Map Unit Bool, ∃ r : Unit → Bool → Prop,
      Accept r (merge p q) ∧ ¬Accept r q ∧ ¬Apart p q :=
  ⟨fun _ => some true,fun _ => some false,fun _ a => a = true,
    fun _ _ e => (Option.some.inj e).symm,
    (fun h => nomatch h () false rfl),fun h => h () true false rfl rfl⟩

end NyeStack.Partition
