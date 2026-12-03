# Lean replay of an affine quadratic optimum

The adapter renders the exact symmetric Hessian, linear term, equality constraints, right-hand side, candidate point and value from an independently supplied `uniqueGlobalMinimum` goal. The Lean proposition states that the point is feasible, its objective equals the specified value, and every distinct feasible point has strictly greater objective.

From the submitted kernel columns and rank minors, the adapter constructs rational coordinate and correction matrices `C` and `R`. Lean checks `Z C + R A = I`, so every direction `d` satisfying `A d = 0` has `Z (C d) = d`. The consumer also checks `Zᵀ (H x + c) = 0` and reconstructs `Zᵀ H Z` from the exact submitted LDL factors. Positive diagonal entries and a checked left inverse of `Lᵀ` establish strict positivity on nonzero kernel coordinates.

The [finite Lean bridge](../../companions/proof-runtime/lean/EncabulatorAffineQuadratic.lean) applies the quadratic expansion at the feasible point. The linear term vanishes by stationarity and the remaining energy is strictly positive in every nonzero feasible direction. The bridge uses the pinned [Mathlib matrix-vector algebra](https://github.com/leanprover-community/mathlib4/blob/51e6992efd06126df61a496bebf8f49482a4e129/Mathlib/Data/Matrix/Mul.lean#L761) and Mathlib’s positive-definiteness lemmas.

Use the [pinned Lean and Mathlib environment](proof-v1-lean-adapter.md#replay-the-two-reference-instances). The package ships `lean/EncabulatorAffineQuadratic.lean`. The replay runner verifies and compiles the cited Mathlib source in isolation and uses the caller’s full pinned Mathlib package for the generated consumer. Point the runner at the pinned Mathlib checkout and a fresh output directory.

```sh
node verification/replay_lean_adapter.mjs --affine-quadratic /path/to/pinned-mathlib4 /path/to/new-output
```

The [receipt](../../verification/lean_affine_quadratic_instance_receipt.json) covers the generic strict-minimality implication and the local `--trust=0` replay of the exact example. The example has a redundant equality constraint, a negative ambient Hessian direction, and a unique feasible minimizer at `(1, 2)` with value `-9/2`. Implementation refinement and independent release verification have separate obligations.
