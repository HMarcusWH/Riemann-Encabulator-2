import PortableSpectralCheck
import Mathlib.LinearAlgebra.Matrix.Notation

namespace Encabulator.PortableSpectralControls

open Matrix PortableSpectral

private def fixture (complement ε η lower pivot : ℚ) : Bool :=
  check (diagonal ![-1/2,complement]) (diagonal ![1,0])
    (Matrix.of ![![1],![0]]) (Matrix.of ![![1,0]]) 1 ![pivot] lower ε η

theorem controls :
    fixture 0 1 0 (-1) (5/12) = true ∧
    fixture (-1/4) 1 (1/4) (-1) (5/12) = true ∧
    fixture (-100) 1 (1/4) (-1) (5/12) = false ∧
    fixture 0 1 (1/3) (-1) (5/12) = false ∧
    fixture 0 1 0 0 (5/12) = false ∧
    fixture 0 1 0 (-1) 0 = false := by
  decide +kernel

end Encabulator.PortableSpectralControls

#print axioms Encabulator.PortableSpectralControls.controls
