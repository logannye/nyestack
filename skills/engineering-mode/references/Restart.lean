/-!
Pruning a fixed list of deterministic, effect-free calls. A record says what
a call returned. Permission, completion and the current proof graph are
independent inputs. The result concerns obtainable items at this cut only.
-/
namespace NyeStack.Restart
set_option genInjectivity false

variable {Key Row : Type}

/-- The key includes the program, complete library and ordered arguments.
Rows include exact local references. A negative answer differs from silence. -/
structure Page (Key Row : Type) where
  lookup : Key → Option (List Row)
  granted : Key → Prop

def Covers (live : Row → Prop) (note : Option (List Row)) :=
  ∃ rows, note = some rows ∧ ∀ y, y ∈ rows → live y

def Sound (p : Page Key Row) (work : Key → List Row) :=
  ∀ k rows, p.granted k → p.lookup k = some rows → work k = rows

def Skip (p : Page Key Row) (live : Row → Prop) (k : Key) :=
  p.granted k ∧ Covers live (p.lookup k)

def Ready (live : Row → Prop) (work : Key → List Row) (order : List Key) (r : Row) :=
  live r ∨ ∃ k, k ∈ order ∧ r ∈ work k

def prune (skipAt : Key → Bool) : List Key → List Key
  | [] => []
  | x :: xs => if skipAt x then prune skipAt xs else x :: prune skipAt xs

theorem retained (skipAt : Key → Bool) (xs : List Key) (k : Key) :
    k ∈ prune skipAt xs ↔ k ∈ xs ∧ skipAt k = false := by
  induction xs with
  | nil => exact ⟨fun h => (nomatch h),fun h => nomatch h.1⟩
  | cons a xs ih =>
    rw [prune]
    cases e : skipAt a with
    | true =>
      constructor
      · intro h
        have t := ih.mp h
        exact ⟨.tail a t.1,t.2⟩
      · rintro ⟨m,h⟩
        cases m with
        | head => exact Bool.noConfusion (e.symm.trans h)
        | tail _ m => exact ih.mpr ⟨m,h⟩
    | false =>
      constructor
      · intro h
        have m : k ∈ a :: prune skipAt xs := h
        cases m with
        | head => exact ⟨.head _,e⟩
        | tail _ n => exact ⟨.tail _ (ih.mp n).1,(ih.mp n).2⟩
      · rintro ⟨m,h⟩
        change k ∈ a :: prune skipAt xs
        cases m with
        | head => exact .head _
        | tail _ n => exact .tail _ (ih.mpr ⟨n,h⟩)

theorem noNovelty {p : Page Key Row} {work : Key → List Row} {live : Row → Prop}
    (sound : Sound p work) {k : Key} (ok : Skip p live k) (r : Row) (h : r ∈ work k) :
    live r := by
  obtain ⟨grant,rows,atKey,all⟩ := ok
  rw [sound k rows grant atKey] at h
  exact all r h

theorem preserve {p : Page Key Row} {work : Key → List Row} {live : Row → Prop}
    (sound : Sound p work) (skipAt : Key → Bool) (law : ∀ k, skipAt k = true → Skip p live k)
    (order : List Key) (r : Row) :
    Ready live work order r ↔ Ready live work (prune skipAt order) r := by
  constructor
  · rintro (h | ⟨k,m,h⟩)
    · exact .inl h
    · cases e : skipAt k with
      | true => exact .inl (noNovelty sound (law k e) r h)
      | false => exact .inr ⟨k,(retained _ _ _).mpr ⟨m,e⟩,h⟩
  · rintro (h | ⟨k,m,h⟩)
    · exact .inl h
    · exact .inr ⟨k,(retained _ _ _).mp m |>.1,h⟩

theorem reopen {p : Page Key Row} {work : Key → List Row} {live : Row → Prop}
    (sound : Sound p work) {k : Key} {r : Row} (returned : r ∈ work k) (gone : ¬live r) :
    ¬Skip p live k := fun h => gone (noNovelty sound h r returned)

theorem unknown (f : Row → Prop) : ¬Covers f none := by
  rintro ⟨_,h,_⟩
  cases h

theorem miss (f : Row → Prop) : Covers f (some []) :=
  ⟨[],rfl,fun _ h => nomatch h⟩

theorem revoke (p : Page Key Row) (live : Row → Prop) (k : Key) (h : ¬p.granted k) :
    ¬Skip p live k := fun ok => h ok.1

/-- The claim alone misses the term and the order and multiplicity of ports. -/
abbrev Product := Nat × Nat × List Nat
def original : Product := (7,5,[3,3,4])
def sameClaim (x : Product) := x.1 = original.1

theorem wrongOccurrence :
    ∃ r, sameClaim r ∧ r.2.1 = original.2.1 ∧ ¬Covers (fun t => t = original) (some [r]) := by
  refine ⟨(7,5,[3,4,3]),rfl,rfl,?_⟩
  rintro ⟨rows,q,h⟩
  cases q
  have bad := h _ (.head _)
  have different : false = true :=
    congrArg (fun z : Product => match z.2.2 with
      | [] => false
      | [_] => false
      | _::a::_ => Nat.beq a 3) bad
  cases different

def page : Page Bool Nat := ⟨fun _ => some [7],fun _ => True⟩
def generate (_ : Bool) := [7]
theorem deterministic : Sound page generate :=
  fun _ _ _ found => Option.some.inj found

theorem repeatable (xs : List Bool) (r : Nat) :
    Ready (fun t => t = 7) generate xs r ↔ Ready (fun t => t = 7) generate (prune id xs) r := by
  refine preserve (p := page) deterministic id ?_ xs r
  intro _ _
  refine ⟨trivial,[7],rfl,?_⟩
  intro t m
  cases m with
  | head => rfl
  | tail _ k => cases k

theorem withdrawn : ¬Skip page (fun _ => False) true :=
  reopen (r := 7) deterministic (.head _) (fun h => h)

theorem lost :
    Ready (fun _ => False) generate [true] 7 ∧ ¬Ready (fun _ => False) generate (prune id [true]) 7 := by
  refine ⟨.inr ⟨true,.head _,.head _⟩,?_⟩
  rintro (h | ⟨_,m,_⟩)
  · exact h
  · cases m

end NyeStack.Restart
