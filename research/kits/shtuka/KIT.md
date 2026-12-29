# Absolute shtuka · finite rational models

Run these commands from the RE2 root with Python 3.12. The second runs the full source comparison against the trusted checkout. It loads the pinned reviewers and compares exact page cells, differential ranks, shifted lengths and translated tower diagnostics.

```sh
python3 -IBS research/kits/shtuka/run.py
python3 -IBS research/kits/shtuka/run.py --re2 .
python3 -IB companions/solver/tests/test_lean.py /absolute/path/to/lean
```

The [source definitions](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Results/Clauses/Shtukas/Defs.lean) motivated the finite model. The file `upstream.sha256` records the historical inputs at gln 9924a353 and RE2 4dddfd11. No external checkout or network access is needed for replay. This kit is distributed in the source tree only.

Matrices are ordered columns of reduced rational strings. In a decreasing flag the forms of grade at least i span the ith level. The checked joint table counts matches by both grades. Subtract the left grade from the right grade for signed relative position. Specify the raw jet source independently of the derived flags. Two node choices can yield identical order-one lifts.

The delayed cancellation example has differential ranks 1, 0, 0, 1, 0. First stability is page 4. In the through and relay cases the local invariants agree while the interval intersections differ. Keep the actual ordered subspaces for this reason.

The Lean proofs check finite identities under their declared hypotheses. Translated tower results retain the separate theorem 8.2 obligation. No global existence or arithmetic conjecture is certified here.

## Run through MCP

