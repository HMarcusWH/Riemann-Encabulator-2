import { admitLinearProof, admitProof } from './admission.mjs';
import { MAX_DIMENSION } from './exact.mjs';
import { affineLeanWitness, ldlTransposeInverse } from './lean-affine-witness.mjs';
import { decodeProof, MAX_WIRE_BYTES, ProofError } from './verify.mjs';

const ZETA_COMMIT = '24895bed922d8a24ed8937c1cac56547260d4ddf';
const MATHLIB_COMMIT = '51e6992efd06126df61a496bebf8f49482a4e129';
const LEAN = {
  toolchain: 'leanprover/lean4:v4.33.0-rc2',
  commit: 'd8b18978322de05a8f3dba51ef03cf5461676c17',
};
const GRAM = {
  module: 'Zeta23.ExceptionalZero.ProbeGramNegativity',
  blob: 'ecc4b574a657c3e90331440a18cbfdefe32faa70',
  declarations: [
    'Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness',
    'Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness_neg',
  ],
};
const FACTOR = {
  module: 'Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness',
  blob: '85ff4116044517fa16079b2eb07c25f130f3fbc5',
  declarations: [
    'Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness.posDef_of_shifted_factor',
  ],
};
const SPECTRAL = {
  module: 'Zeta23.OPICARound4.ArithmeticFrontier.SourceColumnCore',
  blob: '6b475df818c67d8f094cbda3dc6c7d129dfda282',
  declarations: [
    'Zeta23.OPICARound4.ArithmeticFrontier.core_shift_certificate_of_columns',
  ],
};
const SPECTRAL_BRIDGE = {
  module: 'EncabulatorSpectralCore',
  theorem: 'Encabulator.SpectralCore.shift_bound',
};
const SPECTRAL_CHECKER = {
  module: 'EncabulatorSpectralReplay',
  predicate: 'Encabulator.SpectralReplay.check',
  theorem: 'Encabulator.SpectralReplay.sound',
  acceptance: 'EncabulatorConsumer.premiseAccepted',
};
const MATRIX_MULTIPLICATION = {
  repo: 'leanprover-community/mathlib4',
  module: 'Mathlib.Data.Matrix.Mul',
  blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
  declarations: ['Matrix.dotProduct_mulVec'],
};
const LP_BRIDGE = {
  module: 'EncabulatorLinearProgram',
  theorem: 'Encabulator.LinearProgram.farkas_infeasible',
};
const LINEAR_SYSTEM_BRIDGE = {
  module: 'EncabulatorLinearSystem',
  theorem: 'Encabulator.LinearSystem.inconsistent',
};
const AFFINE_QUADRATIC_BRIDGE = {
  module: 'EncabulatorAffineQuadratic',
  theorem: 'Encabulator.AffineQuadratic.strict_minimum',
};

function snapshot(bytes, label) {
  if (!(bytes instanceof Uint8Array)) throw new ProofError('INVALID_PROOF', `${label} must be bytes`);
  if (bytes.byteLength > MAX_WIRE_BYTES) throw new ProofError('RESOURCE_LIMIT', `${label} exceeds the wire size budget`);
  return Buffer.from(bytes);
}

// Only decimal digits and constructor-added punctuation may enter the Lean source.
function leanLiteral(value, type) {
  const match = /^(-?)(0|[1-9][0-9]*)(?:\/([1-9][0-9]*))?$/.exec(value);
  if (!match) throw new ProofError('INVALID_PROOF', 'invalid exact literal for Lean');
  const numerator = `(${match[1]}${match[2]} : ${type})`;
  return match[3] ? `(${numerator} / (${match[3]} : ${type}))` : numerator;
}

const real = value => leanLiteral(value, 'ℝ');
const rational = value => leanLiteral(value, 'ℚ');
const complex = value => `(${real(value)} : ℂ)`;
const vec = (values, literal) => `![${values.map(literal).join(', ')}]`;
const matrix = (values, literal) => `Matrix.of ${vec(values, row => vec(row, literal))}`;
const compactRational = value => value.includes('/') ? `(${value})` : value;
const GRAM_CHECKER = {
  module: 'EncabulatorSignedGram',
  predicate: 'Encabulator.SignedGram.check',
  theorem: 'Encabulator.SignedGram.check_sound',
  acceptance: 'EncabulatorConsumer.premiseAccepted',
};

function gramExpected(goal) {
  const n = goal.witness.length;
  return `import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Data.Complex.Basic

noncomputable section

open Matrix

namespace EncabulatorExpected

def targetMatrix : Matrix (Fin ${n}) (Fin ${n}) ℂ := ${matrix(goal.matrix, complex)}
def targetWitness : Fin ${n} → ℝ := ${vec(goal.witness, real)}
def targetValue : ℝ := ${real(goal.quadraticValue)}

def liftVector (w : Fin ${n} → ℝ) : Fin ${n} → ℂ := fun i => (w i : ℂ)

def energy (w : Fin ${n} → ℝ) : ℝ :=
  (star (liftVector w) ⬝ᵥ (targetMatrix *ᵥ liftVector w)).re

def Statement : Prop :=
  energy targetWitness = targetValue ∧ ¬ (∀ w : Fin ${n} → ℝ, 0 ≤ energy w)

end EncabulatorExpected
`;
}

