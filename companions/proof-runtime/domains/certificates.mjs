import { multiplyPolynomials, readPolynomial, trim } from './algebra.mjs';
import { verifyLdl } from '../ldl-verifier.mjs';

import {
  ZERO, add, array, dimension, dot, equal, matrixVector, multiply, negate, positive, readMatrix, readRational, readVector,
  requireThat, sameVector, subtract, zero,
} from '../exact.mjs';

const nonnegative = value => !positive(negate(value));
const transposeProduct = (matrix, vector, width) => Array.from({ length: width },
  (_, column) => dot(matrix.map(row => row[column]), vector));

/** Check an optimality, infeasibility or unboundedness witness for min cᵀx, Ax=b, x≥0. */
export function verifyLinearProgram(problem, witness) {
  const n = dimension(problem.objective, 'objective', 1);
  const m = dimension(problem.constraints, 'constraints');
  const A = readMatrix(problem.constraints, m, n, 'A');
  const b = readVector(problem.rhs, m, 'b');
  const c = readVector(problem.objective, n, 'c');
  if (witness.kind === 'infeasible') {
    const y = readVector(witness.dual, m, 'Farkas multiplier');
    return transposeProduct(A, y, n).every(nonnegative) && positive(negate(dot(b, y)));
  }

  requireThat(witness.kind === 'optimal' || witness.kind === 'unbounded', 'unknown LP witness');
  const x = readVector(witness.primal, n, 'primal point');
  if (!sameVector(matrixVector(A, x), b) || !x.every(nonnegative)) return false;

  if (witness.kind === 'unbounded') {
    const ray = readVector(witness.ray, n, 'improving direction');
    return ray.every(nonnegative) && matrixVector(A, ray).every(zero) && positive(negate(dot(c, ray)));
  }

  const y = readVector(witness.dual, m, 'dual multiplier');
  const dual = transposeProduct(A, y, n);
  return dual.every((entry, i) => nonnegative(subtract(c[i], entry))) && equal(dot(c, x), dot(b, y));
}

/** Check a univariate polynomial claimed as the sum of squares of rational polynomials. */
export function verifySumOfSquares(coefficients, squares) {
  const degree = dimension(coefficients, 'polynomial', 1) - 1;
  const target = readVector(coefficients, degree + 1, 'polynomial');
  dimension(squares, 'squares');
  const sum = Array(degree + 1).fill(ZERO);
  for (const square of squares) {
    const size = dimension(square, 'square polynomial', 1);
    const factor = readVector(square, size, 'square polynomial');
    while (factor.length && zero(factor.at(-1))) factor.pop();
    if (2 * (factor.length - 1) > degree) return false;
    for (let i = 0; i < factor.length; i++) {
      for (let j = 0; j < factor.length; j++) {
        sum[i + j] = add(sum[i + j], multiply(factor[i], factor[j]));
      }
    }
  }
  return sameVector(sum, target);
}

/** Check a feasible maximum flow together with an equal-capacity source cut. */
export function verifyMaximumFlow(network, certificate) {
  const { vertices, source, sink, edges } = network;
  requireThat(Number.isSafeInteger(vertices) && vertices >= 2 && vertices <= 512, 'invalid vertex count');
  const vertex = value => Number.isSafeInteger(value) && 0 <= value && value < vertices;
  requireThat(vertex(source) && vertex(sink) && source !== sink, 'invalid source and sink');
  requireThat(Array.isArray(edges) && edges.length <= 2048, 'invalid edge count');
  requireThat(Array.isArray(certificate.flows) && certificate.flows.length === edges.length, 'flow dimension mismatch');
  requireThat(Array.isArray(certificate.cut) && certificate.cut.length === vertices
    && certificate.cut.every(value => typeof value === 'boolean'), 'invalid source-side cut');
  array(certificate.cut, vertices, 'source-side cut');
  const cut = certificate.cut;
  if (!cut[source] || cut[sink]) return false;
  const balance = Array(vertices).fill(ZERO);
  let cutCapacity = ZERO;
  for (const [i, edge] of edges.entries()) {
    requireThat(vertex(edge.from) && vertex(edge.to), 'invalid edge endpoint');
    const capacity = readRational(edge.capacity, 'edge capacity');
    const flow = readRational(certificate.flows[i], 'edge flow');
    requireThat(nonnegative(capacity), 'negative capacity');
    if (!nonnegative(flow) || !nonnegative(subtract(capacity, flow))) return false;
    balance[edge.from] = add(balance[edge.from], flow);
    balance[edge.to] = subtract(balance[edge.to], flow);
    if (cut[edge.from] && !cut[edge.to]) cutCapacity = add(cutCapacity, capacity);
  }
  return balance.every((value, i) => i === source || i === sink || zero(value))
    && equal(balance[source], cutCapacity) && equal(balance[sink], negate(cutCapacity));
}

