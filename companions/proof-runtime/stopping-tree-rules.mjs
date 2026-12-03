import { dimension, positive, readRational, record, requireThat, subtract } from './exact.mjs';

export function readStoppingTreeProblem(input) {
  const { nodes, delay, limit } = record(input, ['nodes', 'delay', 'limit'], 'stopping tree problem');
  const size = dimension(nodes, 'stopping tree nodes', 1);
  requireThat(Number.isSafeInteger(delay) && delay >= 0 && delay <= 0xffff_ffff, 'stopping delay must be an unsigned 32-bit integer');
  const costLimit = readRational(limit, 'stopping cost limit');
  const parent = Array(size).fill(-1);
  const depth = Array(size).fill(0);
  const costs = [];
  const tree = nodes.map((entry, i) => {
    requireThat(i === 0 || parent[i] !== -1, 'stopping tree contains a node without an earlier parent');
    if (entry?.kind === 'leaf') {
      const { cost } = record(entry, ['kind', 'cost'], 'stopping tree leaf');
      costs.push(readRational(cost, 'leaf cost'));
      return { kind: 'leaf', cost };
    }
    requireThat(entry?.kind === 'fork', 'stopping tree node must be a leaf or a fork');
    const { cost, left, right } = record(entry, ['kind', 'cost', 'left', 'right'], 'stopping tree fork');
    costs.push(readRational(cost, 'fork cost'));
    for (const child of [left, right]) {
      requireThat(Number.isSafeInteger(child) && child > i && child < size, 'stopping tree child must follow its parent');
      requireThat(parent[child] === -1, 'stopping tree child has more than one incoming edge');
      parent[child] = i;
      depth[child] = depth[i] + 1;
    }
    return { kind: 'fork', cost, left, right };
  });
  return {
    problem: { nodes: tree, delay, limit },
    parent,
    eligible: tree.map((node, i) => node.kind === 'leaf' || depth[i] >= delay),
    high: costs.map(cost => positive(subtract(cost, costLimit))),
  };
}

function nodeIndices(value, size, label, min = 0) {
  const count = dimension(value, label, min);
  requireThat(count <= size && value.every(index => Number.isSafeInteger(index) && index >= 0 && index < size),
    `${label} contain an invalid node index`);
  return value;
}

export const stoppingTreeRules = [
  ['stoppingTreeProblem', {
    inputs: [],
    check: (_, value) => readStoppingTreeProblem(value),
  }],
  ['stoppingCover', {
    inputs: ['stoppingTreeProblem'],
    check: ([source], witness) => {
      const { cover } = record(witness, ['cover'], 'stopping cover witness');
      const { problem, parent, eligible, high } = source;
      const indices = nodeIndices(cover, problem.nodes.length, 'cover nodes');
      const selected = new Set(indices);
      requireThat(selected.size === indices.length, 'stopping cover repeats a node');
      requireThat(indices.every(i => eligible[i] && !high[i]), 'stopping cover uses an ineligible or over-limit node');
      const counts = [];
      for (const [i, node] of problem.nodes.entries()) {
        const count = (i === 0 ? 0 : counts[parent[i]]) + Number(selected.has(i));
        requireThat(count <= 1, 'stopping cover selects more than one node on a path');
        requireThat(node.kind !== 'leaf' || count === 1, 'stopping cover leaves a root-to-leaf path uncovered');
        counts.push(count);
      }
      return { statement: { type: 'stoppingCoverExists', problem } };
    },
  }],
  ['strictHighPath', {
    inputs: ['stoppingTreeProblem'],
    check: ([source], witness) => {
      const { path } = record(witness, ['path'], 'strict high path witness');
      const { problem, parent, eligible, high } = source;
      const indices = nodeIndices(path, problem.nodes.length, 'path nodes', 1);
      requireThat(indices[0] === 0 && problem.nodes[indices.at(-1)].kind === 'leaf',
        'strict high path must run from the root to a leaf');
      requireThat(indices.slice(1).every((i, j) => parent[i] === indices[j]), 'strict high path uses a nonexistent edge');
      requireThat(indices.every(i => !eligible[i] || high[i]), 'strict high path contains an eligible node at or below the limit');
      return { statement: { type: 'strictHighPathExists', problem } };
    },
  }],
];
