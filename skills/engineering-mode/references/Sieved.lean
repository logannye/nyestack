import PrimeParts
/-! Count from 11 inclusive. A survivor is a prime or a composite
avoiding the four divisors. The upper endpoint 121 is decisive. -/
namespace NyeStack.Sieved
set_option genInjectivity false
open Residue CommonFactor PrimeParts
variable {n d : Nat}

def Live (n : Nat) :=
  ¬ Divides 2 n ∧ ¬ Divides 3 n ∧ ¬ Divides 5 n ∧ ¬ Divides 7 n
def Extra (n : Nat) := Live n ∧ ¬Prime n
def keep (n : Nat) := decide (residue 2 n ≠ 0 ∧ residue 3 n ≠ 0 ∧
  residue 5 n ≠ 0 ∧ residue 7 n ≠ 0)
def count : Nat → Nat
  | 0 => 0
  | t+1 => if keep (11+t) then count t+1 else count t

inductive Counts (P : Nat → Prop) : Nat → Nat → Prop
  | start : Counts P 0 0
  | hit {t k} : Counts P t k → P (11+t) → Counts P (t+1) (k+1)
  | miss {t k} : Counts P t k → ¬P (11+t) → Counts P (t+1) k

theorem nonzero (p : 0 < d) : residue d n ≠ 0 ↔ ¬Divides d n :=
  ⟨fun h v => h ((exactly p).mp (dvdZero v)),fun v h => v (zeroDvd ((exactly p).mpr h))⟩

theorem reflect (n : Nat) : keep n = true ↔ Live n := by
  constructor
  · intro e
    obtain ⟨a,b,c,d⟩ := of_decide_eq_true e
    exact ⟨(nonzero (by decide : 0 < 2)).mp a,(nonzero (by decide : 0 < 3)).mp b,
      (nonzero (by decide : 0 < 5)).mp c,(nonzero (by decide : 0 < 7)).mp d⟩
  · rintro ⟨a,b,c,d⟩
    exact decide_eq_true ⟨(nonzero (by decide : 0 < 2)).mpr a,(nonzero (by decide : 0 < 3)).mpr b,
      (nonzero (by decide : 0 < 5)).mpr c,(nonzero (by decide : 0 < 7)).mpr d⟩

theorem survive (l : 11 ≤ n) (h : Prime n) : Live n :=
  ⟨h.2 2 (by decide) (Nat.lt_of_lt_of_le (by decide) l),
    h.2 3 (by decide) (Nat.lt_of_lt_of_le (by decide) l),
    h.2 5 (by decide) (Nat.lt_of_lt_of_le (by decide) l),
    h.2 7 (by decide) (Nat.lt_of_lt_of_le (by decide) l)⟩

theorem large (s : Live n) (h : 1 < d) (w : Divides d n) : 11 ≤ d := by
  have next (a : Nat) (l : a ≤ d) (z : ¬Divides a n) : a+1 ≤ d := by
    cases Nat.eq_or_lt_of_le l with
    | inl e => exact False.elim (z (e.symm ▸ w))
    | inr p => exact p
  have even (k : Nat) : ¬Divides (2*k) n := fun v => s.1 (factor ⟨k,rfl⟩ v)
  have l := next 3 (next 2 h s.1) s.2.1
  have m := next 5 (next 4 l (even 2)) s.2.2.1
  have t := next 7 (next 6 m (even 3)) s.2.2.2
  have u := next 9 (next 8 t (even 4)) (fun v => s.2.1 (factor ⟨3,rfl⟩ v))
  exact next 10 u (even 5)

theorem threshold (l : 11 ≤ n) (s : Extra n) : 121 ≤ n := by
  cases proper n n with
  | inr v => exact False.elim (s.2 ⟨Nat.lt_of_lt_of_le (by decide) l,v⟩)
  | inl v =>
    obtain ⟨d,a,b,e⟩ := v
    obtain ⟨k,h⟩ := e
    have high : 1 < k := by
      apply Nat.lt_of_not_ge
      intro z
      have q := Nat.mul_le_mul_left d z
      rw [← h,Nat.mul_one] at q
      exact Nat.not_le_of_lt b q
    have t := large s.1 a ⟨k,h⟩
    have u := large s.1 high ⟨d,h.trans (Nat.mul_comm _ _)⟩
    rw [h]
    exact Nat.mul_le_mul t u

theorem countStep (t : Nat) :
    count (t+1) = if keep (11+t) then count t+1 else count t := rfl

theorem advance (t : Nat) (h : Live (11+t)) : count (t+1) = count t+1 := by
  rw [countStep,(reflect _).mpr h]
  rfl

theorem stay (t : Nat) (h : ¬Live (11+t)) : count (t+1) = count t := by
  rw [countStep]
  split
  · next w => exact False.elim (h ((reflect _).mp w))
  · rfl

