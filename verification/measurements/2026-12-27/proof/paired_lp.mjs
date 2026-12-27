// Run from the candidate checkout with the baseline checkout as argument.
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

if (process.argv.length !== 3) throw new Error('one baseline checkout required');
const moduleAt = (tree, name) =>
  import(pathToFileURL(resolve(tree, 'companions/proof-runtime/domains', name)));
const { planLinearProgram: original } = await moduleAt(process.argv[2], 'linear-program.mjs');
const { planLinearProgram: changed } = await moduleAt('.', 'linear-program.mjs');
const { verifyLinearProgram } = await moduleAt(process.argv[2], 'certificates.mjs');
if (original === changed) throw new Error('separate checkouts required');

const problems = [];
for (let n = 1; n <= 12; n++) for (const sign of [1, -1]) {
  const constraints = Array.from({ length: n }, (_, i) =>
    Array.from({ length: 2 * n }, (_, j) => i === j % n ? '1' : '0'));
  constraints.push(Array(2 * n).fill('1'));
  problems.push({
    constraints, objective: Array(2 * n).fill('1'), rhs: [...Array(n).fill('1'), String(n + sign)],
  });
}

// Two warm-up pairs then seven alternating pairs. Include independent admission
// for every returned witness. A budget stop reduces coverage.
for (const systems of [2, 256]) for (const reduceColumns of [true, false]) {
  const completed = [0, 0], sample = [[], []];
  for (let pair = -2; pair < 7; pair++) for (let turn = 0; turn < 2; turn++) {
    const k = (pair + 2 + turn) % 2, plan = [original, changed][k];
    let solved = 0;
    const start = performance.now();
    for (const p of problems) {
      const out = plan(p, { systems, reduceColumns });
      if (out.status === 'verified') {
        if (out.witness.kind !== 'infeasible' || !verifyLinearProgram(p, out.witness)) {
          throw new Error('infeasibility witness failed independent replay');
        }
        solved++;
      } else if (out.reason !== 'solve-budget') {
        throw new Error('unexpected refusal');
      }
    }
    const elapsed = performance.now() - start;
    if (pair >= 0) sample[k].push(elapsed);
    completed[k] = solved;
  }
  const median = sample.map(row => row.toSorted((a, b) => a - b)[3]);
  console.log(JSON.stringify({ systems, reduceColumns, completed, median, sample }));
}