function addPolynomials(left, right) {
  return trim(Array.from({ length: Math.max(left.length, right.length) },
    (_, i) => add(left[i] ?? ZERO, right[i] ?? ZERO)));
}

function sumSquares(parts) {
  dimension(parts, 'sum-of-squares terms');
  return parts.reduce((sum, part) => {
    const polynomial = readPolynomial(part);
    return addPolynomials(sum, multiplyPolynomials(polynomial, polynomial));
  }, []);
}

/** Check a bound via an exact identity on the set where every constraint polynomial is nonnegative. */
export function verifyPolynomialBound(objective, constraints, certificate) {
  dimension(constraints, 'constraint polynomials');
  requireThat(certificate.kind === 'lower' || certificate.kind === 'upper', 'invalid polynomial bound direction');
  requireThat(Array.isArray(certificate.multipliers) && certificate.multipliers.length === constraints.length,
    'one sum-of-squares multiplier is required per constraint');
  const value = readRational(certificate.value, 'objective bound');
  const f = readPolynomial(objective);
  const lowerDifference = addPolynomials(f, [negate(value)]);
  const difference = certificate.kind === 'lower' ? lowerDifference : lowerDifference.map(negate);
  const decomposition = constraints.reduce((sum, constraint, i) => addPolynomials(sum,
    multiplyPolynomials(readPolynomial(constraint), sumSquares(certificate.multipliers[i]))),
  sumSquares(certificate.remainder));
  return sameVector(difference, decomposition);
}

/** Check a global minimum for a convex quadratic with affine equality and inequality constraints. */
export function verifyConvexQuadraticMinimum(problem, witness) {
  const n = dimension(problem.hessian, 'Hessian', 1);
  const equalities = dimension(problem.equalities, 'equality rows');
  const inequalities = dimension(problem.inequalities, 'inequality rows');
  const H = readMatrix(problem.hessian, n, n, 'Hessian');
  requireThat(H.every((row, i) => row.every((value, j) => equal(value, H[j][i]))), 'Hessian must be symmetric');
  verifyLdl(H, witness.factor, true);
  const x = readVector(witness.point, n, 'candidate minimizer');
  const c = readVector(problem.linear, n, 'linear term');
  const A = readMatrix(problem.equalities, equalities, n, 'equality coefficients');
  const b = readVector(problem.equalityBounds, equalities, 'equality bounds');
  const G = readMatrix(problem.inequalities, inequalities, n, 'inequality coefficients');
  const h = readVector(problem.inequalityBounds, inequalities, 'inequality bounds');
  const lambda = readVector(witness.equalityMultipliers, equalities, 'equality multipliers');
  const mu = readVector(witness.inequalityMultipliers, inequalities, 'inequality multipliers');
  if (!sameVector(matrixVector(A, x), b) || !mu.every(nonnegative)) return false;
  const slack = matrixVector(G, x).map((value, i) => subtract(h[i], value));
  if (!slack.every((value, i) => nonnegative(value) && zero(multiply(value, mu[i])))) return false;
  const gradient = matrixVector(H, x);
  const equalityNormal = transposeProduct(A, lambda, n);
  const inequalityNormal = transposeProduct(G, mu, n);
  return gradient.every((component, i) => zero(add(add(component, c[i]), add(equalityNormal[i], inequalityNormal[i]))));
}
