import { prepareCanonicalGoal } from '../admission.mjs';
import { encodeProof } from '../verify.mjs';
import { MAX_DIMENSION, ProofError, add, array, divide, dot, multiply, negate, readRational,
  record, requireThat, subtract, writeRational } from '../exact.mjs';

// Shapes use the same named dimension throughout one independent target.
const lp = { objective:'v:n', constraints:'m:k:n', rhs:'v:k' };
const quadratic = { hessian:'m:n:n', linear:'v:n', constraints:'m:k:n', rhs:'v:k' };
const tree = { nodes:'tree', delay:'delay', limit:'q' };
const signatures = {
  uniqueGlobalMinimum: { problem:quadratic, point:'v:n', value:'result' },
  notPositiveSemidefinite: { matrix:'m:n:n', witness:'rv:n', quadraticValue:'result' },
  positiveDefinite: { matrix:'m:n:n' },
  matrixLowerBound: { matrix:'m:n:n', lowerBound:'q' },
  linearProgramOptimal: { problem:lp, point:'v:n', value:'result' },
  linearProgramInfeasible: { problem:lp },
  linearProgramUnbounded: { problem:lp },
  linearSystemInconsistent: { system:{variables:'dim:n', matrix:'m:k:n', rhs:'v:k'} },
  polynomialNonnegative: { coefficients:'v:n' },
  stoppingCoverExists: { problem:tree },
  strictHighPathExists: { problem:tree },
};

function size(n) {
  requireThat(Number.isSafeInteger(n) && n >= 0, 'expected a nonnegative dimension');
  requireThat(n <= MAX_DIMENSION, 'typed dimension exceeds the wire profile', 'RESOURCE_LIMIT');
  return n;
}

function vector(term) {
  record(term, ['type','length','entries'], 'vector literal');
  requireThat(term.type === 'vector', 'expected a vector literal');
  return array(term.entries, size(term.length), 'vector entries');
}

function scalar(term, level, meter) {
  meter.charge(level);
  if (typeof term === 'string') return readRational(term, 'scalar literal');
  const { op, args } = record(term, ['op','args'], 'scalar expression');
  requireThat(['add','sub','mul','div','neg','dot'].includes(op), 'unknown scalar expression');
  array(args, op === 'neg' ? 1 : 2, 'scalar operands');
  const recurse = x => scalar(x, level + 1, meter);
  if (op === 'dot') {
    const left = vector(args[0]), right = vector(args[1]);
    requireThat(left.length === right.length, 'dot product dimensions differ');
    return dot(left.map(recurse), right.map(recurse));
  }
  const left = recurse(args[0]);
  if (op === 'neg') return negate(left);
  const right = recurse(args[1]);
  if (op === 'add') return add(left, right);
  if (op === 'sub') return subtract(left, right);
  if (op === 'mul') return multiply(left, right);
  return divide(left, right);
}

function lowerArguments(input, signature) {
  let remaining = 8_192;
  const meter = { charge(depth) {
    requireThat(depth <= 24 && --remaining >= 0, 'typed expression budget exhausted', 'RESOURCE_LIMIT');
  } };
  const dimensions = new Map();
  function bind(key, n) {
    size(n);
    requireThat(!dimensions.has(key) || dimensions.get(key) === n, `dimension ${key} disagrees with another field`);
    dimensions.set(key, n);
    return n;
  }
  function exact(term, result = false) {
    // The goal codec validates direct result literals against its wider result
    // profile. Input literals used as expression operands retain the input cap.
    if (result && typeof term === 'string') {
      meter.charge(0);
      requireThat(term.length <= 9_868, 'result literal exceeds the wire profile', 'RESOURCE_LIMIT');
      return term;
    }
    return writeRational(scalar(term, 0, meter));
  }
  function field(term, spec) {
    if (typeof spec !== 'string') {
      const keys = Object.keys(spec);
      record(term, keys, 'typed target fields');
      return Object.fromEntries(keys.map(key => [key, field(term[key], spec[key])]));
    }
    const [kind, a, b] = spec.split(':');
    if (kind === 'dim') return bind(a, term);
    if (kind === 'q' || kind === 'result') return exact(term, kind === 'result');
    if (kind === 'v' || kind === 'rv') {
      const entries = vector(term);
      bind(a, entries.length);
      return entries.map(x => exact(x, kind === 'rv'));
    }
    if (kind === 'm') {
      const {type, rows, columns, entries} = record(term, ['type','rows','columns','entries'], 'matrix literal');
      requireThat(type === 'matrix', 'expected a matrix literal');
      bind(a, rows);
      bind(b, columns);
      return array(entries, rows, 'matrix rows').map(row => array(row, columns, 'matrix columns').map(x => exact(x)));
    }
    if (kind === 'delay') {
      requireThat(Number.isSafeInteger(term) && term >= 0 && term <= 0xffff_ffff, 'invalid stopping delay');
      return term;
    }
    const {type, length, entries} = record(term, ['type','length','entries'], 'stopping tree literal');
    requireThat(type === 'tree', 'expected a stopping tree literal');
    return array(entries, size(length), 'tree nodes').map(node => {
      if (node?.kind === 'leaf') {
        record(node, ['kind','cost'], 'leaf');
        return { kind:'leaf', cost:exact(node.cost) };
      }
      record(node, ['kind','cost','left','right'], 'fork');
      requireThat(node.kind === 'fork', 'unknown stopping node');
      return { kind:'fork', cost:exact(node.cost), left:node.left, right:node.right };
    });
  }
  return field(input, signature);
}