function gramConsumer(n, left, right, coefficient, determinant) {
  return `import EncabulatorExpected
import ${GRAM.module}
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000

open Matrix Zeta23.ExceptionalZero EncabulatorExpected

namespace EncabulatorConsumer

private def leftVector : Fin ${n} → ℂ := liftVector ${vec(left, real)}
private def rightVector : Fin ${n} → ℂ := liftVector ${vec(right, real)}
private def weight : ℝ := ${real(coefficient)}
private def delta : ℝ := ${real(determinant)}

theorem checked : EncabulatorExpected.Statement := by
  have hx : star leftVector = leftVector := by
    funext i
    simp [leftVector, liftVector]
  have hy : star rightVector = rightVector := by
    funext i
    simp [rightVector, liftVector]
  have hc : 0 < weight := by norm_num [weight]
  have hd : gramDet leftVector rightVector = (delta : ℂ) := by
    norm_num [gramDet, leftVector, rightVector, liftVector, dotProduct, delta, Fin.sum_univ_succ]
  have hdne : gramDet leftVector rightVector ≠ 0 := by
    rw [hd]
    norm_num [delta]
  have hm : pairBlock weight leftVector rightVector = targetMatrix := by
    apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;>
      norm_num [pairBlock, weight, leftVector, rightVector, liftVector, targetMatrix, vecMulVec]
  have hw : orthoWitness leftVector rightVector = liftVector targetWitness := by
    funext i
    fin_cases i <;>
      norm_num [orthoWitness, leftVector, rightVector, liftVector, targetWitness,
        dotProduct, Fin.sum_univ_succ, Pi.sub_apply, Pi.smul_apply, smul_eq_mul]
  have hid := dotProduct_pairBlock_orthoWitness hx hy weight
  have hneg := dotProduct_pairBlock_orthoWitness_neg hx hy hc hdne
  refine ⟨?_, ?_⟩
  · unfold energy
    rw [← hw, ← hm, hid, hd]
    norm_num [weight, delta, targetValue]
  · intro nonnegative
    have h := nonnegative targetWitness
    unfold energy at h
    rw [← hw, ← hm] at h
    exact (not_lt_of_ge h) hneg

end EncabulatorConsumer

#print axioms EncabulatorConsumer.checked
`;
}

function gramCheckerConsumer(n, left, right, coefficient, determinant) {
  return `import EncabulatorExpected
import ${GRAM_CHECKER.module}
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000

open Matrix EncabulatorExpected
open Zeta23.ExceptionalZero
open Encabulator.SignedGram (Premises check check_sound block witness lift)

namespace EncabulatorConsumer

private def premises : Premises ${n} where
  left := ${vec(left, rational)}
  right := ${vec(right, rational)}
  weight := ${rational(coefficient)}
  determinant := ${rational(determinant)}

theorem premiseAccepted : check premises = true := by decide +kernel

theorem checked : EncabulatorExpected.Statement := by
  have hm : block premises = targetMatrix := by
    apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;>
      norm_num [block, pairBlock, premises, lift, targetMatrix, vecMulVec]
  have hw : witness premises = liftVector targetWitness := by
    funext i
    fin_cases i <;>
      norm_num [witness, orthoWitness, premises, lift, liftVector, targetWitness,
        dotProduct, Fin.sum_univ_succ, Pi.sub_apply, Pi.smul_apply, smul_eq_mul]
  have htarget (h := check_sound premises premiseAccepted) :
      energy targetWitness = targetValue ∧ energy targetWitness < 0 := by
    unfold energy
    rw [← hw, ← hm]
    change Encabulator.SignedGram.energy premises = targetValue ∧
      Encabulator.SignedGram.energy premises < 0
    refine ⟨?_, h.2⟩
    rw [h.1]
    norm_num [premises, targetValue]
  exact ⟨htarget.1, fun nonnegative => (not_lt_of_ge (nonnegative targetWitness)) htarget.2⟩

end EncabulatorConsumer

#print axioms ${GRAM_CHECKER.acceptance}
#print axioms EncabulatorConsumer.checked
`;
}

function factorExpected(goal) {
  const n = goal.matrix.length;
  return `import Mathlib.LinearAlgebra.Matrix.Notation
import ${FACTOR.module}

noncomputable section

open Matrix
open Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness

namespace EncabulatorExpected

def targetMatrix : Matrix (Fin ${n}) (Fin ${n}) ℝ := ${matrix(goal.matrix, real)}

def Statement : Prop :=
  targetMatrixᵀ = targetMatrix ∧ (∀ x : Fin ${n} → ℝ, x ≠ 0 → 0 < quad targetMatrix x)

end EncabulatorExpected
`;
}

function factorConsumer(n, factor, shift) {
  const m = factor[0].length;
  return `import EncabulatorExpected
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000

open Matrix EncabulatorExpected
open Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness

namespace EncabulatorConsumer

private def factor : Matrix (Fin ${n}) (Fin ${m}) ℝ := ${matrix(factor, real)}
private def shift : ℝ := ${real(shift)}

theorem checked : EncabulatorExpected.Statement := by
  have hτ : 0 < shift := by norm_num [shift]
  have hfro :
      froSq (targetMatrix - shift • (1 : Matrix (Fin ${n}) (Fin ${n}) ℝ) - factor * factorᵀ)
        < shift ^ 2 := by
    norm_num [froSq, targetMatrix, shift, factor, Matrix.sub_apply, Matrix.smul_apply,
      Matrix.one_apply, Matrix.mul_apply, Matrix.vecMul, Matrix.transpose_apply, dotProduct, Fin.sum_univ_succ]
  refine ⟨?_, ?_⟩
  · apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;> norm_num [targetMatrix, Matrix.transpose_apply]
  · intro x hx
    exact posDef_of_shifted_factor targetMatrix factor hτ hfro hx

end EncabulatorConsumer

#print axioms EncabulatorConsumer.checked
`;
}

function spectralExpected(goal, withChecker) {
  const n = goal.matrix.length;
  const target = withChecker
    ? `def targetRat : Matrix (Fin ${n}) (Fin ${n}) ℚ := ${matrix(goal.matrix, compactRational)}
def targetMatrix : Matrix (Fin ${n}) (Fin ${n}) ℂ := fun i j => (targetRat i j : ℂ)`
    : `def targetMatrix : Matrix (Fin ${n}) (Fin ${n}) ℂ := ${matrix(goal.matrix, complex)}`;
  return `import Mathlib.Analysis.Matrix.Hermitian
import Mathlib.LinearAlgebra.Matrix.Notation

noncomputable section

open Matrix

namespace EncabulatorExpected

${target}
def lowerBound : ℝ := ${real(goal.lowerBound)}
def Statement : Prop := targetMatrix.IsHermitian ∧
  ∀ x : EuclideanSpace ℂ (Fin ${n}),
    lowerBound * ‖x‖ ^ 2 ≤ (inner ℂ (targetMatrix.toEuclideanLin x) x).re

end EncabulatorExpected
`;
}

