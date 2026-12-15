/-
Finite test for S. Mundhra, arXiv:2504.16393v1, Algorithm 2.1 (p. 6)
and Theorem 2.11 (pp. 10–12). Zero-based insertion positions.
The count excludes failed comparisons, bounds checks and lookahead.
Only the concrete instance in this translation is checked here.
-/
namespace Sumset

structure Scan where
  values : List Nat
  ip : Nat
  cp : Nat
  advances : Nat

/-- Count successful comparisons at consecutive positions of a suffix.
The first greater entry or the end stops the scan. -/
def passes (s : Nat) : List Nat → Nat
  | [] => 0
  | v :: vs => if v ≤ s then 1 + passes s vs else 0

/-- Lines 7–14. The next row's first sum supplies the optional threshold. -/
def insertSum (threshold : Option Nat) (z : Scan) (s : Nat) : Scan :=
  let k := passes s (z.values.drop z.cp)
  let pos := z.cp + k
  let out := z.values.take pos ++ (s :: z.values.drop pos)
  let ip := match threshold with
    | none => z.ip
    | some t => if s ≤ t then pos else z.ip
  ⟨out, ip, pos, z.advances + k⟩

/-- Line 5 restarts cp at ip for each row. y₀ is zero in this instance. -/
def row (x : Nat) (threshold : Option Nat) (z : Scan) : Scan :=
  [0,4,8,12].foldl (fun r y => insertSum threshold r (x + y))
    { z with cp := z.ip, advances := 0 }

def r0 := row 0 (some 1) ⟨[],0,0,0⟩
def r1 := row 1 (some 2) r0
def r2 := row 2 (some 3) r1
def r3 := row 3 none r2
def successful := r0.advances + r1.advances + r2.advances + r3.advances

theorem trace :
    [r0.advances, r1.advances, r2.advances, r3.advances] = [3,7,10,13] ∧
    [0, r0.ip, r1.ip, r2.ip] = [0,0,1,2] ∧
    [r0.cp, r1.cp, r2.cp, r3.cp] = [3,7,11,15] := by
  exact ⟨rfl, rfl, rfl⟩

theorem result :
    r3.values = List.range 16 ∧ successful = 33 ∧ successful > 2 * (4 * 4) := by
  exact ⟨rfl, rfl, by decide⟩

#print result
#print axioms trace
#print axioms result
end Sumset
