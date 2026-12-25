import WireRecords
import Publication

/-! One recipient-owned job. The controller authenticates assignments and
    supplies serialized ticks. A scoped owner may reconcile an existing
    receipt even after the writer's lease ends. The deduplication marker
    outlives the public lookup window. -/
-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack.Recipient
open Records

structure Key where
  principal : Nat
  tenant : Nat
  resource : Nat
  action : Nat
  job : Nat
  deriving DecidableEq

structure Stamp where
  generation : Nat
  worker : Nat
  attempt : Nat
  deriving DecidableEq

def Stamp.grant (v : Stamp) (job : Nat) : Publication.Grant :=
  ⟨job,v.generation,v.worker,v.attempt⟩

structure Receipt where
  owner : Key
  writer : Stamp
  body : Body
  tick : Nat
  count : Nat
  deriving DecidableEq

structure State where
  owner : Key
  last : Nat
  writer : Stamp
  active : Bool
  expires : Nat
  receipt : Option Receipt
  deriving DecidableEq

def initial (k : Key) : State := ⟨k,0,⟨0,0,0⟩,false,0,none⟩

inductive Call where
  | assign (writer : Stamp) (expires : Nat)
  | revoke (generation : Nat)
  | submit (p : Body) (writer : Stamp)
  | status (p : Body)
  deriving DecidableEq

structure Action where
  owner : Key
  tick : Nat
  call : Call
  deriving DecidableEq

inductive Reply where
  | denied | stale | malformed | assigned | revoked
  | missing | conflict | unresolved
  | stored (r : Receipt)
  | known (r : Receipt)
  deriving DecidableEq

def window : Nat := 16

def reconcile (r : Receipt) (p : Body) (t : Nat) : Reply :=
  if t < r.tick + window then
    if p = r.body then .known r else .conflict
  else .unresolved

def permits (s : State) (k : Key) (v : Stamp) (t : Nat) :=
  Publication.permits s.active (s.writer.grant s.owner.job) (v.grant k.job)
    t s.expires s.receipt.isSome

def write (s : State) (k : Key) (t : Nat) (p : Body) (v : Stamp) : Reply :=
  match p.size with
  | none => .malformed
  | some n =>
    match s.receipt with
    | some r => reconcile r p t
    | none => if permits s k v t then .stored ⟨k,v,p,t,n⟩ else .denied

def respond (s : State) (a : Action) : Reply :=
  if a.owner ≠ s.owner then .denied
  else if a.tick < s.last then .stale
  else match a.call with
    | .assign w untilTick =>
      if s.writer.generation < w.generation ∧ a.tick < untilTick then .assigned else .denied
    | .revoke n => if s.writer.generation = n ∧ s.active then .revoked else .denied
    | .submit p v => write s a.owner a.tick p v
    | .status p =>
      if p.size.isSome then
        match s.receipt with
        | none => .missing
        | some r => reconcile r p a.tick
      else .malformed

def advance (s : State) (a : Action) : State :=
  let clocked := {s with last := if s.owner = a.owner then max s.last a.tick else s.last}
  match respond s a,a.call with
  | .assigned,.assign w t => {clocked with writer := w,expires := t,active := true}
  | .revoked,_ => {clocked with active := false}
  | .stored r,_ => {clocked with receipt := some r}
  | _,_ => clocked

theorem neverStored (r : Receipt) (p : Body) (t : Nat) (z : Receipt) :
    reconcile r p t ≠ .stored z := by unfold reconcile; split <;> simp <;> split <;> simp

theorem onWrite {s : State} {k : Key} {t : Nat} {p : Body} {v : Stamp} {r : Receipt}
    (h : write s k t p v = .stored r) :
    s.receipt = none ∧ s.active = true ∧ s.writer = v ∧ t < s.expires ∧
    p.size = some r.count ∧ r = ⟨k,v,p,t,r.count⟩ := by
  unfold write at h
  split at h
  · cases h
  · rename_i n size
    split at h
    · exact (neverStored _ _ _ _ h).elim
    · rename_i empty
      split at h
      · rename_i pass
        obtain ⟨active,eq,valid,_⟩ := (Publication.exact _ _ _ _ _ _).mp pass
        have same : s.writer = v := by
          have pair := congrArg (fun g : Publication.Grant =>
            Stamp.mk g.lease g.worker g.attempt) eq
          exact pair
        cases h
        exact ⟨empty,active,same,valid,size,rfl⟩
      · cases h

/-- The prior decision, an issued lease and the caller's report never
    replace checks in the same serialized step as the effect. -/
def Authorized (s : State) (a : Action) (r : Receipt) :=
  a.owner = s.owner ∧ s.last ≤ a.tick ∧ s.active = true ∧ a.tick < s.expires ∧
  s.receipt = none ∧ a.call = .submit r.body s.writer ∧
  r.owner = a.owner ∧ r.writer = s.writer ∧ r.tick = a.tick ∧
  0 < r.body.width ∧ r.count ≤ 4096 ∧ r.body.width*r.count = r.body.data.length

