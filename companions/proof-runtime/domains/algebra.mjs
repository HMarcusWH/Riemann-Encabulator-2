import {
  ONE, ZERO, add, array, divide, equal, half, multiply, negate, positive, readRational,
  requireThat, subtract, writeRational, writeWireRational, zero,
} from '../exact.mjs';

const MAX_DEGREE = 24;
const MAX_SPLITS = 4096;
const DEFAULT_COMBINATION_WORK = 150_000;
const MAX_COMBINATION_WORK = 1_000_000;
const less = (left, right) => left[0] * right[1] < right[0] * left[1];
const abs = value => positive(value) ? value : negate(value);
const integer = value => [BigInt(value), 1n];

function trim(coefficients) {
  while (coefficients.length > 0 && zero(coefficients.at(-1))) coefficients.pop();
  return coefficients;
}

function readPolynomial(values) {
  requireThat(Array.isArray(values), 'polynomial coefficients must be an array');
  const length = values.length;
  requireThat(length <= MAX_DEGREE + 1, 'polynomial degree budget exceeded', 'RESOURCE_LIMIT');
  array(values, length, 'polynomial coefficients');
  return trim(Array.from({ length }, (_, i) => readRational(values[i], `coefficient ${i}`)));
}

function derivative(polynomial) {
  return polynomial.slice(1).map((value, i) => multiply(value, integer(i + 1)));
}

function evaluate(polynomial, value) {
  return polynomial.reduceRight((sum, coefficient) => add(multiply(sum, value), coefficient), ZERO);
}

function multiplyPolynomials(left, right) {
  if (!left.length || !right.length) return [];
  requireThat(left.length + right.length <= MAX_DEGREE + 2, 'product degree budget exceeded', 'RESOURCE_LIMIT');
  const result = Array(left.length + right.length - 1).fill(ZERO);
  left.forEach((value, i) => right.forEach((other, j) => {
    result[i + j] = add(result[i + j], multiply(value, other));
  }));
  return trim(result);
}

function dividePolynomial(dividend, divisor) {
  requireThat(divisor.length > 0, 'zero polynomial divisor');
  const remainder = dividend.slice();
  const quotient = Array(Math.max(dividend.length - divisor.length + 1, 0)).fill(ZERO);
  while (remainder.length >= divisor.length) {
    const shift = remainder.length - divisor.length;
    const coefficient = divide(remainder.at(-1), divisor.at(-1));
    quotient[shift] = coefficient;
    divisor.forEach((value, index) => {
      remainder[index + shift] = subtract(remainder[index + shift], multiply(coefficient, value));
    });
    trim(remainder);
  }
  return { quotient: trim(quotient), remainder };
}

function monic(polynomial) {
  return polynomial.map(value => divide(value, polynomial.at(-1)));
}

function gcd(left, right) {
  while (right.length) {
    [left, right] = [right, dividePolynomial(left, right).remainder];
  }
  return monic(left);
}

function sturm(polynomial) {
  requireThat(polynomial.length > 0, 'zero polynomial has no isolated roots');
  const squareFree = dividePolynomial(polynomial, gcd(polynomial, derivative(polynomial))).quotient;
  return sturmSquareFree(squareFree);
}

function sturmSquareFree(squareFree) {
  if (squareFree.length === 1) return [squareFree];
  const sequence = [squareFree, derivative(squareFree)];
  while (true) {
    const next = dividePolynomial(sequence.at(-2), sequence.at(-1)).remainder.map(negate);
    if (!next.length) return sequence;
    sequence.push(next);
  }
}

function variations(sequence, endpoint) {
  let previous = 0;
  let changes = 0;
  for (const polynomial of sequence) {
    const value = evaluate(polynomial, endpoint);
    const sign = zero(value) ? 0 : positive(value) ? 1 : -1;
    if (sign === 0) continue;
    if (previous !== 0 && previous !== sign) changes++;
    previous = sign;
  }
  return changes;
}

const count = (sequence, lower, upper) => variations(sequence, lower) - variations(sequence, upper);

