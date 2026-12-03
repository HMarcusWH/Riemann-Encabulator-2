import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { buildTypedGoal, inspectGoal } from '../domains/typed-target.mjs';
import { handleMachineRequest } from '../machine.mjs';

const vec = entries => ({ type:'vector', length:entries.length, entries });
const mat = (rows, columns, entries) => ({ type:'matrix', rows, columns, entries });
const target = (predicate,args) => ({predicate, arguments:args});
const machine = request => handleMachineRequest(Buffer.from(JSON.stringify({id:'a', ...request})));
const examples = fileURLToPath(new URL('../examples/',import.meta.url));
const cli = fileURLToPath(new URL('../cli.mjs',import.meta.url));
const names = ['affine-quadratic','linear-inconsistency','linear-program','linear-program-infeasible',
  'linear-program-unbounded','positive-definite','signed-gram','spectral-core-shift','stopping-cover',
  'strict-high-path','sum-of-squares'];

test('all eleven supported predicates compile to the same bytes as independently authored reference goals', () => {
  function lift(value, field) {
    if (['matrix','hessian','constraints'].includes(field)) return mat(value.length,value[0].length,value);
    if (field === 'nodes') return {type:'tree',length:value.length,entries:value};
    if (Array.isArray(value)) return vec(value);
    if (typeof value !== 'object') return value;
    return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,lift(v,k)]));
  }
  for (const name of names) {
    const goal = JSON.parse(readFileSync(join(examples,`${name}.goal.json`),'utf8'));
    const {type,...args} = goal;
    const built = buildTypedGoal(target(type,lift(args)));
    assert.equal(built.goal,encodeCanonicalGoal(goal));
    assert.deepEqual(inspectGoal(Buffer.from(built.goal)), { formula:built.formula, goalSha256:built.goalSha256 });
    assert.match(built.formula,/∀|∃|∄|There exists|F = ∅/);
    assert.doesNotMatch(built.formula,/undefined|NaN/);
  }
});

test('typed arithmetic and dot products preserve exact rationals and explicit empty shapes', () => {
  const expression = target('uniqueGlobalMinimum', {
    problem:{hessian:mat(1,1,[['1']]),linear:vec(['0']),constraints:mat(0,1,[]),rhs:vec([])},
    point:vec(['0']),value:{op:'dot',args:[vec(['1/2','1/3']),vec(['2','-3'])]},
  });
  const built = buildTypedGoal(expression);
  assert.match(built.formula,/A = 0×1 \[\]/);
  assert.match(built.formula,/f\(u\) = 0/);
  assert.equal(JSON.parse(built.goal).value,'0');
  expression.arguments.problem.constraints.columns = 2;
  assert.throws(() => buildTypedGoal(expression),/dimension n/);
  const m = target('notPositiveSemidefinite',{matrix:mat(1,1,[['-1']]),witness:vec(['1'+'0'.repeat(260)]),quadraticValue:'-1'});
  assert.ok(buildTypedGoal(m).goal.includes(m.arguments.witness.entries[0]));
});

test('the grammar rejects code strings, unknown operators, malformed shapes and bounded work overflow', () => {
  const make = v => target('matrixLowerBound',{matrix:mat(1,1,[['1']]),lowerBound:v});
  for (const value of ['process.exit(1)','2/4',0.5,{op:'eval',args:['1']},{op:'sub',args:['2']},
    {op:'dot',args:[vec(['1']),vec([])]},{op:'div',args:['1','0']},{op:'neg',args:['1'],proof:'x'}]) {
    assert.throws(() => buildTypedGoal(make(value)),{code:'INVALID_PROOF'});
  }
  let deep = '1';
  for (let i=0;i<26;i++) deep={op:'neg',args:[deep]};
  assert.throws(() => buildTypedGoal(make(deep)),{code:'RESOURCE_LIMIT'});
  let broad = '0';
  for (let i=0;i<13;i++) broad={op:'add',args:[broad,broad]};
  assert.throws(() => buildTypedGoal(make(broad)),{code:'RESOURCE_LIMIT'});
  assert.equal(machine({command:'build-goal',expression:target('__proto__',{})}).status,'unsupported');
  assert.equal(machine({command:'build-goal',expression:make('0'),proof:'external'}).status,'invalid_input');
});

test('standalone CLI builds canonical bytes, displays the exact target and rejects a different admissible shape', t => {
  const dir = mkdtempSync(join(tmpdir(),'encab-ui05-'));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  const run = (...args) => spawnSync(process.execPath,[cli,...args],{encoding:'utf8'});
  const input = join(examples,'positive-definite.input.json');
  const statement = JSON.parse(readFileSync(join(examples,'positive-definite.goal.json'),'utf8'));
  const expression = target('positiveDefinite',{matrix:mat(2,2,[
    [{op:'div',args:['9','4']},'1'],['1',{op:'add',args:['3','-1']}],
  ])});
  const exprFile=join(dir,'expression.json'), goalFile=join(dir,'goal.json'), proofFile=join(dir,'proof.json');
  writeFileSync(exprFile,JSON.stringify(expression));
  const built = run('build-goal',exprFile);
  assert.equal(built.status,0,built.stderr);
  assert.equal(built.stdout,encodeCanonicalGoal(statement));
  writeFileSync(goalFile,built.stdout);
  const display = run('show-goal',goalFile);
  assert.equal(display.status,0,display.stderr);
  assert.match(display.stdout,/∀ x ∈ ℝ\^2, x ≠ 0 ⇒ xᵀAx > 0/);
  const plan=run('plan','positive-definite',input);
  assert.equal(plan.status,0,plan.stderr);
  writeFileSync(proofFile,plan.stdout);
  assert.equal(JSON.parse(run('admit',proofFile,goalFile).stdout).status,'established');
  expression.arguments.matrix.entries[0][0]='3';
  writeFileSync(exprFile,JSON.stringify(expression));
  const changed=run('build-goal',exprFile);
  writeFileSync(goalFile,changed.stdout);
  const reject=run('admit',proofFile,goalFile);
  assert.notEqual(reject.status,0);
  assert.equal(JSON.parse(reject.stdout).code,'TARGET_MISMATCH');
  const ndjson=[
    {id:'build',command:'build-goal',expression},
    {id:'view',command:'show-goal',goal:changed.stdout},
    {id:'independent',command:'admit',proof:plan.stdout,goal:built.stdout},
    {id:'missing',command:'admit',proof:plan.stdout},
  ].map(item=>JSON.stringify(item)).join('\n');
  const batch=spawnSync(process.execPath,[cli,'machine'],{input:ndjson,encoding:'utf8'});
  assert.equal(batch.status,0,batch.stderr);
  const [created,view,verified,missing]=batch.stdout.trimEnd().split('\n').map(line=>JSON.parse(line));
  assert.deepEqual([created.status,view.status,verified.status,missing.status],['constructed','inspected','established','invalid_input']);
  assert.equal(created.goalSha256,view.goalSha256);
  assert.equal(created.formula,view.formula);
  assert.equal(verified.formula+'\n',display.stdout);
  assert.equal(Object.hasOwn(created,'proof'),false);
});
