/-! Unilateral deviations, with recomputed payoffs and an exhaustive move obligation. -/
namespace NyeStack.Deviations
set_option genInjectivity false

abbrev Profile (P A : Type) := P → A
variable {P A : Type}

def replace (choose : DecidableEq P) (s : Profile P A) (d : P × A) (p : P) :=
  @ite A (p = d.1) (choose p d.1) d.2 (s p)

theorem one (choose : DecidableEq P) (s : Profile P A) (d : P × A) :
    replace choose s d d.1 = d.2 ∧ ∀ p, p ≠ d.1 → replace choose s d p = s p := by
  constructor
  · unfold replace
    split
    · rfl
    · contradiction
  · intro p h
    unfold replace
    split
    · contradiction
    · rfl

structure Game (P A : Type) where
  choose : DecidableEq P
  legal : Profile P A → P × A → Bool
  payoff : Profile P A → P → Nat

variable (g : Game P A) (s : Profile P A) (slack : Nat)

def violation (d : P × A) :=
  g.legal s d = true ∧ g.payoff s d.1 + slack < g.payoff (replace g.choose s d) d.1

def improves (d : P × A) :=
  g.legal s d && decide (g.payoff s d.1 + slack < g.payoff (replace g.choose s d) d.1)

theorem test (d : P × A) : improves g s slack d = true ↔ violation g s slack d := by
  change (g.legal s d && decide (g.payoff s d.1 + slack < g.payoff (replace g.choose s d) d.1)) = true ↔
    g.legal s d = true ∧ g.payoff s d.1 + slack < g.payoff (replace g.choose s d) d.1
  cases e : g.legal s d with
  | false => exact ⟨(fun h => nomatch h),fun h => (Bool.false_ne_true h.1).elim⟩
  | true => exact ⟨fun h => ⟨rfl,of_decide_eq_true h⟩,fun h => decide_eq_true h.2⟩

def scan : List (P × A) → Option (P × A)
  | [] => none
  | d :: ds => if improves g s slack d then some d else scan ds

theorem found (ds : List (P × A)) (d : P × A) (h : scan g s slack ds = some d) :
    d ∈ ds ∧ violation g s slack d := by
  induction ds with
  | nil => cases h
  | cons m ds ih =>
    rw [scan] at h
    split at h
    · rename_i e
      cases h
      exact ⟨.head _,(test g s slack _).mp e⟩
    · obtain ⟨present,ok⟩ := ih h
      exact ⟨.tail _ present,ok⟩

theorem absent (ds : List (P × A)) (h : scan g s slack ds = none) (d : P × A)
    (here : d ∈ ds) : ¬violation g s slack d := by
  induction ds with
  | nil => cases here
  | cons m ds ih =>
    rw [scan] at h
    split at h
    · cases h
    · rename_i no
      cases here with
      | head => exact fun ok => no ((test _ _ _ _).mpr ok)
      | tail _ e => exact ih h e

def Covers (ds : List (P × A)) := ∀ d, g.legal s d = true → d ∈ ds

theorem complete (ds : List (P × A)) (roster : Covers g s ds) :
    scan g s slack ds = none ↔
    ∀ d, g.legal s d = true → g.payoff (replace g.choose s d) d.1 ≤ g.payoff s d.1 + slack := by
  constructor
  · intro h d ok
    exact Nat.le_of_not_lt (fun win => absent g s slack ds h d (roster d ok) ⟨ok,win⟩)
  · intro bound
    cases h : scan g s slack ds with
    | none => rfl
    | some d =>
      obtain ⟨_,ok,win⟩ := found g s slack ds d h
      exact (Nat.not_lt_of_le (bound d ok) win).elim

/-- Each player may exit. The alternative changes that player's action
without changing the opponent. Both payoffs are functions of the profile. -/
def exitGame : Game Bool Bool where
  choose := inferInstance
  legal _ _ := true
  payoff a p := if a p then (if a (!p) then 2 else 4) else 1

def stay : Profile Bool Bool := fun _ => false

def moves : List (Bool × Bool) := [(false,false),(true,false),(false,true),(true,true)]

theorem covered : Covers exitGame stay moves := by
  rintro ⟨p,a⟩ _
  cases p <;> cases a
  · exact .head _
  · exact .tail _ (.tail _ (.head _))
  · exact .tail _ (.head _)
  · exact .tail _ (.tail _ (.tail _ (.head _)))

theorem tolerance :
    ∀ d, exitGame.legal stay d = true →
    exitGame.payoff (replace exitGame.choose stay d) d.1 ≤ exitGame.payoff stay d.1 + 3 :=
  (complete exitGame stay 3 moves covered).mp rfl

theorem profitable : violation exitGame stay 2 (false,true) :=
  (found exitGame stay 2 moves (false,true) rfl).2

theorem omitted :
    scan exitGame stay 2 [(false,false),(true,false)] = none ∧
    ¬ Covers exitGame stay [(false,false),(true,false)] :=
  ⟨rfl,fun h => absent exitGame stay 2 [(false,false),(true,false)] rfl (false,true) (h _ rfl) profitable⟩

end NyeStack.Deviations
