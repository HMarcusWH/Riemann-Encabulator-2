"""Fixed sparse, seeded and conditional common-support controls."""
from fractions import Fraction as Q
import json
from pathlib import Path
from random import Random
import subprocess

CHECK = """
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {planJointRounding,verifyJointRounding} from './domains/joint-rounding.mjs';
for (const problem of JSON.parse(readFileSync(0,'utf8'))) {
  const witness = planJointRounding(problem);
  const report = verifyJointRounding(problem, witness);
  assert.ok(report.accepted);
  if (problem.kind === 'conditional') {
    assert.equal(report.branches, 15);
    assert.deepEqual(witness.assignment, [1,1,1,1]);
    assert.equal(report.margins[0].charge, '0');
    problem.root.children[0].children.pop();
    assert.throws(()=>verifyJointRounding(problem,witness));
  } else if (problem.cells.length === 4096) {
    assert.equal(report.maxLoss,'0');
    assert.ok(report.margins.every(x=>x.bound==='52'));
    const control = verifyJointRounding(problem,{...witness,assignment:Array(4096).fill(0)});
    assert.equal(control.violated.length,32);
    assert.ok(!control.accepted);
  } else {
    assert.equal(report.maxLoss,'-1271/128');
  }
  console.log(problem.kind,witness.assignment.length,report.margins.length,report.maxLoss);
}
"""


def tests(n):
    return [dict(id="f"+str(i), bias="0") for i in range(n)]


def seeded():
    random = Random(384)
    for _ in range(512):
        p = Q(random.randint(1, 7), 16)
        rows = []
        for i in random.sample(range(23), 5):
            scores = [str(Q(random.randint(0, 8), 8)) for _ in range(3)]
            rows.append([i, scores+["1"]])
        yield dict(probabilities=[str(p), str(Q(1, 2)-p), "1/2", "0"], rows=rows)


def branch(bits):
    if len(bits) == 4:
        a, b, c, d = bits
        scores = [1, a, 1-a, b+d+2*c, d+c*(1-b), a*b+c*d, 3-sum(bits[:3])]
        return dict(scores=list(map(str, scores)))
    p = Q(sum(bits)+1, len(bits)+2)
    return dict(probabilities=[str(1-p), str(p)], children=[branch(bits+[i]) for i in (0, 1)])


if __name__ == "__main__":
    cells = [dict(probabilities=["1/2", "1/2", "0"],
                  rows=[[i, ["1", "0", "1"]], [i+1, ["0", "1", "1"]]])
             for i in range(0, 64, 2)]
    cases = [
        dict(kind="independent", cells=cells*128, tests=tests(64), theta="1/4", logCap="5"),
        dict(kind="independent", cells=list(seeded()), tests=tests(23), theta="1/2", logCap="4"),
        dict(kind="conditional", root=branch([]), tests=tests(7), theta="1/4", logCap="2")
    ]
    subprocess.run(["node", "--input-type=module", "-e", CHECK], input=json.dumps(cases),
                   text=True, check=True, cwd=Path(__file__).resolve().parents[3] / "companions/proof-runtime")
