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
