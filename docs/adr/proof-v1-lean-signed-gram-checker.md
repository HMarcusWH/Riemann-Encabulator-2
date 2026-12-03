# Executable Lean checker for signed Gram premises

`Encabulator.SignedGram.check` decides three conditions on a rational input in any finite dimension. The weight must be positive, the claimed determinant must equal the determinant obtained from exact dot products, and the determinant must be nonzero. Its public input is `Encabulator.SignedGram.Premises n`.

`Encabulator.SignedGram.check_sound` proves that acceptance implies the complex signed Gram block takes the exact real value `-weight * determinant²` at its constructed witness and that this value is negative. It uses the two pinned signed Gram theorems already used by the first adapter.

`generateLeanSignedGramCheckerConsumer(proofBytes, goalBytes)` is an opt-in export from `@riemann-encabulator/proof-runtime/lean-adapter`. The two byte arrays carry the portable proof and its independently supplied goal. The generated consumer proves `check premises = true` by Lean kernel reduction. It separately proves that the constructed block, witness and value agree with the exact objects in the expected proposition. The manifest identifies the Boolean checker, soundness theorem and per-instance acceptance declaration.

The executable trust result applies to this Lean predicate on typed rational premises. The adapter parses portable bytes before Lean receives them. Refinement of that parser, the JavaScript verifier, the planner or Rust is outside this result.

## Local replay

The generated consumer imports `EncabulatorSignedGram`. Use the exact
[checker module](../../verification/lean/EncabulatorSignedGram.lean) from the
repository or the `signed-gram-checker` directory in the CI instance bundle.
The module is a Lean replay input alongside the pinned Zeta23 imports and
Mathlib environment.

Use the pinned toolchain and Mathlib environment from [the first adapter](proof-v1-lean-adapter.md). Run `replay_lean_adapter.mjs` first to produce the signed Gram input bytes and compiled pinned Zeta23 source closure, then replay the new checker against that directory.

```sh
node verification/replay_lean_signed_gram_checker.mjs ./prior-lean-replay ./signed-gram-checker-replay
```

The runner compiles the generic theorem and expected proposition, checks the generated consumer with `--trust=0`, and records input and output digests plus the axiom reports for soundness, acceptance and the conclusion. Its axiom allowlist is `propext`, `Classical.choice` and `Quot.sound`. The checked-in receipt covers the existing signed Gram fixture. Independent verification is tracked separately.
