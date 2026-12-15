import {
  ONE, ZERO, add, array, dimension, divide, equal, multiply, negate, positive, readRational,
  readVector, record, requireThat, subtract, writeWireRational,
} from '../exact.mjs';
import { expectation, finiteMoments } from './finite.mjs';

const sum = vector => vector.reduce(add, ZERO);
const encode = x => writeWireRational(x);
const square = x => multiply(x, x);
const less = (x, y) => positive(subtract(y, x));
const maximum = xs => xs.reduce((a, b) => less(a, b) ? b : a);
const validIndex = (x, n) => Number.isInteger(x) && x >= 0 && x < n && !Object.is(x, -0);

function size(xs, cap, name) {
  requireThat(Array.isArray(xs) && xs.length > 0 && xs.length <= cap, 'invalid ' + name + ' count');
  array(xs, xs.length, name);
  return xs.length;
}

function law(p) {
  const values = readVector(p, dimension(p, 'probabilities', 1), 'probabilities');
  requireThat(values.every(x => !positive(negate(x))) && equal(sum(values), ONE), 'invalid probability law');
  return values.flatMap((x, i) => positive(x) ? [i] : []);
}

/** Every row uses the same law on the same ordered atoms. */
export function verifyCommonLaw(problem, probabilities) {
  const { scores, minima } = record(problem, ['scores', 'minima'], 'common tests');
  const limits = readVector(minima, size(scores, 128, 'tests'), 'minima');
  law(probabilities);
  const means = scores.map(s => readRational(expectation(probabilities, s), 'mean'));
  return means.every((v, i) => !less(v, limits[i]));
}

/** A deterministic pair must appear in every allowed relation. */
export function verifySharedPair(relations, pair) {
  size(relations, 128, 'relations');
  const valid = p => array(p, 2, 'pair').every(x => validIndex(x, 1000000));
  requireThat(valid(pair), 'invalid selected pair');
  let accepted = true;
  for (const choices of relations) {
    size(choices, 1024, 'choices');
    requireThat(choices.every(valid), 'invalid pair in relation');
    accepted &&= choices.some(([a, b]) => pair[0] === a && pair[1] === b);
  }
  return accepted;
}

export function evaluateTwoChains(probabilities, left, right) {
  const n = dimension(probabilities, 'probabilities', 1);
  const a = readVector(left, n, 'first chain');
  const b = readVector(right, n, 'second chain');
  const mean = f => expectation(probabilities, a.map((x, i) => encode(f(x, b[i]))));
  return {
    meet: mean((x, y) => less(x, y) ? x : y), join: mean((x, y) => less(x, y) ? y : x),
    squaredDistance: mean((x, y) => square(subtract(x, y))),
  };
}

function prices(problem) {
  const n = size(problem.tests, 128, 'tests');
  const theta = readRational(problem.theta, 'theta');
  const log = readRational(problem.logCap, 'log cap');
  requireThat(positive(theta) && positive(log), 'nonpositive price');
  // A positive partial sum lower bounds exp(logCap).
  let term = ONE;
  let partial = ONE;
  for (let k = 1n; k <= 20n; k++) {
    term = divide(multiply(term, log), [k, 1n]);
    partial = add(partial, term);
  }
  requireThat(less([BigInt(n), 1n], partial), 'log cap too small');
  const ids = new Set();
  const tests = problem.tests.map(t => {
    const { id, bias } = record(t, ['id', 'bias'], 'test');
    requireThat(typeof id === 'string' && /^[A-Za-z0-9._-]{1,64}$/.test(id) && !ids.has(id), 'invalid test ID');
    ids.add(id);
    const allowance = readRational(bias, 'bias');
    requireThat(!positive(negate(allowance)), 'negative bias allowance');
    return { id, bias: allowance, weight: ONE, loss: ZERO, charge: ZERO, incidence: 0 };
  });
  return { theta, log, tests };
}

function fixed(cells, context, choose, limits) {
  const { tests, theta } = context;
  size(cells, limits.maxCells, 'cells');
  let count = 0;
  let rejected = 0;
  for (const cell of cells) {
    const { probabilities, rows } = record(cell, ['probabilities', 'rows'], 'cell');
    const support = law(probabilities);
    count += size(rows, tests.length, 'incidences');
    requireThat(count <= limits.maxIncidences, 'incidence budget exhausted', 'RESOURCE_LIMIT');
    const touched = new Set();
    const entries = rows.map(row => {
      const [index, raw] = array(row, 2, 'incidence');
      requireThat(validIndex(index, tests.length) && !touched.has(index), 'invalid or repeated incidence');
      touched.add(index);
      const scores = readVector(raw, probabilities.length, 'scores');
      requireThat(scores.every(x => !positive(negate(x))), 'negative score');
      const mean = readRational(expectation(probabilities, raw), 'expected score');
      const cap = multiply(theta, maximum(support.map(k => scores[k])));
      requireThat(!less([1n, 2n], cap), 'step exceeds half cap');
      return { t: tests[index], scores, mean, cap };
    });
    const prices = support.map(i => sum(entries.map(e => multiply(e.t.weight, e.scores[i]))));
    const best = maximum(prices);
    const selected = choose(support, prices.findIndex(x => equal(x, best)));
    if (!equal(prices[support.indexOf(selected)], best)) rejected++;
    for (const { t, scores, mean, cap } of entries) {
      const delta = subtract(mean, scores[selected]);
      t.loss = add(t.loss, delta);
      t.charge = add(t.charge, square(cap));
      t.weight = multiply(t.weight, add(ONE, multiply(theta, delta)));
      t.incidence++;
    }
  }
  return { rejected, incidences: count, branches: 0 };
}

