import Zeta23.CCM.CodimOneMatrixCompletion

#check Zeta23.CCM.codimOneRealPairing_basisDiff
#print axioms Zeta23.CCM.codimOneRealPairing_basisDiff
#check Zeta23.CCM.codimOne_entry_identity_of_basisDiff
#print axioms Zeta23.CCM.codimOne_entry_identity_of_basisDiff
#check Zeta23.CCM.codimOneCompletionVector
#print axioms Zeta23.CCM.codimOneCompletionVector
#check Zeta23.CCM.codimOneMatrixCompletion_of_basisDiff
#print axioms Zeta23.CCM.codimOneMatrixCompletion_of_basisDiff
#check Zeta23.CCM.rank_codimOneMatrixCompletion_of_basisDiff_le_two
#print axioms Zeta23.CCM.rank_codimOneMatrixCompletion_of_basisDiff_le_two

run_cmd do
  let env ← Lean.getEnv
  for name in env.allImportedModuleNames do
    Lean.logInfo m!"P17B_IMPORT {name}"
