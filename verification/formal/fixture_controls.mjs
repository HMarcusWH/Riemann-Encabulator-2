import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { filterTerms } from './filter_witness.mjs';
import {
  admitProof, admitPositiveRealOptimum, positiveRealPolicy, admitPositiveRealBounds, positiveRealBoundsPolicy,
} from '../../companions/proof-runtime/admission.mjs';
import { ZERO, add, multiply, readRational, zero } from '../../companions/proof-runtime/exact.mjs';
import { affineLeanWitness } from '../../companions/proof-runtime/lean-affine-witness.mjs';

const [fixtures, output, option] = process.argv.slice(2);
const profiles = new Map([
  ['--filter-only', ['flat', 'PortableFilterCheck']],
  ['--contacts-only', ['contacts', 'PortableContactCheck']],
  ['--bounds-only', ['bounds', 'PortableBernsteinCheck']],
  ['--toeplitz-only', ['toeplitz', 'PortableToeplitzCheck']],
]);
const filterOnly = profiles.get(option);
if (process.argv.length !== (filterOnly ? 5 : 4)) {
  throw new Error('expected fixture directory, output directory and optional mode ' + [...profiles.keys()].join(', '));
}
const digest = data => createHash('sha256').update(data).digest('hex');
function rat(value) {
  if (typeof value !== 'string' || !/^-?\d+(?:\/[1-9]\d*)?$/.test(value)) throw new Error('invalid rational literal');
  return `(${value} : ℚ)`;
}
const vec = values => `![${values.map(rat).join(', ')}]`;
const mat = (rows, cols) => `(Matrix.of ![${rows.map(vec).join(', ')}] : Matrix (Fin ${rows.length}) (Fin ${cols}) ℚ)`;
const trans = (cols, height) => Array.from({ length: height }, (_, i) => cols.map(col => col[i]));
const list = values => `[${values.map(rat).join(', ')}]`;
const args = (...terms) => terms.join(' ');

function stopping(goal, w, cover) {
  const { nodes, limit, delay } = goal.problem;
  const chosen = new Set(cover ? w.cover : w.path);
  function tree(i) {
    const node = nodes[i];
    return node.kind === 'leaf' ? `(.leaf ${rat(node.cost)})`
      : `(.fork ${rat(node.cost)} ${tree(node.left)} ${tree(node.right)})`;
  }
  function witness(i) {
    const node = nodes[i];
    if (cover) return chosen.has(i) ? '.stop' : `(.both ${witness(node.left)} ${witness(node.right)})`;
    if (node.kind === 'leaf') return '.finish';
    const branch = chosen.has(node.left) ? 'left' : 'right';
    return `(.${branch} ${witness(node[branch])})`;
  }
  const treeTerm = tree(0), witnessTerm = witness(0);
  return {
    call: args('PortableStopping.' + (cover ? 'checkCover' : 'checkPath'), rat(limit), treeTerm, delay, witnessTerm),
    theoremArguments: args(treeTerm, rat(limit), delay, witnessTerm),
  };
}

