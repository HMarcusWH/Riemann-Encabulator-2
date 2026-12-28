# End-to-end replay after PR 64

**28 December 2026** · [Rust timings](../pr64-rust/RESULTS.md) · [Current samples](results/closure.json) · [Earlier samples](results/solver.json) · [Reproduce](#reproduce) · [Published alpha.9 measurements](../alpha9/README.md)

The automatic planner now decides **48 of 48** original requests. The [implementation](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/694bffb8a6d5a306c66a2c114a19982b545a2e49) returns 26 positive certificates and 22 checked obstructions. All 40 earlier decisions hold. Both parameter sets use the same 24 designed templates. This regression panel tests transfer within those families. It does not estimate a general success rate.

| Original inputs, both seeds | Certified | Obstructed | Unknown |
| --- | ---: | ---: | ---: |
| Maps of presented groups | 8 | 8 | 0 |
| Cyclic towers | 6 | 2 | 0 |
| Interacting periodic complexes | 12 | 12 | 0 |
| Total | 26 | 22 | 0 |

## Replay the 48 proofs

Run this from the checkout root with Python 3.11 or later. No Rust worker, MCP server, Lean installation or third-party Python package is required for this step.

~~~sh
python -IBS verification/measurements/pr64/closure.py
~~~

The [proof bundle](results/proofs.json) contains 48 pairs of a request and its full proof, primary seed first. [Replay](closure.py) regenerates the requests and checks them against the original request hashes and oracles. It verifies the proofs and compares the resulting receipts with the [new observations](results/closure.json). For an MCP check of one pair `[q, p]`, send `request=q`, `proof=p` and `action="check"` to `composition_solve` in the matching `solver-composition` profile. Each proof pins its checker. Use this checkout's verifier when replaying the bundle.

The [causal changes](../../../docs/CAUSAL-COMPRESSION.md) decided the four formerly open templates for both seeds without an external rewrite.

| Template | Decision on each original request | Evidence |
| --- | --- | --- |
| `no_scalar_unit` | Certified compression | The selected rows and columns are both `[0,1]`. The leading minor has determinant −1 at zero. |
| `sheared_product` | Certified strong convergence | Subtract the previous period's second residual row from the first. The resulting target is complete on the product. |
| `sheared_sum` | Obstructed strong convergence | The same reversible operation exposes repeating torsion on finite support. |
| `sum_after_failed_pivot` | Obstructed strong convergence | A polynomial projection detects a repeated cokernel. The pivot still fails and `convergence` stays null. The Smith numbers describe the quotient only. |

On each of the last three templates the torsion orders are 7 and 42 in the primary panel, 3 and 12 in the control. The original 16 finite comparisons still match the alpha.9 Smith certificates. Independent Python and installed MCP review each rejected 48 resealed proof changes and 48 wrong-request substitutions. The base wheel reproduced the 48 receipts without native workers. These are exact computational checks. No request in this panel asked for a formal Lean proof.

### Additional parameter checks

Build both `encabulator-solver` and `encabulator-linear` into the same directory and set `ENCABULATOR_SOLVER` to the absolute path of the former. The [variation runner](variations.py) exercised the same 24 templates with 16 more seeds using the offline planner and independent checker. All 384 attempts matched their oracles. Deduplicating by request digest left 335 distinct inputs, eight of which were already in the two fixed panels. The other **327 inputs** yielded 176 positive certificates and 151 obstructions. They include 192 interacting complexes, 88 presented maps and 47 towers. These counts stay separate from the 48 MCP replays.

~~~sh
python -IBS verification/measurements/pr64/variations.py "$ENCABULATOR_SOLVER"
~~~

### Current solver and transport clocks

| Clock | Primary | Parameter control |
| --- | ---: | ---: |
| Offline plan, CLI construction and acceptance | 12.28 ms | 15.96 ms |
| Separate Python checker | 2.26 ms | 3.21 ms |
| MCP plan | 247.14 ms | 262.99 ms |
| MCP solve | 244.93 ms | 257.71 ms |
| MCP checker without producer | 241.59 ms | 228.93 ms |

The clean checkout at `694bffb8` ran on a shared Linux x86-64 host with other regression jobs active. The primary panel pools three solves per case, the control one. Python replay excludes interpreter startup. Each MCP time is one stdio round trip per case including isolated worker startup. Schema validation by the client is outside the timer. On the separate 52-method panel the median CLI solve took 4.36 ms, MCP solve 296.53 ms and MCP replay 287.21 ms. These timings do not establish a speed change. See [Rust measurements](../../../docs/SOLVER_PERFORMANCE.md) for the separate 32-trial comparisons.

## Earlier PR 64 run

The automatic planner originally decided **40 of 48** generated requests. Of those, 22 met the positive objective and 18 had a checked obstruction. Eight remained open. Every decision agreed with the independent calculation. The two seeds vary the same 24 problem templates. This experiment measures transfer within the supported domains. It cannot estimate a general success rate or establish a new theorem.

The Rust binaries, historical replays and package preview used [the merged source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/218f24fc949f421376c631931d7b3d8cd486a3a7). The installed-client audit used a wheel rebuilt from the source distribution with the guidance and recovery changes in this branch. Its version string still reads 0.7.0. The tagged package predates the solver. The composition campaign records a dirty checkout because the tests, guidance and documentation were being edited. The report binds the generator, binaries, corpus, plans' registry and individual receipts by digest.

### Can it solve a different problem?

This table records the earlier solver at `218f24fc`. For the eight subsequent decisions see [the current results](#replay-the-48-proofs).

We generated questions from coordinate changes, finite group presentations, periodic integer differentials and cyclic inverse systems. The [generator and oracles](../../../companions/solver/tests/new_problem_campaign.py) use finite enumeration, prescribed Smith factors and exact identities. They are separate from the solver. Each row below counts the two parameter sets together.

| Question family | Positive | Obstruction | Unknown | Independent test |
| --- | ---: | ---: | ---: | --- |
| Maps of presented groups | 8 | 8 | 0 | Enumerate the finite source, image, kernel and generator lifts |
| Cyclic towers | 6 | 2 | 0 | Compute stabilization or continued descent |
| Interacting periodic complexes | 8 | 8 | 8 | Construct the integer factors, delay and assembly explicitly |
| Total | 22 | 18 | 8 | Zero conflicting decisions |

Three examples from the first seed show why the exact objective matters.

- In `mixed_nonsplit` the map onto a group of order 18 has image index one and kernel of order 16. The solver rejects a section even though every target has a preimage.
- In `hidden_torsion` the completed calculation recovers delay three, six free head coordinates and surviving torsion of orders 7 and 42.
- In `long_descent` stabilization takes 58 periods. The derived limit vanishes and the inverse limit has order seven.

The CLI produced 48 checked receipts. A second Python process rechecked all of them without the producer. With the installed wheel, [two isolated MCP processes](transport.py) planned, solved and replayed the same requests. The proof and receipt hashes matched across interfaces. Both review paths rejected 48 arithmetic or selection mutations with refreshed parent bindings and 48 proof substitutions onto different requests.

The finite comparison used hand-built Smith problems. All 16 answers and certificate bytes agreed between the published alpha.9 linear CLI and this checkout. Those comparisons use 12 distinct certificates because several questions share a matrix. Alpha.9 lacked the composition route. We have no equivalent historical automatic or infinite-case baseline.

### What stayed open

Each of four templates stayed unknown for both seeds. The diagnostic section of the [record](results/solver.json) supplies separate requests and explanations for the reductions below. Their checked conclusions belong to the changed inputs. The original solver did not construct certificates transporting them back.

| Original input | What blocked automatic closure | Separately checked follow-up |
| --- | --- | --- |
| `no_scalar_unit` | No scalar unit was available | Expose a two-coordinate pivot and verify the contraction |
| `sheared_product` | A polynomial shear obscured the delayed block | Undo the shear coefficient by coefficient and verify strong convergence |
| `sheared_sum` | The same shear with finite support | Undo the shear and verify the incomplete target obstruction |
| `sum_after_failed_pivot` | The chosen inverse needs infinite support | Verify the polynomial projection to the residual target and test that target for incompleteness |

For the last row, the harness checks `C − LA = 0` and `F − LB = S` coefficient by coefficient. Lifting the partial sums through the lower coordinates explains the obstruction. The reported Smith data belong to `S`. The [follow-up](#replay-the-48-proofs) now supplies those certificates within the original objectives.

## Installed workflows

The counts here belong to the initial PR 64 run. The [later development build](../../../docs/CAUSAL-CLOSURE.md#local-regression-checks) passed 432 MCP tests and reproduced every profile's availability table, including checker-only review in the base environment.

[Profile results](results/profiles.json) · [Updated wheel timings](results/updated-mcp.json) · [Connection guide](../../../docs/END_TO_END.md#check-a-solver-connection)

| Profile | Full installation | Base installation |
| --- | ---: | ---: |
| `full` | 156/156 | 59/156 |
| `formal` | 18/18 | 9/18 |
| `analysis` | 27/27 | 27/27 |
| `laws` | 30/30 | 15/30 |
| `linear` | 27/27 | 13/27 |
| `solver` | 8/8 | 6/8 |
| `solver-composition` | 10/10 | 6/10 |

The profiles overlap. The two composition calls are opt-in. The base install has only mandatory Python dependencies. It passed every available probe and refused full readiness. It reports the composition producer unavailable but keeps `action="check"` usable. Check the per-action flags before routing an existing proof.

- All 52 single-goal examples came from `engine_status`, matched the repository fixtures, and passed planning, construction and independent replay. The 80 adapters and seven audited calls matched their contracts. With `solver:auto_chain_exact` the first attempt leaves the example open and the second certifies the gap.
- The installed suite passed 430 tests, including stdio, local HTTP, cross-transport replay, missing providers and study replays. The solver workflow also tested both historical catalogues, formal translations with Lean, bounded retries and offline handoffs.
- The [Linux preview](results/preview.json) staged all 12 published-package names and exercised 5,275 exact cases, 65 inherited controls and 65 recipes per build profile. The four local integration shards passed 41 groups. The preview keeps release admission blocked by design.
- All 16 Rust manifests passed 793 tests in each mode. The two opt-in stress tests passed in release. The proof runtime passed 300 Node tests plus two verifier artifact tests. WASI matched all 88 native Zeta-23 receipts and rejected all 88 changed goals. No release or independent approval follows from these results.

## What the renewed measurements say

These comparison rows and the clocks below are the original observations from `218f24fc`. Use the [current solver run](#current-solver-and-transport-clocks) for the causal extensions.

The host was Linux x86-64, CPython 3.12.16 and Node 24.24.0. Other jobs ran concurrently on the same host. Compare within paired experiments and use absolute clocks for planning only.

| Study | Fresh result | Implication |
| --- | --- | --- |
| [Core and profiles](../pr64-rust/README.md) | Median elapsed changes of +0.56% across 19 core calls, +0.36% across 29 profiles and +0.96% in the 64-pair profile repeat | No clear general speed change against alpha.9 |
| [Solver](results/solver.json) | Twelve separate targets took 4.357 ms and a shared reduction took 0.841 ms, including Rust replay | Share the reduction when targets use the same matrix |
| [Discovery](results/discovery.json) | 94/144 sentinel, 9,594/13,824 development and 28,857/41,472 held-out attempts verified. All attempts replayed with zero losses | Of 12,615 open held-out attempts, 6,510 exhausted rational operations and 6,105 hit the work cap |
| [Observable span](results/discovery.json) | At work cap 600, span verified 1,770/3,456 held-out cases against 1,554 for automatic quotient selection, with no losses | The 216 additional results belong to this panel |
| [Recurrences](results/workflows.json) | Screening verified 909/1,000 primary models and 262/400 fresh ones. Full fallback recovered 91 and 138 respectively | Preserve fallback. Standalone Berlekamp–Massey and wide replay also verified all 1,400 |
| [Structure](results/studies.json) | 40/40 tensor predictions matched. Assisted median time was 1.52× and 1.47× conventional time. The wide comparison also favored ordinary execution overall | Avoid promoting compression as the default on these workloads |
| [Proof construction](results/proof.json) | 13 of 24 attempts established the goal, eight rejected wrong goals and three reached resource limits. All three delivery backends agreed on 63 filter panels | A resource stop leaves the question open |
| [Further terms](results/studies.json) | Of 46 forecasts, 39 matched the next 48 terms, six disagreed and one abstained. Two of nine longer checks matched | Matching a prefix gives finite evidence only |
| [Archived studies](results/studies.json) | Six kits, 384 registry entries, 26 deterministic outputs and 13 Lean axiom audits replayed | Frozen submissions and pinned study engines retain their original provenance |

The separate [forward evidence bundle](../alpha4/forward.json) matched its recorded archive digest. Both vendored arithmetic files matched this source. All 736 public cases, 4,832 method results and 736 proof pairs reproduced. The deterministic digest was `525f56ee82dafe85b5dcebf161926cbf4efbd7434303bacbea76424b477fd51a`.

### Solver and transport clocks

| Clock | Primary | Parameter control |
| --- | ---: | ---: |
| Offline plan, CLI construction and acceptance | 16.65 ms | 13.79 ms |
| Separate Python checker | 3.47 ms | 2.83 ms |
| MCP plan | 243.50 ms | 269.49 ms |
| MCP solve | 254.73 ms | 274.55 ms |
| MCP checker without producer | 225.59 ms | 251.01 ms |

Offline medians pool three runs per primary case and one per control. Checker-only timing excludes interpreter startup. MCP medians use one stdio round trip per case including isolated worker startup, with persistent servers and client schema validation outside the timer. The solve call plans again. On the separate 52-method panel the median CLI solve took 3.00 ms, MCP solve 218.23 ms and MCP replay 210.38 ms. For many small requests prefer checked batches where available. Worker startup is worth profiling before changing any isolation guarantees.

In the four-question composition comparison, all four approaches closed both positive goals and refused both negative ones. Direct calls were fastest on these small inputs. Automatic selection and history here demonstrate checked assembly, with no extra solved objectives.

## Reproduce

Use the repository root, an isolated virtual environment with the [installed full wheel and test dependencies](../../../companions/mcp/README.md), and the matching release workers. Set `ENCABULATOR_NATIVE` and `ENCABULATOR_SOLVER` to absolute paths. Keep the matching `encabulator-linear` beside `encabulator-solver`. Build the alpha.9 linear control with a separate target directory. The base interpreter must be from a second virtual environment containing only the wheel and its mandatory dependencies.

~~~bash
set -eu
audit="$PWD/verification/measurements/pr64"
work=$(mktemp -d)
git worktree add --detach "$work/alpha9" d6bd63f748196c6728807f4a00d954a2ed86b5ff
cargo build --locked --release --manifest-path "$work/alpha9/companions/mcp/native/Cargo.toml" \
    --target-dir "$work/old" --bin encabulator-linear
bash "$audit/solver.sh" "$work/old/release/encabulator-linear" "$work/solver"
python -IBS "$audit/closure.py" --solver "$ENCABULATOR_SOLVER" \
    --report "$work/solver/solver.json" --proofs "$work/new-proofs.json"
python -IB "$audit/profiles.py" "$work/profiles" --base-python "$BASE_PYTHON"
"$BASE_PYTHON" -IB "$audit/closure.py" --mcp
python -IB verification/test_measured_pr64.py
~~~

To reproduce the earlier 40-decision run, use the [first audit checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/107576714ba465306c48e5e7393e067efc4e650b) and its harness with the original Rust binaries from `218f24fc`. The archived [results](results/solver.json) retain the separate diagnostic requests.

For the earlier workloads use the [environment and controls](../alpha9/README.md#repeat-a-suite) and the [Rust driver](../pr64-rust/README.md#reproduce). Use a clean worktree for the merged benchmark subject. Keep the driver from this audit checkout. The proof driver enables NumPy when constructing the separation data, then verifies them with `-IBS`. Install the pinned CLUE checkout's requirements for the ODE comparison.

~~~bash
driver="$PWD/verification/measurements/alpha9/replay.sh"
git worktree add --detach "$work/source" 218f24fc949f421376c631931d7b3d8cd486a3a7
for suite in proof discovery workflows structure studies
do
  (cd "$work/source" && bash "$driver" "$suite" "$work/$suite") > "$work/$suite.log" 2>&1
done
python -IB "$audit/panels.py" "$work/proof" --proof-log "$work/proof.log"
python -IB "$audit/panels.py" "$work/discovery"
python -IB "$audit/workflows.py" "$work/workflows"
python -IB "$audit/studies.py" "$work/structure" "$work/studies" \
    --structure-log "$work/structure.log" --studies-log "$work/studies.log"
~~~

The historical workflow lane uses the wheel from the merged subject. For the revised wheel rerun `benchmark.py`, `stage_benchmark.py`, `benchmark_checked_batches.py` and all three `listing_benchmark.py` modes under `companions/mcp/tests`. The [preview reader](preview.py) accepts the production preview JSON, Lean registry, package output directory and four local integration receipts. These derived reports contain the measured counts and selected clocks. Regenerate full traces locally with the commands above.