function nonrootSplit(polynomial, lower, upper) {
  let point = half(add(lower, upper));
  while (zero(evaluate(polynomial, point))) {
    // All candidates are distinct, and the polynomial has finitely many roots.
    point = half(add(lower, point));
  }
  return point;
}

function maxSteps(steps) {
  requireThat(Number.isSafeInteger(steps) && steps >= 0 && steps <= MAX_SPLITS, 'invalid subdivision budget');
  return steps;
}

function wireRoot(polynomial, lower, upper) {
  return {
    coefficients: polynomial.map(value => writeWireRational(value, 'defining coefficient')),
    lower: writeWireRational(lower, 'lower endpoint'), upper: writeWireRational(upper, 'upper endpoint'),
  };
}

function checkedRoot(root, charge) {
  requireThat(root !== null && typeof root === 'object', 'expected a root object');
  const polynomial = readPolynomial(root.coefficients);
  charge?.((polynomial.length + 1) ** 3);
  const lower = readRational(root.lower, 'lower endpoint');
  const upper = readRational(root.upper, 'upper endpoint');
  requireThat(less(lower, upper), 'isolating interval must be increasing');
  requireThat(!zero(evaluate(polynomial, lower)) && !zero(evaluate(polynomial, upper)),
    'isolating interval endpoints must be nonroots');
  const sequence = sturm(polynomial);
  requireThat(count(sequence, lower, upper) === 1, 'interval must contain exactly one distinct real root');
  return { polynomial, sequence, lower, upper };
}

/** Check a polynomial and open rational isolating interval. */
export function verifyRealRoot(root) {
  checkedRoot(root);
  return true;
}

/** Construct ordered, disjoint open isolating intervals for every distinct real root. */
export function isolateRealRoots(coefficients, splits = 256) {
  maxSteps(splits);
  const polynomial = readPolynomial(coefficients);
  return isolateIntervals(polynomial, sturm(polynomial), splits)
    .map(([lower, upper]) => wireRoot(polynomial, lower, upper));
}

function isolateIntervals(polynomial, sequence, splits) {
  let remaining = splits;
  if (polynomial.length === 1) return [];
  let max = ZERO;
  for (const coefficient of polynomial.slice(0, -1)) {
    const scaled = abs(divide(coefficient, polynomial.at(-1)));
    if (less(max, scaled)) max = scaled;
  }
  const bound = add(integer(2), max);
  const lower = negate(bound);
  const stack = [[lower, bound, count(sequence, lower, bound)]];
  const result = [];
  while (stack.length) {
    const [a, b, roots] = stack.pop();
    if (roots === 0) continue;
    if (roots === 1) {
      result.push([a, b]);
      continue;
    }
    requireThat(remaining-- > 0, 'real root subdivision budget exhausted', 'RESOURCE_LIMIT');
    const middle = nonrootSplit(polynomial, a, b);
    const below = count(sequence, a, middle);
    stack.push([middle, b, roots - below], [a, middle, below]);
  }
  return result;
}

/** Use disjoint square-free factors to label the multiplicity of each isolated root. */
export function isolateRealRootMultiplicities(coefficients, splits = 256) {
  maxSteps(splits);
  const polynomial = readPolynomial(coefficients);
  requireThat(polynomial.length > 0, 'zero polynomial has no isolated roots');
  let repeated = gcd(polynomial, derivative(polynomial));
  const squareFree = dividePolynomial(polynomial, repeated).quotient;
  const sequence = sturmSquareFree(squareFree);
  let remaining = squareFree;
  const factors = [];
  for (let multiplicity = 1; remaining.length > 1; multiplicity++) {
    const shared = gcd(remaining, repeated);
    const exact = dividePolynomial(remaining, shared).quotient;
    if (exact.length > 1) factors.push({ multiplicity, chain: sturmSquareFree(exact) });
    remaining = shared;
    repeated = dividePolynomial(repeated, shared).quotient;
  }
  return isolateIntervals(polynomial, sequence, splits).map(([lower, upper]) => {
    const matching = factors.filter(({ chain }) => count(chain, lower, upper) === 1);
    requireThat(matching.length === 1, 'root does not have a unique square-free factor');
    return { root: wireRoot(polynomial, lower, upper), multiplicity: matching[0].multiplicity };
  });
}

