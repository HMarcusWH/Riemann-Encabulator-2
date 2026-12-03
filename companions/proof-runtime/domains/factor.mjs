import {
  MAX_DIMENSION, ONE, ZERO, add, divide, multiply, negate, readRational, record, requireThat,
  subtract, writeRational, zero,
} from '../exact.mjs';
import { dividePolynomial, evaluate, monic, multiplyPolynomials, readPolynomial, trim } from './algebra.mjs';

const MAX_WORK = 2_000_000;
const MAX_BITS = 16_384n;
const MAX_TERMS = 512;
const integer = value => [BigInt(value), 1n];
const abs = value => value < 0n ? -value : value;

function budget(limit) {
  requireThat(Number.isSafeInteger(limit) && limit >= 0 && limit <= MAX_WORK, 'invalid factorization work budget');
  let remaining = limit;
  return amount => {
    requireThat(amount <= remaining, 'factorization work budget exhausted', 'RESOURCE_LIMIT');
    remaining -= amount;
  };
}

function bounded(value) {
  requireThat((abs(value) >> MAX_BITS) === 0n, 'integer factorization capacity exceeded', 'RESOURCE_LIMIT');
  return value;
}

function gcd(a, b) {
  a = abs(a);
  b = abs(b);
  while (b !== 0n) [a, b] = [b, a % b];
  return a;
}

function primitiveLimit(polynomial) {
  const denominator = polynomial.reduce((lcm, [, value]) => bounded(lcm / gcd(lcm, value) * value), 1n);
  const coefficients = polynomial.map(([a, b]) => bounded(denominator / b * a));
  const content = coefficients.reduce(gcd, 0n);
  const divisor = coefficients.at(-1) < 0n ? -content : content;
  return coefficients.map(value => integer(value / divisor));
}

function integerDivisors(value, charge) {
  const target = abs(value);
  const small = [];
  const large = [];
  for (let d = 1n; d <= target / d; d++) {
    charge(1);
    if (target % d === 0n) {
      small.push(d);
      if (target / d !== d) large.push(target / d);
    }
  }
  return small.concat(large.reverse());
}

function interpolator(points) {
  const bases = points.map((point, index) => {
    let shape = [ONE];
    let divisor = ONE;
    points.forEach((other, otherIndex) => {
      if (index !== otherIndex) {
        shape = multiplyPolynomials(shape, [negate(other), ONE]);
        divisor = multiply(divisor, subtract(point, other));
      }
    });
    return shape.map(coefficient => divide(coefficient, divisor));
  });
  return values => {
    const coefficients = Array(points.length).fill(ZERO);
    bases.forEach((basis, index) => {
      basis.forEach((coefficient, degree) => {
        coefficients[degree] = add(coefficients[degree], multiply(integer(values[index]), coefficient));
      });
    });
    return trim(coefficients);
  };
}

function properFactor(polynomial, charge) {
  const width = Math.floor((polynomial.length - 1) / 2) + 1;
  const points = [];
  const values = [];
  for (let position = 0; points.length < width; position++) {
    charge(polynomial.length);
    const magnitude = Math.ceil(position / 2);
    const point = integer(position % 2 === 0 ? magnitude : -magnitude);
    const value = evaluate(polynomial, point);
    if (zero(value)) return [negate(point), ONE];
    points.push(point);
    values.push(value[0]);
  }
  const options = values.map((value, i) => {
    const divisors = integerDivisors(value, charge);
    // Flipping an integer factor's sign preserves divisibility. Fix the
    // value at the first point to be positive to avoid that duplicate.
    return i === 0 ? divisors : divisors.concat(divisors.map(x => -x));
  });
  charge(width ** 3);
  const interpolate = interpolator(points);
  const positions = Array(width).fill(0);
  while (true) {
    charge(width * width);
    const candidate = interpolate(positions.map((entry, i) => options[i][entry]));
    if (candidate.length >= 2 && candidate.every(([, den]) => den === 1n)) {
      charge(polynomial.length * candidate.length);
      const normalized = monic(candidate);
      if (dividePolynomial(polynomial, normalized).remainder.length === 0) return normalized;
    }
    let place = 0;
    while (place < width && positions[place] === options[place].length - 1) {
      positions[place] = 0;
      place++;
    }
    if (place === width) return null;
    positions[place]++;
  }
}

function factorsOverQ(poly, charge) {
  const factors = [];
  const stack = [poly];
  while (stack.length > 0) {
    const polynomial = stack.pop();
    if (polynomial.length <= 1) continue;
    charge(polynomial.length);
    const primitive = primitiveLimit(polynomial);
    const factor = primitive.length === 2 ? null : properFactor(primitive, charge);
    if (factor === null) {
      factors.push(monic(polynomial));
    } else {
      const { quotient, remainder } = dividePolynomial(polynomial, factor);
      requireThat(remainder.length === 0, 'factor did not divide the original polynomial');
      stack.push(factor, quotient);
    }
  }
  return factors;
}