theorem authorized {s : State} {a : Action} {r : Receipt} (h : respond s a = .stored r) :
    Authorized s a r := by
  unfold respond at h
  split at h
  · cases h
  · rename_i owner
    split at h
    · cases h
    · rename_i tick
      split at h
      · split at h <;> cases h
      · split at h <;> cases h
      · rename_i p v op
        obtain ⟨empty,active,eq,valid,size,receipt⟩ := onWrite h
        rw [receipt]
        subst v
        exact ⟨by grind,by omega,active,valid,empty,op,rfl,rfl,rfl,(exactCount _ _ _ _).mp size⟩
      · split at h
        · split at h
          · cases h
          · exact (neverStored _ _ _ _ h).elim
        · cases h

end NyeStack.Recipient


namespace NyeStack.Recipient
open Records

def run : State → List Action → State
  | s,[] => s
  | s,a::xs => run (advance s a) xs

abbrev Effect := State × Action × Receipt

def newly (s : State) (a : Action) : List Effect :=
  match respond s a with
  | .stored r => [(s,a,r)]
  | _ => []

def effects : State → List Action → List Effect
  | _,[] => []
  | s,a::xs => newly s a ++ effects (advance s a) xs

theorem oneStep (s : State) (a : Action) :
    s.receipt.toList ++ (newly s a).map (·.2.2) = (advance s a).receipt.toList := by
  cases e : respond s a with
  | stored r =>
    have empty := (authorized e).2.2.2.2.1
    simp [newly,advance,e,empty]
  | assigned => cases op : a.call <;> simp [newly,advance,e,op]
  | _ => simp [newly,advance,e]

/-- Conservation is stronger than a duplicate check. The final receipt
    accounts for every effect, including a receipt present at the start. -/
theorem ledger (s : State) (xs : List Action) :
    s.receipt.toList ++ (effects s xs).map (·.2.2) = (run s xs).receipt.toList := by
  induction xs generalizing s with
  | nil => simp [run,effects]
  | cons a xs ih => rw [run,effects,List.map_append,← List.append_assoc,oneStep,ih]

theorem atMostOnce (s : State) (xs : List Action) :
    (effects s xs).length ≤ 1 ∧ (s.receipt.isSome = true → effects s xs = []) := by
  have h := congrArg List.length (ledger s xs)
  rw [List.length_append,List.length_map] at h
  cases eq : s.receipt <;> cases e : (run s xs).receipt <;>
    simp [e,eq] at h ⊢ <;> simp_all

theorem eachAuthorized (s : State) (xs : List Action) :
    ∀ e ∈ effects s xs, Authorized e.1 e.2.1 e.2.2 := by
  induction xs generalizing s with
  | nil => simp [effects]
  | cons a xs ih =>
    intro e he
    rw [effects,List.mem_append] at he
    cases he with
    | inr tail => exact ih _ _ tail
    | inl first =>
      unfold newly at first
      split at first
      · rw [List.mem_singleton] at first
        subst e
        exact authorized ‹_›
      · cases first

theorem assigned {s : State} {a : Action} {w : Stamp} {t : Nat}
    (op : a.call = .assign w t) (h : respond s a = .assigned) :
    s.writer.generation < w.generation ∧ a.tick < t := by
  simp only [respond,op] at h
  split at h
  · cases h
  split at h
  · cases h
  split at h
  · assumption
  · cases h

theorem increases (s : State) (a : Action) :
    (advance s a).writer = s.writer ∨
    s.writer.generation < (advance s a).writer.generation := by
  cases e : respond s a with
  | assigned =>
    cases op : a.call with
    | assign w t =>
      right
      simpa [advance,e,op] using (assigned op e).1
    | _ => left; simp [advance,e,op]
  | _ => left; simp [advance,e]

theorem monotone (s : State) (xs : List Action) :
    s.writer.generation ≤ (run s xs).writer.generation := by
  induction xs generalizing s with
  | nil => exact Nat.le_refl _
  | cons a xs ih =>
    apply Nat.le_trans _ (ih (advance s a))
    cases increases s a with
    | inl e => rw [e]; exact Nat.le_refl _
    | inr h => exact Nat.le_of_lt h

theorem staleNeverStores {s : State} {v : Stamp} (old : v.generation < s.writer.generation)
    (xs : List Action) (k : Key) (t : Nat) (p : Body) (r : Receipt) :
    respond (run s xs) ⟨k,t,.submit p v⟩ ≠ .stored r := by
  intro e
  have equal : v = (run s xs).writer := (Call.submit.inj (authorized e).2.2.2.2.2.1).2
  have := monotone s xs
  rw [← equal] at this
  omega

