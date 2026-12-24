/-!
A project can compute a point lookup from a cut inside a batch of rows.
Versions are per key. A deletion has a positive revision and no payload.
The caller enforces identity of the payload for repeated versions.
-/
namespace NyeStack.Retained
set_option genInjectivity false

structure Event where
  key : Nat
  revision : Nat
  value : Option Nat

abbrev Cell := Nat × Option Nat
abbrev Index := Nat → Cell

def empty : Index := fun _ => (0,none)

/-- The condition of the storage operation. An equal revision never wins. -/
def select (k : Nat) (old : Cell) (e : Event) : Cell :=
  if e.key = k ∧ old.1 < e.revision then (e.revision,e.value) else old

theorem held {k : Nat} {c : Cell} {e : Event} (h : ¬ (e.key = k ∧ c.1 < e.revision)) :
    select k c e = c := by
  unfold select
  split
  · contradiction
  · rfl

theorem moved {k : Nat} {c : Cell} {e : Event} (h : e.key = k ∧ c.1 < e.revision) :
    select k c e = (e.revision,e.value) := by
  unfold select
  split
  · rfl
  · contradiction

def next (index : Index) (e : Event) : Index := fun k => select k (index k) e

def lookupAt (k : Nat) (es : List Event) := es.foldl (select k) (empty k)

theorem point (k : Nat) (s : Index) (es : List Event) :
    (es.foldl next s) k = es.foldl (select k) (s k) := by
  induction es generalizing s with
  | nil => rfl
  | cons e es ih => exact ih (next s e)

theorem append {X Y : Type} (f : X → Y → X) (s : X) (a b : List Y) :
    (a ++ b).foldl f s = b.foldl f (a.foldl f s) := by
  induction a generalizing s with
  | nil => rfl
  | cons e _ ih => exact ih (f s e)

/-- A query never needs to reconstruct unrelated keys, even for a key first seen later. -/
theorem resume (k : Nat) (xs ys : List Event) :
    ((xs ++ ys).foldl next empty) k = ys.foldl (select k) (lookupAt k xs) :=
  (point k _ _).trans (append _ _ _ _)

theorem independent (s : Index) (e : Event) (k : Nat) (other : e.key ≠ k) :
    next s e k = s k :=
  held (fun h => other h.1)

theorem refuses (c : Cell) (e : Event) (k : Nat) (earlier : e.revision ≤ c.1) :
    select k c e = c :=
  held (fun h => Nat.not_lt_of_ge earlier h.2)

theorem repeated (k : Nat) (c : Cell) (e : Event) :
    select k (select k c e) e = select k c e := by
  by_cases move : e.key = k ∧ c.1 < e.revision
  · rw [show select k c e = (e.revision,e.value) from moved move]
    exact refuses _ _ _ (Nat.le_refl _)
  · have keep : select k c e = c := held move
    exact congrArg (fun x => select k x e) keep

theorem oneLimit (k limit : Nat) (c : Cell) (e : Event) :
    (select k c e).1 ≤ limit ↔
      c.1 ≤ limit ∧ (e.key = k → e.revision ≤ limit) := by
  by_cases h : e.key = k ∧ c.1 < e.revision
  · rw [show select k c e = (e.revision,e.value) from moved h]
    exact ⟨fun x => ⟨Nat.le_trans (Nat.le_of_lt h.2) x,fun _ => x⟩,fun x => x.2 h.1⟩
  · rw [show select k c e = c from held h]
    exact ⟨fun x => ⟨x,fun k' => Nat.le_trans (Nat.le_of_not_lt (fun lt => h ⟨k',lt⟩)) x⟩,
      fun x => x.1⟩

/-- Independent characterization of the greatest revision on each key. -/
theorem limit (k cap : Nat) (c : Cell) (es : List Event) :
    (es.foldl (select k) c).1 ≤ cap ↔
      c.1 ≤ cap ∧ ∀ e ∈ es, e.key = k → e.revision ≤ cap := by
  induction es generalizing c with
  | nil => exact ⟨fun h => ⟨h,fun _ m => nomatch m⟩,fun h => h.1⟩
  | cons e es ih =>
    constructor
    · intro h
      obtain ⟨b,rest⟩ := (ih _).mp h
      obtain ⟨a,f⟩ := (oneLimit _ _ _ _).mp b
      refine ⟨a,?_⟩
      intro y m
      cases m with
      | head => exact f
      | tail _ r => exact rest y r
    · rintro ⟨a,b⟩
      exact (ih _).mpr ⟨(oneLimit _ _ _ _).mpr ⟨a,b e (.head _)⟩,fun y r => b y (.tail _ r)⟩

abbrev Catalog := Nat → Nat → Option Nat

def Identified (cat : Catalog) (es : List Event) :=
  ∀ e ∈ es, cat e.key e.revision = e.value

theorem identified (cat : Catalog) (k : Nat) (es : List Event)
    (consistent : Identified cat es) (c : Cell) (prior : cat k c.1 = c.2) :
    cat k (es.foldl (select k) c).1 = (es.foldl (select k) c).2 := by
  induction es generalizing c with
  | nil => exact prior
  | cons e es ih =>
    refine ih (fun x m => consistent x (.tail _ m)) (select k c e) ?_
    by_cases h : e.key = k ∧ c.1 < e.revision
    · rw [show select k c e = (e.revision,e.value) from moved h]
      exact h.1 ▸ consistent e (.head _)
    · rw [show select k c e = c from held h]
      exact prior

theorem reordered (cat : Catalog) (k : Nat) (xs ys : List Event)
    (zero : cat k 0 = none) (a : Identified cat xs) (b : Identified cat ys)
    (same : ∀ e, e ∈ xs ↔ e ∈ ys) :
    lookupAt k xs = lookupAt k ys := by
  have eq : (lookupAt k xs).1 = (lookupAt k ys).1 := by
    apply Nat.le_antisymm
    · exact (limit _ _ _ _).mpr ⟨Nat.zero_le _,fun e m =>
        ((limit k (lookupAt k ys).1 (empty k) ys).mp (Nat.le_refl _)).2 e ((same e).mp m)⟩
    · exact (limit _ _ _ _).mpr ⟨Nat.zero_le _,fun e m =>
        ((limit k (lookupAt k xs).1 (empty k) xs).mp (Nat.le_refl _)).2 e ((same e).mpr m)⟩
  have val := ((identified cat k xs a (empty k) zero).symm.trans
    (congrArg (cat k) eq)).trans (identified cat k ys b (empty k) zero)
  exact Prod.ext eq val

/-- The visible projection forgets a deletion, making a delayed write ambiguous. -/
def remove : Event := ⟨1,2,none⟩
def old : Event := ⟨1,1,some 7⟩

theorem lost : (lookupAt 1 [remove]).2 = (lookupAt 1 []).2 ∧
    (lookupAt 1 [remove,old]).2 ≠ (lookupAt 1 [old]).2 :=
  ⟨rfl,fun h => nomatch h⟩

theorem conflict :
    lookupAt 1 [old,⟨1,1,none⟩] ≠ lookupAt 1 [⟨1,1,none⟩,old] :=
  fun h => nomatch congrArg Prod.snd h

end NyeStack.Retained
