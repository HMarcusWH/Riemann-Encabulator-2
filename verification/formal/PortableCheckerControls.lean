import PortableLinearChecks
import PortableStoppingChecks
import PortableShiftedCheck
import PortableLDLCheck
import PortableSchurCheck
import PortableSOSCheck
import Mathlib.LinearAlgebra.Matrix.Notation

namespace Encabulator.PortableControls
open Matrix PortableLinear

theorem linearControls :
    checkInconsistency (Matrix.of ![![0]]) ![1] ![1] = true ∧
    checkInconsistency (Matrix.of ![![1]]) ![1] ![1] = false ∧
    checkInconsistency (0 : Mat 0 2) 0 0 = false ∧
    checkFarkas (Matrix.of ![![1]]) ![-1] ![1] = true ∧
    checkFarkas (Matrix.of ![![1]]) ![-1] ![-1] = false ∧
    checkOptimal (Matrix.of ![![1,1]]) ![1] ![1,2] ![1,0] ![1] 1 = true ∧
    checkOptimal (Matrix.of ![![1,1]]) ![1] ![1,2] ![1,0] ![2] 1 = false ∧
    checkOptimal (Matrix.of ![![1,1]]) ![1] ![1,2] ![1,0] ![1] 0 = false ∧
    checkUnbounded (Matrix.of ![![1,0]]) ![1] ![1,-1] ![1,0] ![0,1] = true ∧
    checkUnbounded (Matrix.of ![![1,0]]) ![1] ![1,-1] ![1,0] ![1,1] = false ∧
    checkUnbounded (Matrix.of ![![1,0]]) ![1] ![1,0] ![1,0] ![0,1] = false := by decide +kernel

open PortableStopping

private def tree : Tree := .fork (-1/2) (.leaf 3) (.fork 2 (.leaf 5) (.leaf 6))

theorem treeControls :
    checkCover 3 tree 1 (.both .stop .stop) = true ∧
    checkCover 3 tree 1 .stop = false ∧
    checkCover 2 tree 1 (.both .stop .stop) = false ∧
    checkPath 1 tree 1 (.right (.left .finish)) = true ∧
    checkPath 2 tree 1 (.right (.left .finish)) = false ∧
    checkPath 1 tree 0 (.right (.left .finish)) = false ∧
    checkPath 1 tree 1 (.right .finish) = false ∧
    checkCover 0 (.leaf 0) 4294967295 .stop = true := by decide +kernel

theorem shiftedControls :
    PortableShifted.check (Matrix.of ![![2]]) (Matrix.of ![![1]]) 1 = true ∧
    PortableShifted.check (Matrix.of ![![3]]) (Matrix.of ![![1]]) 1 = false ∧
    PortableShifted.check (Matrix.of ![![1]]) (Matrix.of ![![1]]) 0 = false := by decide +kernel

theorem ldlControls :
    PortableLDL.check (Matrix.of ![![1,2],![2,5]]) (Matrix.of ![![1,0],![2,1]]) ![1,1] = true ∧
    PortableLDL.check (Matrix.of ![![1,2],![2,4]]) (Matrix.of ![![1,0],![2,1]]) ![1,0] = false ∧
    PortableLDL.check (Matrix.of ![![2,1],![1,1]]) (Matrix.of ![![1,1],![0,1]]) ![1,1] = false ∧
    PortableLDL.check (Matrix.of ![![1,2],![2,6]]) (Matrix.of ![![1,0],![2,1]]) ![1,1] = false := by
  decide +kernel

theorem schurControls :
    PortableSchur.check (Matrix.of ![![0,1],![1,0]]) ![-1,1] (-2) (Matrix.of ![![1]]) ![0] ![1] (-1) = true ∧
    PortableSchur.check (Matrix.of ![![0,1],![1,0]]) ![-1,1] (-2) (Matrix.of ![![1]]) ![1] ![1] (-1) = false ∧
    PortableSchur.check (Matrix.of ![![0,0],![0,-2]]) ![0,1] (-2) (Matrix.of ![![1]]) ![0] ![0] 0 = false ∧
    PortableSchur.check (Matrix.of ![![0,1],![1,0]]) ![-1,1] (-1) (Matrix.of ![![1]]) ![0] ![1] (-1) = false ∧
    PortableSchur.check (Matrix.of ![![0,1],![1,0]]) ![-1,1] (-2) (Matrix.of ![![1]]) ![0] ![1] 1 = false := by
  decide +kernel

theorem sosControls :
    PortableSOS.check [5/2,1,1] [[1/2,1], [3/2]] = true ∧
    PortableSOS.check [5/2,2,1] [[1/2,1], [3/2]] = false ∧
    PortableSOS.check [0] [] = true ∧
    PortableSOS.check [0,0,1] [[0,1,0,0]] = true ∧
    PortableSOS.check [] [[1]] = false := by decide +kernel

end Encabulator.PortableControls

#print axioms Encabulator.PortableControls.linearControls
#print axioms Encabulator.PortableControls.treeControls
#print axioms Encabulator.PortableControls.shiftedControls
#print axioms Encabulator.PortableControls.ldlControls
#print axioms Encabulator.PortableControls.schurControls
#print axioms Encabulator.PortableControls.sosControls
