import CommitCuts

/-! Packed test vectors for comparing the public SQLite path with the formal
    transition. Both the reply and independently observed tables are checked. -/
-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack.AdapterCases
open Recipient Recipient.Trial Store Records

def event : Nat → Action
  | 0 => ⟨owner,1,.assign first 12⟩
  | 1 => ⟨owner,2,.assign replacement 12⟩
  | 2 => send first
  | 3 => send replacement
  | 4 => ⟨owner,3,.revoke 1⟩
  | 5 => ⟨owner,3,.revoke 2⟩
  | 6 => ⟨owner,3,.status body⟩
  | 7 => ⟨owner,12,.submit body replacement⟩
  | 8 => ⟨owner,18,.status body⟩
  | 9 => ⟨owner,19,.status body⟩
  | 10 => ⟨owner,4,.submit {body with width := 3} replacement⟩
  | 11 => ⟨owner,4,.submit ⟨2,[3,4]⟩ replacement⟩
  | 12 => ⟨owner,4,.submit ⟨4,[1,2,3,4,5,6,7,8,9]⟩ replacement⟩
  | 13 => ⟨owner,3,.submit ⟨2,[]⟩ replacement⟩
  | 14 => ⟨owner,3,.submit ⟨0,[]⟩ first⟩
  | 15 => ⟨owner,19,.submit body first⟩
  | 16 => ⟨owner,5,.assign ⟨3,6,3⟩ 30⟩
  | 17 => ⟨owner,5,.submit body ⟨3,6,3⟩⟩
  | 18 => ⟨owner,4,.submit body {replacement with worker := 8}⟩
  | 19 => ⟨owner,4,.submit body {replacement with attempt := 1}⟩
  | 20 => ⟨{owner with tenant := 9},4,.submit body replacement⟩
  | 21 => ⟨{owner with principal := 9},4,.submit body replacement⟩
  | 22 => ⟨{owner with resource := 9},4,.status body⟩
  | 23 => ⟨{owner with action := 9},4,.submit body replacement⟩
  | 24 => ⟨{owner with job := 9},4,.status body⟩
  | 25 => ⟨owner,11,.submit body replacement⟩
  | 26 => ⟨owner,11,.assign ⟨3,6,3⟩ 11⟩
  | _ => ⟨owner,4,.status ⟨2,[3]⟩⟩

def histories : List (List Nat) :=
  [[],[0],[0,1],[0,4],[0,1,5],[0,2],[0,1,3],[0,1,3,16],[0,1,16],
    [0,1,3,19],[0,1,13],[0,1,9],[0,1,3,9],[0,1,16,17]]

def casesToCheck : List (List Nat) :=
  histories.flatMap fun xs => (List.range 28).map fun i => xs ++ [i]

def pack (r : Receipt) : List Nat :=
  [r.owner.principal,r.owner.tenant,r.owner.resource,r.owner.action,r.owner.job,
    r.writer.generation,r.writer.worker,r.writer.attempt,r.tick,r.count,r.body.width] ++
  r.body.data.map UInt8.toNat

def reply : Reply → List Nat
  | .denied => [0]
  | .stale => [1]
  | .malformed => [2]
  | .assigned => [3]
  | .revoked => [4]
  | .missing => [5]
  | .conflict => [6]
  | .unresolved => [7]
  | .stored r => 8 :: pack r
  | .known r => 9 :: pack r

def observe (s : State) : List (List Nat) :=
  let z := image s
  let k := z.control.owner
  [[k.principal,k.tenant,k.resource,k.action,k.job,z.control.last,z.control.writer.generation,
    z.control.writer.worker,z.control.writer.attempt,if z.control.active then 1 else 0,
    z.control.expires],
   ((z.payload.map fun p => p.width :: p.data.map UInt8.toNat).getD []),
   ((z.effect.map pack).getD [])] ++ (z.index.map fun r => r.1 :: r.2.map UInt8.toNat)

def follow : State → List Nat → List (List (List Nat))
  | _,[] => []
  | s,i::xs =>
    let a := event i
    let t := advance s a
    (reply (respond s a) :: observe t) :: follow t xs

def vectors := casesToCheck.map fun xs => (xs,follow (initial owner) xs)

theorem populated : casesToCheck.length = 392 ∧
    ∀ xs ∈ casesToCheck, 1 ≤ xs.length ∧ xs.length ≤ 5 := by
  constructor
  · decide +kernel
  · intro xs m
    obtain ⟨ys,inHist,hit⟩ := List.mem_flatMap.mp m
    obtain ⟨i,_,rfl⟩ := List.mem_map.mp hit
    have bound : ∀ l ∈ histories, l.length ≤ 4 := by decide +kernel
    have := bound _ inHist
    simp only [List.length_append,List.length_cons,List.length_nil]
    omega
end NyeStack.AdapterCases
