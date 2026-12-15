module

public import PortableToeplitzCheck
public import Mathlib.LinearAlgebra.Matrix.Notation

@[expose] public section

namespace Encabulator.PortableToeplitzControls

open PortableFilter

/-- At the negative sign the residual last moment is -1 while the
diagonal is 1. Its supporting Chebyshev points satisfy T₄(x) = -1,
so restricting a search to rational nodes would miss this case. -/
def rows : Rows 2 4 := ![![2,0,0,0,1], ![-2,0,0,0,1]]

def boxes (s : ℚ) : Vec 2 := if s = 1 then ![1,0] else ![0,1]

def factor (s : ℚ) (i j : Fin 5) : ℚ :=
  if i = j then 1 else if i = 4 ∧ j = 0 then s else 0

def pivot (_ : ℚ) : Vec 5 := ![1,1,1,1,0]

def candidate (q : ℚ) (L : ℚ → Fin 5 → Vec 5) (D : ℚ → Vec 5) : Bool :=
  checkToeplitz rows [-1,1] 1 q ![1,0,0,0,-1] boxes L D none

theorem controls :
    candidate 1 factor pivot = true ∧
    candidate 2 factor pivot = false ∧
    candidate 1 (fun _ => factor 1) pivot = false ∧
    candidate 1 factor (fun _ => ![1,1,1,1,1]) = false ∧
    candidate 1 factor (fun _ => ![1,1,1,1,-1]) = false ∧
    toeplitz rows (-1) 1 (boxes 1) (factor (-1)) (pivot (-1)) = false ∧
    flat rows (-1) 1 (boxes (-1)) = false := by
  decide +kernel

theorem singular_lower_bound (s : ℚ) (hs : s ∈ [-1,1])
    (b : Fin 5 → ℝ) (hb : b 0 = 1)
    (hc : ∀ θ : ℝ, 0 ≤ ∑ j : Fin 5, b j * Real.cos (j.val * θ)) :
    1 ≤ realCost rows s b := by
  have h := checkToeplitz_sound rows [-1,1] 1 1 ![1,0,0,0,-1] boxes factor pivot none
    controls.1
  simpa only [Rat.cast_one] using (h.2.2.2.2 s hs).2 b hb hc

end Encabulator.PortableToeplitzControls

#print axioms Encabulator.PortableToeplitzControls.controls
#print axioms Encabulator.PortableToeplitzControls.singular_lower_bound