theorem account (t : Nat) :
    ∃ a b, Counts Prime t a ∧ Counts Extra t b ∧ count t = a+b := by
  induction t with
  | zero => exact ⟨0,0,.start,.start,rfl⟩
  | succ t ih =>
    obtain ⟨a,b,u,v,e⟩ := ih
    have l := Nat.le_add_right 11 t
    cases Decidable.em (keep (11+t) = true) with
    | inr h =>
      have no : ¬ Live (11+t) := fun z => h ((reflect _).mpr z)
      exact ⟨a,b,.miss u (fun z => no (survive l z)),.miss v (fun z => no z.1),(stay t no).trans e⟩
    | inl h =>
      have s := (reflect _).mp h
      cases proper (11+t) (11+t) with
      | inl k =>
        obtain ⟨d,g,r,w⟩ := k
        have no : ¬Prime (11+t) := fun z => z.2 d g r w
        exact ⟨a,b+1,.miss u no,.hit v ⟨s,no⟩,by rw [advance t s,e]; rfl⟩
      | inr k =>
        have p : Prime (11+t) := ⟨Nat.lt_of_lt_of_le (by decide) l,k⟩
        exact ⟨a+1,b,.hit u p,.miss v (fun z => z.2 p),by rw [advance t s,e,Nat.succ_add]⟩

theorem before (t : Nat) (small : t ≤ 110) : Counts Prime t (count t) := by
  induction t with
  | zero => exact .start
  | succ t ih =>
    have prev := ih (Nat.le_trans (Nat.le_succ _) small)
    have l := Nat.le_add_right 11 t
    have r : 11+t < 121 := Nat.add_lt_add_left (show t < 110 from small) 11
    cases Decidable.em (keep (11+t) = true) with
    | inl h =>
      have v := (reflect _).mp h
      rw [advance t v]
      apply Counts.hit prev
      cases proper (11+t) (11+t) with
      | inr z => exact ⟨Nat.lt_of_lt_of_le (by decide) l,z⟩
      | inl z =>
        obtain ⟨d,a,b,w⟩ := z
        exact False.elim (Nat.not_le_of_lt r (threshold l ⟨v,fun p => p.2 d a b w⟩))
    | inr h =>
      have no : ¬Live (11+t) := fun z => h ((reflect _).mpr z)
      rw [stay t no]
      exact .miss prev (fun p => no (survive l p))

theorem endpoint : Extra 121 :=
  ⟨(reflect 121).mp (by decide +kernel),fun z => z.2 11 (by decide) (by decide) ⟨11,rfl⟩⟩

theorem change : Counts Prime 110 26 ∧ Counts Prime 111 26 ∧ count 110 = 26 ∧ count 111 = 27 := by
  have e : count 110 = 26 := by decide +kernel
  have p := before 110 (Nat.le_refl _)
  rw [e] at p
  exact ⟨p,.miss p endpoint.2,e,(advance 110 endpoint.1).trans (congrArg (fun t : Nat => t+1) e)⟩

theorem origin {P : Nat → Prop} {t a : Nat} (h : Counts P t a) :
    t=0 → a=0 := by
  induction h with
  | start => exact fun _ => rfl
  | hit _ _ _ => exact fun e => False.elim (Nat.ne_of_lt (Nat.zero_lt_succ _) e.symm)
  | miss _ _ _ => exact fun e => False.elim (Nat.ne_of_lt (Nat.zero_lt_succ _) e.symm)

theorem last {P : Nat → Prop} {t a : Nat} (h : Counts P t a) (n : Nat) :
    t = n+1 → ∃ j, Counts P n j ∧ ((P (11+n) ∧ a = j+1) ∨ (¬P (11+n) ∧ a=j)) := by
  induction h with
  | start => exact fun e => False.elim (Nat.ne_of_lt (Nat.zero_lt_succ _) e)
  | hit u v _ =>
    intro e
    cases Nat.succ.inj e
    exact ⟨_,u,.inl ⟨v,rfl⟩⟩
  | miss u v _ =>
    intro e
    cases Nat.succ.inj e
    exact ⟨_,u,.inr ⟨v,rfl⟩⟩

theorem unique {P : Nat → Prop} {t a b : Nat} (h : Counts P t a) (w : Counts P t b) :
    a=b := by
  induction h generalizing b with
  | start => exact (origin w rfl).symm
  | hit _ v ih =>
    obtain ⟨_,u,q⟩ := last w _ rfl
    rcases q with ⟨_,e⟩|⟨z,_⟩
    · exact (congrArg Nat.succ (ih u)).trans e.symm
    · exact False.elim (z v)
  | miss _ z ih =>
    obtain ⟨_,u,q⟩ := last w _ rfl
    rcases q with ⟨v,_⟩|⟨_,e⟩
    · exact False.elim (z v)
    · exact (ih u).trans e.symm

theorem law (t a b : Nat) (u : Counts Prime t a) (v : Counts Extra t b) :
    count t = a+b := by
  obtain ⟨_,_,p,q,h⟩ := account t
  rw [unique u p,unique v q]
  exact h

theorem firstExtra : Counts Extra 110 0 ∧ Counts Extra 111 1 := by
  obtain ⟨_,b,p,q,_⟩ := account 110
  have e := law 110 26 b change.1 q
  have z := cancel 26 b 0 (e.symm.trans change.2.2.1)
  rw [z] at q
  exact ⟨q,.hit q endpoint⟩

end NyeStack.Sieved