function refine(root, charge) {
  charge?.(4 * (root.polynomial.length + 1) ** 2);
  const middle = nonrootSplit(root.polynomial, root.lower, root.upper);
  if (count(root.sequence, root.lower, middle)) root.upper = middle;
  else root.lower = middle;
}

/** Compare real algebraic roots by exact common-root tests and interval refinement. */
export function compareRealRoots(leftRoot, rightRoot, splits = 256) {
  let remaining = maxSteps(splits);
  const left = checkedRoot(leftRoot);
  const right = checkedRoot(rightRoot);
  const common = sturm(gcd(left.polynomial, right.polynomial));
  while (true) {
    if (!less(right.lower, left.upper)) return -1;
    if (!less(left.lower, right.upper)) return 1;
    const a = less(left.lower, right.lower) ? right.lower : left.lower;
    const b = less(left.upper, right.upper) ? left.upper : right.upper;
    if (count(common, a, b) === 1) return 0;
    requireThat(remaining-- > 0, 'real root comparison budget exhausted', 'RESOURCE_LIMIT');
    refine(left);
    refine(right);
  }
}

function simplifiedFraction(numerator, denominator) {
  const top = readPolynomial(numerator);
  const bottom = readPolynomial(denominator);
  requireThat(bottom.length > 0, 'zero rational function denominator');
  const common = gcd(top, bottom);
  const simplifiedBottom = dividePolynomial(bottom, common).quotient;
  const scale = simplifiedBottom.at(-1);
  return {
    numerator: dividePolynomial(top, common).quotient.map(value => divide(value, scale)),
    denominator: monic(simplifiedBottom),
    nonzero: monic(bottom),
  };
}

/** Cancel algebraically while retaining the original denominator's exclusions. */
export function simplifyRationalFunction(numerator, denominator) {
  const result = simplifiedFraction(numerator, denominator);
  return Object.fromEntries(Object.entries(result).map(([field, entries]) => [field,
    entries.map(value => writeWireRational(value, field))]));
}

/** Compare two univariate rational expressions on their common domain. */
export function equalOnCommonDomain(leftNumerator, leftDenominator, rightNumerator, rightDenominator) {
  const l = simplifiedFraction(leftNumerator, leftDenominator);
  const r = simplifiedFraction(rightNumerator, rightDenominator);
  return JSON.stringify([l.numerator.map(writeRational), l.denominator.map(writeRational)])
    === JSON.stringify([r.numerator.map(writeRational), r.denominator.map(writeRational)]);
}

/** Verify an exact factor product. Each supplied factor keeps its given multiplicity. */
export function verifyPolynomialFactorization(coefficients, factors) {
  const polynomial = readPolynomial(coefficients);
  requireThat(Array.isArray(factors) && factors.length <= MAX_DEGREE + 1, 'invalid factor list');
  array(factors, factors.length, 'factors');
  const product = factors.reduce((result, factor) => multiplyPolynomials(result, readPolynomial(factor)), [ONE]);
  return JSON.stringify(polynomial.map(writeRational)) === JSON.stringify(product.map(writeRational));
}

export { readPolynomial, dividePolynomial, evaluate, multiplyPolynomials, trim, monic };

/** Compute the sign of a rational polynomial at an isolated real algebraic root. */
export function signAtRealRoot(root, coefficients, splits = 256) {
  let remaining = maxSteps(splits);
  const isolated = checkedRoot(root);
  const polynomial = readPolynomial(coefficients);
  if (!polynomial.length) return 0;
  const common = sturm(gcd(isolated.polynomial, polynomial));
  if (count(common, isolated.lower, isolated.upper) === 1) return 0;
  const sequence = sturm(polynomial);
  while (true) {
    const lowerValue = evaluate(polynomial, isolated.lower);
    const upperValue = evaluate(polynomial, isolated.upper);
    if (!zero(lowerValue) && !zero(upperValue) && count(sequence, isolated.lower, isolated.upper) === 0) {
      return positive(lowerValue) ? 1 : -1;
    }
    requireThat(remaining-- > 0, 'algebraic sign subdivision budget exhausted', 'RESOURCE_LIMIT');
    refine(isolated);
  }
}

