import { ONE, ZERO, add, array, readRational, record, requireThat, subtract, writeWireRational } from '../exact.mjs';
import { monic, multiplyPolynomials, readPolynomial, simplifyRationalFunction, trim } from './algebra.mjs';

const MAX_EXPRESSION_NODES = 64;
const binary = new Set(['add', 'subtract', 'multiply', 'divide']);
const wire = polynomial => polynomial.map(value => writeWireRational(value, 'expression coefficient'));

function combine(left, right, operation) {
  const width = Math.max(left.length, right.length);
  return trim(Array.from({ length: width }, (_, index) =>
    operation(left[index] ?? ZERO, right[index] ?? ZERO)));
}

function restrictions(...groups) {
  const unique = new Map(groups.flatMap(group => [...group]));
  return [...unique].sort(([left], [right]) => left < right ? -1 : Number(left > right));
}

function fold(node, parents, facts) {
  const left = facts[parents[0]];
  const right = facts[parents[1]];
  const exclusions = restrictions(left.nonzero, right.nonzero);
  const product = multiplyPolynomials;
  let numerator;
  let denominator;
  switch (node.op) {
  case 'divide': {
    requireThat(right.numerator.length > 0, 'expression divides by the identically zero function');
    numerator = product(left.numerator, right.denominator);
    denominator = product(left.denominator, right.numerator);
    if (right.numerator.length > 1) {
      const polynomial = wire(monic(right.numerator));
      exclusions.push([JSON.stringify(polynomial), polynomial]);
    }
    break;
  }
  case 'multiply':
    numerator = product(left.numerator, right.numerator);
    denominator = product(left.denominator, right.denominator);
    break;
  default:
    numerator = combine(product(left.numerator, right.denominator),
      product(right.numerator, left.denominator), node.op === 'add' ? add : subtract);
    denominator = product(left.denominator, right.denominator);
  }
  const simplified = simplifyRationalFunction(wire(numerator), wire(denominator));
  return {
    numerator: readPolynomial(simplified.numerator),
    denominator: readPolynomial(simplified.denominator),
    nonzero: restrictions(exclusions),
  };
}

/** Lower a finite one-variable expression DAG to its exact rational function and domain. */
export function normalizeRationalExpression(nodes) {
  requireThat(Array.isArray(nodes) && nodes.length > 0, 'expression requires a nonempty node array');
  requireThat(nodes.length <= MAX_EXPRESSION_NODES, 'expression node limit exceeded', 'RESOURCE_LIMIT');
  array(nodes, nodes.length, 'expression nodes');
  const facts = [];
  const graph = [];
  for (const [index, node] of nodes.entries()) {
    requireThat(node !== null && typeof node === 'object' && Object.hasOwn(node, 'op'),
      'expected an expression node');
    let parents = [];
    if (binary.has(node.op)) {
      record(node, ['op', 'left', 'right'], 'binary expression');
      parents = [node.left, node.right];
      requireThat(parents.every(parent => Number.isSafeInteger(parent) && parent >= 0 && parent < index),
        'expression references must identify earlier nodes');
      facts.push(fold(node, parents, facts));
    } else {
      const literal = node.op === 'constant';
      requireThat(literal || node.op === 'variable', 'unsupported expression operation');
      record(node, literal ? ['op', 'value'] : ['op'], 'expression leaf');
      const numerator = literal ? trim([readRational(node.value, 'constant')]) : [ZERO, ONE];
      facts.push({ numerator, denominator: [ONE], nonzero: [] });
    }
    graph.push(parents);
  }
  const reached = new Set();
  const pending = [graph.length - 1];
  while (pending.length) {
    const index = pending.pop();
    if (reached.has(index)) continue;
    reached.add(index);
    pending.push(...graph[index]);
  }
  requireThat(reached.size === graph.length, 'expression contains nodes outside the root dependency graph');
  const { numerator, denominator, nonzero } = facts.at(-1);
  return { numerator: wire(numerator), denominator: wire(denominator), nonzero: nonzero.map(entry => entry[1]) };
}

/** Check algebraic equality everywhere both expressions are defined. */
export function compareRationalExpressions(left, right) {
  const l = normalizeRationalExpression(left);
  const r = normalizeRationalExpression(right);
  const exclusions = expression => expression.nonzero.map(poly => [JSON.stringify(poly), poly]);
  return {
    equal: JSON.stringify([l.numerator, l.denominator]) === JSON.stringify([r.numerator, r.denominator]),
    nonzero: restrictions(exclusions(l), exclusions(r)).map(entry => entry[1]),
  };
}
