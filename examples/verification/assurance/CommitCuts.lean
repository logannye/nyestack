import Recipient

/-! Abstract a single transaction as private writes and one atomic publication.
    The proof covers every prefix of this program. Atomic publication is an
    assumption on the adapter and storage engine. -/
-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack.Store
open Recipient Records

abbrev Row := Nat × List UInt8

def rows (r : Receipt) : List Row :=
  (List.range r.count).map fun i =>
    (i,(r.body.data.drop (i*r.body.width)).take r.body.width)

structure Image where
  control : State
  payload : Option Body
  index : List Row
  effect : Option Receipt
  deriving DecidableEq

def image (s : State) : Image :=
  ⟨{s with receipt := none},s.receipt.map Receipt.body,
    (s.receipt.map rows).getD [],s.receipt⟩

structure Journal where
  durable : Image
  staging : Image
  ack : Bool

inductive Op where
  | lock | control | payload | index | effect | commit | acknowledge
  deriving DecidableEq

def program := [Op.lock,.control,.payload,.index,.effect,.commit,.acknowledge]

def perform (next : Image) (j : Journal) : Op → Journal
  | .lock => ⟨j.durable,j.durable,false⟩
  | .control => {j with staging.control := next.control}
  | .payload => {j with staging.payload := next.payload}
  | .index => {j with staging.index := next.index}
  | .effect => {j with staging.effect := next.effect}
  | .commit => {j with durable := j.staging}
  | .acknowledge => {j with ack := true}

def cut (old next : Image) (k : Nat) : Journal :=
  (program.take k).foldl (perform next) ⟨old,old,false⟩

def recover (j : Journal) : Journal := ⟨j.durable,j.durable,false⟩

theorem idempotent (j : Journal) : recover (recover j) = recover j := rfl

theorem everyCut (old next : Image) (k : Nat) :
    (recover (cut old next k)).durable = (if k < 6 then old else next) ∧
    (cut old next k).ack = decide (7 ≤ k) := by
  match k with
  | 0 | 1 | 2 | 3 | 4 | 5 | 6 => exact ⟨rfl,rfl⟩
  | n+7 =>
    have done : 7 ≤ n+7 := Nat.le_add_left _ _
    have early : ¬ n+7 < 6 := Nat.not_lt_of_ge (Nat.le_trans (by decide : 6 ≤ 7) done)
    simp [cut,program,recover,perform,early,done]

theorem atomic (s : State) (a : Action) (k : Nat) :
    let old := image s
    let next := image (advance s a)
    let j := cut old next k
    (recover j).durable = next ∨ ((recover j).durable = old ∧ j.ack = false) := by
  have h := everyCut (image s) (image (advance s a)) k
  dsimp only
  rw [h.1,h.2]
  split
  · rename_i lt
    exact .inr ⟨rfl,decide_eq_false (Nat.not_le_of_lt (Nat.lt_succ_of_lt lt))⟩
  · exact .inl rfl

/-- The independent observation includes the actual indexed rows and
    accepted identity. A matched reply alone cannot certify a journey. -/
def confirms (a : Action) (reply : Reply) (seen : Image) : Bool :=
  match a.call,reply,seen.effect with
  | .submit p v,.stored r,some z =>
    decide (z = r ∧ r.owner = a.owner ∧ r.tick = a.tick ∧ r.writer = v ∧
      r.body = p ∧ p.size = some r.count ∧ seen.payload = some p ∧ seen.index = rows r)
  | _,_,_ => false

theorem readback {a : Action} {reply : Reply} {seen : Image}
    (ok : confirms a reply seen = true) :
    ∃ r, reply = .stored r ∧ a.call = .submit r.body r.writer ∧
      a.owner = r.owner ∧ a.tick = r.tick ∧ seen.effect = some r ∧
      seen.payload = some r.body ∧ seen.index = rows r ∧ seen.index.length = r.count ∧
      r.body.width*r.count = r.body.data.length := by
  unfold confirms at ok
  split at ok
  · rename_i p v r z op saved
    obtain ⟨rfl,key,tick,writer,body,size,payload,index⟩ := of_decide_eq_true ok
    subst p v
    exact ⟨_,rfl,op,key.symm,tick.symm,saved,payload,index,
      by simp [index,rows],((exactCount _ _ _ _).mp size).2.2⟩
  · cases ok

theorem complete {s : State} {a : Action} {r : Receipt} (h : respond s a = .stored r) :
    confirms a (respond s a) (image (advance s a)) = true := by
  obtain ⟨receipt,_,size⟩ := installed h
  obtain ⟨_,_,_,_,_,op,key,writer,tick,_⟩ := authorized h
  simp [confirms,h,image,op,receipt,size,key,writer,tick]

namespace Trial
open Recipient.Trial

theorem truncated :
    confirms (send replacement) (.stored receipt) (image saved) = true ∧
    confirms (send replacement) (.stored receipt)
      {image saved with index := (rows receipt).take 2} = false ∧
    confirms (send replacement) (.stored receipt)
      {image saved with payload := none} = false ∧
    confirms (send first) (.stored receipt) (image saved) = false := by decide +kernel
end Trial
end NyeStack.Store
