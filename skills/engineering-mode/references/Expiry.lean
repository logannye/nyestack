/-! A single issued code. Event timestamps are readings of one clock.
A visible counter and an external opening request are separate outputs. -/
namespace NyeStack.Expiry
set_option genInjectivity false

structure Window where
  deadline : Nat
  online : Bool
  used : Bool

inductive Action where
  | disconnect | reconnect | scan

def issue (now duration : Nat) : Window := ⟨now+duration,true,false⟩

def display (w : Window) (now : Nat) := if w.online then some (w.deadline - now) else none
def allowed (w : Window) (now : Nat) := w.online && !w.used && decide (now < w.deadline)

def step (w : Window) (now : Nat) : Action → Window × Bool
  | .disconnect => ({w with online := false},false)
  | .reconnect => ({w with online := true},false)
  | .scan => if allowed w now then ({w with used := true},true) else (w,false)

abbrev Trace := List (Nat × Action)
def replay (w : Window) : Trace → Window
  | [] => w
  | (t,a)::xs => replay (step w t a).1 xs

theorem clock (w : Window) (t : Nat) (a : Action) : (step w t a).1.deadline = w.deadline := by
  cases a with
  | scan => rw [step]; split <;> rfl
  | _ => rfl

theorem fixed (w : Window) (events : Trace) : (replay w events).deadline = w.deadline := by
  induction events generalizing w with
  | nil => rfl
  | cons e es ih =>
    obtain ⟨t,a⟩ := e
    exact (ih _).trans (clock w t a)

theorem expired (w : Window) (now : Nat) (late : w.deadline ≤ now) :
    step w now .scan = (w,false) := by
  have ended : decide (now < w.deadline) = false := decide_eq_false (Nat.not_lt_of_le late)
  rw [step,allowed,ended]
  cases w.online <;> cases w.used <;> rfl

theorem atExpiry (w : Window) (xs : Trace) :
    step (replay w xs) w.deadline .scan = (replay w xs,false) :=
  expired _ _ (Nat.le_of_eq (fixed _ _))

theorem sticky (w : Window) (seen : w.used = true) (xs : Trace) : (replay w xs).used = true := by
  induction xs generalizing w with
  | nil => exact seen
  | cons item xs ih =>
    obtain ⟨t,a⟩ := item
    apply ih
    cases a with
    | scan =>
      rw [step]
      split
      · rfl
      · exact seen
    | _ => exact seen

theorem once (w : Window) (xs : Trace) (t u : Nat) (success : (step w t .scan).2 = true) :
    (step (replay (step w t .scan).1 xs) u .scan).2 = false := by
  have consumed : (step w t .scan).1.used = true := by
    rw [step] at success ⊢
    split at success <;> rename_i h
    · rw [h]; rfl
    · cases success
  have h := sticky _ consumed xs
  generalize z : replay (step w t .scan).1 xs = last at h ⊢
  rw [step,allowed,h]
  cases last.online <;> rfl

def restore (w : Window) : Window := replay w [(10,.disconnect),(27,.reconnect)]

theorem pickup :
    display (restore (issue 0 30)) 27 = some 3 ∧
    (step (issue 0 30) 29 .scan).2 = true ∧
    (step (restore (issue 0 30)) 30 .scan).2 = false :=
  ⟨rfl,rfl,congrArg Prod.snd (atExpiry (issue 0 30) [(10,.disconnect),(27,.reconnect)])⟩

theorem resetFails : (step (issue 27 30) 30 .scan).2 ≠ (step (restore (issue 0 30)) 30 .scan).2 :=
  fun e => Bool.noConfusion e

end NyeStack.Expiry
