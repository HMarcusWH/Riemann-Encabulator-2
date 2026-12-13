import Std

namespace DifferenceGram
open Lean.Grind

-- Real and imaginary parts written as coordinates. No division is needed.
theorem overlap_gap {R : Type} [CommRing R] (x y a b : R) :
    (1 + x*x + y*y)*(1 + a*a + b*b)
    - (1 + x*a + y*b)^2 - (y*a - x*b)^2
    = (x-a)^2 + (y-b)^2 := by
  grind

theorem two_site {R : Type} [CommRing R] (u v x y : R) :
    (u*x + v*y)^2 - (u+v)*(u*x^2 + v*y^2) = -(u*v)*(x-y)^2 := by
  grind

#print axioms overlap_gap
#print axioms two_site
end DifferenceGram
