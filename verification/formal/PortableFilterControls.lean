module

public import PortableFilterCheck
public import Mathlib.LinearAlgebra.Matrix.Notation

@[expose] public section

namespace Encabulator.PortableFilterControls

open PortableFilter

-- Both final rows are tied at the optimum a = (1, 1/2). Each sign uses
-- a distinct pair of strictly interior dual coefficients on the tied rows.
def rows : Rows 4 1 := ![![3/2,-1], ![-3/2,1], ![-1,2], ![1,-2]]

def boxes (t : ℚ) : Vec 4 :=
  if t = 1 then ![1,0,3/4,1/4] else ![0,1,1/4,3/4]

def runCheck (q : ℚ) (w : ℚ → Vec 4) (mode : Option ℕ) : Bool :=
  check rows [-1,1] 1 q ![1,1/2] w mode

theorem controls :
    runCheck 1 boxes none = true ∧
    runCheck 1 boxes (some 0) = true ∧
    runCheck 2 boxes none = false ∧
    -- A valid witness for the selected sign cannot cover the opposite sign.
    runCheck 1 (fun _ => boxes 1) none = false ∧
    -- Preserve the constant lower bound but spoil moment cancellation.
    runCheck 1 (fun t => if t = 1 then ![1,0,0,1/3] else boxes t) none = false ∧
    runCheck 1 (fun t => if t = 1 then ![1,0,2,3/2] else boxes t) none = false ∧
    check rows [-1] 1 1 ![1,1/2] boxes none = false ∧
    boundaryCheck ![(1 : ℚ),1,1/4] none = false ∧
    boundaryCheck ![(1 : ℚ),1,1/4] (some 0) = false ∧
    boundaryCheck ![(1 : ℚ),1,1/4] (some 3) = true ∧
    boundaryCheck ![(1 : ℚ),2] (some 3) = false := by
  decide +kernel

end Encabulator.PortableFilterControls

#print axioms Encabulator.PortableFilterControls.controls
