// Separate registry for the closed P -> Q proof. Neither step is available
// through legacy verifyProof or through conditional proof admission.
import { createHash } from 'node:crypto';
import { array, record, requireThat } from './exact.mjs';
import {
  FILTER_CEILINGS, evaluateBounds, evaluatePositiveReal, filterArithmetic, readPositiveRealProblem,
} from './domains/positive-real.mjs';

export const PROBLEM = 'positiveRealFilterProblem';
export const OPTIMUM = 'positiveRealFilterOptimum';
export const BOUNDS = 'positiveRealFilterBoundsV1';
const POLICY = 'riemann-encabulator/rust-proof-policy-v1';

export function positiveRealPolicy(limits = {}) {
  return { format: POLICY, allowedAssumptions: [], allowedRules: [OPTIMUM, PROBLEM],
    limits: filterArithmetic(limits).limits };
}

export function positiveRealBoundsPolicy(limits = {}) {
  return { format: POLICY, allowedAssumptions: [], allowedRules: [BOUNDS, PROBLEM],
    limits: filterArithmetic(limits).limits };
}

function checkEnvelope(value, limits, encode) {
  let remaining = limits.maxNodes;
  function count(x, depth) {
    requireThat(--remaining >= 0 && depth <= limits.maxDepth, 'proof structure exceeds policy', 'RESOURCE_LIMIT');
    if (x !== null && typeof x === 'object') {
      for (const child of Object.values(x)) count(child, depth + 1);
    }
  }
  count(value, 0);
  requireThat(Buffer.byteLength(encode(value)) <= limits.maxWireBytes, 'wire size exceeds policy', 'RESOURCE_LIMIT');
}

export function problemHash(problem, encode) {
  return createHash('sha256').update(encode(problem)).digest('hex');
}

export function filterRules(proof, goal, policy, encode, knownRule, bounds = false) {
  const claim = bounds ? BOUNDS : OPTIMUM;
  const { format, allowedAssumptions, allowedRules, limits } = record(policy,
    ['format', 'allowedAssumptions', 'allowedRules', 'limits'], 'explicit filter policy');
  requireThat(format === POLICY, 'unknown filter policy', 'UNSUPPORTED_GOAL');
  requireThat(Array.isArray(allowedAssumptions) && !allowedAssumptions.length,
    'only closed goals are supported', 'UNSUPPORTED_GOAL');
  requireThat(Array.isArray(allowedRules) && new Set(allowedRules).size === allowedRules.length,
    'policy must supply distinct rules');
  for (const name of allowedRules) {
    requireThat(name === PROBLEM || name === OPTIMUM || name === BOUNDS || knownRule(name), 'unknown policy rule', 'UNSUPPORTED_GOAL');
  }
  requireThat(allowedRules.includes(PROBLEM) && allowedRules.includes(claim),
    'filter rules disabled by policy', 'REJECTED');
  record(limits, Object.keys(FILTER_CEILINGS), 'filter policy limits');
  const m = filterArithmetic(limits);
  checkEnvelope(goal, limits, encode);
  const target = record(goal, bounds ? ['type', 'problemSha256', 'lower', 'upper'] : ['type', 'problemSha256', 'value'], 'expected filter goal');
  requireThat(target.type === claim, 'unsupported filter goal', 'UNSUPPORTED_GOAL');
  requireThat(typeof target.problemSha256 === 'string' && /^[a-f0-9]{64}$/.test(target.problemSha256),
    'expected a lowercase SHA-256 digest');
  if (bounds) {
    const l = m.scalar(target.lower), u = m.scalar(target.upper);
    requireThat(l[0] >= 0n && l[0] * u[1] <= u[0] * l[1], 'invalid target interval', 'REJECTED');
  } else m.scalar(target.value);
  checkEnvelope(proof, limits, encode);
  requireThat(Array.isArray(proof?.steps) && proof.steps.length <= limits.maxSteps, 'proof step limit exceeded',
    Array.isArray(proof?.steps) ? 'RESOURCE_LIMIT' : 'INVALID_INPUT');
  // No other rules consume these two types, so a connected proof has exactly two steps.
  array(proof.steps, 2, 'closed filter proof');
  m.tick();
  m.tick();
  const rules = new Map([
    [PROBLEM, {
      inputs: [],
      check: (_, raw) => ({
        problem: readPositiveRealProblem(raw, m), sha256: problemHash(raw, encode),
      }),
    }],
    [claim, {
      inputs: [PROBLEM],
      check: ([source], witness) => {
        if (bounds) {
          const interval = evaluateBounds(source.problem, witness, m);
          return { statement: { type: BOUNDS, problemSha256: source.sha256, ...interval } };
        }
        const { upper } = evaluatePositiveReal(source.problem, witness, m, true);
        return { statement: { type: OPTIMUM, problemSha256: source.sha256, value: upper } };
      },
    }],
  ]);
  return { rules, meter: m };
}
