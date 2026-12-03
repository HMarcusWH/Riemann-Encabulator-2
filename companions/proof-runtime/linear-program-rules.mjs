import { dimension, dot, readMatrix, readVector, record, requireThat, writeMatrix, writeRational, writeVector } from './exact.mjs';
import { verifyLinearProgram } from './domains/certificates.mjs';

export function readProofLinearProgram(input) {
  const { objective, constraints, rhs } = record(input, ['objective', 'constraints', 'rhs'], 'linear program');
  const variables = dimension(objective, 'objective', 1);
  const rows = dimension(constraints, 'constraint rows');
  const cost = readVector(objective, variables, 'objective');
  const matrix = readMatrix(constraints, rows, variables, 'constraints');
  const bounds = readVector(rhs, rows, 'right-hand side');
  return {
    variables, rows, cost,
    program: { objective: writeVector(cost), constraints: writeMatrix(matrix), rhs: writeVector(bounds) },
  };
}

export function describeLinearProgramCertificate(source, supplied) {
  const { variables, rows, cost, program } = source;
  switch (supplied?.kind) {
    case 'optimal': {
      const { primal, dual } = record(supplied, ['kind', 'primal', 'dual'], 'LP optimality certificate');
      const x = readVector(primal, variables, 'primal point');
      const y = readVector(dual, rows, 'dual multiplier');
      const point = writeVector(x);
      return {
        witness: { kind: 'optimal', primal: point, dual: writeVector(y) },
        statement: { type: 'linearProgramOptimal', problem: program, point, value: writeRational(dot(cost, x)) },
      };
    }
    case 'infeasible': {
      const { dual } = record(supplied, ['kind', 'dual'], 'LP infeasibility certificate');
      return {
        witness: { kind: 'infeasible', dual: writeVector(readVector(dual, rows, 'Farkas multiplier')) },
        statement: { type: 'linearProgramInfeasible', problem: program },
      };
    }
    case 'unbounded': {
      const { primal, ray } = record(supplied, ['kind', 'primal', 'ray'], 'LP unboundedness certificate');
      return {
        witness: { kind: 'unbounded', primal: writeVector(readVector(primal, variables, 'primal point')),
          ray: writeVector(readVector(ray, variables, 'improving direction')) },
        statement: { type: 'linearProgramUnbounded', problem: program },
      };
    }
    default:
      requireThat(false, 'unknown LP certificate kind');
  }
}

export const linearProgramRules = [
  ['linearProgramProblem', {
    inputs: [],
    check: (_, value) => readProofLinearProgram(value),
  }],
  ['linearProgramCertificate', {
    inputs: ['linearProgramProblem'],
    check: ([source], supplied) => {
      const { witness, statement } = describeLinearProgramCertificate(source, supplied);
      requireThat(verifyLinearProgram(source.program, witness), 'LP witness fails the exact certificate check');
      return { statement };
    },
  }],
];
