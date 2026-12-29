# Research through MCP

Start with the [full installation and MCP client setup](README.md) on Linux or WSL. The full installer prepares a private source snapshot, Python libraries, Node and the two native research executables. Keep the installation together. Each call uses a fresh worker and reads the installed snapshot. Calls need no network access, package manager or compiler.

The four tools below belong to the `studies` group. Find their machine-readable examples at `encabulator://examples/<tool>`. The JSON snippets are **tool arguments**.

## Start with a question

**Can the learned recurrence search prove the Fibonacci law?** Call `screened_recurrence` with this source.

```json
{
  "matrix": [[1, 1], [1, 0]],
  "initial": [1, 0],
  "observation": [0, 1],
  "generation": 10
}
```

The first samples are 0, 1, 1, 2, 3. Expect `verified: true`, `certificate.law` equal to `[-1,-1,1]`, `det` equal to `"-1"` and two zero residuals. Coefficients start with the lowest shift. The law says $-a_n-a_{n+1}+a_{n+2}=0$. The exact model check extends this identity to every nonnegative index by Cayley–Hamilton. The nonzero leading Hankel determinant rules out a shorter recurrence.

Use one of these two input forms.

- To certify a model, provide a square integer `matrix` $A$, an `initial` column $x$ and an `observation` row $c$ of the same dimension, from 1 through 16. Each entry must lie between −10,000 and 10,000. The tool computes 32 terms of $cA^n x$, searches from the prefix and checks any returned law against the source.
- For an unknown source, provide `samples` alone with exactly 32 integers. Use JSON numbers within ±9,007,199,254,740,991 or canonical decimal strings of up to 128 digits, with an optional minus sign. A fit is a `proposal` with `verified: false` and no certificate. Multiple continuations can agree on the prefix.

Both forms accept `generation` from 0 to 10, default 10. Compare generation 0 with 10 to inspect method use, calls and operation counts in `prediction`. Set `bounded_only` to `true` to omit the full 16 × 17 Hankel fallback. A `miss` means this search returned no admissible law. The zero sequence gives a miss because this objective requires positive degree and a nonsingular leading block. Large integer outputs use decimal strings to preserve precision.