function conditional(root, context, choose, limits) {
  const { tests, theta } = context;
  let nodes = 0;
  let branches = 0;
  function compile(node, depth) {
    requireThat(++nodes <= limits.maxNodes && depth <= 24, 'tree budget exhausted', 'RESOURCE_LIMIT');
    if (node?.scores !== undefined) {
      record(node, ['scores'], 'leaf');
      return { mean: readVector(node.scores, tests.length, 'leaf scores') };
    }
    branches++;
    const { probabilities, children } = record(node, ['probabilities', 'children'], 'branch');
    const support = law(probabilities);
    const descendants = array(children, probabilities.length, 'children').map(x => compile(x, depth + 1));
    const moments = tests.map((_, t) => finiteMoments(probabilities, descendants.map(d => encode(d.mean[t]))));
    const mean = moments.map(m => readRational(m.meanLeft, 'mean'));
    const charge = moments.map(m => multiply(square(theta), readRational(m.varianceLeft, 'variance')));
    const factors = support.map(j => tests.map((_, t) => {
      const x = multiply(theta, subtract(mean[t], descendants[j].mean[t]));
      requireThat(!less(ONE, x), 'downward jump exceeds conditional cap');
      return divide(add(add(ONE, x), square(x)), add(ONE, charge[t]));
    }));
    return { mean, charge, support, descendants, factors };
  }
  let branch = compile(root, 0);
  let rejected = 0;
  let path = 0;
  while (branch.support) {
    const { support, factors, charge, mean, descendants } = branch;
    const costs = factors.map(row => sum(row.map((factor, t) => multiply(factor, tests[t].weight))));
    const best = costs.reduce((a, b) => less(a, b) ? a : b);
    const selected = choose(support, costs.findIndex(x => equal(x, best)));
    const i = support.indexOf(selected);
    if (!equal(costs[i], best)) rejected++;
    branch = descendants[selected];
    tests.forEach((test, t) => {
      test.weight = multiply(test.weight, factors[i][t]);
      test.charge = add(test.charge, charge[t]);
      test.loss = add(test.loss, subtract(mean[t], branch.mean[t]));
      test.incidence++;
    });
    path++;
  }
  requireThat(branches > 0, 'expected a branching law');
  return { rejected, branches, incidences: path * tests.length };
}

function run(problem, witness, options = {}) {
  const tree = problem?.kind === 'conditional';
  record(problem, ['kind', 'tests', 'theta', 'logCap', tree ? 'root' : 'cells'], 'rounding problem');
  requireThat(tree || problem.kind === 'independent', 'unknown rounding model');
  const limits = { maxCells: 8192, maxIncidences: 65536, maxNodes: 2048 };
  for (const [k, v] of Object.entries(options)) {
    requireThat(Object.hasOwn(limits, k) && Number.isInteger(v) && v > 0 && v <= limits[k], 'invalid rounding limit');
    limits[k] = v;
  }
  const context = prices(problem);
  const { theta, log, tests } = context;
  const assignment = [];
  if (witness !== undefined) {
    record(witness, ['kind', 'theta', 'logCap', 'assignment'], 'shared assignment');
    requireThat(witness.kind === problem.kind && witness.theta === problem.theta && witness.logCap === problem.logCap,
      'model or pricing changed');
    size(witness.assignment, tree ? 24 : limits.maxCells, 'assignment');
  }
  function choose(support, best) {
    const selected = witness === undefined ? support[best] : witness.assignment[assignment.length];
    requireThat(validIndex(selected, 24) && support.includes(selected), 'selection outside common support');
    assignment.push(selected);
    return selected;
  }
  const stats = tree ? conditional(problem.root, context, choose, limits) : fixed(problem.cells, context, choose, limits);
  requireThat(witness === undefined || witness.assignment.length === assignment.length, 'unused assignment');
  const margins = tests.map(({ id, bias, charge, incidence, loss }) => {
    const bound = divide(add(log, charge), theta);
    const margin = subtract(bound, add(loss, bias));
    return { id, incidence, loss: encode(loss), bias: encode(bias), charge: encode(charge),
      bound: encode(bound), margin: encode(margin) };
  });
  const violated = margins.filter(m => m.margin.startsWith('-')).map(m => m.id);
  return {
    witness: { kind: problem.kind, theta: problem.theta, logCap: problem.logCap, assignment },
    ...stats, margins, violated, accepted: stats.rejected === 0 && violated.length === 0,
    maxLoss: encode(maximum(tests.map(t => t.loss))),
  };
}

export function planJointRounding(problem, limits) {
  return run(problem, undefined, limits).witness;
}

export function verifyJointRounding(problem, witness, limits) {
  requireThat(witness !== undefined, 'missing common assignment');
  return run(problem, witness, limits);
}
