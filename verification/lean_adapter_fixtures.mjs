import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { encodeCanonicalGoal } from '../companions/proof-runtime/admission.mjs';
import { generateLeanConsumer, generateLeanSignedGramCheckerConsumer } from '../companions/proof-runtime/lean-adapter.mjs';
import { planProof } from '../companions/proof-runtime/planner.mjs';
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
];

if (process.argv.length !== 3) throw new Error('expected a new fixture output directory');
const out = process.argv[2];
const generated = cases.map(test => {
  const proof = Buffer.from(encodeProof(planProof(test.mode, test.input)), 'utf8');
  const goal = Buffer.from(encodeCanonicalGoal(test.goal), 'utf8');
  return { key: test.key, proof, goal, ...generateLeanConsumer(proof, goal) };
});

const gram = generated.find(test => test.key === 'signed-gram');
generated.push({
  key: 'signed-gram-checker', proof: gram.proof, goal: gram.goal,
  ...generateLeanSignedGramCheckerConsumer(gram.proof, gram.goal),
});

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