const row = x => '[' + x.join(', ') + ']';
const matrix = (x, columns) => `${x.length}×${columns} [${x.map(row).join(', ')}]`;
const space = n => `ℝ^${n}`;

function formula(g) {
  if (Object.hasOwn(g, 'matrix')) {
    const n = g.matrix.length;
    const basis = `A = ${matrix(g.matrix,n)}\n`;
    if (g.type === 'positiveDefinite') return basis + `∀ x ∈ ${space(n)}, x ≠ 0 ⇒ xᵀAx > 0`;
    if (g.type === 'matrixLowerBound') {
      return basis + `A is Hermitian and ∀ z ∈ ℂ^${n}, Re(z*Az) ≥ (${g.lowerBound}) ‖z‖²`;
    }
    return basis + `v = ${row(g.witness)}\nvᵀAv = ${g.quadraticValue} and ∃ x ∈ ${space(n)}, xᵀAx < 0`;
  }
  if (g.type === 'polynomialNonnegative') {
    const p = g.coefficients.map((c,j) => j === 0 ? `(${c})` : `(${c})·x^${j}`).join(' + ');
    return `∀ x ∈ ℝ, ${p} ≥ 0`;
  }
  if (g.type === 'linearSystemInconsistent') {
    const s = g.system;
    return `A = ${matrix(s.matrix,s.variables)}\nb = ${row(s.rhs)}\n∄ x ∈ ${space(s.variables)}, Ax = b`;
  }
  const p = g.problem;
  if (Object.hasOwn(p, 'nodes')) {
    const nodes = p.nodes.map((node,i) => node.kind === 'leaf' ? `${i} leaf(${node.cost})`
      : `${i} fork(${node.cost}, children ${node.left}, ${node.right})`).join(' | ');
    const data = `T = ${nodes}\nEligible = leaves or nodes at depth ≥ ${p.delay}.\n`;
    return data + (g.type === 'stoppingCoverExists'
      ? `There exists a set of eligible nodes of cost ≤ ${p.limit} meeting every root-to-leaf path exactly once.`
      : `There exists a root-to-leaf path on which every eligible node has cost > ${p.limit}.`);
  }
  const quad = g.type === 'uniqueGlobalMinimum';
  const c = quad ? p.linear : p.objective;
  const data = `A = ${matrix(p.constraints,c.length)}\nb = ${row(p.rhs)}\nc = ${row(c)}\n`;
  if (quad) {
    return data + `H = ${matrix(p.hessian,c.length)}\nu = ${row(g.point)}\nf(x) = ½ xᵀHx + cᵀx\n`
      + `Au = b and f(u) = ${g.value}. ∀ x ∈ ${space(c.length)}, Ax = b and x ≠ u ⇒ f(x) > f(u).`;
  }
  const feasible = `F = {x ∈ ${space(c.length)} | Ax = b and x ≥ 0}\n`;
  if (g.type === 'linearProgramInfeasible') return data + feasible + 'F = ∅';
  if (g.type === 'linearProgramUnbounded') return data + feasible + '∀ B ∈ ℝ, ∃ x ∈ F, cᵀx < B';
  return data + feasible + `u = ${row(g.point)} ∈ F and cᵀu = ${g.value}. ∀ x ∈ F, cᵀu ≤ cᵀx.`;
}

/** Keep the rendering and the verifier bound to one validated goal. */
export function prepareTypedGoal(bytes) {
  const { statement, goalSha256, admit } = prepareCanonicalGoal(bytes);
  return Object.freeze({ formula: formula(statement), goalSha256, admit });
}

/** Describe the actual validated canonical bytes without asserting the goal. */
export function inspectGoal(bytes) {
  const { formula, goalSha256 } = prepareTypedGoal(bytes);
  return { formula, goalSha256 };
}

/** Build a caller-owned target from a bounded expression, independently of any proof. */
export function buildTypedGoal(expression) {
  const {predicate, arguments:input} = record(expression, ['predicate','arguments'], 'typed target expression');
  if (typeof predicate !== 'string' || !Object.hasOwn(signatures,predicate)) {
    throw new ProofError('UNSUPPORTED_GOAL', 'unsupported typed target predicate');
  }
  const args = lowerArguments(input, signatures[predicate]);
  // inspectGoal validates the exact encoded statement and binds the displayed digest.
  const goal = encodeProof({ type:predicate, ...args });
  return { goal, ...inspectGoal(Buffer.from(goal,'utf8')) };
}
