# Lean replay of an original-coordinate inconsistency certificate

The adapter renders the exact matrix, right-hand side and variable count from an independently supplied `linearSystemInconsistent` goal. The generated consumer checks `Aᵀ y = 0` and `bᵀ y ≠ 0` for the supplied rational left obstruction. The [finite Lean theorem](../../companions/proof-runtime/lean/EncabulatorLinearSystem.lean) applies the [pinned Mathlib dot-product identity](https://github.com/leanprover-community/mathlib4/blob/51e6992efd06126df61a496bebf8f49482a4e129/Mathlib/Data/Matrix/Mul.lean#L761) to contradict any purported real solution of `A x = b`.

Use the [pinned Lean and Mathlib environment](proof-v1-lean-adapter.md#replay-the-two-reference-instances). The package ships `lean/EncabulatorLinearSystem.lean`. The replay runner verifies and compiles the cited Mathlib source in isolation and uses the caller’s full pinned Mathlib package for the generated consumer. Point it at the pinned Mathlib checkout and a fresh output directory.

```sh
node verification/replay_lean_adapter.mjs --linear-inconsistency /path/to/pinned-mathlib4 /path/to/new-output
```

The separate [receipt](../../verification/lean_linear_inconsistency_instance_receipt.json) covers the generic implication and local `--trust=0` replay of the exact rational example. JavaScript and Rust implementation refinement and independent release verification have separate obligations.
