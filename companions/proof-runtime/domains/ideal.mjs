import {
  ONE, add, array, divide, equal, multiply, negate, readRational, record, requireThat, writeWireRational, zero,
} from '../exact.mjs';

const MAX_VARIABLES = 8;
const MAX_POLYNOMIALS = 16;
const MAX_DEGREE = 64;
const MAX_TERMS = 256;
const DEFAULT_WORK = 250_000;
const MAX_WORK = 1_000_000;

function workBudget(limit) {
  requireThat(Number.isSafeInteger(limit) && limit >= 0 && limit <= MAX_WORK,
    'invalid sparse polynomial work budget');
  let remaining = limit;
  return () => {
    requireThat(remaining > 0, 'sparse polynomial work budget exhausted', 'RESOURCE_LIMIT');
    remaining--;
  };
}

function variableCount(variables) {
  requireThat(Number.isSafeInteger(variables) && variables >= 0, 'invalid variable count');
  requireThat(variables <= MAX_VARIABLES, 'variable budget exceeded', 'RESOURCE_LIMIT');
  return variables;
}

function boundedArray(values, maximum, label) {
  requireThat(Array.isArray(values), `${label} must be an array`);
  requireThat(values.length <= maximum, `${label} exceeds its size budget`, 'RESOURCE_LIMIT');
  return array(values, values.length, label);
}

// Read the indexed wire data even when a caller overrides an array method.
const readIndexed = (values, read) => Array.from({ length: values.length }, (_, i) => read(values[i], i));

function compareExponents(left, right) {
  for (let i = 0; i < left.length; i++) {
    if (left[i] !== right[i]) return left[i] - right[i];
  }
  return 0;
}

function checkDegree(exponents) {
  const degree = exponents.reduce((sum, power) => sum + power, 0);
  requireThat(degree <= MAX_DEGREE, 'polynomial degree budget exceeded', 'RESOURCE_LIMIT');
}

function readPolynomial(values, variables, charge, label) {
  charge();
  let previous;
  return readIndexed(boundedArray(values, MAX_TERMS, label), (value, i) => {
    charge();
    const term = record(value, ['exponents', 'coefficient'], `${label} term ${i}`);
    const exponents = readIndexed(array(term.exponents, variables, 'monomial exponents'), power => {
      requireThat(Number.isSafeInteger(power) && power >= 0 && !Object.is(power, -0), 'invalid monomial exponent');
      requireThat(power <= MAX_DEGREE, 'monomial exponent budget exceeded', 'RESOURCE_LIMIT');
      return power;
    });
    checkDegree(exponents);
    requireThat(previous === undefined || compareExponents(previous, exponents) < 0,
      'polynomial terms must be in strictly ascending lexicographic order');
    previous = exponents;
    const coefficient = readRational(term.coefficient, `${label} coefficient ${i}`);
    requireThat(!zero(coefficient), 'sparse polynomial terms must have nonzero coefficients');
    return { exponents, coefficient };
  });
}

function readPolynomials(values, variables, charge, label) {
  return readIndexed(boundedArray(values, MAX_POLYNOMIALS, label), (value, i) =>
    readPolynomial(value, variables, charge, `${label}[${i}]`));
}

function addMultiple(sum, polynomial, shift, scale, charge) {
  for (const term of polynomial) {
    charge();
    const exponents = term.exponents.map((power, i) => power + shift[i]);
    checkDegree(exponents);
    const key = exponents.join(',');
    const old = sum.get(key);
    let coefficient = multiply(term.coefficient, scale);
    if (old !== undefined) coefficient = add(old.coefficient, coefficient);
    if (zero(coefficient)) {
      sum.delete(key);
    } else {
      requireThat(old !== undefined || sum.size < MAX_TERMS,
        'intermediate polynomial term budget exceeded', 'RESOURCE_LIMIT');
      sum.set(key, { exponents, coefficient });
    }
  }
}

function combination(generators, multipliers, charge) {
  const sum = new Map();
  for (const [i, generator] of generators.entries()) {
    for (const term of multipliers[i]) {
      charge();
      addMultiple(sum, generator, term.exponents, term.coefficient, charge);
    }
  }
  return sum;
}

function isCombination(target, generators, multipliers, charge) {
  const sum = combination(generators, multipliers, charge);
  return sum.size === target.length && target.every(term => {
    charge();
    const actual = sum.get(term.exponents.join(','));
    return actual !== undefined && equal(actual.coefficient, term.coefficient);
  });
}

function leadingTerm(polynomial, charge) {
  let leading;
  for (const term of polynomial.values()) {
    charge();
    if (leading === undefined || compareExponents(leading.exponents, term.exponents) < 0) leading = term;
  }
  return leading;
}

const difference = (upper, lower) => upper.map((power, i) => power - lower[i]);

