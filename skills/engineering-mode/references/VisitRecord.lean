import Deadline

/-!
Keep endpoint, any hit, and persistence since first entry distinct. The
record includes time zero. An exit from the target is never erased by a
later return. All three scores share one distribution and denominator.
-/
namespace NyeStack.VisitRecord
set_option genInjectivity false
open Weighted Deadline
variable {S E : Type}

structure Record (S : Type) where
  state : S
  seen : Bool
  intact : Bool

variable (target : S → Bool) (move : S → E → S)

def start (x : S) : Record S := ⟨x,target x,true⟩

def track (q : Record S) (e : E) : Record S :=
  let y := move q.state e
  ⟨y,q.seen || target y,q.intact && (!target q.state || target y)⟩

def noExit : S → List E → Bool
  | _,[] => true
  | x,e :: xs => (!target x || target (move x e)) && noExit (move x e) xs

theorem nextExit (x : S) (e : E) (rest : List E) :
    noExit target move x (e :: rest) =
    ((!target x || target (move x e)) && noExit target move (move x e) rest) := rfl

theorem scan (q : Record S) (events : List E) (recorded : (q.seen || target q.state) = q.seen) :
    run (track target move) q events =
    ⟨run move q.state events,q.seen || visits target move q.state events,
      q.intact && noExit target move q.state events⟩ := by
  induction events generalizing q with
  | nil =>
    rw [visits,recorded]
    cases q with
    | mk state seen intact => cases intact <;> rfl
  | cons e xs ih =>
    have h : ((track target move q e).seen || target (track target move q e).state) =
        (track target move q e).seen := by
      unfold track
      dsimp only
      cases q.seen <;> cases target (move q.state e) <;> rfl
    rw [run,ih _ h,visits,run,nextExit]
    unfold track
    dsimp only
    have u (x y z : Bool) : ((x || y) || z) = (x || (y || z)) := by cases x <;> rfl
    have v (x y z : Bool) : ((x && y) && z) = (x && (y && z)) := by cases x <;> rfl
    rw [u,← u q.seen (target q.state),recorded]
    have firstHit (a : S) (rest : List E) :
        (target a || visits target move a rest) = visits target move a rest := by
      cases rest <;> rw [visits] <;> cases target a <;> rfl
    rw [v,firstHit]

def hit (q : Record S) := score q.seen
def endpoint (q : Record S) := score (target q.state)
def persist (q : Record S) := score (q.intact && target q.state)

theorem initial (x : S) (events : List E) :
    run (track target move) (start target x) events =
    ⟨run move x events, visits target move x events,noExit target move x events⟩ := by
  have h : ((start target x).seen || target (start target x).state) =
      (start target x).seen := by unfold start; dsimp only; cases target x <;> rfl
  rw [scan _ _ _ _ h]
  unfold start
  dsimp only
  cases events <;> rw [visits] <;> cases target x <;> rfl

def model (p : Law E) := compile p (track target move)

theorem allScores (p : Law E) (x : S) (n : Nat) (f : Record S → Nat) :
    expectation (distribution (model target move p) (start target x) n) f =
    (value (model target move p) f n (start target x),mass p.rows ^ n) :=
  exactValue _ n _ f

def toggle := model id (fun b (_ : Unit) => !b) (pure ())
def after (n : Nat) := distribution toggle (start id true) n

theorem reentry (f : Record Bool → Nat) :
    expectation (after 2) f = (f ⟨true,true,false⟩,1) := by
  rw [after,toggle,allScores]
  change (1 * (1 * f ⟨true,true,false⟩ + 0) + 0,1) = _
  rw [Nat.mul_comm 1, Nat.mul_one,Nat.mul_comm 1,Nat.mul_one]
  rfl

theorem splitScores :
    expectation (after 1) hit = (1,1) ∧ expectation (after 1) (endpoint id) = (0,1) ∧
    expectation (after 2) (endpoint id) = (1,1) ∧ expectation (after 2) (persist id) = (0,1) :=
  ⟨rfl,rfl,reentry _,reentry _⟩

end NyeStack.VisitRecord
