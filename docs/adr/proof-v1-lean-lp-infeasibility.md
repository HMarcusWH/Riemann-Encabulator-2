# Lean replay of a linear infeasibility certificate

For `linearProgramCertificate` with `witness.kind = 'infeasible'`, the adapter proves that there is no nonnegative real vector `x` with `A x = b`. The exact matrix and right-hand side come from the independent `linearProgramInfeasible` goal. The goal bytes also bind the supplied objective. Feasibility itself depends only on the constraints.

The generated consumer checks nonnegativity in every component of `Aᵀ y` and checks `yᵀ b < 0` for the supplied rational multiplier `y`. The [finite Lean theorem](../../companions/proof-runtime/lean/EncabulatorLinearProgram.lean) proves that a feasible `x` would make `yᵀ b = (yᵀ A) x` nonnegative. It uses [the pinned Mathlib dot-product identity](https://github.com/leanprover-community/mathlib4/blob/51e6992efd06126df61a496bebf8f49482a4e129/Mathlib/Data/Matrix/Mul.lean#L761).

Use the [pinned Lean and Mathlib environment](proof-v1-lean-adapter.md#replay-the-two-reference-instances). The package ships `lean/EncabulatorLinearProgram.lean`. The replay runner verifies and compiles the cited Mathlib source in isolation and uses the caller's full pinned Mathlib package for the generated consumer. Point the runner at the pinned Mathlib source checkout and a fresh output directory.

```sh
node verification/replay_lean_adapter.mjs --lp-infeasible /path/to/pinned-mathlib4 /path/to/new-output
```

The receipt covers the generic Farkas implication and a local `--trust=0` replay of the exact example. The example uses `A = [[1]]`, `b = [-1]` and `y = [1]`. Optimality and improving-ray certificates have separate Lean adapter obligations.