function reducesToZero(remainder, basis, charge) {
  while (remainder.size > 0) {
    const leading = leadingTerm(remainder, charge);
    const divisor = basis.find(({ lead }) => {
      charge();
      return lead.exponents.every((power, i) => power <= leading.exponents[i]);
    });
    // An irreducible leading term survives all reductions of smaller terms.
    if (divisor === undefined) return false;
    addMultiple(remainder, divisor.polynomial, difference(leading.exponents, divisor.lead.exponents),
      divide(negate(leading.coefficient), divisor.lead.coefficient), charge);
  }
  return true;
}

function criticalPair(left, right, charge) {
  charge();
  const lcm = left.lead.exponents.map((power, i) => Math.max(power, right.lead.exponents[i]));
  const remainder = new Map();
  addMultiple(remainder, left.polynomial, difference(lcm, left.lead.exponents),
    divide(ONE, left.lead.coefficient), charge);
  addMultiple(remainder, right.polynomial, difference(lcm, right.lead.exponents),
    divide(negate(ONE), right.lead.coefficient), charge);
  return remainder;
}

/** Verify target = sum_i multipliers[i] * generators[i] over Q. */
export function verifyIdealMembership(problem, witness, work = DEFAULT_WORK) {
  const input = record(problem, ['variables', 'generators', 'target'], 'ideal membership problem');
  const { multipliers } = record(witness, ['multipliers'], 'ideal membership witness');
  const variables = variableCount(input.variables);
  const charge = workBudget(work);
  const generators = readPolynomials(input.generators, variables, charge, 'generators');
  const target = readPolynomial(input.target, variables, charge, 'target');
  array(multipliers, generators.length, 'membership multipliers');
  const coefficients = readPolynomials(multipliers, variables, charge, 'membership multipliers');
  return isCombination(target, generators, coefficients, charge);
}

function readSquares(values, variables, charge, label) {
  const factors = readPolynomials(values, variables, charge, label);
  return Array.from(combination(factors, factors, charge).values());
}

/** Verify a lower or upper objective bound on a finite rational semialgebraic description. */
export function verifySemialgebraicBound(problem, witness, work = DEFAULT_WORK) {
  const input = record(problem, ['variables', 'objective', 'inequalities', 'equalities'],
    'semialgebraic bound problem');
  const {
    kind, value, remainder, inequalityMultipliers, equalityMultipliers,
  } = record(witness, ['kind', 'value', 'remainder', 'inequalityMultipliers', 'equalityMultipliers'],
    'semialgebraic bound witness');
  requireThat(kind === 'lower' || kind === 'upper', 'invalid semialgebraic bound direction');
  const variables = variableCount(input.variables);
  const charge = workBudget(work);
  const bound = readRational(value, 'objective bound');
  const objective = readPolynomial(input.objective, variables, charge, 'objective');
  const inequalities = boundedArray(input.inequalities, MAX_POLYNOMIALS, 'inequalities');
  const equalities = boundedArray(input.equalities, MAX_POLYNOMIALS, 'equalities');
  requireThat(inequalities.length + equalities.length <= MAX_POLYNOMIALS,
    'semialgebraic constraint budget exceeded', 'RESOURCE_LIMIT');
  array(inequalityMultipliers, inequalities.length, 'inequality multipliers');
  array(equalityMultipliers, equalities.length, 'equality multipliers');

  const inequalityTerms = readIndexed(inequalities, (constraint, i) => {
    const { polynomial, relation } = record(constraint, ['polynomial', 'relation'], `inequality ${i}`);
    requireThat(relation === 'nonnegative' || relation === 'nonpositive', 'invalid inequality direction');
    const parsed = readPolynomial(polynomial, variables, charge, `inequality ${i}`);
    if (relation === 'nonnegative') return parsed;
    return parsed.map(term => ({ ...term, coefficient: negate(term.coefficient) }));
  });
  const equalityTerms = readPolynomials(equalities, variables, charge, 'equalities');
  const inequalitySquares = readIndexed(inequalityMultipliers, (values, i) =>
    readSquares(values, variables, charge, `inequality multiplier ${i}`));
  const equalityPolynomials = readPolynomials(equalityMultipliers, variables, charge, 'equality multipliers');
  const freeSquares = readSquares(remainder, variables, charge, 'free sum of squares');

  const exponents = Array(variables).fill(0);
  const unit = [{ exponents, coefficient: ONE }];
  const sign = kind === 'lower' ? ONE : negate(ONE);
  const target = new Map();
  addMultiple(target, objective, exponents, sign, charge);
  if (!zero(bound)) {
    addMultiple(target, [{ exponents, coefficient: bound }], exponents, negate(sign), charge);
  }
  return isCombination(Array.from(target.values()), [unit, ...inequalityTerms, ...equalityTerms],
    [freeSquares, ...inequalitySquares, ...equalityPolynomials], charge);
}

/** Verify the supplied lexicographic Gröbner basis of the ideal generated by generators. */
export function verifyGroebnerBasis(problem, witness, work = DEFAULT_WORK) {
  return checkGroebnerBasis(problem, witness, workBudget(work));
}

