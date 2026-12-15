import { ZERO, add, array, dimension, equal, multiply, positive, readRational, readVector,
  record, requireThat, writeWireRational, zero } from '../exact.mjs';

function prime(p) {
  requireThat(Number.isSafeInteger(p) && p >= 2 && p <= 1000000000, 'prime outside trial-division range');
  for (let d = 2; d * d <= p; d++) requireThat(p % d !== 0, 'composite prime label');
}

function label(id) {
  requireThat(typeof id === 'string' && /^[A-Za-z0-9._-]{1,64}$/.test(id), 'invalid ledger label');
}

export function classifyPrimeRoles(values, factorizations) {
  const count = dimension(values, 'values', 1);
  array(factorizations, count, 'factorizations');
  const positions = new Map();
  let radical = 1n;
  const bases = values.map((value, i) => {
    const [base, den] = readRational(value, 'base');
    requireThat(den === 1n && base >= 1n, 'expected a positive integral base');
    let product = 1n;
    let previous = 1;
    dimension(factorizations[i], 'factors');
    for (const pair of factorizations[i]) {
      const [p, power] = array(pair, 2, 'prime power');
      prime(p);
      requireThat(p > previous && Number.isInteger(power) && power > 0 && power <= 850,
        'prime powers must be positive, distinct and sorted');
      previous = p;
      product *= BigInt(p) ** BigInt(power);
      requireThat(product <= base, 'excess prime factor');
      if (!positions.has(p)) {
        radical *= BigInt(p);
        positions.set(p, []);
      }
      positions.get(p).push([i, power]);
    }
    requireThat(product === base, 'incomplete factorization');
    return base;
  });
  const roles = [...positions].sort(([p], [q]) => p - q).map(([p, at]) => ({
    prime: p, positions: at, shared: at.length > 1, privateFirstPower: at.length === 1 && at[0][1] === 1,
  }));
  return {
    radical: writeWireRational([radical, 1n]), maxBase: String(bases.reduce((x, y) => x > y ? x : y)),
    roles, pairwiseCoprime: roles.every(r => !r.shared),
  };
}

// A layer balances independently. Places and target IDs have no defaults.
// Contributions are supplied measurements, not inferred local-height theorems.
export function verifyHeightLedger(problem, witness) {
  record(problem, ['values', 'primitiveSum', 'layers'], 'height ledger');
  record(witness, ['factorizations', 'radical', 'layers'], 'height evidence');
  const summary = classifyPrimeRoles(problem.values, witness.factorizations);
  requireThat(witness.radical === summary.radical, 'radical mismatch');
  requireThat(typeof problem.primitiveSum === 'boolean', 'missing primitive requirement');
  if (problem.primitiveSum) {
    const [a, b, c] = array(problem.values, 3, 'primitive triple').map(x => BigInt(x));
    requireThat(a + b === c && summary.pairwiseCoprime, 'not a primitive sum');
  }
  const ids = new Set();
  array(witness.layers, dimension(problem.layers, 'layers'), 'layer evidence');
  for (const [i, layer] of problem.layers.entries()) {
    const { id, target, places, scale, measurements } =
      record(layer, ['id', 'target', 'places', 'scale', 'measurements'], 'layer');
    label(id);
    label(target);
    requireThat(!ids.has(id), 'duplicate layer');
    ids.add(id);
    const ev = record(witness.layers[i], ['id', 'target', 'places', 'scale', 'charges'], 'layer evidence');
    const n = dimension(places, 'places', 1);
    places.forEach(place => { if (place !== 'infinity') prime(place); });
    requireThat(new Set(places).size === n, 'duplicate place');
    requireThat(ev.id === id && ev.target === target && ev.scale === scale &&
      array(ev.places, n, 'claimed places').every((p, k) => p === places[k]), 'layer provenance mismatch');
    const factor = readRational(scale, 'layer scale');
    requireThat(positive(factor), 'invalid layer scale');
    const data = readVector(measurements, n, 'measurements');
    const charges = readVector(ev.charges, n, 'charges');
    requireThat(data.every((x, j) => equal(multiply(factor, x), charges[j])), 'charge mismatch');
    requireThat(zero(charges.reduce(add, ZERO)), 'unbalanced layer');
  }
  return { ...summary, balancedLayers: ids.size };
}
