import PortableAffineCheck
import Mathlib.LinearAlgebra.Matrix.Notation

namespace Encabulator.PortableAffineControls

open Matrix PortableAffine

private def fixture (rhs value pivot : ℚ) (correction : Mat 2 1) : Bool :=
  check (diagonal ![2,2]) (Matrix.of ![![1,0]]) ![rhs] ![0,0] ![1,0] value
    (Matrix.of ![![0],![1]]) (Matrix.of ![![0,1]]) correction 1 1 ![pivot]

theorem controls :
    fixture 1 1 2 (Matrix.of ![![1],![0]]) = true ∧
    fixture 2 1 2 (Matrix.of ![![1],![0]]) = false ∧
    fixture 1 2 2 (Matrix.of ![![1],![0]]) = false ∧
    fixture 1 1 0 (Matrix.of ![![1],![0]]) = false ∧
    fixture 1 1 2 0 = false ∧
    -- Zero nullity is legitimate when the constraints fix the entire point.
    check (1 : Mat 1 1) 1 ![2] ![0] ![2] 2 (0 : Mat 1 0) 0 1 0 0 0 = true ∧
    -- An empty claimed basis must fail when an unconstrained direction remains.
    check (1 : Mat 1 1) (0 : Mat 0 1) 0 ![0] ![0] 0 (0 : Mat 1 0) 0 0 0 0 0 = false := by
  decide +kernel

end Encabulator.PortableAffineControls

#print axioms Encabulator.PortableAffineControls.controls