function spectralConsumer(n, core, epsilon, eta, ldl, withChecker) {
  const r = core.columns.length;
  const coreData = withChecker
    ? `private def columnsRat : Matrix (Fin ${n}) (Fin ${r}) ℚ := (${matrix(core.columns, compactRational)})ᵀ
private def coordinatesRat : Matrix (Fin ${r}) (Fin ${n}) ℚ := ${matrix(core.coordinates, compactRational)}
private def columns := Encabulator.SpectralReplay.lift columnsRat
private def coordinates := Encabulator.SpectralReplay.lift coordinatesRat
private def projector := columns * coordinates`
    : `private def columns : Matrix (Fin ${n}) (Fin ${r}) ℂ := (${matrix(core.columns, complex)})ᵀ
private def coordinates : Matrix (Fin ${r}) (Fin ${n}) ℂ := ${matrix(core.coordinates, complex)}
private def projector : Matrix (Fin ${n}) (Fin ${n}) ℂ := ${matrix(core.projector, complex)}`;
  const tolerance = withChecker
    ? `private def etaRat : ℚ := ${compactRational(eta)}
private def eta : ℝ := (etaRat : ℝ)

theorem premiseAccepted : ${SPECTRAL_CHECKER.predicate} targetRat columnsRat coordinatesRat etaRat = true := by
  decide +kernel`
    : `private def eta : ℝ := ${real(eta)}`;
  const premises = withChecker
    ? `  have checkedPremises := ${SPECTRAL_CHECKER.theorem} targetRat columnsRat coordinatesRat etaRat premiseAccepted
  have hH : targetMatrix.IsHermitian := checkedPremises.1
  have hP : projector = columns * coordinates := rfl
  have hη : 0 ≤ eta := by norm_num [eta, etaRat]
  have hbudget : eta ≤ epsilon / 4 := by norm_num [eta, etaRat, epsilon]
  have hleak : frobeniusSquared (targetMatrix - projector * targetMatrix) ≤ eta ^ 2 := checkedPremises.2`
    : `  have hH : targetMatrix.IsHermitian := by
    change targetMatrixᴴ = targetMatrix
    apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;> norm_num [targetMatrix, Matrix.conjTranspose_apply]
  have hP : projector = columns * coordinates := by
    apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;>
      norm_num [projector, columns, coordinates, Matrix.mul_apply, Fin.sum_univ_succ]
  have hη : 0 ≤ eta := by norm_num [eta]
  have hbudget : eta ≤ epsilon / 4 := by norm_num [eta, epsilon]
  have hleak : frobeniusSquared (targetMatrix - projector * targetMatrix) ≤ eta ^ 2 := by
    norm_num [frobeniusSquared, targetMatrix, projector, eta, Matrix.sub_apply, Matrix.mul_apply,
      Fin.sum_univ_succ]`;
  const foldedData = withChecker ? 'columnsRat, Encabulator.SpectralReplay.lift, targetRat, ' : '';
  return `import EncabulatorExpected
import ${SPECTRAL_BRIDGE.module}
${withChecker ? `import ${SPECTRAL_CHECKER.module}\n` : ''}import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 2000000
${withChecker ? 'set_option maxRecDepth 8192\n' : ''}
open Matrix EncabulatorExpected
open Encabulator.SpectralCore (frobeniusSquared shift_bound)
open scoped ComplexOrder BigOperators

namespace EncabulatorConsumer

${coreData}
private def factor : Matrix (Fin ${r}) (Fin ${r}) ℂ := ${matrix(ldl.lower, complex)}
private def pivots : Fin ${r} → ℂ := ${vec(ldl.diagonal, complex)}
private def epsilon : ℝ := ${real(epsilon)}
${tolerance}

theorem checked : EncabulatorExpected.Statement := by
${premises}
  have heq : columnsᴴ * targetMatrix * columns +
      ((11 * epsilon / 12 : ℝ) : ℂ) • (columnsᴴ * columns) = factor * diagonal pivots * factorᴴ := by
    apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;>
      norm_num [${foldedData}columns, targetMatrix, epsilon, factor, pivots, Matrix.add_apply,
        Matrix.smul_apply, Matrix.mul_apply, Matrix.conjTranspose_apply, Matrix.transpose_apply,
        Matrix.diagonal_apply, Matrix.vecMul, dotProduct, Fin.sum_univ_succ] <;> ring
  have hdiag : (diagonal pivots).PosSemidef := by
    apply Matrix.PosSemidef.diagonal
    intro i
    fin_cases i <;> norm_num [pivots, Complex.nonneg_iff]
  have hcore := hdiag.mul_mul_conjTranspose_same factor
  rw [← heq] at hcore
  have htarget : lowerBound = -epsilon := by norm_num [lowerBound, epsilon]
  refine ⟨hH, ?_⟩
  intro x
  rw [htarget]
  exact shift_bound targetMatrix projector columns coordinates hH hP hη hbudget hleak hcore x

end EncabulatorConsumer

#print axioms ${SPECTRAL_BRIDGE.theorem}
${withChecker ? `#print axioms ${SPECTRAL_CHECKER.theorem}\n#print axioms ${SPECTRAL_CHECKER.acceptance}\n` : ''}#print axioms EncabulatorConsumer.checked
`;
}

function linearInfeasibleExpected(problem) {
  const n = problem.objective.length;
  const m = problem.rhs.length;
  return `import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic
import Mathlib.LinearAlgebra.Matrix.Notation

noncomputable section

open Matrix

namespace EncabulatorExpected

def objective : Fin ${n} → ℝ := ${vec(problem.objective, real)}
def constraints : Matrix (Fin ${m}) (Fin ${n}) ℝ := ${matrix(problem.constraints, real)}
def rhs : Fin ${m} → ℝ := ${vec(problem.rhs, real)}
def Statement : Prop := ¬ ∃ x : Fin ${n} → ℝ, (∀ j, 0 ≤ x j) ∧ constraints *ᵥ x = rhs

end EncabulatorExpected
`;
}

function linearInfeasibleConsumer(variables, dual) {
  return `import EncabulatorExpected
import ${LP_BRIDGE.module}
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000

open Matrix EncabulatorExpected

namespace EncabulatorConsumer

private def multiplier : Fin ${dual.length} → ℝ := ${vec(dual, real)}

theorem checked : EncabulatorExpected.Statement := by
  have hdual (j : Fin ${variables}) : 0 ≤ (multiplier ᵥ* constraints) j := by
    fin_cases j
    all_goals norm_num [multiplier, constraints, Matrix.vecMul, dotProduct, Fin.sum_univ_succ]
  have hneg : multiplier ⬝ᵥ rhs < 0 := by
    norm_num [multiplier, rhs, dotProduct, Fin.sum_univ_succ]
  exact Encabulator.LinearProgram.farkas_infeasible constraints rhs multiplier hdual hneg

end EncabulatorConsumer

#print axioms ${LP_BRIDGE.theorem}
#print axioms EncabulatorConsumer.checked
`;
}

function linearBoundSources(rule, goal, witness) {
  const { problem } = goal;
  const n = problem.objective.length;
  const m = problem.rhs.length;
  const optimal = witness.kind === 'optimal';
  const bridge = {
    module: 'EncabulatorLinearProgramBounds',
    theorem: optimal ? 'Encabulator.LinearProgramBounds.dual_bound' : 'Encabulator.LinearProgramBounds.unbounded_below',
  };
  const statement = optimal ? `def targetPoint : Fin ${n} → ℝ := ${vec(goal.point, real)}
def targetValue : ℝ := ${real(goal.value)}
def Statement : Prop :=
  (∀ j, 0 ≤ targetPoint j) ∧ constraints *ᵥ targetPoint = rhs ∧ objective ⬝ᵥ targetPoint = targetValue ∧
    ∀ q : Fin ${n} → ℝ, (∀ j, 0 ≤ q j) → constraints *ᵥ q = rhs → targetValue ≤ objective ⬝ᵥ q`
    : `def Statement : Prop :=
  ∀ B : ℝ, ∃ q : Fin ${n} → ℝ, (∀ j, 0 ≤ q j) ∧ constraints *ᵥ q = rhs ∧ objective ⬝ᵥ q < B`;
  const expected = `import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic
import Mathlib.LinearAlgebra.Matrix.Notation

noncomputable section
open Matrix

namespace EncabulatorExpected

def objective : Fin ${n} → ℝ := ${vec(problem.objective, real)}
def constraints : Matrix (Fin ${m}) (Fin ${n}) ℝ := ${matrix(problem.constraints, real)}
def rhs : Fin ${m} → ℝ := ${vec(problem.rhs, real)}
${statement}

end EncabulatorExpected
`;
  const certificate = optimal ? `private def dual : Fin ${m} → ℝ := ${vec(witness.dual, real)}`
    : `private def ray : Fin ${n} → ℝ := ${vec(witness.ray, real)}`;
  const finish = optimal ? `  have hdual (j : Fin ${n}) : (dual ᵥ* constraints) j ≤ objective j := by
    fin_cases j
    all_goals norm_num [dual, constraints, objective, vecMul, dotProduct, Fin.sum_univ_succ]
  have hdualValue : dual ⬝ᵥ rhs = targetValue := by
    norm_num [dual, rhs, targetValue, dotProduct, Fin.sum_univ_succ]
  have hcost : objective ⬝ᵥ primal = targetValue := by
    norm_num [objective, primal, targetValue, dotProduct, Fin.sum_univ_succ]
  have hpoint : targetPoint = primal := rfl
  exact ⟨hpoint ▸ hx, hpoint ▸ hAx, hpoint ▸ hcost,
    dual_bound constraints rhs dual objective targetValue hdual hdualValue⟩`
    : `  have hd (j : Fin ${n}) : 0 ≤ ray j := by
    fin_cases j
    all_goals norm_num [ray]
  have hAd : constraints *ᵥ ray = 0 := by
    funext i
    fin_cases i${m ? '\n    all_goals norm_num [constraints, ray, mulVec, dotProduct, Fin.sum_univ_succ]' : ''}
  have himprove : objective ⬝ᵥ ray < 0 := by
    norm_num [objective, ray, dotProduct, Fin.sum_univ_succ]
  exact unbounded_below constraints rhs objective primal ray hx hAx hd hAd himprove`;
  const consumer = `import EncabulatorExpected
import EncabulatorLinearProgramBounds
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000
open Matrix EncabulatorExpected Encabulator.LinearProgramBounds

namespace EncabulatorConsumer

private def primal : Fin ${n} → ℝ := ${vec(witness.primal, real)}
${certificate}

theorem checked : EncabulatorExpected.Statement := by
  have hx (j : Fin ${n}) : 0 ≤ primal j := by
    fin_cases j
    all_goals norm_num [primal]
  have hAx : constraints *ᵥ primal = rhs := by
    funext i
    fin_cases i${m ? '\n    all_goals norm_num [constraints, primal, rhs, mulVec, dotProduct, Fin.sum_univ_succ]' : ''}
${finish}

end EncabulatorConsumer

#print axioms ${bridge.theorem}
#print axioms EncabulatorConsumer.checked
`;
  const theorem = optimal ? MATRIX_MULTIPLICATION : {
    ...MATRIX_MULTIPLICATION,
    declarations: ['Matrix.mulVec_add', 'Matrix.mulVec_smul', 'dotProduct_add', 'dotProduct_smul'],
  };
  return { rule, theorem, bridge, expected, consumer };
}

const SCHUR_BRIDGE = {
  module: 'EncabulatorSingularSchur',
  theorem: 'Encabulator.SingularSchur.resonant_energy',
};

function schurConsumer({ predecessorLdl, kernel, scale }) {
  const n = kernel.length;
  const size = n + 1;
  const shell = [...Array(n).fill('0'), '1'];
  return `import EncabulatorExpected
import EncabulatorSingularSchur
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000

open Matrix EncabulatorExpected Encabulator.SingularSchur

namespace EncabulatorConsumer

private def predecessor : Matrix (Fin ${n}) (Fin ${n}) ℝ :=
  fun i j => (targetMatrix i.castSucc j.castSucc).re
private def lower : Matrix (Fin ${n}) (Fin ${n}) ℝ := ${matrix(predecessorLdl.lower, real)}
private def pivots : Fin ${n} → ℝ := ${vec(predecessorLdl.diagonal, real)}
private def k : Fin ${size} → ℂ := ${vec([...kernel, '0'], complex)}
private def e : Fin ${size} → ℂ := ${vec(shell, complex)}
private def scale : ℂ := ${complex(scale)}
private def coupling : ℂ := e ⬝ᵥ (targetMatrix *ᵥ k)

theorem predecessor_checked : predecessor.PosSemidef := by
  apply predecessor_psd predecessor lower pivots
  · apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;>
      norm_num [predecessor, targetMatrix, lower, pivots, diagonal_apply, Matrix.mul_apply,
        transpose_apply, vecMul, dotProduct, Fin.sum_univ_succ]
  · intro i
    fin_cases i <;> norm_num [pivots]

theorem coupling_checked : coupling ≠ 0 := by
  norm_num [coupling, targetMatrix, k, e, mulVec, dotProduct, Fin.sum_univ_succ]

theorem checked : EncabulatorExpected.Statement := by
  have hsym : targetMatrixᵀ = targetMatrix := by
    apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;> norm_num [targetMatrix, transpose_apply]
  have hk : targetMatrix *ᵥ k = coupling • e := by
    funext i
    fin_cases i <;> norm_num [coupling, targetMatrix, k, e, mulVec, dotProduct,
      Pi.smul_apply, smul_eq_mul, Fin.sum_univ_succ]
  have hke : k ⬝ᵥ e = 0 := by norm_num [k, e, dotProduct, Fin.sum_univ_succ]
  have hee : e ⬝ᵥ e = 1 := by norm_num [e, dotProduct, Fin.sum_univ_succ]
  have hw : liftVector targetWitness = scale • k + e := by
    funext i
    fin_cases i <;> norm_num [liftVector, targetWitness, k, e, scale,
      Pi.add_apply, Pi.smul_apply, smul_eq_mul]
  have hfixed : star (liftVector targetWitness) = liftVector targetWitness := by
    funext i
    simp [liftVector]
  have hv : energy targetWitness = targetValue := by
    unfold energy
    rw [hfixed, resonant_energy targetMatrix k e _ scale coupling hsym hk hke hee hw]
    norm_num [targetMatrix, e, k, scale, coupling, targetValue, mulVec, dotProduct, Fin.sum_univ_succ]
  refine ⟨hv, fun h => ?_⟩
  have hn := h targetWitness
  rw [hv] at hn
  norm_num [targetValue] at hn

end EncabulatorConsumer

#print axioms ${SCHUR_BRIDGE.theorem}
#print axioms EncabulatorConsumer.predecessor_checked
#print axioms EncabulatorConsumer.coupling_checked
#print axioms EncabulatorConsumer.checked
`;
}

// Past the version 1 dimension the vector literals nest deeper than Lean's default.
const wide = (rows, columns) => Math.max(rows, columns) > MAX_DIMENSION;
const RECURSION = 'set_option maxRecDepth 100000\n';

function linearSystemExpected(system) {
  const n = system.variables;
  const m = system.rhs.length;
  return `import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic
import Mathlib.LinearAlgebra.Matrix.Notation

noncomputable section
${wide(m, n) ? RECURSION : ''}
open Matrix

namespace EncabulatorExpected

def inputMatrix : Matrix (Fin ${m}) (Fin ${n}) ℝ := ${matrix(system.matrix, real)}
def rhs : Fin ${m} → ℝ := ${vec(system.rhs, real)}
def Statement : Prop := ¬ ∃ x : Fin ${n} → ℝ, inputMatrix *ᵥ x = rhs

end EncabulatorExpected
`;
}

// A wide obstruction is a short combination of rows: write y as a sum of
// Pi.single terms, extract each used row by reduction and add the literal rows.
function wideLinearSystemConsumer(left, rows, rhs) {
  const used = left.map((value, index) => [index, value]).filter(([, value]) => value !== '0');
  const multiplier = used.map(([index, value]) => `Pi.single ${index} ${real(value)}`).join(' + ');
  const extracted = used.flatMap(([index]) => [
    `  have row${index} : inputMatrix ${index} = ${vec(rows[index], real)} := rfl`,
    `  have rhs${index} : rhs ${index} = ${real(rhs[index])} := rfl`,
  ]);
  return `import EncabulatorExpected
import ${LINEAR_SYSTEM_BRIDGE.module}
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 4000000
set_option linter.unusedTactic false
${RECURSION}
open Matrix EncabulatorExpected

namespace EncabulatorConsumer

private def multiplier : Fin ${left.length} → ℝ := ${multiplier}

private theorem singleRow (i : Fin ${left.length}) (c : ℝ) :
    Pi.single i c ᵥ* inputMatrix = c • inputMatrix i := by
  funext j
  simp [Matrix.vecMul, dotProduct, Pi.single_apply]

private theorem singleDot (i : Fin ${left.length}) (c : ℝ) : Pi.single i c ⬝ᵥ rhs = c * rhs i := by
  simp [dotProduct, Pi.single_apply]

theorem checked : EncabulatorExpected.Statement := by
${extracted.join('\n')}
  have hleft : multiplier ᵥ* inputMatrix = 0 := by
    simp only [multiplier, add_vecMul, singleRow, ${used.map(([index]) => `row${index}`).join(', ')}]
    simp only [Matrix.smul_cons, Matrix.smul_empty, Matrix.cons_add_cons, Matrix.empty_add_empty]
    norm_num
    all_goals exact Subsingleton.elim _ _
  have hrhs : multiplier ⬝ᵥ rhs ≠ 0 := by
    simp only [multiplier, add_dotProduct, singleDot, ${used.map(([index]) => `rhs${index}`).join(', ')}]
    norm_num
  exact Encabulator.LinearSystem.inconsistent inputMatrix rhs multiplier hleft hrhs

end EncabulatorConsumer

#print axioms ${LINEAR_SYSTEM_BRIDGE.theorem}
#print axioms EncabulatorConsumer.checked
`;
}

function linearSystemConsumer(variables, left) {
  const normalizeColumns = variables === 0 ? '' :
    '\n    all_goals norm_num [multiplier, inputMatrix, Matrix.vecMul, dotProduct, Fin.sum_univ_succ]';
  return `import EncabulatorExpected
import ${LINEAR_SYSTEM_BRIDGE.module}
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 1000000

open Matrix EncabulatorExpected

namespace EncabulatorConsumer

private def multiplier : Fin ${left.length} → ℝ := ${vec(left, real)}

theorem checked : EncabulatorExpected.Statement := by
  have hleft : multiplier ᵥ* inputMatrix = 0 := by
    funext j
    fin_cases j${normalizeColumns}
  have hrhs : multiplier ⬝ᵥ rhs ≠ 0 := by
    norm_num [multiplier, rhs, dotProduct, Fin.sum_univ_succ]
  exact Encabulator.LinearSystem.inconsistent inputMatrix rhs multiplier hleft hrhs

end EncabulatorConsumer

#print axioms ${LINEAR_SYSTEM_BRIDGE.theorem}
#print axioms EncabulatorConsumer.checked
`;
}

function affineExpected(goal) {
  const { hessian, linear, constraints, rhs } = goal.problem;
  const n = hessian.length;
  const m = constraints.length;
  return `import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic
import Mathlib.LinearAlgebra.Matrix.Notation

noncomputable section

open Matrix

namespace EncabulatorExpected

def hessian : Matrix (Fin ${n}) (Fin ${n}) ℝ := ${matrix(hessian, real)}
def linear : Fin ${n} → ℝ := ${vec(linear, real)}
def constraints : Matrix (Fin ${m}) (Fin ${n}) ℝ := ${matrix(constraints, real)}
def rhs : Fin ${m} → ℝ := ${vec(rhs, real)}
def targetPoint : Fin ${n} → ℝ := ${vec(goal.point, real)}
def targetValue : ℝ := ${real(goal.value)}
def objective (x : Fin ${n} → ℝ) : ℝ := (x ⬝ᵥ (hessian *ᵥ x)) / 2 + linear ⬝ᵥ x

def Statement : Prop :=
  constraints *ᵥ targetPoint = rhs ∧ objective targetPoint = targetValue ∧
    ∀ x : Fin ${n} → ℝ, constraints *ᵥ x = rhs → x ≠ targetPoint → objective targetPoint < objective x

end EncabulatorExpected
`;
}

function affineConsumer(problem, basis, ldl) {
  const n = problem.hessian.length;
  const m = problem.constraints.length;
  const r = basis.columns.length;
  const { coordinates, residual, lowerInverse } = affineLeanWitness(problem, basis, ldl);
  return `import EncabulatorExpected
import ${AFFINE_QUADRATIC_BRIDGE.module}
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 4000000

open Matrix EncabulatorExpected
open Encabulator.AffineQuadratic (positive_of_ldl strict_minimum)

namespace EncabulatorConsumer

private def columns : Matrix (Fin ${n}) (Fin ${r}) ℝ := (${matrix(basis.columns, real)})ᵀ
private def coordinates : Matrix (Fin ${r}) (Fin ${n}) ℝ := ${matrix(coordinates, real)}
private def correction : Matrix (Fin ${n}) (Fin ${m}) ℝ := ${matrix(residual, real)}
private def lower : Matrix (Fin ${r}) (Fin ${r}) ℝ := ${matrix(ldl.lower, real)}
private def leftInverse : Matrix (Fin ${r}) (Fin ${r}) ℝ := ${matrix(lowerInverse, real)}
private def pivots : Fin ${r} → ℝ := ${vec(ldl.diagonal, real)}

theorem checked : EncabulatorExpected.Statement := by
  have hsym : hessianᵀ = hessian := by
    apply Matrix.ext
    intro i j
    fin_cases i
    all_goals fin_cases j
    all_goals norm_num [hessian, Matrix.transpose_apply]
  have hfeasible : constraints *ᵥ targetPoint = rhs := by
    funext i
    fin_cases i${m > 0 ? '\n    all_goals norm_num [constraints, targetPoint, rhs, Matrix.mulVec, dotProduct, Fin.sum_univ_succ]' : ''}
  have hspan : columns * coordinates + correction * constraints = 1 := by
    apply Matrix.ext
    intro i j
    fin_cases i
    all_goals fin_cases j
    all_goals norm_num [columns, coordinates, correction, constraints, Matrix.add_apply,
      Matrix.transpose_apply, Matrix.one_apply, Matrix.mul_apply, Fin.sum_univ_succ]
  have hstationary : columnsᵀ *ᵥ (hessian *ᵥ targetPoint + linear) = 0 := by
    funext i
    fin_cases i${r > 0 ? `
    all_goals norm_num [columns, hessian, targetPoint, linear, Matrix.mulVec, Matrix.transpose_apply,
      Pi.add_apply, dotProduct, Fin.sum_univ_succ]` : ''}
  have hfactor : columnsᵀ * hessian * columns = lower * diagonal pivots * lowerᵀ := by
    apply Matrix.ext
    intro i j
    fin_cases i${r > 0 ? `
    all_goals fin_cases j
    all_goals norm_num [columns, hessian, lower, pivots, Matrix.transpose_apply,
      Matrix.diagonal_apply, Matrix.mul_apply, Matrix.vecMul, dotProduct, Fin.sum_univ_succ]` : ''}
  have hinverse : leftInverse * lowerᵀ = 1 := by
    apply Matrix.ext
    intro i j
    fin_cases i${r > 0 ? `
    all_goals fin_cases j
    all_goals norm_num [leftInverse, lower, Matrix.transpose_apply, Matrix.one_apply, Matrix.mul_apply,
      Fin.sum_univ_succ]` : ''}
  have hpivots (i : Fin ${r}) : 0 < pivots i := by
    fin_cases i${r > 0 ? '\n    all_goals norm_num [pivots]' : ''}
  have hpositive := positive_of_ldl _ lower leftInverse pivots hfactor hinverse hpivots
  have hvalue : objective targetPoint = targetValue := by
    norm_num [objective, targetPoint, targetValue, hessian, linear,
      Matrix.mulVec, dotProduct, Fin.sum_univ_succ]
  exact ⟨hfeasible, hvalue, strict_minimum hessian constraints columns coordinates correction
    rhs linear targetPoint hsym hfeasible hspan hstationary hpositive⟩

end EncabulatorConsumer

#print axioms ${AFFINE_QUADRATIC_BRIDGE.theorem}
#print axioms EncabulatorConsumer.checked
`;
}

function ldlConsumer(n, ldl) {
  const inverse = ldlTransposeInverse(ldl.lower);
  return `import EncabulatorExpected
import EncabulatorAffineQuadratic
import Mathlib.Tactic.NormNum

noncomputable section
set_option maxHeartbeats 4000000
open Matrix EncabulatorExpected
open ${FACTOR.module}
namespace EncabulatorConsumer

private def lower : Matrix (Fin ${n}) (Fin ${n}) ℝ := ${matrix(ldl.lower, real)}
private def leftInverse : Matrix (Fin ${n}) (Fin ${n}) ℝ := ${matrix(inverse, real)}
private def pivots : Fin ${n} → ℝ := ${vec(ldl.diagonal, real)}

theorem checked : EncabulatorExpected.Statement := by
  have hfactor : targetMatrix = lower * diagonal pivots * lowerᵀ := by
    ext i j
    fin_cases i <;> fin_cases j <;> norm_num [targetMatrix, lower, pivots, Matrix.diagonal_apply,
      Matrix.transpose_apply, Matrix.mul_apply, Matrix.vecMul, dotProduct, Fin.sum_univ_succ]
  have hinverse : leftInverse * lowerᵀ = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;> norm_num [leftInverse, lower, Matrix.transpose_apply,
      Matrix.one_apply, Matrix.mul_apply, Fin.sum_univ_succ]
  have hpivots (i : Fin ${n}) : 0 < pivots i := by
    fin_cases i <;> norm_num [pivots]
  have hpos := Encabulator.AffineQuadratic.positive_of_ldl _ lower leftInverse pivots hfactor hinverse hpivots
  constructor
  · apply Matrix.ext
    intro i j
    fin_cases i <;> fin_cases j <;> norm_num [targetMatrix, Matrix.transpose_apply]
  · intro x hx
    simpa only [quad, star_trivial, Matrix.mulVec, dotProduct, Finset.mul_sum, mul_assoc]
      using hpos.dotProduct_mulVec_pos hx

end EncabulatorConsumer
#print axioms Encabulator.AffineQuadratic.positive_of_ldl
#print axioms EncabulatorConsumer.checked
`;
}

const stoppingModule = 'Zeta23.OPICARound6.PrimeFactorPaths.StoppingAlgebra';

function stoppingExpected(goal) {
  const { nodes, limit, delay } = goal.problem;
  // Children always follow their parent in the admitted wire format.
  const definitions = nodes.map((node, i) => {
    const children = node.kind === 'fork' ? ` node${node.left} node${node.right}` : '';
    return `def node${i} : Observations := .${node.kind} ${real(node.cost)}${children}`;
  }).reverse();
  const cover = goal.type === 'stoppingCoverExists';
  return `import ${stoppingModule}

noncomputable section
open ${stoppingModule}
namespace EncabulatorExpected

${definitions.join('\n')}
def limit : ℝ := ${real(limit)}
def delay : ℕ := ${delay}
def Statement : Prop :=
  node0.${cover ? 'canCover' : 'hasHighPath'} limit delay ∧ ${cover ? 'node0.value delay ≤ limit' : 'limit < node0.value delay'}

end EncabulatorExpected
`;
}

function stoppingSources(rule, problem, witness, goal) {
  const cover = rule === 'stoppingCover';
  const predicate = cover ? 'canCover' : 'hasHighPath';
  const equivalence = cover ? 'value_le_iff_cover' : 'lt_value_iff_highPath';
  const selected = new Set(cover ? witness.cover : witness.path);
  const premises = [];
  function visit(i, delay) {
    const node = problem.nodes[i];
    const compare = 'by norm_num [limit]';
    let term;
    if (node.kind === 'leaf') {
      term = `by norm_num [node${i}, Observations.${predicate}, limit]`;
    } else if (cover && selected.has(i)) {
      term = `Or.inl (${compare})`;
    } else if (cover) {
      visit(node.left, Math.max(delay - 1, 0));
      visit(node.right, Math.max(delay - 1, 0));
      const both = `⟨h${node.left}, h${node.right}⟩`;
      term = delay === 0 ? `Or.inr ${both}` : both;
    } else {
      const left = selected.has(node.left);
      const child = left ? node.left : node.right;
      visit(child, Math.max(delay - 1, 0));
      const branch = `Or.${left ? 'inl' : 'inr'} h${child}`;
      term = delay === 0 ? `⟨${compare}, ${branch}⟩` : branch;
    }
    premises.push(`  have h${i} : node${i}.${predicate} limit ${delay} := ${term}`);
  }
  visit(0, problem.delay);
  return {
    rule,
    theorem: {
      module: stoppingModule,
      blob: '8cdd39daf327bf7b7e1f04df09d9c5e0c59710d2',
      declarations: [`${stoppingModule}.Observations.${equivalence}`],
    },
    expected: stoppingExpected(goal),
    consumer: `import EncabulatorExpected
import Mathlib.Tactic.NormNum

open ${stoppingModule} EncabulatorExpected
namespace EncabulatorConsumer

theorem checked : EncabulatorExpected.Statement := by
${premises.join('\n')}
  exact ⟨h0, (Observations.${equivalence} node0 limit delay).2 h0⟩

end EncabulatorConsumer
#print axioms EncabulatorConsumer.checked
`,
  };
}

function sosSources(goal, squares) {
  const polynomial = coefficients => coefficients.reduceRight((rest, coefficient) =>
    rest === undefined ? real(coefficient) : `(${real(coefficient)} + x * ${rest})`, undefined);
  return {
    rule: 'sumOfSquares',
    theorem: { ...FACTOR, declarations: [`${FACTOR.module}.normSq_pos`] },
    expected: `import Mathlib.Data.Real.Basic

noncomputable section
namespace EncabulatorExpected

def target (${goal.coefficients.length > 1 ? 'x' : '_x'} : ℝ) : ℝ := ${polynomial(goal.coefficients)}
def Statement : Prop := ∀ x : ℝ, 0 ≤ target x

end EncabulatorExpected
`,
    consumer: `import EncabulatorExpected
import ${FACTOR.module}
import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Tactic.Ring

noncomputable section
set_option maxHeartbeats 4000000
open Matrix EncabulatorExpected
open ${FACTOR.module}
namespace EncabulatorConsumer

private def components (${squares.some(square => square.length > 1) ? 'x' : '_x'} : ℝ) : Fin ${squares.length} → ℝ := ${vec(squares, polynomial)}

theorem checked : EncabulatorExpected.Statement := by
  intro x
  have identity : target x = normSq (components x) := by
    norm_num [target, normSq, components, Fin.sum_univ_succ] <;> ring
  rw [identity]
  by_cases h : components x = 0
  · simp [h, normSq]
  · exact (normSq_pos h).le

end EncabulatorConsumer
#print axioms EncabulatorConsumer.checked
`,
  };
}

function sources(proof, goal, refinement) {
  const byId = new Map(proof.steps.map(step => [step.id, step]));
  const root = byId.get(proof.conclusion);
  if (refinement === SPECTRAL_CHECKER && root.rule !== 'spectralCoreShift') {
    throw new ProofError('UNSUPPORTED_LEAN_RULE', 'this proof rule has no executable spectral Lean checker');
  }
  if (root.rule === 'negativeQuadraticForm') {
    const [block, explicit] = root.premises.map(id => byId.get(id));
    const [left, right, coefficient] = block.premises.map(id => byId.get(id).witness);
    const renderConsumer = refinement === GRAM_CHECKER ? gramCheckerConsumer : gramConsumer;
    return {
      rule: root.rule,
      theorem: GRAM,
      expected: gramExpected(goal),
      consumer: renderConsumer(goal.witness.length, left, right, coefficient, explicit.witness.gramDeterminant),
    };
  }
  if (refinement === GRAM_CHECKER) {
    throw new ProofError('UNSUPPORTED_LEAN_RULE', 'this proof rule has no executable Lean checker');
  }
  if (root.rule === 'positiveByShiftedFactor') {
    const { factor, shift } = root.witness;
    return {
      rule: root.rule,
      theorem: FACTOR,
      expected: factorExpected(goal),
      consumer: factorConsumer(goal.matrix.length, factor, shift),
    };
  }
  if (root.rule === 'spectralCoreShift') {
    const [leak, psd] = root.premises.map(id => byId.get(id));
    const [core, shift] = leak.premises.map(id => byId.get(id));
    const withChecker = refinement === SPECTRAL_CHECKER;
    return {
      rule: root.rule,
      theorem: SPECTRAL,
      bridge: SPECTRAL_BRIDGE,
      expected: spectralExpected(goal, withChecker),
      consumer: spectralConsumer(goal.matrix.length, core.witness, shift.witness, leak.witness.eta, psd.witness, withChecker),
    };
  }
  if (root.rule === 'linearProgramCertificate' && root.witness.kind === 'infeasible') {
    return {
      rule: root.rule,
      theorem: MATRIX_MULTIPLICATION,
      bridge: LP_BRIDGE,
      expected: linearInfeasibleExpected(goal.problem),
      consumer: linearInfeasibleConsumer(goal.problem.objective.length, root.witness.dual),
    };
  }
  if (root.rule === 'linearProgramCertificate' && ['optimal', 'unbounded'].includes(root.witness.kind)) {
    return linearBoundSources(root.rule, goal, root.witness);
  }
  if (root.rule === 'singularSchurWitness') {
    return {
      rule: root.rule,
      theorem: MATRIX_MULTIPLICATION,
      bridge: SCHUR_BRIDGE,
      expected: gramExpected(goal),
      consumer: schurConsumer(root.witness),
    };
  }
  if (root.rule === 'linearInconsistency') {
    return {
      rule: root.rule,
      theorem: MATRIX_MULTIPLICATION,
      bridge: LINEAR_SYSTEM_BRIDGE,
      expected: linearSystemExpected(goal.system),
      consumer: wide(goal.system.rhs.length, goal.system.variables)
        ? wideLinearSystemConsumer(root.witness.left, goal.system.matrix, goal.system.rhs)
        : linearSystemConsumer(goal.system.variables, root.witness.left),
    };
  }
  if (root.rule === 'uniqueGlobalMinimum') {
    const positive = byId.get(root.premises[1]);
    const basis = byId.get(positive.premises[0]);
    return {
      rule: root.rule,
      theorem: MATRIX_MULTIPLICATION,
      bridge: AFFINE_QUADRATIC_BRIDGE,
      expected: affineExpected(goal),
      consumer: affineConsumer(goal.problem, basis.witness, positive.witness),
    };
  }
  if (root.rule === 'stoppingCover' || root.rule === 'strictHighPath') {
    const problem = byId.get(root.premises[0]).witness;
    return stoppingSources(root.rule, problem, root.witness, goal);
  }
  if (root.rule === 'positiveByLdl') {
    return {
      rule: root.rule,
      theorem: { ...FACTOR, declarations: [`${FACTOR.module}.quad`] },
      bridge: { module: 'EncabulatorAffineQuadratic', theorem: 'Encabulator.AffineQuadratic.positive_of_ldl' },
      expected: factorExpected(goal),
      consumer: ldlConsumer(goal.matrix.length, root.witness),
    };
  }
  if (root.rule === 'sumOfSquares') return sosSources(goal, root.witness.squares);
  throw new ProofError('UNSUPPORTED_LEAN_RULE', 'this proof rule has no Lean adapter');
}

function generate(proofBytes, goalBytes, refinement, policy) {
  const proofSnapshot = snapshot(proofBytes, 'proof');
  const goalSnapshot = snapshot(goalBytes, 'goal');
  const verdict = policy === undefined
    ? admitProof(proofSnapshot, goalSnapshot)
    : admitLinearProof(proofSnapshot, goalSnapshot, policy);
  if (verdict.status !== 'established') throw new ProofError(verdict.code, verdict.message);

  const proof = decodeProof(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(proofSnapshot));
  // The target module depends solely on the independently supplied goal bytes.
  const goal = JSON.parse(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(goalSnapshot));
  const rendered = sources(proof, goal, refinement);
  return {
    manifest: {
      format: 'encabulator.lean-consumer.v1',
      status: 'generated',
      rule: rendered.rule,
      proofFormat: verdict.format,
      proofSha256: verdict.proofSha256,
      goalSha256: verdict.goalSha256,
      lean: { ...LEAN },
      mathlibCommit: MATHLIB_COMMIT,
      zetaCommit: ZETA_COMMIT,
      source: { ...rendered.theorem, declarations: [...rendered.theorem.declarations] },
      ...(rendered.bridge && { bridge: { ...rendered.bridge } }),
      ...(refinement && { refinement: { ...refinement } }),
      declaration: 'EncabulatorConsumer.checked',
      expectedType: 'EncabulatorExpected.Statement',
    },
    expected: rendered.expected,
    consumer: rendered.consumer,
  };
}

/**
 * Generate an offline consumer of one independently supplied proof-v1 goal.
 * Pass a version 2 linear policy to admit linear proofs past 24 variables.
 */
export function generateLeanConsumer(proofBytes, goalBytes, { policy } = {}) {
  return generate(proofBytes, goalBytes, undefined, policy);
}

/** Generate a signed Gram consumer that evaluates the Lean Boolean premise checker. */
export function generateLeanSignedGramCheckerConsumer(proofBytes, goalBytes) {
  return generate(proofBytes, goalBytes, GRAM_CHECKER);
}

/** Generate a compact spectral consumer with an executable rational premise checker. */
export function generateLeanSpectralCheckerConsumer(proofBytes, goalBytes) {
  return generate(proofBytes, goalBytes, SPECTRAL_CHECKER);
}
