import Deadline
/-!
A site copies the next site, with the first site at the high bit. A fresh
uniform choice from four sites is made each tick. The fixed initial word
1100 has two no-op choices. Retaining just one would change the law.
-/
namespace NyeStack.RingVote
set_option genInjectivity false
open Weighted Deadline

abbrev State := Bool × Bool × Bool × Bool
abbrev Site := Bool × Bool
def sites : Law Site :=
  ⟨[((false,false),1),((false,true),1),((true,false),1),((true,true),1)],by decide⟩

def update : State → Site → State
  | (_,b,c,d), (false,false) => (b,b,c,d)
  | (a,_,c,d), (false,true) => (a,c,c,d)
  | (a,b,_,d), (true,false) => (a,b,d,d)
  | (a,b,c,_), (true,true) => (a,b,c,a)

def votes : State → Nat
  | (a,b,c,d) => score a + score b + score c + score d

def word : State → Nat
  | (a,b,c,d) => score a * 8 + score b * 4 + score c * 2 + score d

def agrees : State → Bool
  | (a,b,c,d) => (a == b) && (b == c) && (c == d)

def start : State := (true,true,false,false)
def alternate : State := (true,false,true,false)
def single : State := (true,false,false,false)
def empty : State := (false,false,false,false)

def transition := compile sites update
def arrive := compile sites (stop agrees update)
def sameWord (n : Nat) (x : State) := score (word x == n)
def consensus (x : State) := score (agrees x)

theorem contributions (x : State) (f : State → Nat) :
    expectation (transition.atRow x) f =
    expectation sites (fun a => f (update x a)) := eventLaw sites update x f

theorem double :
    expectation (transition.atRow start) (sameWord 12) = (2,4) ∧
    (2:Nat)*3 ≠ 1*4 := by
  rw [contributions]
  exact ⟨rfl,by decide⟩

theorem path :
    update start (false,true) = single ∧ update single (false,false) = empty ∧
    expectation (transition.atRow start) (sameWord 8) = (1,4) ∧
    expectation (transition.atRow single) (sameWord 0) = (1,4) := by
  rw [contributions,contributions]
  exact ⟨rfl,rfl,rfl,rfl⟩

theorem hit (x : State) (n : Nat) :
    expectation (distribution arrive x n) consensus = (value arrive consensus n x,4^n) :=
  exactValue arrive n x consensus

theorem two :
    expectation (distribution arrive start 2) consensus = (2,16) := (hit start 2).trans rfl

theorem distinct :
    votes start = votes alternate ∧
    expectation (distribution arrive alternate 2) consensus = (4,16) ∧
    expectation (distribution arrive start 2) consensus ≠
      expectation (distribution arrive alternate 2) consensus := by
  have e : expectation (distribution arrive alternate 2) consensus = (4,16) :=
    (hit alternate 2).trans rfl
  refine ⟨rfl,e,?_⟩
  rw [two,e]
  intro bad
  have z : (2:Nat)=4 := congrArg Prod.fst bad
  exact (by decide : (2:Nat) ≠ 4) z

theorem startsCount :
    agrees (run (stop agrees update) empty [(false,true)]) = true :=
  (stopped agrees update empty [(false,true)]).trans rfl

end NyeStack.RingVote
