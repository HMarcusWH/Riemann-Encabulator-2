// Optional large-contact replay. All inputs are admitted before rendering.
// Each leaf carries its original rows and box slices. Internal nodes expose
// only exact totals, checked by kernel reduction against their two children.
import { createHash } from 'node:crypto';
import { readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { admitPositiveRealOptimum, positiveRealPolicy } from '../../companions/proof-runtime/admission.mjs';
import {
  ZERO, add, dot, multiply, positive, readRational, requireThat, vectorAdd, writeRational,
} from '../../companions/proof-runtime/exact.mjs';
import { filterArithmetic } from '../../companions/proof-runtime/domains/positive-real.mjs';
import { MAX_WIRE_BYTES } from '../../companions/proof-runtime/verify.mjs';
import { contactBoundary, contactProof } from './filter_witness.mjs';

const [path, out] = process.argv.slice(2);
requireThat(process.argv.length === 4, 'expected packet and output directories');
const digest = data => createHash('sha256').update(data).digest('hex');
function bytes(name) {
  const file = join(path, name);
  requireThat(statSync(file).size <= MAX_WIRE_BYTES, 'input too large');
  return readFileSync(file);
}

const goal = bytes('goal.json'), proof = bytes('proof.json');
const verdict = admitPositiveRealOptimum(goal, proof, positiveRealPolicy());
requireThat(verdict.status === 'established', verdict.message);
const { steps, conclusion } = JSON.parse(proof);
const root = steps.find(step => step.id === conclusion);
const p = steps.find(step => step.id === root.premises[0]).witness;
const w = root.witness;
requireThat(p.rows <= 4096, 'too many rows for chunked Lean replay');
const { bytes: contacts, items } = contactProof(path, p, w, filterArithmetic());
const signs = '[' + p.signs.join(', ') + ']';
const a = w.a.map(x => readRational(x)), s = readRational(w.sign);
const rows = Array.from({ length: p.rows }, (_, i) =>
  p.rowMajor.slice(i * p.columns, (i + 1) * p.columns).map(x => readRational(x)));
const boxes = items.map(({ box }) => {
  const dense = Array(p.rows).fill(ZERO);
  for (const [i, weight] of box) dense[i] = readRational(weight);
  return dense;
});

const q = x => '(' + x + ' : ℚ)';
const rat = x => q(writeRational(x));
const vec = v => '![' + v.map(rat).join(', ') + ']';
const matrix = m => '![' + m.map(vec).join(', ') + ']';
// Admission requires either a singleton sign or [-1, 1].
const bySign = v => v.length === 1 ? '(fun _ => ' + v[0] + ')'
  : '(fun t => if t = -1 then ' + v[0] + ' else ' + v[1] + ')';

const n = p.columns - 1;
const blockSize = 16;
const namespace = 'Encabulator.ContactChunks';
const source = [
  'module', 'public import PortableFilterChunks', 'public import Mathlib.LinearAlgebra.Matrix.Notation',
  'public section', 'open Encabulator.PortableFilter', 'namespace ' + namespace,
  'set_option maxHeartbeats 4000000', 'abbrev conclusionOf {p : Prop} (_ : p) : Prop := p',
  `def a : Vec ${p.columns} := ${vec(a)}`,
];
let count = 0;
function render(lo, hi) {
  const leaf = hi - lo <= blockSize;
  let left, right, value, moments;
  if (leaf) {
    value = ZERO;
    moments = boxes.map(() => Array(p.columns).fill(ZERO));
    for (let i = lo; i < hi; i++) {
      const term = multiply(s, dot(rows[i], a));
      if (positive(term)) value = add(value, term);
      boxes.forEach((box, j) => {
        const signed = multiply(readRational(p.signs[j]), box[i]);
        moments[j] = vectorAdd(moments[j], rows[i].map(x => multiply(x, signed)));
      });
    }
  } else {
    const mid = Math.floor((lo + hi) / 2);
    left = render(lo, mid);
    right = render(mid, hi);
    value = add(left.value, right.value);
    moments = left.moments.map((v, j) => vectorAdd(v, right.moments[j]));
  }
  const i = count++;
  source.push(`def v${i} : ℚ := ${rat(value)}`,
    `def ms${i} : ℚ → Vec ${p.columns} := ${bySign(moments.map(vec))}`);
  let proofTerm;
  if (leaf) {
    source.push(
      `def rows${i} : Rows ${hi-lo} ${n} := ${matrix(rows.slice(lo, hi))}`,
      `def box${i} : ℚ → Vec ${hi-lo} := ${bySign(boxes.map(u => vec(u.slice(lo, hi))))}`,
      `noncomputable def f${i} : Objective ${n} := realCost rows${i}`,
      `theorem block${i} : blockOk rows${i} ${signs} ${rat(s)} a box${i} v${i} ms${i} = true := by decide +kernel`);
    proofTerm = `block_sound _ _ _ _ _ _ _ block${i}`;
  } else {
    const l = left.i, r = right.i;
    source.push(
      `noncomputable def f${i} : Objective ${n} := fun t x => f${l} t x + f${r} t x`,
      `theorem join${i} : joinBlocksOk ${signs} v${l} v${r} v${i} ms${l} ms${r} ms${i} = true := by decide +kernel`);
    proofTerm = `joinBlocks_sound ok${l} ok${r} _ _ join${i}`;
  }
  source.push(`theorem ok${i} : BlockFacts f${i} ${signs} ${rat(s)} a v${i} ms${i} := ${proofTerm}`);
  return { i, value, moments };
}

const { i, value } = render(0, p.rows);
requireThat(writeRational(value) === JSON.parse(goal).value, 'chunk sum differs from admitted optimum');
const prices = bySign(items.map(item => q(item.value)));
const atoms = bySign(items.map(item => '[' +
  item.contacts.map(([x, t]) => '(' + q(x) + ', ' + q(t) + ')').join(', ') + ']'));
const boundary = w.boundary === 'l1' ? 'none' : '(some ' + contactBoundary(a) + ')';
const application = `closeContacts_sound ok${i} _ _ _ done`;
source.push(
  'def prices : ℚ → ℚ := ' + prices,
  'def atoms : ℚ → Atoms := ' + atoms,
  `theorem done : closeContactsOk ${signs} ${rat(s)} a v${i} ms${i} prices atoms ${boundary} = true := by decide +kernel`,
  `theorem conclusion : conclusionOf (${application}) := ${application}`,
  '#print axioms conclusion', `#print axioms ok${i}`, 'end ' + namespace);
const generated = source.join('\n') + '\n';
requireThat(Buffer.byteLength(generated) <= 4_194_304, 'generated Lean exceeds export budget');
const binding = {
  proofSha256: digest(proof), goalSha256: digest(goal), contactsSha256: digest(contacts),
  sourceSha256: digest(generated), rows: p.rows, blockSize, blocks: (count + 1) / 2,
  objective: namespace + '.f' + i, conclusion: namespace + '.conclusion',
};
writeFileSync(join(out, 'ContactChunks.lean'), generated, { flag: 'wx' });
writeFileSync(join(out, 'contact-chunks.json'), JSON.stringify(binding, null, 2) + '\n', { flag: 'wx' });
