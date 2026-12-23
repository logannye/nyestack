import Controls

/-! Keep a proof use distinct from its conclusion. The catalog view includes
    authorization. Changes to a leaf reopen the path that read it. -/
namespace NyeStack.Kernel
universe u v
variable {K : Kernel.{u,v}} {g : K.Ctx}

def Recipe.keys : Recipe K → List Key
  | .use k => [k]
  | .call _ _ f x => f.keys ++ x.keys

theorem Recipe.mem_keys (p : Recipe K) (k : Key) : k ∈ p.keys ↔ p.reads k := by
  induction p with
  | use a => simp [keys,reads,eq_comm]
  | call _ _ f x i j => simp [keys,reads,i,j]

/-- Retain the checked term and all reads at the original question. -/
structure Use (q : K.Request g) where
  code : Recipe K
  term : K.Tm
  proof : Recipe.Derives q.view code q.target term

namespace Use
variable {q b : K.Request g}

def accept (q : K.Request g) (p : Recipe K) : Option (Use q) :=
  match h : p.replay q.view q.target with
  | some t => some ⟨p,t,Recipe.sound h⟩
  | none => none

theorem success (q : K.Request g) (p : Recipe K) :
    (accept q p).isSome = true ↔ ∃ t, Recipe.Derives q.view p q.target t := by
  unfold accept
  split
  · exact ⟨fun _ => ⟨_,Recipe.sound ‹_›⟩,fun _ => rfl⟩
  · rename_i fail
    exact ⟨fun h => (by cases h),fun ⟨_,h⟩ => by rw [Recipe.complete h] at fail; cases fail⟩

def signature (d : Option (K.Declaration g)) := d.map fun x => (x.target,x.term)

theorem signature_exact (x y : Option (K.Declaration g)) :
    signature x = signature y ↔ x = y := by
  cases x <;> cases y <;> simp [signature]
  rename_i a b
  cases a; cases b; simp

def current [DecidableEq K.Tm] (u : Use q) (b : K.Request g) : Bool :=
  decide (q.target = b.target) && u.code.keys.all fun k =>
    decide (signature (q.view k) = signature (b.view k))

theorem current_iff [DecidableEq K.Tm] (u : Use q) (b : K.Request g) :
    u.current b = true ↔
      q.target = b.target ∧ ∀ k, u.code.reads k → q.view k = b.view k := by
  simp only [current,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true,Recipe.mem_keys,
    signature_exact]

/-- A current use reconstructs the original *term*, even if other derivations
    of the same conclusion would choose different witnesses. -/
def reuse [DecidableEq K.Tm] (u : Use q) (h : u.current b = true) : Use b :=
  let ok := (current_iff u b).mp h
  ⟨u.code,u.term,Recipe.sound (by
    rw [← ok.1,← u.code.stable q.view b.view _ ok.2]
    exact Recipe.complete u.proof)⟩

theorem reopened [DecidableEq K.Tm] (u : Use q) {k : Key}
    (read : u.code.reads k) (changed : q.view k ≠ b.view k) : u.current b = false := by
  cases e : u.current b with
  | false => rfl
  | true => exact (changed (((current_iff u b).mp e).2 k read)).elim

/-- Independence here is disjoint catalog support. Toolchain and transitive
    dependencies must be checked separately. -/
def Apart (x y : Use q) := ∀ k, x.code.reads k → ¬ y.code.reads k

theorem surviving [DecidableEq K.Tm] {x y : Use q} (a : Apart x y)
    (goal : q.target = b.target)
    (confined : ∀ k, ¬ x.code.reads k → q.view k = b.view k) :
    y.current b = true := by
  apply (current_iff _ _).mpr
  exact ⟨goal,fun k read => confined k fun h => a k h read⟩

/-- Searching alternatives can find a use or expose the exact unfulfilled request.
    The second constructor has no proof of nonexistence. -/
inductive Response (q : K.Request g) where
  | solved (u : Use q)
  | residual (tried : Nat) (limit : Nat)

def search (q : K.Request g) (fuel : Nat) (candidates : List (Recipe K)) : Response q :=
  match (candidates.take fuel).findSome? (accept q) with
  | some x => .solved x
  | none => .residual (min candidates.length fuel) fuel

def answer (u : Use q) : (application q.view).Answer ⟨q.target,trivial⟩ :=
  ⟨u.term,u.proof.valid,u.code,u.proof⟩

theorem faithful (u : Use q) :
    u.code.replay q.view q.target = some u.answer.val := Recipe.complete u.proof
end Use

end NyeStack.Kernel

namespace NyeStack.UseCases
open Kernel Controls

def direct : Key := ⟨30,1,0⟩
def sources (n : Nat) : arithmetic.Catalog 0 :=
  fun k => if k = direct then some (exportAt 7)
    else if k = arg then some (exportAt n) else catalog k

def query (n : Nat) : arithmetic.Request 0 := ⟨7,sources n, fun _ => true⟩
def byCall : Use (query 2) :=
  ⟨usingKey arg,7,Recipe.sound (by decide)⟩
def byFact : Use (query 2) :=
  ⟨.use direct,7,Recipe.sound (by decide)⟩

theorem separate : Use.Apart byCall byFact := by
  intro k h
  change fn = k ∨ arg = k at h
  change direct ≠ k
  rcases h with rfl | rfl <;> decide

theorem drift :
    byCall.current (query 4) = false ∧ byFact.current (query 4) = true ∧
    (Use.accept (query 4) byCall.code).isSome = false ∧
    (Use.accept (query 4) byFact.code).isSome = true := by decide

def survivor : Use (query 4) := byFact.reuse drift.2.1

theorem sameAnswer : survivor.answer.val = byCall.answer.val := rfl

theorem exhausted :
    Use.search (query 4) 1 [byCall.code,byFact.code] = .residual 1 1 := rfl
end NyeStack.UseCases
