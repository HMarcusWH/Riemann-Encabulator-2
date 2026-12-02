import Zeta23.CCM.BoundaryFlatProjection

#check Zeta23.CCM.boundaryFlatCorrection
#print axioms Zeta23.CCM.boundaryFlatCorrection
#check Zeta23.CCM.centeredMoment_zero_boundaryFlatCorrection
#print axioms Zeta23.CCM.centeredMoment_zero_boundaryFlatCorrection
#check Zeta23.CCM.centeredMoment_one_boundaryFlatCorrection
#print axioms Zeta23.CCM.centeredMoment_one_boundaryFlatCorrection
#check Zeta23.CCM.centeredMoment_two_boundaryFlatCorrection
#print axioms Zeta23.CCM.centeredMoment_two_boundaryFlatCorrection
#check Zeta23.CCM.boundaryFlatProject_boundaryFlat
#print axioms Zeta23.CCM.boundaryFlatProject_boundaryFlat
#check Zeta23.CCM.boundaryFlatProject_idempotent
#print axioms Zeta23.CCM.boundaryFlatProject_idempotent

run_cmd do
  let env ← Lean.getEnv
  for name in env.allImportedModuleNames do
    Lean.logInfo m!"P19_IMPORT {name}"
