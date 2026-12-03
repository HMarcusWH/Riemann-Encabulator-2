import Zeta23.OPICAFollowup.ConfluentProfiles

#check Zeta23.OPICAFollowup.OPICAConfluentAudit.normalizedHermite_determinant
#print axioms Zeta23.OPICAFollowup.OPICAConfluentAudit.normalizedHermite_determinant
#check Zeta23.OPICAFollowup.OPICAConfluentAudit.coordinateHermite_determinant
#print axioms Zeta23.OPICAFollowup.OPICAConfluentAudit.coordinateHermite_determinant
#check Zeta23.OPICAFollowup.profile_jet_confluent_determinant
#print axioms Zeta23.OPICAFollowup.profile_jet_confluent_determinant

#check Zeta23.OPICAFollowup.OPICAConfluentAudit.hasseFunctional_eq_taylor_coeff
#print axioms Zeta23.OPICAFollowup.OPICAConfluentAudit.hasseFunctional_eq_taylor_coeff
#check Zeta23.OPICAFollowup.OPICAGroupedConfluent.grouped_gap_product
#print axioms Zeta23.OPICAFollowup.OPICAGroupedConfluent.grouped_gap_product

run_cmd do
  let env ← Lean.getEnv
  for name in env.allImportedModuleNames do
    Lean.logInfo m!"P19_IMPORT {name}"
