# Finite enlargements and descent traces

Run these commands from RE2 root. The checkers and fixtures in this directory work offline.
The optional regeneration commands read a trusted checkout of
[the BS research repository at e639d12](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/e639d12716cb8626b615a9c94b430b1246593dbd).
Keep generated captures in a fresh directory.

```bash
set -eu
d=qa/integration/beilinson-soule/trace
w=$(mktemp -d)
cargo build --release --manifest-path companions/mcp/native/Cargo.toml
export ENCABULATOR_LINEAR="${ENCABULATOR_LINEAR:-$PWD/companions/mcp/native/target/release/encabulator-linear}"
python3 -IB verification/test_support_trace.py -v
python3 -IBOO verification/test_support_trace.py -v
cargo test --manifest-path profiles/arbitrary-precision/Cargo.toml --lib support_trace
python3 -IB -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["goal"]))' "$d/campaign22.json" >"$w/goal"
python3 -IB companions/discovery/enlargement.py "$w/goal" --binary "$ENCABULATOR_LINEAR" --budget 1000000000 --out "$w/proof"
python3 -IB verification/check_enlargement.py "$w/goal" "$w/proof"
```

The Python runners accept a separately supplied goal and proof. The independent replay
for a research case also binds the stage identities through the external goals.
The Rust profile handles the numerical embeddings and grouped descent. The Python
checker additionally verifies labels, phases, original tuple expansions and recursive children.

- **R2** · Each stage declares ordered rows, relations, targets and the corresponding S and T.
  Each transition lists three injections and the allowed added relations. The complete embedded
  columns must agree even on rows absent at the previous stage. New evidence is checked
  against fresh matrix digests. The native runner charges each successful proposal to a
  cumulative arithmetic budget and stops on a failed attempt. Its failure report identifies
  the completed prefix only. The profile helper accepts a previously proposed certificate
  or recomputes from scratch. Use `Budget::profiled` to count modular passes, maximum
  matrix bytes, live nonzeros after row updates and reconstructed coefficient bits.
  Use `Budget::used` for arithmetic cost. Peak matrix bytes excludes allocator overhead.
- **Campaign 22** · The commands above check residual dimensions 1 then 0. The archived
  four-column detector, divided by two, needs a 37-coefficient correction in the original
  dictionary. The result recovers all 26 target terms with zero in all 54 exterior rows.
  The original dual fails on the new dictionary. This fixture concerns the explicit
  reconstruction. Minimal detector support is checked separately.
- **R3** · The generic checker takes a sparse target, S, optional J, original labels,
  an ordered list of phases, row priorities and a base-column suffix. Each step must lower
  the highest active phase and level in lexicographic priority after collecting the entire
  group. A child must appear once, lower free rank and embed every column correctly.
  The flattened coefficients pass the original R1 equality with residual dimension zero.
  The W3 adapter independently recomputes the signed eleven-term expansion, orientation,
  binary key, wedge, displacement totals, auxiliary intervals and slice corrections.
  It retains the full expanded columns even in a unit interval.
- **R10 finite controls** · `check_w3_trace.RULE` binds the two unit families, their
  source pin, substitution policy and unresolved premises. The tests replay the C4
  example, C6 holdout and translations by seven, reject cropped zero-span tails, and
  compare full-column reductions before and after the slice lifts. A finite rule instance
  does not establish universal coverage or termination. The rank, six-column, wedge and
  exceptional C3 rescue cases are independently replayed as supplied finite traces.

## Optional source reconstruction

Use a virtual environment with SymPy 1.14 and python-flint for the two trusted importers.
They use upstream reducers to propose groups and use the local Python checkers to verify them.
The binary sweep needs only standard-library Python and the specified checkout.

```bash
python3 -B "$d/export_campaign22.py" "$BS" "$w/campaign22.json"
python3 -B "$d/export_w3.py" "$BS" --out "$w/w3.json"
cmp "$d/campaign22.json" "$w/campaign22.json"
cmp "$d/w3.json" "$w/w3.json"
python3 -IB "$d/export_w3.py" "$BS" --widths 2 3 4 6 8 10
```

The binary sweep enumerates independent targets from the boundary. The columns in its
output give width, edge rows and independently replayed kernel vectors.

| Width | Rows | Replayed |
|---:|---:|---:|
| 2 | 30 | 9 |
| 3 | 72 | 29 |
| 4 | 146 | 73 |
| 6 | 414 | 257 |
| 8 | 898 | 625 |
| 10 | 1662 | 1241 |

## U9c finite path pilot

```bash
python3 -IB companions/discovery/induction.py --out "$w/path"
python3 -IB verification/check_induction.py "$w/path/goal.json" "$w/path/evidence.json"
```

The extractor compares replayed traces across consecutive widths and emits a guarded
two-step template, a dependency list and Lean source. The checker accepts just the
specified integer telescoping example with original-coordinate identities. Finite
acceptance leaves general obligations open. To run the separate kernel stage use
`python3 -IB companions/discovery/induction.py --out "$w/kernel" --lean "$(command -v lean)"`
with Lean 4.33.0-rc2 at d8b18978322d. This example imports Init only. Preserve its JSON
kernel report separately. Run the independent negative controls and fresh kernel replay
with the command below. Optionally add `--other-lean /path/to/another/lean` to replace
the simulated version mismatch with a second installed toolchain.

```bash
python3 -IB verification/replay_induction_kernel.py --lean "$(command -v lean)"
```

The pinned replay of the path identity accepts only the expected statement. It reports
`propext` and `Quot.sound` as dependencies and has no hypotheses. The test also checks
that Lean itself rejects a changed conclusion. This theorem concerns only the telescoping
identity. The [wide Lean controls](../../../../docs/LEAN_CHECKS.md)
also require pinned Mathlib.

## B2 four-variable sparse cross-check

```bash
cargo test --manifest-path profiles/multivariate/Cargo.toml --example laurent_check
cargo build --manifest-path profiles/multivariate/Cargo.toml --example laurent_check
python3 -IB verification/cross_check_laurent.py "${CARGO_TARGET_DIR:-profiles/multivariate/target}/debug/examples/laurent_check"
```

For the four B2 elliptic fixtures this checks signed exponent shifts and full exact
coefficient tables with the existing bounded Rust polynomial profile. The Python
checker is still responsible for the original JSON grammar and reflection claims.
An out-of-range input or work refusal cannot substitute for a successful product check.
