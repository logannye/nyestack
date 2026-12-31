namespace NyeStack.Discovery
set_option genInjectivity false
universe u v w z

/-- A decoder between two acceptance predicates, directed from supplier to recipient. -/
structure Route {A : Type u} {B : Type v} (P : A → Prop) (Q : B → Prop) where
  decode : A → B
  sound : ∀ x, P x → Q (decode x)

section Routes
variable {A : Type u} {B : Type v} {C : Type w} {D : Type z}
variable {P : A → Prop} {Q : B → Prop} {R : C → Prop} {S : D → Prop}

def Route.apply (r : Route P Q) (x : {a // P a}) : {b // Q b} :=
  ⟨r.decode x.val, r.sound x.val x.property⟩

def Route.id (P : A → Prop) : Route P P :=
  ⟨fun x => x, fun _ h => h⟩

def Route.comp (r : Route P Q) (s : Route Q R) : Route P R :=
  ⟨fun x => s.decode (r.decode x), fun x h => s.sound _ (r.sound x h)⟩

theorem Route.comp_apply (r : Route P Q) (s : Route Q R) (x : {a // P a}) :
    (r.comp s).apply x = s.apply (r.apply x) := rfl

theorem Route.id_comp (r : Route P Q) : (Route.id P).comp r = r := rfl

theorem Route.comp_id (r : Route P Q) : r.comp (Route.id Q) = r := rfl

theorem Route.assoc (r : Route P Q) (s : Route Q R) (t : Route R S) :
    (r.comp s).comp t = r.comp (s.comp t) := rfl

/-- Keep the branch tag even when both alternatives yield the same kind of result. -/
def Alternative (P : A → Prop) (Q : B → Prop) : Sum A B → Prop :=
  Sum.elim P Q

def Route.either (r : Route P R) (s : Route Q R) : Route (Alternative P Q) R where
  decode := Sum.elim r.decode s.decode
  sound x := by
    cases x with
    | inl a => exact r.sound a
    | inr b => exact s.sound b

theorem alternative_iff : (∃ x, Alternative P Q x) ↔ (∃ a, P a) ∨ (∃ b, Q b) := by
  constructor
  · rintro ⟨x, h⟩
    cases x with
    | inl a => exact .inl ⟨a, h⟩
    | inr b => exact .inr ⟨b, h⟩
  · rintro (⟨a, h⟩ | ⟨b, h⟩)
    · exact ⟨.inl a, h⟩
    · exact ⟨.inr b, h⟩

end Routes

section Applications
variable {W : Type u}

/-- Both arguments share one witness. The second type can depend on the first value. -/
structure Coupled (A : W → Type v) (B : (i : W) → A i → Type w) where
  witness : W
  first : A witness
  second : B witness first

variable {A : W → Type v} {B : (i : W) → A i → Type w} {C : Type z}

def Joint (P : (i : W) → A i → Prop) (Q : (i : W) → (a : A i) → B i a → Prop)
    (x : Coupled A B) : Prop :=
  P x.witness x.first ∧ Q x.witness x.first x.second

variable {P : (i : W) → A i → Prop} {Q : (i : W) → (a : A i) → B i a → Prop} {R : C → Prop}

theorem joint_iff : (∃ x, Joint P Q x) ↔ ∃ i a, P i a ∧ ∃ b, Q i a b :=
  ⟨fun ⟨x, ha, hb⟩ => ⟨x.witness, x.first, ha, x.second, hb⟩,
   fun ⟨i, a, ha, b, hb⟩ => ⟨⟨i, a, b⟩, ha, hb⟩⟩

def Route.combine (f : (i : W) → (a : A i) → B i a → C)
    (ok : ∀ i a b, P i a → Q i a b → R (f i a b)) : Route (Joint P Q) R :=
  ⟨fun x => f x.witness x.first x.second, fun _ h => ok _ _ _ h.1 h.2⟩

def Route.supply (i : W) (a : A i) (ha : P i a) : Route (Q i a) (Joint P Q) :=
  ⟨fun b => ⟨i, a, b⟩, fun _ hb => ⟨ha, hb⟩⟩

def Route.resume (r : Route (Joint P Q) R) (i : W) (a : A i) (ha : P i a) :
    Route (Q i a) R :=
  (Route.supply i a ha).comp r

theorem Route.resume_apply (r : Route (Joint P Q) R) (i : W) (a : A i) (ha : P i a)
    (b : B i a) (hb : Q i a b) :
    (r.resume i a ha).apply ⟨b, hb⟩ = r.apply ⟨⟨i, a, b⟩, ha, hb⟩ := rfl

theorem mismatch {x y : W} (different : x ≠ y) :
    (∃ i, i = x) ∧ (∃ i, i = y) ∧ ¬ ∃ i, i = x ∧ i = y :=
  ⟨⟨x, rfl⟩, ⟨y, rfl⟩, fun ⟨_, hx, hy⟩ => different (hx.symm.trans hy)⟩

end Applications

section Observations
variable {X : Type u} {Y : Type v} {A : Type w}

abbrev Reach (obs : X → Y → Prop) := {y : Y // ∃ x, obs x y}

/-- A closed decision must work for every state admitting its reading.
    The least closed majorant is supplied only on attainable readings. -/
theorem feasible_iff (obs : X → Y → Prop) (le : A → A → Prop)
    (closed : Reach obs → A → Prop) (lower upper : X → A) (least : Reach obs → A)
    (trans : ∀ {a b c}, le a b → le b c → le a c)
    (hc : ∀ y, closed y (least y))
    (hm : ∀ (y : Reach obs) x, obs x y.val → le (lower x) (least y))
    (hl : ∀ y a, closed y a → (∀ x, obs x y.val → le (lower x) a) → le (least y) a) :
    (∃ act : Reach obs → A, (∀ y, closed y (act y)) ∧
      ∀ (y : Reach obs) x, obs x y.val → le (lower x) (act y) ∧ le (act y) (upper x)) ↔
    ∀ (y : Reach obs) x, obs x y.val → le (least y) (upper x) := by
  constructor
  · rintro ⟨act, valid, bounds⟩ y x h
    exact trans (hl y (act y) (valid y) (fun t ht => (bounds y t ht).1)) (bounds y x h).2
  · exact fun fits => ⟨least, hc, fun y x h => ⟨hm y x h, fits y x h⟩⟩

end Observations
end NyeStack.Discovery
