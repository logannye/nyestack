import Capability
import Std

/-! Length is measured in bytes. The bound is in records. Zero records are
    valid and zero width is invalid. No truncation or modular arithmetic. -/
namespace NyeStack.Records

def decode (bytes width cap : Nat) : Option Nat :=
  if 0 < width ∧ bytes % width = 0 ∧ bytes / width ≤ cap
  then some (bytes / width) else none

theorem exactCount (bytes width cap n : Nat) :
    decode bytes width cap = some n ↔ 0 < width ∧ n ≤ cap ∧ width*n = bytes := by
  constructor
  · unfold decode
    split
    · rintro e
      cases e
      obtain ⟨pos,divides,limit⟩ := ‹0 < width ∧ _ ∧ _›
      exact ⟨pos,limit,Nat.mul_div_cancel' (Nat.dvd_iff_mod_eq_zero.mpr divides)⟩
    · intro e; cases e
  · rintro ⟨pos,limit,rfl⟩
    simp [decode,Nat.mul_mod_right,Nat.mul_div_cancel_left _ pos,pos,limit]

def request : Spec where
  Input := Nat × Nat × Nat
  pre _ := True
  Out _ := Option Nat
  post p r := ∀ n, r = some n ↔ 0 < p.2.1 ∧ n ≤ p.2.2 ∧ p.2.1*n = p.1

def parse : request.Method :=
  fun p => ⟨decode p.val.1 p.val.2.1 p.val.2.2, exactCount _ _ _⟩

structure Body where
  width : Nat
  data : List UInt8
  deriving DecidableEq

def Body.size (p : Body) := decode p.data.length p.width 4096

theorem boundaries :
    decode 0 4 0 = some 0 ∧ decode 8 4 2 = some 2 ∧ decode 9 4 2 = none ∧
    decode 8 4 1 = none ∧ decode 0 0 2 = none ∧ decode (2^64) 4 4096 = none := by decide

end NyeStack.Records
