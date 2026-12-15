module

public import PortableBernsteinCheck
public import Mathlib.LinearAlgebra.Matrix.Notation

@[expose] public section

namespace Encabulator.PortableBoundaryControls

open PortableFilter

def rows : Rows 2 1 := ![![2,1], ![-2,1]]
def boxes (s : ℚ) : Vec 2 := if s = 1 then ![1,0] else ![0,1]
def prices (_ : ℚ) : ℚ := 1
def atoms (s : ℚ) : Atoms := [(s,1)]

def endpoint : Bernstein.Certificate := ⟨0,1,[1],[1],.leaf [1]⟩
def loose : Bernstein.Certificate := ⟨0,0,[1],[1,0],.split (.leaf [1,1]) (.leaf [1,1])⟩

theorem contactControls :
    checkContacts rows [-1,1] 1 1 ![1,-1] boxes prices atoms none = true ∧
    checkContacts rows [-1,1] 1 1 ![1,-1] boxes prices (fun _ => atoms 1) none = false ∧
    checkContacts rows [-1,1] 1 1 ![1,-1] boxes prices (fun s => [(s,2)]) none = false ∧
    contact rows 1 1 1 ![1,0] [(1,2),(1,-1)] = false ∧
    contact rows 1 1 1 ![1,0] [(2,1/2),(0,1/2)] = false ∧
    -- A better normalized competitor outside the circle-positive feasible set.
    cost rows 1 ![1,-2] = 0 ∧ boundaryCheck ![(1 : ℚ),-2] none = false := by
  decide +kernel

theorem boundControls :
    checkBounds rows [-1,1] 1 1 1 ![1,-1] boxes prices atoms endpoint = true ∧
    checkBounds rows [-1,1] 1 1 2 ![1,0] boxes prices atoms loose = true ∧
    checkBounds rows [-1,1] 1 1 1 ![1,0] boxes prices atoms loose = false ∧
    checkBounds rows [-1,1] 1 0 2 ![1,0] boxes prices atoms loose = false ∧
    Bernstein.check ![(1 : ℚ),0,1] ⟨0,0,[0,1],[2],.leaf [2]⟩ = true ∧
    Bernstein.check ![(1 : ℚ),0,1] ⟨0,0,[1,1],[2],.leaf [2]⟩ = false ∧
    Bernstein.check ![(1 : ℚ),1] ⟨1,0,[1],[1],.leaf [1]⟩ = true ∧
    Bernstein.check ![(1 : ℚ),1] endpoint = false ∧
    Bernstein.covers [1,0] (-1) 1 (.split (.leaf [1,1]) (.leaf [1,2])) = false ∧
    Bernstein.covers [-1] (-1) 1 (.leaf [-1]) = false := by
  decide +kernel

end Encabulator.PortableBoundaryControls

#print axioms Encabulator.PortableBoundaryControls.contactControls
#print axioms Encabulator.PortableBoundaryControls.boundControls
