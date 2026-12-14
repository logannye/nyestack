namespace Attribution

abbrev Rows := List (Int × Int)

def represented (xs : Rows) : Int := (xs.map Prod.fst).sum
def descendants (xs : Rows) : Int := (xs.map Prod.snd).sum
def differences (xs : Rows) : Int := (xs.map fun x => x.2 - x.1).sum

theorem transmission (xs : Rows) :
    differences xs = descendants xs - represented xs := by
  induction xs with
  | nil => decide
  | cons x xs ih =>
    simp only [differences, descendants, represented, List.map_cons, List.sum_cons] at *
    rw [ih]
    symm
    apply Int.sub_eq_iff_eq_add.mpr
    rw [← Int.add_assoc, Int.add_right_comm _ _ x.1, Int.sub_add_cancel,
        Int.add_assoc, Int.sub_add_cancel]

def between (source : List Int) (xs : Rows) : Int :=
  (source.length : Int) * represented xs - (xs.length : Int) * source.sum

def within (source : List Int) (xs : Rows) : Int :=
  (source.length : Int) * differences xs

theorem price (source : List Int) (xs : Rows) :
    (source.length : Int) * descendants xs - (xs.length : Int) * source.sum =
      between source xs + within source xs := by
  unfold between within
  rw [transmission, Int.mul_sub]
  apply Int.sub_eq_iff_eq_add.mpr
  rw [Int.add_right_comm, Int.sub_add_cancel, Int.add_comm, Int.sub_add_cancel]

end Attribution

#print axioms Attribution.transmission
#print axioms Attribution.price
