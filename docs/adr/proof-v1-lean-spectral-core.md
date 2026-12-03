# Lean replay of a spectral core certificate

The proof-v1 `spectralCoreShift` adapter generates a consumer of the exact matrix and lower bound in an independently supplied `matrixLowerBound` goal. The Lean statement views the real rational matrix as a Hermitian operator on complex Euclidean coordinates and bounds its quadratic energy in every direction. This includes all real directions in the original coordinates.

The consumer binds the supplied projection to its column and coordinate matrices, checks the squared Frobenius bound on the full residual `H - P H`, and verifies the shifted core through its supplied LDL factor. The shift acts on the physical Gram matrix of the possibly nonorthogonal columns. Zero pivots are admissible, so the core can be semidefinite. The Lean theorem uses range containment from `P = B C` for its leakage argument.

The [Lean bridge](../../companions/proof-runtime/lean/EncabulatorSpectralCore.lean) derives the column-space and leakage premises of `core_shift_certificate_of_columns`. That theorem lives in the pinned [Zeta23 source](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/SourceColumnCore.lean). The finite bridge bounds each matrix row using Cauchy–Schwarz and lifts the core matrix's positive semidefiniteness to the operator on column coordinates.

## Replay

Use the [pinned Lean and Mathlib environment](proof-v1-lean-adapter.md#replay-the-two-reference-instances). For standalone generated consumers, place the compiled `EncabulatorSpectralCore.lean` module and pinned `SourceColumnCore.lean` module on `LEAN_PATH`. The replay runner verifies the pinned upstream source blob before compiling both. Point it at a fresh output directory.

```sh
node verification/replay_lean_adapter.mjs --spectral /path/to/pinned-zeta-23-lean /path/to/new-output
```

The reference instance uses nonorthogonal columns, a singular shifted core and a whole-complement residual at the exact tolerance. The runner compiles the consumer with `--trust=0` and records the upstream and bridge identities, exact proof and independent goal hashes, and the Lean axiom report.

The replay covers the finite proposition for that instance and the soundness of the mathematical bridge. The JavaScript and Rust implementations, independent release admission, and analytic source estimates have separate obligations.
