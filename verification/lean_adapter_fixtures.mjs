import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { encodeCanonicalGoal } from '../companions/proof-runtime/admission.mjs';
import { generateLeanConsumer, generateLeanSignedGramCheckerConsumer } from '../companions/proof-runtime/lean-adapter.mjs';
import { certifyLinearProgram, planProof } from '../companions/proof-runtime/planner.mjs';
import { encodeProof } from '../companions/proof-runtime/verify.mjs';

const root = new URL('../companions/proof-runtime/examples/', import.meta.url);
const fixture = filename => JSON.parse(readFileSync(new URL(filename, root), 'utf8'));
const cases = [
  {
    key: 'signed-gram',
    mode: 'signed-gram',
    input: fixture('signed-gram.input.json'),
    goal: fixture('signed-gram.goal.json'),
  },
  {
    key: 'shifted-factor',
    mode: 'positive-definite',
    input: fixture('positive-definite.input.json'),
    goal: fixture('positive-definite.goal.json'),
  },
  {
    key: 'spectral-core-shift',
    mode: 'spectral-core-shift',
    input: fixture('spectral-core-shift.input.json'),
    goal: fixture('spectral-core-shift.goal.json'),
  },
  {
    key: 'linear-program-infeasible',
    certify: ({ problem, witness }) => certifyLinearProgram(problem, witness),
    input: fixture('linear-program-infeasible.input.json'),
    goal: fixture('linear-program-infeasible.goal.json'),
  },
  {
    key: 'linear-inconsistency',
    mode: 'linear-inconsistency',
    input: fixture('linear-inconsistency.input.json'),
    goal: fixture('linear-inconsistency.goal.json'),
  },
  {
    key: 'affine-quadratic',
    mode: 'affine-quadratic',
    input: fixture('affine-quadratic.input.json'),
    goal: fixture('affine-quadratic.goal.json'),
  },
  ...['stopping-cover', 'strict-high-path'].map(mode => ({
    key: mode, mode, input: fixture(`${mode}.input.json`), goal: fixture(`${mode}.goal.json`),
  })),
];

const [out, selected] = process.argv.slice(2);
if (!out || process.argv.length > 4) throw new Error('expected a new fixture output directory and optional fixture ID');
const fixtures = selected ? cases.filter(test => test.key === selected) : cases;
if (fixtures.length === 0) throw new Error('unknown fixture ID');
const generated = fixtures.map(test => {
  const certificate = test.certify ? test.certify(test.input) : planProof(test.mode, test.input);
  const proof = Buffer.from(encodeProof(certificate), 'utf8');
  const goal = Buffer.from(encodeCanonicalGoal(test.goal), 'utf8');
  return { key: test.key, proof, goal, ...generateLeanConsumer(proof, goal) };
});

const gram = generated.find(test => test.key === 'signed-gram');
if (gram) {
  generated.push({
    key: 'signed-gram-checker', proof: gram.proof, goal: gram.goal,
    ...generateLeanSignedGramCheckerConsumer(gram.proof, gram.goal),
  });
}

mkdirSync(out);
for (const test of generated) {
  const target = join(out, test.key);
  mkdirSync(target);
  const files = {
    'proof.json': test.proof,
    'goal.json': test.goal,
    'EncabulatorExpected.lean': test.expected,
    'EncabulatorConsumer.lean': test.consumer,
    'manifest.json': JSON.stringify(test.manifest, null, 2) + '\n',
  };
  for (const [file, contents] of Object.entries(files)) {
    writeFileSync(join(target, file), contents, { flag: 'wx' });
  }
}
