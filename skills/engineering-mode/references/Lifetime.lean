/-!
One allocation with a fixed initialized prefix. Each ticket is issued once.
Cancellation stops new borrows. It does not acknowledge outstanding reads.
A terminal release requires a distinct return for every issued ticket.
-/
namespace NyeStack.Lifetime
set_option genInjectivity false

abbrev Active := Nat → Bool
def empty : Active := fun _ => false
def set (a : Active) (i : Nat) (v : Bool) : Active :=
  fun j => if j = i then v else a j

inductive State where
  | live (openForWork : Bool) (next : Nat) (active : Active)
  | freed

inductive Op where
  | borrow (id : Nat)
  | read (id first bytes : Nat)
  | done (id : Nat)
  | cancel
  | release

def start := State.live true 0 empty

inductive Step (init : Nat) : State → Op → State → Prop where
  | issue {n a} : Step init (.live true n a) (.borrow n) (.live true (n+1) (set a n true))
  | observe {o n a k i b} : a k = true → i+b ≤ init →
      Step init (.live o n a) (.read k i b) (.live o n a)
  | finish {o n a k} : a k = true →
      Step init (.live o n a) (.done k) (.live o n (set a k false))
  | close {n a} : Step init (.live true n a) .cancel (.live false n a)
  | free {n a} : (∀ k, a k = false) → Step init (.live false n a) .release .freed

inductive Trace (init : Nat) : State → List Op → State → Prop where
  | stop {s} : Trace init s [] s
  | more {s o t os u} : Step init s o t → Trace init t os u → Trace init s (o :: os) u

variable {init cap : Nat} {s t u : State} {before after : List Op} {o : Op}

theorem atOperation (h : Trace init s (before ++ o :: after) t) :
    ∃ v w, Trace init s before v ∧ Step init v o w ∧ Trace init w after t := by
  induction before generalizing s with
  | nil =>
    cases h with
    | more first rest => exact ⟨_,_,.stop,first,rest⟩
  | cons a l ih =>
    cases h with
    | more first rest =>
      obtain ⟨_,_,p,b,k⟩ := ih rest
      exact ⟨_,_,.more first p,b,k⟩

theorem safety (size : init ≤ cap) (id i b : Nat)
    (h : Trace init start (before ++ .read id i b :: after) t) :
    ∃ o n a, Trace init start before (.live o n a) ∧ a id = true ∧
      i+b ≤ init ∧ i+b ≤ cap := by
  obtain ⟨_,_,p,op,_⟩ := atOperation h
  cases op with
  | observe active fits => exact ⟨_,_,_,p,active,fits,Nat.le_trans fits size⟩

theorem drained (h : Trace init s (before ++ Op.release :: after) t) :
    after = [] ∧ t = .freed ∧ ∃ n a,
      Trace init s before (.live false n a) ∧ ∀ k, a k = false := by
  obtain ⟨_,_,p,op,rest⟩ := atOperation h
  cases op with
  | free clear =>
    cases rest with
    | stop => exact ⟨rfl,rfl,_,_,p,clear⟩
    | more impossible _ => cases impossible

def Held (k : Nat) : State → Prop
  | .live _ _ a => a k = true
  | .freed => False

theorem stays {k : Nat} (h : Step init s o t) (a : Held k s) (other : o ≠ .done k) :
    Held k t := by
  cases h with
  | issue =>
    rw [Held,set]
    split
    · rfl
    · exact a
  | observe => exact a
  | finish =>
    rw [Held,set]
    split
    · next e => exact False.elim (other (congrArg Op.done e.symm))
    · exact a
  | close => exact a
  | free h => exact False.elim (Bool.false_ne_true ((h k).symm.trans a))

theorem returns {k : Nat} (h : Trace init s after .freed) (a : Held k s) :
    Op.done k ∈ after := by
  generalize eq : State.freed = t at h
  induction h with
  | stop => cases eq; exact False.elim a
  | @more s o t ops u first _ ih =>
    cases first with
    | issue => exact .tail _ (ih (stays (init := init) .issue a (fun e => nomatch e)) eq)
    | observe live ok =>
      exact .tail _ (ih (stays (init := init) (.observe live ok) a (fun e => nomatch e)) eq)
    | @finish _ _ _ j live =>
      by_cases h : j = k
      · cases h; exact .head _
      · exact .tail _ (ih (stays (init := init) (.finish live) a (fun e => h (by cases e; rfl))) eq)
    | close => exact .tail _ (ih (stays (init := init) .close a (fun e => nomatch e)) eq)
    | free clear => exact False.elim (Bool.false_ne_true ((clear k).symm.trans a))

theorem released {id : Nat}
    (h : Trace init start (before ++ Op.borrow id :: after) .freed) : Op.done id ∈ after := by
  obtain ⟨_,_,_,step,rest⟩ := atOperation h
  cases step with
  | issue =>
    apply returns rest
    rw [Held,set]
    split
    · rfl
    · contradiction

theorem canceled :
    Trace 6 start [.borrow 0,.cancel,.read 0 2 4,.done 0,.release] .freed :=
  .more .issue (.more .close (.more (.observe rfl (by decide)) (.more (.finish rfl)
    (.more (.free (by intro k; unfold set; split <;> rfl)) .stop))))

theorem late (t : State) :
    ¬ Trace 6 start [.borrow 0,.cancel,.release,.read 0 2 4] t := by
  intro h
  have bad := (drained (before := [.borrow 0,.cancel]) (after := [.read 0 2 4]) h).1
  cases bad

end NyeStack.Lifetime