function render(goal, proof) {
  const byId = new Map(proof.steps.map(s => [s.id, s]));
  const root = byId.get(proof.conclusion);
  const w = root.witness;
  const children = step => step.premises.map(id => byId.get(id));
  if (root.rule === 'positiveRealFilterOptimum') {
    // Admission has already bound the original matrix and sign list to the caller's goal.
    // The Lean subcase also requires every nonconstant box moment to vanish.
    const { rows, columns, signs, rowMajor } = children(root)[0].witness;
    const matrix = Array.from({ length: rows }, (_, i) => rowMajor.slice(i*columns, (i+1)*columns));
    const boxes = w.lower.map(({ sign, box }) => {
      const weights = Array(rows).fill('0');
      for (const [i, x] of box) weights[i] = x;
      for (let j = 1; j < columns; j++) {
        const sum = box.reduce((t, [i, x]) => add(t, multiply(readRational(x), readRational(matrix[i][j]))), ZERO);
        if (!zero(sum)) throw new Error('nonzero moment outside the flat-dual theorem');
      }
      return `if t = ${rat(sign)} then ${vec(weights)} else `;
    });
    const data = `(![${matrix.map(vec).join(', ')}] : PortableFilter.Rows ${rows} ${columns-1})`;
    return args('PortableFilter.check', data, list(signs), rat(w.sign), rat(goal.value), vec(w.a),
      `(fun t => ${boxes.join('')}(fun _ => 0))`, w.boundary === 'l1' ? 'none' : '(some 18)');
  }
  if (root.rule === 'linearInconsistency') {
    return args('PortableLinear.checkInconsistency', mat(goal.system.matrix, goal.system.variables), vec(goal.system.rhs), vec(w.left));
  }
  if (root.rule === 'linearProgramCertificate') {
    const { objective, constraints, rhs } = goal.problem;
    const system = args(mat(constraints, objective.length), vec(rhs));
    if (w.kind === 'infeasible') return args('PortableLinear.checkFarkas', system, vec(w.dual));
    if (w.kind === 'optimal') return args('PortableLinear.checkOptimal', system, vec(objective), vec(goal.point), vec(w.dual), rat(goal.value));
    if (w.kind === 'unbounded') return args('PortableLinear.checkUnbounded', system, vec(objective), vec(w.primal), vec(w.ray));
  }
  if (root.rule === 'stoppingCover' || root.rule === 'strictHighPath') return stopping(goal, w, root.rule === 'stoppingCover');
  if (root.rule === 'sumOfSquares') return args('PortableSOS.check', list(goal.coefficients), `[${w.squares.map(list).join(', ')}]`);
  if (root.rule === 'uniqueGlobalMinimum') {
    const p = goal.problem;
    const [, positive] = children(root);
    const [basis] = children(positive);
    const ldl = positive.witness;
    const aux = affineLeanWitness(p, basis.witness, ldl);
    const n = p.linear.length, m = p.rhs.length, r = ldl.diagonal.length;
    return args('PortableAffine.check', mat(p.hessian, n), mat(p.constraints, n), vec(p.rhs), vec(p.linear),
      vec(goal.point), rat(goal.value), mat(trans(basis.witness.columns, n), r), mat(aux.coordinates, n),
      mat(aux.residual, m), mat(ldl.lower, r), mat(aux.lowerInverse, r), vec(ldl.diagonal));
  }
  const n = goal.matrix.length;
  const matrix = mat(goal.matrix, n);
  if (root.rule === 'positiveByShiftedFactor') return args('PortableShifted.check', matrix, mat(w.factor, w.factor[0].length), rat(w.shift));
  if (root.rule === 'positiveByLdl') return args('PortableLDL.check', matrix, mat(w.lower, n), vec(w.diagonal));
  if (root.rule === 'singularSchurWitness') {
    return args('PortableSchur.check', matrix, vec(goal.witness), rat(goal.quadraticValue), mat(w.predecessorLdl.lower, n - 1),
      vec(w.predecessorLdl.diagonal), vec(w.kernel), rat(w.scale));
  }
  if (root.rule === 'spectralCoreShift') {
    const [leak, psd] = children(root);
    const [core, shift] = children(leak);
    const { columns, coordinates, projector } = core.witness;
    return args('PortableSpectral.check', matrix, mat(projector, n), mat(trans(columns, n), columns.length),
      mat(coordinates, n), mat(psd.witness.lower, columns.length), vec(psd.witness.diagonal),
      rat(goal.lowerBound), rat(shift.witness), rat(leak.witness.eta));
  }
  throw new Error(`unregistered terminal rule ${root.rule}`);
}

const registry = JSON.parse(readFileSync(new URL('./registry.json', import.meta.url), 'utf8'));
const modules = filterOnly ? [filterOnly[1]] : Object.keys(registry.modules);
const acceptedRules = new Map(Object.values(registry.modules).flat().map(([rule, predicate, theorem]) => [rule, { predicate, theorem }]));
const ids = filterOnly ? ['positive-real-' + filterOnly[0]] : ['affine-quadratic', 'linear-inconsistency', 'linear-program-infeasible', 'linear-program-optimal',
  'linear-program-unbounded', 'positive-ldl', 'shifted-factor', 'singular-schur', 'spectral-core-shift',
  'stopping-cover', 'strict-high-path', 'sum-of-squares', 'positive-real-flat',
  'positive-real-contacts', 'positive-real-bounds', 'positive-real-toeplitz'];
