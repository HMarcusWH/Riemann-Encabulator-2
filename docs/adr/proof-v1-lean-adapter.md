# Lean replay for proof-v1 certificates

The adapter supports signed Gram negativity, shifted-factor positive definiteness, [spectral core shifts](proof-v1-lean-spectral-core.md), [linear infeasibility with a Farkas multiplier](proof-v1-lean-lp-infeasibility.md), [original-coordinate linear inconsistency](proof-v1-lean-linear-inconsistency.md) and [unique affine quadratic minima](proof-v1-lean-affine-quadratic.md). It checks exact finite values from a proof-v1 certificate against the expected proposition.

## Generate an instance

Supply canonical proof bytes and a separately authored canonical goal. See [proof runtime](../../companions/proof-runtime/README.md) for proof-v1 encoding.

```sh
node companions/proof-runtime/lean-adapter-cli.mjs proof.json goal.json new-instance
```

The command creates a new directory containing three files.

| File | Purpose |
| --- | --- |
| `EncabulatorExpected.lean` | Exact typed proposition derived from the supplied goal, including the matrix, witness and value for signed Gram negativity. |
| `EncabulatorConsumer.lean` | Typed evidence for the selected rule. It checks the source theorem’s hypotheses and proves `EncabulatorExpected.Statement`. |
| `manifest.json` | Proof and goal byte identities, source revision and blob, theorem declarations, compiler pins and a `generated` status. |

The admission checker requires the portable proof to establish the separately supplied goal. The emitted Lean text uses fixed templates with canonical exact rational literals. The generated consumer applies the known source declarations and uses kernel-checked arithmetic for the actual finite premises. A positive-definiteness proof using the direct LDL rule is outside this adapter’s rule registry. Goal mismatch and unsupported rules are explicit errors.

## Replay the two reference instances

Use official Lean `v4.33.0-rc2` at compiler commit `d8b18978322de05a8f3dba51ef03cf5461676c17`, zeta-23-lean at `24895bed922d8a24ed8937c1cac56547260d4ddf`, and the checkout’s locked Mathlib `51e6992efd06126df61a496bebf8f49482a4e129` environment. Prepare compiled Mathlib and package dependencies for that compiler. The replay runner verifies the original Git blob identity of each required Zeta23 source, rebuilds those source modules in its output directory, and uses the caller’s prepared Mathlib dependency environment.

For a POSIX host with the required Lake environment, run from the Encabulator checkout. The output directory must be new.

```sh
encab=$(pwd)
zeta=/absolute/path/to/pinned-zeta-23-lean
out=/absolute/path/to/new-replay-output
test "$(git -C "$zeta" rev-parse HEAD)" = 24895bed922d8a24ed8937c1cac56547260d4ddf
(
  cd "$zeta"
  lake exe cache get
  test "$(git -C .lake/packages/mathlib rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
  lake env node "$encab/verification/replay_lean_adapter.mjs" "$zeta" "$out"
)
```

Where the package build directories are already prepared, supply them in `LEAN_PATH`. The runner accepts a third optional argument for the Lean executable to use.

The runner compiles the target modules and checks the corresponding generated consumers with `--trust=0`. It records the actual compiler version, proof and goal hashes, generated source hashes, kernel log hashes, and reported axioms. The receipt scope is the exact reference instances and supplied dependency environment. The existing pinned [Gram source replay](../../verification/source_audits/p17a/README.md) and [shifted-factor source replay](../../verification/source_audits/p16b2/README.md) provide source-declaration evidence. Instance replay and executable checker refinement have separate evidence scopes.

Use the linked guides for the separate replay modes and packaged Lean bridges. Run `node --test` inside `companions/proof-runtime` to test adapter generation and expected-goal rejection.
