/-!
Write x = T - 1 and y = V - 1. Use the basis 1, x, y, x²/2, xy, y²/2
for the *negative* free energy on one patch. Formal differentiation
lowers a divided power, so no division is needed on coefficients. The
analytical interpretation requires a scalar field admitting these halves.
-/
namespace NyeStack.Potential
set_option genInjectivity false
variable {K : Type}

structure Line (K : Type) where
  base : K
  t : K
  v : K

structure Quad (K : Type) where
  constant : K
  t : K
  v : K
  tt : K
  tv : K
  vv : K

def entropy (f : Quad K) : Line K := ⟨f.t,f.tt,f.tv⟩
def pressure (f : Quad K) : Line K := ⟨f.v,f.tv,f.vv⟩
def reconstruct (c : K) (s p : Line K) : Quad K :=
  ⟨c,s.base,p.base,s.t,s.v,p.v⟩

def Fits (s p : Line K) (f : Quad K) := entropy f = s ∧ pressure f = p

theorem criterion (c : K) (s p : Line K) :
    (∃ f, f.constant = c ∧ Fits s p f) ↔ s.v = p.t := by
  constructor
  · rintro ⟨f,_,rfl,rfl⟩
    rfl
  · intro h
    refine ⟨reconstruct c s p,rfl,rfl,?_⟩
    change Line.mk p.base s.v p.v = p
    rw [h]

theorem unique (f : Quad K) (s p : Line K) (h : Fits s p f) :
    reconstruct f.constant s p = f := by
  rcases h with ⟨rfl,rfl⟩
  rfl

def eval (a m : K → K → K) (l : Line K) (x y : K) : K :=
  a l.base (a (m l.t x) (m l.v y))

theorem patch (a m : K → K → K) (s p : Line K) (f : Quad K) (h : Fits s p f)
    (x y : K) :
    eval a m (entropy f) x y = eval a m s x y ∧
    eval a m (pressure f) x y = eval a m p x y := by
  rw [h.1,h.2]
  exact ⟨rfl,rfl⟩

def heat : Line Int := ⟨1,1,1⟩
def force : Line Int := ⟨0,1,-2⟩

theorem examplePatch (c : Int) :
    ∃ f, f.constant = c ∧ Fits heat force f :=
  (criterion c heat force).mpr rfl

/-- u = 2x, w = 2y. Return four times the pressure. The drift adds
    x(x - 1). Its temperature derivative is 2x - 1. -/
def scaled (u w : Int) := 2 * eval Int.add Int.mul force u w
def drift (u w : Int) := scaled u w + u * (u-2)
def mixedError (u : Int) := u - 1

theorem nodes :
    drift 0 0 = scaled 0 0 ∧ drift 2 0 = scaled 2 0 ∧
    drift 1 0 = 1 ∧ scaled 1 0 = 2 ∧ drift 1 0 ≠ scaled 1 0 ∧
    mixedError 0 = -1 ∧ mixedError 1 = 0 ∧ mixedError 2 = 1 :=
  ⟨rfl,rfl,rfl,rfl,by decide,rfl,rfl,rfl⟩

theorem badSlope (c : Int) :
    ¬ ∃ f, f.constant = c ∧ Fits heat (Line.mk 0 0 (-2)) f := by
  intro h
  exact (by decide : (1:Int) ≠ 0) ((criterion c _ _).mp h)

end NyeStack.Potential