Use the [source installation](../../../companions/mcp/README.md#install-from-source) with the matching native executable. Start with `shtuka({"action":"catalogue"})`. Each entry supplies a description and a complete solve example. Pass the same operation and original data to `action="check"` with the returned evidence. The checker uses only the installed Python files. Retain the original inputs separately, including the block index, orientation, translation step and thresholds.

| Operations | Input and interpretation |
|---|---|
| `flag_joint`, `filtered_page_ranks` | Pass the existing solver goal in `data.goal`. Each answer contains the goal and ordinary solver evidence, reusable for case replay. |
| `match_image`, `filtered_defect`, `bands_*`, `move_leg`, `dilation_crossing`, `interval_intersections`, `order_one_bars`, `realize_legs`, `rees_*` | Use the ordered columns and frames below. Keep the distinction between a right limit and a value at a cut. Negative decisions can carry a frontier or a separator. |
| `jets_*`, `division_*`, `relation_*`, `action_inspect`, `trace_*` | Use the raw application data below. On large erasure panels set `export_lost` to a zero-based index to export solver batches for that loss while retaining every panel witness. |
| `schur_pages` | Pass an `integral_schur` subject in `source` and an integer `block` (0 for a finite input). Differential matrices are target rows. The comparison checks the E0 change, the ranks and bidegrees from E1, and mutually inverse induced maps at E1 and E2. Preserve the integral membership decision separately. |
| `boardman_pages` | Pass a `boardman_half` or `boardman_whole` goal in `tower`. Compare E1 and stable bidegrees. Set `compute_W=true` on a whole-plane goal to compare the block (8.7) rows. A translated-tower diagnostic retains its theorem obligations. |
| `family_pages` | Pass the registered nonuniform `source`, a supported `block` and `route` equal to `direct` or `crossing`. The indexed Boardman conclusion comes from the entire registered couple. Transfer to the source still needs the formal composition proof. |
| `discover_conditions` | Nest the `operation` and `data` of any of the four page routes above and add `stable_by` (0–33) and `chain_at_most` (0–12). Inspect both Boolean decisions. |
| `compressed_tower` | Supply `source`, `block`, both thresholds and a valid translation `step` for the selected block. Reuse the two Schur schedules for discovery and whole-plane comparison. Each tower translates that single rational block. A fully cancelled block is explicitly empty. |
| `select_candidates` | Supply one `operation`, 1–16 complete input objects in `candidates` and an integer `threshold`. Decisions cover exactly that list. Repeated inputs share one checked witness. |

The condition engine derives the support potential from a degree-normalized square-zero differential, with denominators cleared by a single positive least common multiple. The row coefficients must fit the existing bound of one million in absolute value. A path bound of 1 can coexist with a nonzero page-3 differential. The first stable page comes from the independent flag calculation. Each nonempty block returns its own `subject` and `root` for the differential law.

For candidate selection, `jets_erasure` and `filtered_defect` use a minimum common dimension and a minimum shift respectively. The four page routes use a maximum first stable page. For `realize_legs` and `division_inclusion` set the threshold to 1. Vacuous inclusion is reported separately. Use the zero-based witness index on each decision.

For a kernel check, pass the matching entry of `handoffs` to `composition_solve` in the `solver-composition` profile. The reviewer regenerates these requests from the retained data and checked subjects. The entries request formal proofs for the original and reduced coverage laws, the integral contraction or the registered source-family comparison as applicable. Empty blocks have no differential-law handoff. A translated block never receives the registered source-family theorem.

Each operation and data pair has a 64 KiB canonical JSON limit. Evidence is bounded to 160 KiB for replay. A shared native ledger covers nested computations. A batch can reuse an identical native proposal but independently reviews every item. The 512 KiB worker response budget is divided between items. Retry an item individually if it exceeds its share.

## Native finite operations

The solver crate exposes the following typed Rust modules under `flags`. All entry points that perform algebra take a shared `Meter`. Retain the external problem when checking a result.

| Module | Operations | Limit |
|---|---|---|
| `joint` | `match_flags`, `match_image` | Up to 16 rows and columns. Grades −16 through 16. |
| `bands` | `profile`, `evaluate`, `update`, `move_leg`, `dilate`, `dilation_crossing`, `pullback` | Positive rational cuts, left value at each endpoint, zero levels outside. |
| `intervals` | `interval_intersections`, `order_one_bars`, `verify_bars` | Keep actual vectors. Interval bars require order one. |
| `realize` | `realize_legs`, `verify_realization` | Bounded free-leg problem. A negative decision needs a complete frontier. |
| `rees` | `rees_lattice`, `rees_recognize`, `verify_obstruction`, `rees_compare` | Up to height 16. The truncation denotes the full preimage. Check closure under multiplication by u and substitution by 2u. |

### Reproduce the page comparison on Linux

```sh
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml
python3 -IBS research/kits/shtuka/bench.py --solver "$SOLVER" --out /tmp/flag-bench.json
```

Set `SOLVER` to the built `encabulator-solver` executable. The checked-in `benchmarks.json` contains seven-trial medians. On the delayed fixture the rank method used 896 evidence bytes for one solve. Five individual lift solves used 3,831 bytes. The latter also return explicit witnesses. The CLI timing includes process startup and native replay. Independent Python replay is timed separately. The measurements do not select a default route.

## Applications and evidence

Only `flag.joint` and `spectral.page_ranks` add public solver goals. Both use the normal solver request, native replay, independent Python checker and installed MCP worker. Use `spectral.page` for actual quotient lifts. Only replayed lift evidence can cross the existing `page_target_v1` boundary. The rank schedule can help select a page to construct.

The remaining Rust operations are available through the dedicated MCP tool. Their finite limits are part of the contract.

| Entry point | What to keep and verify |
|---|---|
| `joint::filtered_defect` | Check each projected leakage rank against the joint pairs. A zero map has no greatest finite shift. Request a shift from −33 through 33. |
| `jets::lift`, `jets::verify` | Supply the original ordered sites including infinity. Check the Taylor basis by repeated division or reversal. Dimension times order and site count are each at most 12. The largest lifted grade is 16. |
| `jets::erasure_recovery` | Keep each lost row index, checked reduction and the common subspace. Nonempty retained panels export ordinary `relation.batch` goals in groups of at most 64 targets. For the aligned and crossed examples every retained rank is three. The common dimensions are three and zero. |
| `division::{Form, Split, Inclusion}` | Check the normalization, quotient and canonical remainder or vacuity at the strict total-degree cap (at most 33). Each site profile has total multiplicity at most 16. Collisions use the maximum required order at a sum. |
| `transport::Relation`, `transport::inspect_action` | Include the vertical space in a relation image. Check generator commutation and each dual containment separately. The action result concerns only the supplied operators. |
| `transport::trace_form`, `transport::check_scaled_decoder`, `transport::trace_transport` | Check unit and multiplication, detect a radical, verify the supplied scale and replay both directions on the attainable images. Retain any obstruction. Recompute from the original probes and conjugator when checking external data. |

The `--re2` comparison exercises the translated Boardman towers, nonuniform finite blocks, elliptic signed labels, shared reductions and observation tests. Retain the signed elliptic label even when shifts agree. Keep the condition-discovery coverage test, contraction proofs and tower obligations separate. The jet panels provide linear recovery data. A cost model and a specified loss policy are still needed to select a charged design.

### Reproduce the native and independent checks

From the repository root with the pinned Rust toolchain, Lean 4.37.1 and Python 3.12, run the following in addition to the commands above.

```sh
cargo test --locked --release --manifest-path companions/solver/Cargo.toml
cargo test --locked --release --manifest-path companions/mcp/native/Cargo.toml
python3 -IBS companions/solver/tests/test_flag_ranks.py --solver "$SOLVER"
python3 -IB companions/mcp/build_review_examples.py "$SOLVER" --check
export ENCABULATOR_NATIVE="$(realpath target/release/encabulator-mcp-native)"
python3 -IB -m unittest discover -s companions/mcp/tests -p test_shtuka.py
python3 -IB companions/mcp/tests/benchmark_shtuka.py
```

Use the matching wheel and set `ENCABULATOR_LEAN` to the pinned compiler to include installed formal handoffs. The worker benchmark rotates three modes over the same eight erasure requests (two distinct inputs), discards one warm-up and reports seven-trial medians. It checks every expanded witness against separate calls.

The Python checker recomputes ranks directly. The native reviewer checks fresh minor and kernel certificates. Work and intermediate coefficient growth depend on the algorithm. Exhaustion in one reviewer leaves that review incomplete. A successful result elsewhere cannot override a failed check.

### Lean scope

`FlagReduction` proves that the computed ordered rational columns preserve spans, identify the kernel of projection and give the mixed ranks. `FlagSchedule` imports it and `FlagPages` to derive cell counts, gaps, stability and the finite block identity. The quotient-image interpretation requires its two local dimension charts. `FlagBands` covers the finite incidence and layer laws under its stated coordinate hypotheses. `FlagDivision` includes the weighted Taylor identities and split-site criterion with explicit local and CRT hypotheses. `FlagTransport` covers the finite relation and transport identities.

The Lean harness pins the sources, builds imported files in a temporary directory, treats warnings as errors and checks each listed declaration's axioms. The proofs do not establish equivalence of the Rust or Python programs with their mathematical models. The general arithmetic existence, integral representation and infinite convergence problems remain open here.
