/-! Three-product recombination at every coefficient. Equality is a supplied equivalence,
so different representations of a scalar need not be equal Lean terms. -/
namespace NyeStack.Convolution
set_option genInjectivity false

structure Coeff (X : Type) where
  zero : X
  add : X → X → X
  mul : X → X → X
  sub : X → X → X
  eq : X → X → Prop
  refl : ∀ a, eq a a
  sym : ∀ {a b}, eq a b → eq b a
  trans : ∀ {a b c}, eq a b → eq b c → eq a c
  sum : ∀ {a b c d}, eq a b → eq c d → eq (add a c) (add b d)
  prod : ∀ {a b c d}, eq a b → eq c d → eq (mul a c) (mul b d)
  diff : ∀ {a b c d}, eq a b → eq c d → eq (sub a c) (sub b d)
  undo : ∀ a b, eq (sub (add a b) b) a
  empty : ∀ a, eq (add zero a) a
  absorb : ∀ a, eq (mul zero a) zero
  plus : ∀ a b, eq (add a b) (add b a)
  times : ∀ a b, eq (mul a b) (mul b a)
  assoc : ∀ a b c, eq (add (add a b) c) (add a (add b c))
  distribute : ∀ a b c, eq (mul (add a b) c) (add (mul a c) (mul b c))

abbrev Series (X : Type) := Nat → X
variable {X : Type} (r : Coeff X)

theorem finish (x : X) : r.eq (r.add x r.zero) x := r.trans (r.plus _ _) (r.empty _)

theorem rightZero (x : X) : r.eq (r.mul x r.zero) r.zero := r.trans (r.times _ _) (r.absorb _)

theorem rightDist (x y z : X) :
    r.eq (r.mul x (r.add y z)) (r.add (r.mul x y) (r.mul x z)) :=
  r.trans (r.times _ _) (r.trans (r.distribute _ _ _) (r.sum (r.times _ _) (r.times _ _)))

theorem interchange (x y z t : X) :
    r.eq (r.add (r.add x y) (r.add z t)) (r.add (r.add x z) (r.add y t)) :=
  r.trans (r.assoc _ _ _) (r.trans (r.sum (r.refl _)
    (r.trans (r.sym (r.assoc _ _ _)) (r.trans (r.sum (r.plus _ _) (r.refl _))
      (r.assoc _ _ _)))) (r.sym (r.assoc _ _ _)))

theorem middle (x y z t : X) :
    r.eq (r.sub (r.add (r.add x y) (r.add z t)) (r.add x t)) (r.add y z) :=
  r.trans (r.diff (r.trans (r.sum (r.plus _ _) (r.refl _)) (interchange r _ _ _ _))
    (r.refl _)) (r.undo _ _)

def Matches (p q : Series X) := ∀ i, r.eq (p i) (q i)
def rest (p : Series X) (i : Nat) := p (i+1)
def plus (p q : Series X) (i : Nat) := r.add (p i) (q i)
def minus (p q : Series X) (i : Nat) := r.sub (p i) (q i)
def push (p : Series X) : Series X
  | 0 => r.zero
  | n+1 => p n

def shift : Nat → Series X → Series X
  | 0, p => p
  | n+1, p => push r (shift n p)

def low : Nat → Series X → Series X
  | 0, _ => fun _ => r.zero
  | k+1, p => fun i => match i with
    | 0 => p 0
    | j+1 => low k (rest p) j

def high : Nat → Series X → Series X
  | 0, p => p
  | n+1, p => high n (rest p)

def join (k : Nat) (p q : Series X) := plus r p (shift r k q)

theorem padded (k : Nat) (p : Series X) :
    Matches r (join r k (low r k p) (high k p)) p := by
  induction k generalizing p with
  | zero => exact fun i => r.empty (p i)
  | succ k ih =>
    intro i
    cases i with
    | zero => exact finish r (p 0)
    | succ i => exact ih (rest p) i

theorem congrShift (k : Nat) {p q : Series X} (h : Matches r p q) :
    Matches r (shift r k p) (shift r k q) := by
  induction k with
  | zero => exact h
  | succ k ih =>
    intro i
    cases i with
    | zero => exact r.refl _
    | succ i => exact ih i

theorem addShift (k : Nat) (p q : Series X) :
    Matches r (shift r k (plus r p q)) (plus r (shift r k p) (shift r k q)) := by
  induction k with
  | zero => exact fun _ => r.refl _
  | succ k ih =>
    intro i
    cases i with
    | zero => exact r.sym (r.empty _)
    | succ i => exact ih i

/-- Head times coefficient n, followed by the sum over the remaining n positions. -/
def conv (p q : Series X) : Series X
  | 0 => r.mul (p 0) (q 0)
  | n+1 => r.add (r.mul (p 0) (q (n+1))) (conv (rest p) q n)

theorem congrConv {p q v w : Series X} (a : Matches r p v) (b : Matches r q w) :
    Matches r (conv r p q) (conv r v w) := by
  intro i
  induction i generalizing p v with
  | zero => exact r.prod (a 0) (b 0)
  | succ i ih =>
    exact r.sum (r.prod (a 0) (b (i+1)))
      (ih (p := rest p) (v := rest v) (fun j => a (j+1)))

