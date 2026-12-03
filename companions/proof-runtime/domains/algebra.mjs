import {
  ONE, ZERO, add, array, divide, half, multiply, negate, positive, readRational,
  requireThat, subtract, writeRational, writeWireRational, zero,
} from '../exact.mjs';

const MAX_DEGREE = 24;
const MAX_SPLITS = 4096;
const less = (left, right) => left[0] * right[1] < right[0] * left[1];
const abs = value => positive(value) ? value : negate(value);
const integer = value => [BigInt(value), 1n];

function trim(coefficients) {
  while (coefficients.length > 0 && zero(coefficients.at(-1))) coefficients.pop();
  return coefficients;
}

function readPolynomial(values) {
  requireThat(Array.isArray(values), 'polynomial coefficients must be an array');
  requireThat(values.length <= MAX_DEGREE + 1, 'polynomial degree budget exceeded', 'RESOURCE_LIMIT');
  array(values, values.length, 'polynomial coefficients');
  return trim(values.map((value, i) => readRational(value, `coefficient ${i}`)));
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
  const result = {
    coefficients: polynomial.map(writeRational), lower: writeWireRational(lower), upper: writeWireRational(upper),
  };
  return result;
}

function checkedRoot(root) {
  requireThat(root !== null && typeof root === 'object', 'expected a root object');
  const polynomial = readPolynomial(root.coefficients);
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
  let remaining = maxSteps(splits);
  const polynomial = readPolynomial(coefficients);
  const sequence = sturm(polynomial);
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
      result.push(wireRoot(polynomial, a, b));
      continue;
    }
    requireThat(remaining-- > 0, 'real root subdivision budget exhausted', 'RESOURCE_LIMIT');
    const middle = nonrootSplit(polynomial, a, b);
    const below = count(sequence, a, middle);
    stack.push([middle, b, roots - below], [a, middle, below]);
  }
  return result;
}

function refine(root) {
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
