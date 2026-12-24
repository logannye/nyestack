import Forecast
import Detection

/-! When does an exact detector readout suffice for every future word?
This receiver has two histories which agree through one symbol. A response
is a rational expectation on a common scale, never an observed sample. -/
namespace NyeStack.ObservationUse
open Forecast Sufficiency Weighted Detection
set_option genInjectivity false

variable (k : Kernel Bool (Option Bool)) (accept : Bool → Bool) (n b : Nat)

def view (h : Bool) := recorded (Weighted.pure h) k accept n b
def signal (h : Bool) := integral (bin accept) (k.atRow h).rows
def count (h : Bool) := n * signal k accept h + b * k.denominator

theorem calibration (h : Bool) :
    view k accept n b h = (count k accept n b h,k.denominator) := by
  unfold view
  rw [response]
  change (n * (1 * signal k accept h + 0) + b * (k.denominator * 1),k.denominator * 1) = _
  rw [Nat.one_mul,Nat.mul_one]
  rfl

theorem separating :
    Enough (fun _ => True) (view k accept n b) source.mass ↔
    count k accept n b false ≠ count k accept n b true := by
  refine Iff.trans (classify _) ?_
  constructor
  · intro all same
    have e : view k accept n b false = view k accept n b true := by
      rw [calibration,calibration,same]
    exact Bool.noConfusion (all false true trivial trivial e)
  · intro distinct x y _ _ h
    rw [calibration,calibration] at h
    have eq : count k accept n b x = count k accept n b y := congrArg Prod.fst h
    cases x <;> cases y
    · rfl
    · exact False.elim (distinct eq)
    · exact False.elim (distinct eq.symm)
    · rfl

theorem predicts :
    Enough (fun _ => True) (view selection id 8 1) source.mass :=
  (separating _ _ _ _).mpr (show 4 ≠ 36 by decide)

theorem blurred :
    ¬Enough (fun _ => True) (view half (fun _ => true) 8 1) source.mass :=
  fun h => (separating _ _ _ _).mp h rfl

theorem dark : ¬Enough (fun _ => True) (view k accept 0 b) source.mass :=
  fun h => (separating _ _ _ _).mp h (by unfold count; rw [Nat.zero_mul,Nat.zero_mul])

end NyeStack.ObservationUse
