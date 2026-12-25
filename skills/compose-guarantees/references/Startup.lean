import Std

namespace Startup

variable {S : Type}

def Together (ready : S → Nat → Prop) (group : List S) (t : Nat) : Prop :=
  ∀ s ∈ group, ready s t

def Persistent (ready : S → Nat → Prop) : Prop :=
  ∀ s t u, t ≤ u → ready s t → ready s u

def Responds (needs : S → List S) (ready : S → Nat → Prop) : Prop :=
  ∀ s t, Together ready (needs s) t → ∃ u, t ≤ u ∧ ready s u

def Earlier (needs : S → List S) (rank : S → Nat) : Prop :=
  ∀ s, ∀ d ∈ needs s, rank d < rank s

def rankCertificate {n : Nat} (needs : Fin n → List (Fin n)) (rank : Fin n → Nat) : Bool :=
  (List.finRange n).all fun s => (needs s).all fun d => decide (rank d < rank s)

theorem rankCertificate_iff {n : Nat} (needs : Fin n → List (Fin n)) (rank : Fin n → Nat) :
    rankCertificate needs rank = true ↔ Earlier needs rank := by
  simp [rankCertificate, Earlier, List.mem_finRange]

theorem synchronize {ready : S → Nat → Prop} (stable : Persistent ready)
    (group : List S) (each : ∀ s ∈ group, ∃ t, ready s t) :
    ∃ t, Together ready group t := by
  induction group with
  | nil => exact ⟨0, by simp [Together]⟩
  | cons a xs ih =>
    obtain ⟨t, ht⟩ := each a (by simp)
    obtain ⟨u, hu⟩ := ih (fun s hs => each s (List.mem_cons_of_mem a hs))
    refine ⟨max t u, ?_⟩
    intro s member
    rcases List.mem_cons.mp member with head | tail
    · subst s
      exact stable a t _ (Nat.le_max_left t u) ht
    · exact stable s u _ (Nat.le_max_right t u) (hu s tail)

theorem joint_progress {needs : S → List S} {rank : S → Nat}
    {ready : S → Nat → Prop} (order : Earlier needs rank)
    (stable : Persistent ready) (localProgress : Responds needs ready)
    (group : List S) : ∃ t, Together ready group t := by
  have reach : ∀ n s, rank s < n → ∃ t, ready s t := by
    intro n
    induction n with
    | zero => exact fun s h => False.elim (Nat.not_lt_zero (rank s) h)
    | succ n ih =>
      intro s hs
      obtain ⟨t, ht⟩ := synchronize stable (needs s) (fun d hd =>
        ih d (Nat.lt_of_lt_of_le (order s d hd) (Nat.le_of_lt_succ hs)))
      obtain ⟨u, _, hu⟩ := localProgress s t ht
      exact ⟨u, hu⟩
  exact synchronize stable group (fun s _ => reach (rank s + 1) s (Nat.lt_succ_self _))

abbrev Service := Fin 3

-- Service 0 waits for 2, 1 waits for 0, and 2 waits for 1.
def waits (s : Service) : List Service := [s - 1]

def neverReady (_ : Service) (_ : Nat) : Prop := False

theorem circular_witness :
    Persistent neverReady ∧ Responds waits neverReady ∧
    ¬ (∃ t, Together neverReady [0, 1, 2] t) := by
  refine ⟨by simp [Persistent, neverReady], by simp [Responds, Together, waits, neverReady], ?_⟩
  rintro ⟨t, h⟩
  exact h 0 (by simp)

theorem no_rank (r : Service → Nat) : ¬ Earlier waits r := by
  intro h
  have ac := h 0 2 (.head _)
  have ba := h 1 0 (.head _)
  have cb := h 2 1 (.head _)
  exact Nat.lt_irrefl _ (Nat.lt_trans (Nat.lt_trans ac ba) cb)

def boot (s : Service) : List Service := if s = 0 then [] else waits s

def level (s : Service) : Nat := s.val

theorem boot_order : Earlier boot level :=
  (rankCertificate_iff boot level).mp (by decide)

theorem reachable_boot :
    ∃ r : Service → Nat → Prop,
      Persistent r ∧ Responds boot r ∧ Together r [0, 1, 2] 2 := by
  refine ⟨fun s t => level s ≤ t, ?_, ?_, ?_⟩
  · exact fun _ _ _ h h' => Nat.le_trans h' h
  · exact fun s t _ => ⟨max t (level s), Nat.le_max_left _ _, Nat.le_max_right _ _⟩
  · exact fun s _ => Nat.le_of_lt_succ s.isLt

def fitsBudget (bounds : List Nat) (capacity : Nat) : Bool :=
  decide (bounds.sum ≤ capacity)

theorem fitsBudget_iff (bounds : List Nat) (capacity : Nat) :
    fitsBudget bounds capacity = true ↔ bounds.sum ≤ capacity := by
  simp [fitsBudget]

theorem memory_within_budget (reservations : List (Nat × Nat)) (capacity : Nat)
    (bounded : ∀ p ∈ reservations, p.1 ≤ p.2)
    (fits : fitsBudget (reservations.map Prod.snd) capacity = true) :
    (reservations.map Prod.fst).sum ≤ capacity := by
  apply Nat.le_trans _ ((fitsBudget_iff _ _).mp fits)
  clear fits
  induction reservations with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add (bounded x (by simp)) (ih (fun p hp => bounded p (List.mem_cons_of_mem x hp)))

#print axioms rankCertificate_iff
#print axioms synchronize
#print axioms joint_progress
#print axioms circular_witness
#print axioms no_rank
#print axioms boot_order
#print axioms reachable_boot
#print axioms fitsBudget_iff
#print axioms memory_within_budget

end Startup