theorem original {s : State} {r : Receipt} (old : s.receipt = some r) (xs : List Action) :
    (run s xs).receipt = some r := by
  have L := ledger s xs
  rw [(atMostOnce s xs).2 (by rw [old]; rfl),old] at L
  cases h : (run s xs).receipt <;> simp [h] at L
  exact congrArg some L.symm

end NyeStack.Recipient


namespace NyeStack.Recipient
open Records

theorem stableOwner (s : State) (xs : List Action) : (run s xs).owner = s.owner := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    rw [run,ih]
    cases h : respond s a with
    | assigned => cases e : a.call <;> simp [advance,h,e]
    | _ => simp [advance,h]

theorem installed {s : State} {a : Action} {r : Receipt} (h : respond s a = .stored r) :
    (advance s a).receipt = some r ∧ (advance s a).owner = r.owner ∧
    r.body.size = some r.count := by
  obtain ⟨key,_,_,_,_,_,who,_,_,size⟩ := authorized h
  refine ⟨by simp [advance,h],?_,(exactCount _ _ _ _).mpr size⟩
  rw [who,key]
  exact stableOwner s [a]

/-- Only the scoped key, same body and public status operation are needed
    to recover a lost acknowledgment. Resubmitting also returns the original
    receipt. An absent or expired observation never licenses a fresh key. -/
theorem lostReply {s : State} {a : Action} {r : Receipt} (h : respond s a = .stored r)
    (xs : List Action) (t : Nat) (v : Stamp)
    (clock : (run (advance s a) xs).last ≤ t) (retained : t < r.tick + window) :
    let b := run (advance s a) xs
    respond b ⟨r.owner,t,.status r.body⟩ = .known r ∧
    respond b ⟨r.owner,t,.submit r.body v⟩ = .known r := by
  obtain ⟨saved,key,size⟩ := installed h
  have pinned := original saved xs
  have owner := (stableOwner (advance s a) xs).trans key
  simp [respond,write,reconcile,owner,Nat.not_lt.mpr clock,pinned,retained,size]

theorem expiry {s : State} {r : Receipt} (saved : s.receipt = some r) (p : Body)
    {n : Nat} (ok : p.size = some n) (t : Nat) (v : Stamp) (clock : s.last ≤ t)
    (late : r.tick + window ≤ t) :
    respond s ⟨s.owner,t,.status p⟩ = .unresolved ∧
    respond s ⟨s.owner,t,.submit p v⟩ = .unresolved := by
  simp [respond,write,reconcile,Nat.not_lt.mpr clock,saved,Nat.not_lt.mpr late,ok]

theorem conflict {s : State} {r : Receipt} (saved : s.receipt = some r) (p : Body)
    {n : Nat} (ok : p.size = some n) (diff : p ≠ r.body) (t : Nat) (v : Stamp)
    (clock : s.last ≤ t) (retained : t < r.tick + window) :
    respond s ⟨s.owner,t,.submit p v⟩ = .conflict := by
  simp [respond,write,reconcile,Nat.not_lt.mpr clock,saved,retained,ok,diff]

namespace Trial

def owner : Key := ⟨1,2,3,4,5⟩
def first : Stamp := ⟨1,6,1⟩
def replacement : Stamp := ⟨2,7,2⟩
def body : Body := ⟨2,[1,2,3,4,5,6]⟩
def start : State := advance (initial owner) ⟨owner,1,.assign first 12⟩
def changed : State := advance start ⟨owner,2,.assign replacement 12⟩
def send (v : Stamp) : Action := ⟨owner,3,.submit body v⟩
def receipt : Receipt := ⟨owner,replacement,body,3,3⟩
def saved := advance changed (send replacement)

theorem stale :
    respond changed (send first) = .denied ∧
    respond changed ⟨owner,12,.submit body replacement⟩ = .denied ∧
    respond changed ⟨owner,1,.submit body replacement⟩ = .stale ∧
    respond changed ⟨owner,3,.assign first 40⟩ = .denied ∧
    respond (advance changed ⟨owner,3,.revoke 2⟩) (send replacement) = .denied ∧
    respond changed ⟨{owner with tenant := 8},3,.submit body replacement⟩ = .denied := by decide

theorem reconcileCheck :
    respond changed ⟨owner,3,.status body⟩ = .missing ∧
    respond changed (send replacement) = .stored receipt ∧
    respond saved ⟨owner,18,.status body⟩ = .known receipt ∧
    respond saved ⟨owner,18,.submit {body with width := 3} replacement⟩ = .conflict ∧
    respond saved ⟨owner,19,.submit body first⟩ = .unresolved ∧
    respond saved ⟨owner,19,.status body⟩ = .unresolved := by decide
end Trial
end NyeStack.Recipient
