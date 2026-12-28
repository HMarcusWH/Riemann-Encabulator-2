/-!
Coordinates for two restricted computations. The additive input is the
monoid of finite dimensions with direct sum. The second input is a pair of
verified reductions by elementary row additions and stabilization. This
file does not identify a general exact category with either presentation.
-/
namespace RE2.KCoordinates

abbrev Pair := Nat × Nat

def Balance (x y : Pair) : Prop := x.1 + y.2 = y.1 + x.2

abbrev Completed := Quot Balance

def value (x : Pair) : Int := (x.1 : Int) - x.2

theorem balance_iff (x y : Pair) : Balance x y ↔ value x = value y := by
  unfold Balance value
  omega

def dimension : Completed → Int :=
  Quot.lift value (fun x y h => (balance_iff x y).mp h)

def sectionOf (z : Int) : Completed := Quot.mk Balance (z.toNat, (-z).toNat)

theorem coordinates_right (z : Int) : dimension (sectionOf z) = z := by
  change (↑z.toNat : Int) - ↑(-z).toNat = z
  omega

theorem coordinates_left (x : Completed) : sectionOf (dimension x) = x := by
  refine Quot.inductionOn x ?_
  intro y
  apply Quot.sound
  apply (balance_iff _ _).mpr
  exact coordinates_right (value y)

/-- The group completion coordinate takes the exact-triple relation to
integer addition. The equality of dimensions is checked by explicit splitting. -/
theorem split_additive (a b c : Nat) (split : b = a+c) :
    dimension (Quot.mk Balance (b,0)) =
    dimension (Quot.mk Balance (a,0)) + dimension (Quot.mk Balance (c,0)) := by
  change ((b : Int)-0) = ((a : Int)-0) + ((c : Int)-0)
  omega

universe u v

/-- Reflexive symmetric transitive closure of elementary moves. These are
row additions and insertion of a trailing identity block for the field run. -/
inductive Stable {M : Type u} (step : M → M → Prop) : M → M → Prop where
  | move {a b} : step a b → Stable step a b
  | refl (a) : Stable step a a
  | symm {a b} : Stable step a b → Stable step b a
  | trans {a b c} : Stable step a b → Stable step b c → Stable step a c

variable {M : Type u} {C : Type v}

theorem invariant {step : M → M → Prop} (d : M → C)
    (preserve : ∀ a b, step a b → d a = d b) {a b : M}
    (chain : Stable step a b) : d a = d b := by
  induction chain with
  | move h => exact preserve _ _ h
  | refl _ => rfl
  | symm _ ih => exact ih.symm
  | trans _ _ left right => exact left.trans right

/-- No assumption that every matrix is reducible is needed for the two
submitted matrices. The verifier checks the two reduction witnesses. -/
theorem scalar_normal_forms {step : M → M → Prop} (d : M → C) (scalar : C → M)
    (preserve : ∀ a b, step a b → d a = d b) (a b : M)
    (left : Stable step a (scalar (d a))) (right : Stable step b (scalar (d b))) :
    Stable step a b ↔ d a = d b := by
  constructor
  · exact invariant d preserve
  · intro h
    rw [h] at left
    exact .trans left (.symm right)

#print axioms balance_iff
#print axioms coordinates_right
#print axioms coordinates_left
#print axioms split_additive
#print axioms invariant
#print axioms scalar_normal_forms
end RE2.KCoordinates