const imports = [...modules, 'Mathlib.LinearAlgebra.Matrix.Notation'];
const source = [...(filterOnly ? ['module', ''] : []),
  ...imports.map(name => (filterOnly ? 'public import ' : 'import ') + name),
  ...(filterOnly ? ['', 'public section'] : []), '',
  'set_option maxHeartbeats 4000000', 'open Matrix Encabulator', 'namespace Encabulator.PortableFixtureControls',
  (filterOnly ? '' : 'private ') + 'abbrev conclusionOf {p : Prop} (_ : p) : Prop := p'];
const bindings = [];
for (const id of ids) {
  const filter = id.startsWith('positive-real-');
  const mode = filter ? id.slice('positive-real-'.length) : undefined;
  const path = filterOnly ? fixtures : mode === 'flat'
    ? fileURLToPath(new URL('../../qa/integration/filter/multitie', import.meta.url))
    : filter ? fileURLToPath(new URL('./filters/' + mode, import.meta.url)) : join(fixtures, id);
  const proofBytes = readFileSync(join(path, 'proof.json'));
  const goalBytes = readFileSync(join(path, 'goal.json'));
  const verdict = mode === 'bounds' ? admitPositiveRealBounds(goalBytes, proofBytes, positiveRealBoundsPolicy())
                : filter ? admitPositiveRealOptimum(goalBytes, proofBytes, positiveRealPolicy())
                         : admitProof(proofBytes, goalBytes);
  if (verdict.status !== 'established') throw new Error(`${id}: ${verdict.message}`);
  const proof = JSON.parse(proofBytes);
  const root = proof.steps.find(s => s.id === proof.conclusion);
  const rule = filter && mode !== 'bounds' ? root.rule + '/' + mode :
    root.rule === 'linearProgramCertificate' ? root.rule + '/' + root.witness.kind : root.rule;
  if (!acceptedRules.has(rule)) throw new Error(`${id}: terminal rule missing from formal registry`);
  const name = id.replaceAll('-', '_');
  const terms = filter && mode !== 'flat'
    ? filterTerms(mode, path, proof.steps.find(step => step.id === root.premises[0]).witness,
      root.witness, name, source, digest, Boolean(filterOnly))
    : render(JSON.parse(goalBytes), proof);
  const call = typeof terms === 'string' ? terms : terms.call;
  const theoremArguments = typeof terms === 'string' ? terms.slice(terms.indexOf(' ') + 1) : terms.theoremArguments;
  const { predicate, theorem } = acceptedRules.get(rule);
  if (!call.startsWith(predicate.replace(/^Encabulator\./, '') + ' ')) throw new Error(`${id}: wrong checker`);
  const application = `${theorem} ${theoremArguments} ${name}`;
  source.push('', `theorem ${name} : ${call} = true := by decide +kernel`,
    `theorem ${name}_conclusion : conclusionOf (${application}) :=\n  ${application}`);
  bindings.push({ id, rule, predicate, theorem, declaration: `Encabulator.PortableFixtureControls.${name}`,
    conclusion: `Encabulator.PortableFixtureControls.${name}_conclusion`,
    proofSha256: digest(proofBytes), goalSha256: digest(goalBytes), ...terms.extra });
}
if (!filterOnly && new Set(bindings.map(row => row.rule)).size !== acceptedRules.size) {
  throw new Error('missing registered fixture');
}
source.push('', 'end Encabulator.PortableFixtureControls', '',
  ...bindings.flatMap(row => [row.declaration, row.conclusion].map(name => '#print axioms ' + name)));
const generated = source.join('\n') + '\n';
if (Buffer.byteLength(generated) > 4_194_304) throw new Error('generated Lean exceeds export budget');
writeFileSync(join(output, 'PortableFixtureControls.lean'), generated, { flag: 'wx' });
writeFileSync(join(output, 'portable-checker-bindings.json'), JSON.stringify(bindings, null, 2) + '\n', { flag: 'wx' });