/** Construct the algebraic image y = scale*x + offset for nonzero rational scale. */
export function transformRealRoot(root, scale, offset) {
  const isolated = checkedRoot(root);
  const a = readRational(scale, 'algebraic scale');
  const b = readRational(offset, 'algebraic offset');
  requireThat(!zero(a), 'algebraic scale must be nonzero');
  const substitution = [divide(negate(b), a), divide(ONE, a)];
  const transformed = isolated.polynomial.reduceRight((sum, coefficient) => {
    const next = multiplyPolynomials(sum, substitution);
    if (!next.length) return [coefficient];
    next[0] = add(next[0], coefficient);
    return trim(next);
  }, []);
  const x = add(multiply(a, isolated.lower), b);
  const y = add(multiply(a, isolated.upper), b);
  const coefficients = monic(transformed).map(value => writeWireRational(value, 'transformed coefficient'));
  const result = { coefficients, lower: writeWireRational(positive(a) ? x : y), upper: writeWireRational(positive(a) ? y : x) };
  verifyRealRoot(result);
  return result;
}

function combinationBudget(work) {
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= MAX_COMBINATION_WORK,
    'invalid real algebraic combination work budget');
  let remaining = work;
  return amount => {
    requireThat(amount <= remaining, 'real algebraic combination work budget exhausted', 'RESOURCE_LIMIT');
    remaining -= amount;
  };
}

function shiftedPolynomial(polynomial, z, charge) {
  return polynomial.reduceRight((sum, coefficient) => {
    charge(4 * (sum.length + 1));
    const next = multiplyPolynomials(sum, [z, negate(ONE)]);
    if (!next.length) return [coefficient];
    next[0] = add(next[0], coefficient);
    return next;
  }, []);
}

function reversedScaledPolynomial(polynomial, z, charge) {
  charge(3 * polynomial.length);
  const result = Array(polynomial.length);
  let power = ONE;
  for (let j = 0; j < polynomial.length; j++) {
    result[polynomial.length - 1 - j] = multiply(polynomial[j], power);
    if (j + 1 < polynomial.length) power = multiply(power, z);
  }
  return trim(result);
}

function determinant(matrix) {
  let value = ONE;
  for (let i = 0; i < matrix.length; i++) {
    const pivot = matrix.findIndex((row, j) => j >= i && !zero(row[i]));
    if (pivot === -1) return ZERO;
    if (pivot !== i) {
      [matrix[i], matrix[pivot]] = [matrix[pivot], matrix[i]];
      value = negate(value);
    }
    const diagonal = matrix[i][i];
    value = multiply(value, diagonal);
    for (let row = i + 1; row < matrix.length; row++) {
      if (zero(matrix[row][i])) continue;
      const factor = divide(matrix[row][i], diagonal);
      for (let column = i + 1; column < matrix.length; column++) {
        matrix[row][column] = subtract(matrix[row][column], multiply(factor, matrix[i][column]));
      }
    }
  }
  return value;
}

function quotientNorm(monicModulus, multiplier, charge) {
  const degree = monicModulus.length - 1;
  charge(4 * monicModulus.length * (multiplier.length + 1) + 2 * (degree + 1) ** 3);
  const start = dividePolynomial(multiplier, monicModulus).remainder;
  let column = Array.from({ length: degree }, (_, i) => start[i] ?? ZERO);
  const columns = [];
  for (let i = 0; i < degree; i++) {
    columns.push(column);
    if (i + 1 < degree) {
      // Multiply this column by x and replace x^degree using the monic modulus.
      const leading = column[degree - 1];
      column = column.map((_, j) =>
        subtract(column[j - 1] ?? ZERO, multiply(leading, monicModulus[j])));
    }
  }
  // The stored rows are the multiplication matrix's columns. Their determinants agree.
  return determinant(columns);
}