If native arithmetic reaches a width or work limit, the result is `open`.
Read `prediction.error` for the stopping condition. A model candidate that
fails its independent check is `rejected`. Only `verified` certifies the
source. For rational samples or a shorter prefix, use the
[rational recurrence tools](LAWS.md#rational-recurrences).

To test your own source law on a new model, use the [recurrence planner](PLANNER.md). Its `compare` option runs a direct control with the same limits. The [paired archive benchmark](PLANNER.md#paired-check-on-archived-targets) measures this choice separately from the frozen generation policies.

## Trace a failed conjecture

1. Call `study_records` with `{"collection":"judgments","query":"00b18897df340644c02f8a94/assisted"}`.
2. Take the row's `key` and call `recheck_theorem` with `{"key":"00b18897df340644c02f8a94/assisted"}`.
3. Inspect `verdict` and `submission.witness`. The fitted recurrence fails at zero-based index 71 with residual 1. The returned task, model and candidate let you reconstruct the failure.
4. Try `{"key":"07e8af577db7cf7c14098994/assisted"}` for a proved Lyapunov certificate. Inspect the positive minors in `submission.proof`.

The [archive checker](../../research/kits/archive/README.md) verifies input hashes and independently rejudges the submission. A verdict of `supported` means agreement on the recorded samples. `proved` requires a proof for the model. `falsified` includes a counterexample. `unresolved` means the submission has no candidate.

### Find other evidence

Use `study_records` with a `collection` from the table. It needs only the saved table in the source tree, not the replay runtime: the catalogue lists it under the `study tables` backend and reports each readable collection in `study_collections`. The replay tools need the full `research` backend. The optional `query` is a literal case-insensitive substring of a row's JSON, up to 128 characters. Paging starts at `offset` 0. The default `limit` is 10 rows and the maximum is 25. Pass `next_offset` as the next offset until it is null. The response includes `matched`, the source filename and its SHA-256 digest. The status `lookup_only` identifies historical data. CSV columns preserve their text. Keyed JSON tables return `key` and `record` pairs.

| Collections | Contents |
| --- | --- |
| `cases`, `orders` | Structure tasks and results under the two operator orders |
| `judgments`, `outcomes`, `counterexamples`, `theorem-transfers` | Theorem submissions, experiment metadata, failures and reuse |
| `dependencies`, `theorem-graph`, `spectral-claims` | Primary and integrated node lists with parent links, plus spectral claims and their premises |
| `predictions`, `mutations`, `followup`, `bm` | Algorithm proposals, rejection cases, refinements and Berlekamp–Massey results |
| `controls`, `growth`, `decisions`, `transfers`, `earned` | Accumulation controls, snapshots, decisions, transfers, registered facts and proposal methods |
| `shtuka` | Signed elliptic frame counts, independent rank certificates and outer membership |
| `cellular`, `overlap`, `graphs` | Cellular-automaton classifications, overlap laws and graph census |
| `short`, `polynomial`, `universal`, `dense`, `learning` | Ambiguous prefixes, polynomial fits, universal tests, dense and learning benchmark summaries |
| `integration`, `obstructions` | Acceptance procedures and failure modes with conditions for reopening |

## Reproduce an experiment

Call `replay_study` with one suite, for example `{"suite":"kits"}`. Allow the client to wait up to seven minutes, especially for `kits` or `qa-signed-sums`. A successful call returns `status: "replayed"` and an output digest. The six-kit run includes a receipt with scripts, package versions, hashes and per-kit output. The obstruction replay returns all 22 records. Other runs return the last 16,384 characters of output with a truncation flag. Timings and memory measurements can change the output digest between runs.

| Suite | What the run checks |
| --- | --- |
| `shtuka` | [Finite absolute shtuka](../../research/kits/shtuka/README.md) with six standalone checks and eleven in the RE2 pass |
| `kits` | [The original six kits](../../research/kits/README.md), including overlap discovery and direct stability probes |
| `archive`, `overlap`, `graphs`, `spectral`, `finite`, `stability` | Individual kit replays with their default checks |
| `overlap-discovery`, `stability-direct` | Extended overlap search or direct length-16 probes |
| `theorems`, `rule14`, `local-stability`, `scale` | Frozen registry audit of 384 judgments, Rule 14 identities, local path identities or exact scale witnesses |
| `spectral-windows`, `calibration`, `ratios` | Finite Gram windows, fixed margins or polynomial identities and ratio diagnostics |
| `accumulation`, `screening` | Audit learned facts and dependencies, or exercise the native screened solver on frozen sources and adverse cases |
| `power-sums`, `cellular` | Replay filter and power-sum certificates, or regenerate cellular classifications and certificates |
| `autonomous` | Check pinned primary and confirmation banks, rejudge archived proofs and compare three regenerated score files byte for byte |
| `boundary`, `ode`, `spectral-reductions`, `implicit` | Structure study bounds, reduced polynomial fields, spectral evidence or direct coefficient convolution |
| `benchmarks` | [Six recurrence comparisons](../../research/recurrence-benchmarks/README.md) including rebuilt dense tables and fresh sparse and corruption controls |
| `obstructions` | Validate the inventory and four compact countermodels. Review-only rows carry no computational verdict. Linked procedures have their own scopes. |
| `filters` | Positive-real filter discovery and independent replay tests |
| `qa-correlation`, `qa-covariance`, `qa-rounding`, `qa-height`, `qa-signed-sums` | [Arithmetic reference experiments](../../docs/RESEARCH_ARITHMETIC.md), including the large prime-pair count |
| `qa-displacement`, `qa-minors`, `qa-restrictions`, `qa-shared-labels`, `qa-tensors`, `qa-comparisons` | Exact finite reference cases for the named integration families |
| `qa-spectral` | Regenerate 1,123 finite goals, produce local Node proofs and independently check proofs and mutations |

The `study` field labels execution and data splits. The shtuka run solves and compares public development examples against the checked results. Autonomous replay retains the original 17 order disagreements and 46 strict reductions among 61 possible. Its reordered science cases reuse the original holdout. A new performance claim requires new held-out inputs.

These runs preserve the recorded evidence. The theorem audit checks every proposal binding and rebuilds the integrated dependency graph. The accumulation audit uses the historical `--quick` mode. The `benchmarks` suite checks recorded measurements. To collect new timings, run the [source drivers](../../research/recurrence-benchmarks/README.md#measure-a-new-run) in a disposable copy. The [27 December rerun](../../verification/measurements/2026-12-27/README.md) keeps these timings separate from the archived tables. The original structure launcher requires [matching alpha.2 sources](../../research/README.md#replay-the-original-structure-study) to rebuild its native service. Use `archive` for the corrected operator-order comparison and the individual structure suites above for the other checks. A successful finite replay does not settle any open asymptotic claim.

## Diagnose an installation

If a required source or executable is missing, rerun the [full installer](README.md) and reconnect with the generated client configuration. The research backend expects the matching `ENCABULATOR_SOURCE`, `ENCABULATOR_ACCUMULATE` and `ENCABULATOR_SPARSE` locations from that installation. All three are local administrator settings. Clients can supply neither a command nor an input path. The historical hash checks need `sha256sum` or POSIX `shasum`. A mismatch is grounds to restore the trusted snapshot.

For maintainers, run the tests from a matching source tree using the installed Python environment with those settings exported. The opt-in suite launches every replay through the same isolated worker as MCP.

```sh
ENCABULATOR_STUDIES_ALL=1 python -IB -m unittest discover -s companions/mcp/tests -p test_studies.py -v
```
