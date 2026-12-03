# Conditional spectral rule replay

The optional sequent takes one caller-selected consequent and up to 64 distinct, ordered antecedents. Each atom contains a symmetric rational matrix of dimension 1 through 24 and denotes a predicate on real vectors. A lower-bound atom means `a Σᵢ xᵢ² ≤ Σᵢⱼ Aᵢⱼ xᵢ xⱼ` for every vector. A positive-definite atom requires a strictly positive quadratic form on every nonzero vector.

`ConditionalSpectral.sequent_sound` proves that acceptance yields the exact requested conclusion under the assumptions used by its finite derivation. It checks every input atom for validity and every used assumption for allowlist membership. Repeated uses count once. A closed leaf is justified by an explicitly supplied sound closed-verifier result for the same typed goal.

The three inference rules check the complete output atom. Addition requires equal dimensions and returns the sum of the matrices and the bounds. Weakening keeps the matrix and permits any bound less than or equal to the original. Strict positivity requires a strictly positive lower bound.

The hosted portable Lean replay archives `conditional-spectral/conditional-spectral-receipt.json` separately from the closed-rule registry. The receipt includes source hashes, checked Lean inputs, kernel output digests and per-theorem axiom sets. Finite controls cover altered output matrices or bounds, dimension mismatch, zero and negative bounds, duplicate premises, unlisted assumptions, stale consequents and rejected closed leaves.

The Lean model begins with typed rational matrices and finite derivation trees. The native and Python lanes cover JSON decoding, canonical rational encodings, indexed DAG traversal and receipt serialization.
