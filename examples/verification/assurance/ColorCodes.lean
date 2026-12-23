import Ramsey33

/-! The Python enumerator numbers unordered edges in lexicographic order,
    starting at bit zero. Reverse and diagonal cells never consume bits. -/
namespace NyeStack.ColorCodes

def width : Nat → Nat
  | 0 => 0
  | n+1 => n + width n

theorem size (n : Nat) : 2 * width n = n * (n-1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [width,Nat.mul_add,ih,Nat.add_sub_cancel,Nat.succ_mul n n]
    cases n with
    | zero => rfl
    | succ n => rw [Nat.add_sub_cancel,Nat.mul_succ (n+1) n]; omega

def rank : Nat → Nat → Nat → Nat
  | 0,_,_ => 0
  | _+1,0,j => j-1
  | n+1,i+1,j => n + rank n i (j-1)

def edge : Nat → Nat → Nat × Nat
  | 0,_ => (0,0)
  | n+1,k =>
    if k < n then (0,k+1)
    else ((edge n (k-n)).1+1,(edge n (k-n)).2+1)

theorem onEdge {n i j : Nat} (a : i < j) (b : j < n) :
    rank n i j < width n ∧ edge n (rank n i j) = (i,j) := by
  induction n generalizing i j with
  | zero => omega
  | succ n ih =>
    cases i with
    | zero =>
      have m : j-1 < n := by omega
      simp only [rank,width,edge,m,↓reduceIte]
      exact ⟨by omega,Prod.ext rfl (show j-1+1 = j by omega)⟩
    | succ i =>
      have h := ih (i := i) (j := j-1) (by omega) (by omega)
      have m : ¬ n + rank n i (j-1) < n := by omega
      simp only [rank,width,edge,m,↓reduceIte,Nat.add_sub_cancel_left,h.2]
      exact ⟨by omega,Prod.ext rfl (show j-1+1 = j by omega)⟩

theorem onIndex {n k : Nat} (lt : k < width n) :
    (edge n k).1 < (edge n k).2 ∧ (edge n k).2 < n ∧
    rank n (edge n k).1 (edge n k).2 = k := by
  induction n generalizing k with
  | zero => cases lt
  | succ n ih =>
    rw [width] at lt
    rw [edge]
    split
    · simp [rank]; omega
    · have h := ih (k := k-n) (by omega)
      simp only [Nat.succ_lt_succ_iff,rank,Nat.add_sub_cancel,h.2.2]
      exact ⟨h.1,h.2.1,by omega⟩

abbrev Edge (n : Nat) := {p : Nat × Nat // p.1 < p.2 ∧ p.2 < n}
abbrev Code (n : Nat) := Fin (width n) → Bool
abbrev Coloring (n : Nat) := Edge n → Bool
variable {n : Nat}

def index (e : Edge n) : Fin (width n) :=
  ⟨rank n e.val.1 e.val.2,(onEdge e.property.1 e.property.2).1⟩
def pair (k : Fin (width n)) : Edge n :=
  ⟨edge n k.val,(onIndex k.isLt).1,(onIndex k.isLt).2.1⟩
def decode (bits : Code n) : Coloring n := fun e => bits (index e)
def encode (c : Coloring n) : Code n := fun k => c (pair k)

theorem right (c : Coloring n) : decode (encode c) = c := by
  funext e
  exact congrArg c (Subtype.ext (onEdge e.property.1 e.property.2).2)

theorem left (bits : Code n) : encode (decode bits) = bits := by
  funext k
  exact congrArg bits (Fin.ext (onIndex k.isLt).2.2)

theorem once (c : Coloring n) :
    ∃ b : Code n, decode b = c ∧ ∀ d : Code n, decode d = c → d = b := by
  refine ⟨encode c,right c,?_⟩
  intro d e
  rw [← e,left]

def atPair (i j : Fin n) (h : i < j) : Edge n := ⟨(i.val,j.val),h,j.isLt⟩

def table (c : Coloring n) (i j : Fin n) :=
  if h : i < j then c (atPair i j h) else false

def mono (b : Code n) : Prop :=
  ∃ (i j k : Fin n) (a : i < j) (d : j < k),
    b (index (atPair i j a)) = b (index (atPair i k (Fin.lt_trans a d))) ∧
    b (index (atPair i k (Fin.lt_trans a d))) = b (index (atPair j k d))

theorem strict (b : Code n) : mono b ↔ Triangle (table (decode b)) := by
  constructor <;> rintro ⟨i,j,k,a,d,h⟩
  · refine ⟨i,j,k,a,d,?_⟩
    simpa only [table,a,d,Fin.lt_trans a d,↓reduceDIte,decode] using h
  · refine ⟨i,j,k,a,d,?_⟩
    simpa only [table,a,d,Fin.lt_trans a d,↓reduceDIte,decode] using h

/-- Pairwise count equality for any checker that implements the specified bit predicate. -/
theorem count (xs : List (Code n)) (bitTest : Code n → Bool) (colorTest : Coloring n → Bool)
    (h : ∀ b, bitTest b = true ↔ mono b)
    (k : ∀ c, colorTest c = true ↔ Triangle (table c)) :
    (xs.map decode).countP colorTest = xs.countP bitTest := by
  have e : (fun b => colorTest (decode b)) = bitTest := by
    funext b
    exact Bool.eq_iff_iff.mpr (((k _).trans (strict b).symm).trans (h b).symm)
  rw [List.countP_map]
  exact congrArg (fun f => xs.countP f) e

theorem six (b : Code 6) : mono b := (strict b).mpr (upper _)

/-- Adding one unused diagonal flag destroys uniqueness. -/
theorem extraBit (b : Code n) :
    (b,false) ≠ (b,true) ∧ decode (b,false).1 = decode (b,true).1 :=
  ⟨fun h => Bool.noConfusion (congrArg Prod.snd h),rfl⟩

theorem order : rank 5 0 4 = 3 ∧ rank 5 1 2 = 4 ∧ rank 5 3 4 = 9 := by decide
end NyeStack.ColorCodes