function interpolateIntegers(samples, charge) {
  const length = samples.length;
  charge(8 * length ** 2);
  const coefficients = Array(length).fill(ZERO);
  let binomial = [ONE];
  for (let k = 0; k < length; k++) {
    for (let j = 0; j < binomial.length; j++) {
      coefficients[j] = add(coefficients[j], multiply(samples[0], binomial[j]));
    }
    if (k + 1 < length) {
      for (let j = 0; j + 1 < samples.length; j++) samples[j] = subtract(samples[j + 1], samples[j]);
      samples.pop();
      binomial = multiplyPolynomials(binomial, [integer(-k), ONE]).map(value =>
        divide(value, integer(k + 1)));
    }
  }
  return coefficients;
}

function combinationPolynomial(left, right, transform, charge) {
  const degree = (left.length - 1) * (right.length - 1);
  requireThat(degree <= MAX_DEGREE, 'real algebraic combination degree budget exceeded', 'RESOURCE_LIMIT');
  // Over the algebraic closure, multiplication by the transformed right polynomial
  // acts by its value at each distinct root of the square-free left polynomial.
  // The norm is monic of degree m*n in z. Evaluate it at m*n+1 integers.
  const samples = Array.from({ length: degree + 1 }, (_, z) =>
    quotientNorm(left, transform(right, integer(z), charge), charge));
  const coefficients = interpolateIntegers(samples, charge);
  requireThat(equal(coefficients[degree], ONE), 'real algebraic combination norm is not monic');
  return coefficients;
}

function sumEnclosure(left, right) {
  return [add(left.lower, right.lower), add(left.upper, right.upper)];
}

function productEnclosure(left, right) {
  let lower = multiply(left.lower, right.lower);
  let upper = lower;
  for (const [a, b] of [[left.lower, right.upper], [left.upper, right.lower], [left.upper, right.upper]]) {
    const value = multiply(a, b);
    if (less(value, lower)) lower = value;
    if (less(upper, value)) upper = value;
  }
  return [lower, upper];
}

function combineRealRoots(leftRoot, rightRoot, transform, enclosure, work) {
  const charge = combinationBudget(work);
  let left = checkedRoot(leftRoot, charge);
  let right = checkedRoot(rightRoot, charge);
  if (left.sequence[0].length > right.sequence[0].length) [left, right] = [right, left];
  const norm = combinationPolynomial(monic(left.sequence[0]), monic(right.sequence[0]), transform, charge);
  charge((norm.length + 1) ** 3);
  const sequence = sturm(norm);
  const polynomial = sequence[0];
  while (true) {
    charge(4 * (polynomial.length + 1) ** 2);
    const [closedLower, closedUpper] = enclosure(left, right);
    const width = subtract(closedUpper, closedLower);
    // Pad the closed arithmetic enclosure to bind the target to an open interval.
    const lower = subtract(closedLower, width);
    const upper = add(closedUpper, width);
    if (!zero(evaluate(polynomial, lower)) && !zero(evaluate(polynomial, upper))
      && count(sequence, lower, upper) === 1) {
      return wireRoot(polynomial, lower, upper);
    }
    refine(left, charge);
    refine(right, charge);
  }
}

/** Construct the isolated real algebraic sum of the two supplied roots. */
export function addRealRoots(leftRoot, rightRoot, work = DEFAULT_COMBINATION_WORK) {
  return combineRealRoots(leftRoot, rightRoot, shiftedPolynomial, sumEnclosure, work);
}

/** Construct the isolated real algebraic product of the two supplied roots. */
export function multiplyRealRoots(leftRoot, rightRoot, work = DEFAULT_COMBINATION_WORK) {
  return combineRealRoots(leftRoot, rightRoot, reversedScaledPolynomial, productEnclosure, work);
}
