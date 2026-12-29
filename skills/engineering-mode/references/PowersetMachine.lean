/-! Subset construction for finite nondeterministic machines without silent moves.
    The deterministic state is a bit per source state. Duplicate enumerations
    are harmless for existential acceptance, unlike path counts. -/
namespace NyeStack.PowersetMachine
set_option genInjectivity false
variable {Q Letter : Type}

structure Machine (Q Letter : Type) where
  states : List Q
  covers : ∀ q, q ∈ states
  start : Q → Bool
  move : Q → Letter → Q → Bool
  accept : Q → Bool

def any (f : Q → Bool) : List Q → Bool
  | [] => false
  | x::xs => if f x then true else any f xs

private theorem split (f : Q → Bool) (l : List Q) :
    any f l = true ↔ ∃ x, x ∈ l ∧ f x = true := by
  induction l with
  | nil =>
    constructor
    · exact fun h => (Bool.false_ne_true h).elim
    · rintro ⟨_,k,_⟩
      cases k
  | cons x xs k =>
    rw [any]
    split
    · next h => exact ⟨fun _ => ⟨x,.head _,h⟩,fun _ => rfl⟩
    · next h =>
      constructor
      · intro a
        obtain ⟨y,b,e⟩ := k.mp a
        exact ⟨y,.tail _ b,e⟩
      · rintro ⟨y,b,e⟩
        cases b with
        | head => exact (h e).elim
        | tail _ b => exact k.mpr ⟨y,b,e⟩

variable (m : Machine Q Letter)

private theorem search (f : Q → Bool) :
    any f m.states = true ↔ ∃ q, f q = true :=
  (split f m.states).trans ⟨fun ⟨q,_,h⟩ => ⟨q,h⟩,fun ⟨q,h⟩ => ⟨q,m.covers q,h⟩⟩

private theorem both (a b : Bool) : (a && b) = true ↔ a = true ∧ b = true := by
  cases a with
  | false => exact ⟨fun h => (Bool.false_ne_true h).elim,fun h => h.1⟩
  | true => exact ⟨fun h => ⟨rfl,h⟩,fun h => h.2⟩

def acceptsFrom : Q → List Letter → Prop
  | q, [] => m.accept q = true
  | q, a::w => ∃ r, m.move q a r = true ∧ acceptsFrom r w

def language (w : List Letter) :=
  ∃ q, m.start q = true ∧ acceptsFrom m q w

def advance (s : Q → Bool) (a : Letter) (r : Q) :=
  any (fun q => s q && m.move q a r) m.states

def run : (Q → Bool) → List Letter → (Q → Bool)
  | s, [] => s
  | s, a::w => run (advance m s a) w

def final (s : Q → Bool) := any (fun q => s q && m.accept q) m.states
def check (w : List Letter) := final m (run m m.start w)

theorem append (s : Q → Bool) (u v : List Letter) :
    run m s (u ++ v) = run m (run m s u) v := by
  induction u generalizing s with
  | nil => rfl
  | cons a _ k => exact k (advance m s a)

theorem paths (s : Q → Bool) (w : List Letter) :
    final m (run m s w) = true ↔ ∃ q, s q = true ∧ acceptsFrom m q w := by
  induction w generalizing s with
  | nil =>
    apply (search m (fun q => s q && m.accept q)).trans
    exact ⟨fun ⟨x,h⟩ => ⟨x,(both _ _).mp h⟩,fun ⟨x,h⟩ => ⟨x,(both _ _).mpr h⟩⟩
  | cons a w k =>
    apply (k (advance m s a)).trans
    constructor
    · rintro ⟨r,h,e⟩
      obtain ⟨q,l⟩ := (search m (fun q => s q && m.move q a r)).mp h
      obtain ⟨atStart,edge⟩ := (both _ _).mp l
      exact ⟨q,atStart,r,edge,e⟩
    · rintro ⟨q,h,r,edge,e⟩
      exact ⟨r,(search m _).mpr ⟨q,(both _ _).mpr ⟨h,edge⟩⟩,e⟩

theorem equivalent (w : List Letter) : check m w = true ↔ language m w :=
  paths m m.start w

/-- Keeping only the first possible successor would drop the accepting branch. -/
def fork : Machine Bool Unit where
  states := [false,true]
  covers q := by cases q with
                  | false => exact .head _
                  | true => exact .tail _ (.head _)
  start q := !q
  move _ _ _ := true
  accept := id

theorem alternatives : check fork [()] = true ∧ fork.move false () false = true ∧
    ¬acceptsFrom fork false [] :=
  ⟨rfl,rfl,Bool.false_ne_true⟩

end NyeStack.PowersetMachine