function writeChecked(value) {
  const wire = writeRational(value);
  readRational(wire, 'exact output coefficient');
  return wire;
}

function wireCompare(left, right) {
  return left < right ? -1 : left > right ? 1 : 0;
}

/** Factor a nonzero polynomial in Q[X] into monic irreducibles, with multiplicity. */
export function factorPolynomial(coefficients, maxWork = 500_000) {
  const polynomial = readPolynomial(coefficients);
  requireThat(polynomial.length > 0, 'zero polynomial has no factorization into irreducibles');
  const factors = factorsOverQ(polynomial, budget(maxWork))
    .map(factor => factor.map(writeChecked))
    .sort((left, right) => left.length - right.length || wireCompare(left.join(','), right.join(',')));
  return { unit: writeChecked(polynomial.at(-1)), factors };
}

function readSystem(system, charge) {
  const { variables, equations } = record(system, ['variables', 'equations'], 'triangular system');
  requireThat(Number.isSafeInteger(variables) && variables > 0 && variables <= MAX_DIMENSION,
    'invalid triangular system dimension');
  requireThat(Array.isArray(equations) && equations.length === variables, 'triangular system must have one equation per variable');
  return equations.map((terms, row) => {
    requireThat(Array.isArray(terms) && terms.length <= MAX_TERMS, 'triangular term limit exceeded', 'RESOURCE_LIMIT');
    const seen = new Set();
    return terms.map(term => {
      charge(variables + 1);
      const { exponents, coefficient } = record(term, ['exponents', 'coefficient'], 'triangular term');
      requireThat(Array.isArray(exponents) && exponents.length === variables && exponents.every(
        (power, i) => Number.isSafeInteger(power) && power >= 0 && power <= 24 && (i <= row || power === 0)),
      'invalid exponent or dependence on a later variable');
      const key = exponents.join(',');
      requireThat(!seen.has(key), 'duplicate triangular monomial');
      seen.add(key);
      const value = readRational(coefficient, 'triangular coefficient');
      requireThat(!zero(value), 'zero coefficients must be omitted');
      return { exponents, value };
    });
  });
}

function scalarPower(value, exponent, charge) {
  let result = ONE;
  let power = value;
  let n = exponent;
  while (n > 0) {
    charge(1);
    if (n % 2 === 1) result = multiply(result, power);
    n = Math.floor(n / 2);
    if (n > 0) power = multiply(power, power);
  }
  return result;
}

function fiber(terms, prefix, charge) {
  const polynomial = Array(25).fill(ZERO);
  for (const { exponents, value } of terms) {
    charge(prefix.length + 1);
    const coefficient = prefix.reduce(
      (result, coordinate, i) => multiply(result, scalarPower(coordinate, exponents[i], charge)), value);
    const power = exponents[prefix.length];
    polynomial[power] = add(polynomial[power], coefficient);
  }
  return trim(polynomial);
}

/** Check a rational solution in the original triangular equations. */
export function verifyTriangularRationalPoint(system, point, maxWork = 500_000) {
  const charge = budget(maxWork);
  const equations = readSystem(system, charge);
  requireThat(Array.isArray(point) && point.length === equations.length, 'point dimension does not match the system');
  const coordinates = point.map(value => readRational(value, 'solution coordinate'));
  return equations.every((terms, index) =>
    zero(evaluate(fiber(terms, coordinates.slice(0, index), charge), coordinates[index])));
}

/** Enumerate all rational solutions of a triangular system with finite nonzero fibers. */
export function solveTriangularRational(system, maxWork = 500_000) {
  const charge = budget(maxWork);
  const equations = readSystem(system, charge);
  let prefixes = [[]];
  for (const terms of equations) {
    const next = [];
    for (const prefix of prefixes) {
      charge(1);
      const polynomial = fiber(terms, prefix, charge);
      requireThat(polynomial.length > 0, 'a zero fiber is outside the finite triangular solver domain', 'UNSUPPORTED');
      const roots = new Map();
      for (const factor of factorsOverQ(polynomial, charge)) {
        if (factor.length === 2) {
          const root = negate(factor[0]);
          roots.set(writeChecked(root), root);
        }
      }
      for (const [wire, root] of [...roots].sort(([left], [right]) => wireCompare(left, right))) {
        charge(wire.length + prefix.length);
        next.push([...prefix, root]);
      }
    }
    prefixes = next;
  }
  return prefixes.map(point => point.map(writeChecked));
}
