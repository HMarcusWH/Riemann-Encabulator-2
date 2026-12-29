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

The other operations are Rust APIs. Their finite limits are part of the contract.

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
```

The Python checker recomputes ranks directly. The native reviewer checks fresh minor and kernel certificates. Work and intermediate coefficient growth depend on the algorithm. Exhaustion in one reviewer leaves that review incomplete. A successful result elsewhere cannot override a failed check.

### Lean scope

`FlagReduction` proves that the computed ordered rational columns preserve spans, identify the kernel of projection and give the mixed ranks. `FlagSchedule` imports it and `FlagPages` to derive cell counts, gaps, stability and the finite block identity. The quotient-image interpretation requires its two local dimension charts. `FlagBands` covers the finite incidence and layer laws under its stated coordinate hypotheses. `FlagDivision` includes the weighted Taylor identities and split-site criterion with explicit local and CRT hypotheses. `FlagTransport` covers the finite relation and transport identities.

The Lean harness pins the sources, builds imported files in a temporary directory, treats warnings as errors and checks each listed declaration's axioms. The proofs do not establish equivalence of the Rust or Python programs with their mathematical models. The general arithmetic existence, integral representation and infinite convergence problems remain open here.
