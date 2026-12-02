import Zeta23.ExceptionalZero.ProbeGramNegativity

#check Zeta23.ExceptionalZero.gramDet
#print axioms Zeta23.ExceptionalZero.gramDet
#check Zeta23.ExceptionalZero.orthoWitness
#print axioms Zeta23.ExceptionalZero.orthoWitness
#check Zeta23.ExceptionalZero.pairBlock
#print axioms Zeta23.ExceptionalZero.pairBlock
#check Zeta23.ExceptionalZero.dotProduct_orthoWitness_left
#print axioms Zeta23.ExceptionalZero.dotProduct_orthoWitness_left
#check Zeta23.ExceptionalZero.dotProduct_orthoWitness_right
#print axioms Zeta23.ExceptionalZero.dotProduct_orthoWitness_right
#check Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness
#print axioms Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness
#check Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness_neg
#print axioms Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness_neg

run_cmd do
  let env ← Lean.getEnv
  for name in env.allImportedModuleNames do
    Lean.logInfo m!"P17A_IMPORT {name}"