theorem addLeft (p q w : Series X) :
    Matches r (conv r (plus r p q) w) (plus r (conv r p w) (conv r q w)) := by
  intro i
  induction i generalizing p q with
  | zero => exact r.distribute _ _ _
  | succ i ih =>
    exact r.trans (r.sum (r.distribute _ _ _) (ih (rest p) (rest q))) (interchange r _ _ _ _)

theorem addRight (p q w : Series X) :
    Matches r (conv r w (plus r p q)) (plus r (conv r w p) (conv r w q)) := by
  intro i
  induction i generalizing w with
  | zero => exact rightDist r _ _ _
  | succ i ih => exact r.trans (r.sum (rightDist r _ _ _) (ih (rest w))) (interchange r _ _ _ _)

theorem pushLeft (p q : Series X) :
    Matches r (conv r (push r p) q) (push r (conv r p q)) := by
  intro i
  cases i with
  | zero => exact r.absorb _
  | succ n => exact r.trans (r.sum (r.absorb _) (r.refl _)) (r.empty _)

theorem pushRight (p q : Series X) :
    Matches r (conv r p (push r q)) (push r (conv r p q)) := by
  intro i
  induction i generalizing p with
  | zero => exact rightZero r _
  | succ n ih =>
    refine r.trans (r.sum (r.refl _) (ih (rest p))) ?_
    cases n with
    | zero => exact finish r _
    | succ n => exact r.refl _

theorem delayLeft (k : Nat) (p q : Series X) :
    Matches r (conv r (shift r k p) q) (shift r k (conv r p q)) := by
  induction k with
  | zero => exact fun _ => r.refl _
  | succ k ih =>
    intro i
    exact r.trans (pushLeft r (shift r k p) q i) (congrShift r 1 ih i)

theorem delayRight (k : Nat) (p q : Series X) :
    Matches r (conv r p (shift r k q)) (shift r k (conv r p q)) := by
  induction k with
  | zero => exact fun _ => r.refl _
  | succ k ih =>
    intro i
    exact r.trans (pushRight r p (shift r k q) i) (congrShift r 1 ih i)

def combine (k : Nat) (first all last : Series X) :=
  join r k first (join r k (minus r all (plus r first last)) last)

theorem cross (a b c d f g h : Series X)
    (u : Matches r f (conv r a c)) (v : Matches r g (conv r (plus r a b) (plus r c d)))
    (w : Matches r h (conv r b d)) :
    Matches r (minus r g (plus r f h)) (plus r (conv r a d) (conv r b c)) := by
  intro i
  have e := r.trans (v i) (r.trans (addLeft r a b (plus r c d) i)
    (r.sum (addRight r c d a i) (addRight r c d b i)))
  exact r.trans (r.diff e (r.sum (u i) (w i))) (middle r _ _ _ _)

theorem overlap (k : Nat) (a b c d f g h : Series X)
    (u : Matches r f (conv r a c)) (v : Matches r g (conv r (plus r a b) (plus r c d)))
    (w : Matches r h (conv r b d)) :
    Matches r (combine r k f g h) (conv r (join r k a b) (join r k c d)) := by
  intro i
  have s := addLeft r a (shift r k b) (join r k c d) i
  have t := r.trans s (r.sum (addRight r c (shift r k d) a i)
    (addRight r c (shift r k d) (shift r k b) i))
  have e := r.trans t (r.trans (r.assoc _ _ _) (r.sum (r.refl _) (r.sym (r.assoc _ _ _))))
  apply r.sym
  refine r.trans e (r.sum (r.sym (u i)) ?_)
  apply r.sym
  refine r.trans (addShift r k (minus r g (plus r f h)) (shift r k h) i) (r.sum ?_ ?_)
  · exact r.trans (congrShift r k (cross r a b c d f g h u v w) i)
      (r.trans (addShift r k (conv r a d) (conv r b c) i)
        (r.sum (r.sym (delayRight r k a d i)) (r.sym (delayLeft r k b c i))))
  · exact r.trans (congrShift r k (congrShift r k w) i)
      (r.trans (congrShift r k (fun j => r.sym (delayRight r k b d j)) i)
        (r.sym (delayLeft r k b (shift r k d) i)))

theorem recombine (k : Nat) (p q f g h : Series X)
    (u : Matches r f (conv r (low r k p) (low r k q)))
    (v : Matches r g (conv r (plus r (low r k p) (high k p)) (plus r (low r k q) (high k q))))
    (w : Matches r h (conv r (high k p) (high k q))) :
    Matches r (combine r k f g h) (conv r p q) :=
  fun i => r.trans (overlap r k _ _ _ _ _ _ _ u v w i)
    (congrConv r (padded r k p) (padded r k q) i)

def fast : Nat → Series X → Series X → Series X
  | 0, p, q => conv r p q
  | k+1, p, q =>
    let n := 2^k
    combine r n (fast k (low r n p) (low r n q))
      (fast k (plus r (low r n p) (high n p)) (plus r (low r n q) (high n q)))
      (fast k (high n p) (high n q))

theorem correct (depth : Nat) (p q : Series X) :
    Matches r (fast r depth p q) (conv r p q) := by
  induction depth generalizing p q with
  | zero => exact fun _ => r.refl _
  | succ k ih =>
    rw [fast]
    exact recombine r (2^k) p q _ _ _ (ih _ _) (ih _ _) (ih _ _)

end NyeStack.Convolution