function checkGroebnerBasis(problem, witness, charge) {
  const input = record(problem, ['variables', 'generators', 'basis'], 'Gröbner basis problem');
  const { basisCombinations } = record(witness, ['basisCombinations'], 'Gröbner basis witness');
  const variables = variableCount(input.variables);
  const generators = readPolynomials(input.generators, variables, charge, 'generators');
  const basis = readPolynomials(input.basis, variables, charge, 'basis').map(polynomial => {
    requireThat(polynomial.length > 0, 'a Gröbner basis polynomial must be nonzero');
    return { polynomial, lead: polynomial.at(-1) };
  });
  const combinations = readIndexed(array(basisCombinations, basis.length, 'basis combinations'), (row, i) => {
    array(row, generators.length, `basis combination ${i}`);
    return readPolynomials(row, variables, charge, `basis combination ${i}`);
  });

  if (!basis.every(({ polynomial }, i) => isCombination(polynomial, generators, combinations[i], charge))) {
    return false;
  }
  for (const generator of generators) {
    const remainder = new Map(generator.map(term => {
      charge();
      return [term.exponents.join(','), term];
    }));
    if (!reducesToZero(remainder, basis, charge)) return false;
  }
  for (const [i, left] of basis.entries()) {
    for (let j = i + 1; j < basis.length; j++) {
      if (!reducesToZero(criticalPair(left, basis[j], charge), basis, charge)) return false;
    }
  }
  return true;
}

const ordered = polynomial => Array.from(polynomial.values()).sort((a, b) => compareExponents(a.exponents, b.exponents));
const wirePolynomial = polynomial => ordered(polynomial).map(({ coefficient, exponents }) =>
  ({ exponents: exponents.slice(), coefficient: writeWireRational(coefficient) }));

function divisorOf(term, basis, charge) {
  return basis.find(({ lead }) => {
    charge();
    return lead.exponents.every((power, i) => power <= term.exponents[i]);
  });
}

/** Bounded Buchberger construction. Every admitted output is rechecked on the public wire representation. */
export function constructGroebnerBasis(problem, work = DEFAULT_WORK) {
  const input = record(problem, ['variables', 'generators'], 'basis construction problem');
  const variables = variableCount(input.variables);
  const charge = workBudget(work);
  const generators = readPolynomials(input.generators, variables, charge, 'generators');
  const unit = { coefficient: ONE, exponents: Array(variables).fill(0) };
  const basis = [];
  for (const [i, polynomial] of generators.entries()) {
    if (polynomial.length) basis.push({ polynomial, lead: polynomial.at(-1),
      combination: generators.map((_, j) => i === j ? [unit] : []) });
  }
  // Each pair recorded here has a standard representation using the current
  // basis, including a nonzero remainder if it was added as a new basis element.
  const resolved = [];
  const paired = (i, j) => resolved[Math.max(i, j)]?.has(Math.min(i, j));
  for (let j = 0; j < basis.length; j++) {
    resolved[j] = new Set();
    for (let i = 0; i < j; i++) {
      const a = basis[i], b = basis[j];
      charge();
      if (a.lead.exponents.every((power, k) => power === 0 || b.lead.exponents[k] === 0)) {
        resolved[j].add(i);
        continue;
      }
      const lcm = a.lead.exponents.map((p, k) => Math.max(p, b.lead.exponents[k]));
      const covered = [...resolved[j]].some(k => {
        charge();
        return paired(i, k) && basis[k].lead.exponents.every((power, axis) => power <= lcm[axis]);
      });
      if (covered) {
        resolved[j].add(i);
        continue;
      }
      const value = new Map(), combination = generators.map(() => new Map());
      function accumulate(element, shift, scale) {
        addMultiple(value, element.polynomial, shift, scale, charge);
        element.combination.forEach((coefficient, k) =>
          addMultiple(combination[k], coefficient, shift, scale, charge));
      }
      accumulate(a, difference(lcm, a.lead.exponents), divide(ONE, a.lead.coefficient));
      accumulate(b, difference(lcm, b.lead.exponents), divide(negate(ONE), b.lead.coefficient));
      while (value.size) {
        const lead = leadingTerm(value, charge);
        const divisor = divisorOf(lead, basis, charge);
        if (!divisor) {
          requireThat(basis.length < MAX_POLYNOMIALS, 'constructed basis exceeds its size budget', 'RESOURCE_LIMIT');
          basis.push({ polynomial: ordered(value), lead, combination: combination.map(ordered) });
          break;
        }
        accumulate(divisor, difference(lead.exponents, divisor.lead.exponents),
          divide(negate(lead.coefficient), divisor.lead.coefficient));
      }
      resolved[j].add(i);
    }
  }
  const result = { basis: basis.map(b => wirePolynomial(b.polynomial)),
    basisCombinations: basis.map(b => b.combination.map(wirePolynomial)) };
  requireThat(checkGroebnerBasis({ ...input, basis: result.basis },
    { basisCombinations: result.basisCombinations }, charge), 'constructed basis failed independent replay');
  return result;
}
