# Riemann Encabulator 2 · Build and test

[Replay all 48 solver proofs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) · [Published alpha.9 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce alpha.9 and earlier studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran)

## Current checkout

See the [48-item integration index](docs/INTEGRATED-48.md) for the development wheel, 50 finite shtuka operations and proof boundaries.

The [end-to-end audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md) includes a clean Linux package preview, all seven MCP profiles, the updated solver workflow and a comparison with the tagged Rust release. The [replay commands](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#reproduce) keep the published and development measurements separate.

To work on cumulative discovery, record `git rev-parse HEAD 'HEAD^{tree}'` in the checkout you intend to test. Start by [replaying a case](docs/GETTING_STARTED.md#replay-a-case-from-current-source) with standard Python. Then [change the requested outcome](docs/RESEARCH_METHODS.md#does-the-evidence-answer-the-question) and verify that the same evidence leaves it unmet. For the installed server, [test a handoff](docs/END_TO_END.md#move-and-replay-a-recurrence-case) with a changed model. Keep the case, the independent request and any open premises together with the revision.

The full profile exposes 157 MCP tools. The three composition-only tools bring the total across all seven profiles to 160. Its [100 case adapters](companions/discovery/CASES.md#replay-through-mcp) include 57 solver goals with 70 methods. The [graded core checks](docs/adr/solver-bounded-core.md) and [Zeta replay campaign](docs/SOLVER_ZETA.md) exercise the new code. The [alpha.9 results](docs/PERFORMANCE.md#published-alpha9-measurements) cover 154 installed MCP examples, 41 local integration groups and [paired benchmarks](verification/measurements/alpha9/README.md). The [earlier audit measurements](verification/measurements/2026-12-27/README.md) retain their original baselines. For an edit, run the [checks for the affected component](CONTRIBUTING.md) first.

<a id="alpha9-build"></a>

<a id="alpha10-candidate-build"></a>

<a id="alpha10-release-build"></a>

<a id="alpha11-release-build"></a>

<a id="alpha13-release-build"></a>

## Alpha.15 release build

Start with the [alpha.15 candidate packages](docs/GETTING_STARTED.md#install-from-a-local-checkout) to use the libraries or either CLI. To reproduce those packages from source, follow the [release checkout](docs/END_TO_END.md#select-the-twelve-package-revision) and record the commit and tree. The core, six profiles and five companions have separate manifests. Running `cargo test` at the root exercises only the core.

[Documentation](docs/README.md) · [Runtime map](docs/ARCHITECTURE.md#choose-an-execution-path) · [Rust benchmarks](docs/PERFORMANCE.md#rust-benchmarks) · [Repository benchmarks](docs/PERFORMANCE.md#research-benchmarks) · [Release checks](docs/ALPHA15_RELEASE_CHECKLIST.md)

| Goal | Start here |
| --- | --- |
| Choose between direct Hankel, a polynomial ratio and a law for every starting state | [Choose a solver](docs/RECURRENCE_SOLVERS.md) · [Check the measurements](research/recurrence-benchmarks/README.md) |
| Replay the research examples and their negative controls | [Research methods](docs/RESEARCH_METHODS.md) |
| Discover a recurrence, save it and use it in another calculation | [Run the mathematical companions](#run-the-mathematical-companions) |
| Test every Rust library and its examples | [Test all twelve Rust packages](#test-all-twelve-rust-packages) |
| Verify the packaged libraries and both installed commands | [Reproduce the local archive audit](docs/RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) |
| Check the Python analytical engine and existing discovery tools | [Run the build](#run-the-build) |
| Reproduce an application to the Zeta-23 spectral study | [Replay the finite calculations](#reproduce-a-research-calculation) |

Start from the [release checkout](docs/END_TO_END.md#1-check-out-the-candidate-and-build-the-core). Use Bash at the repository root and Python 3.12 or later. Substitute `python` for `python3` if needed.

## Reproduce the solver comparison

Use the [benchmark instructions](research/recurrence-benchmarks/README.md#check-the-records-locally) to build the locked worker and install the two Python dependencies. With that environment still active, the audit command is

```bash
"$work/venv/bin/python" -IB research/recurrence-benchmarks/audit.py
```

This checks the recorded comparisons and reruns the sparse and corrupted-input controls. The finite CI job runs the same command after the 50-case screening regression. The [timing tables](docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs) give search and verification costs separately where available. Fresh measurements use the original engine revision and a disposable copy of each driver.

## Run the mathematical companions

With Rust 1.100.1 and a host linker installed, this command works offline. It builds the three libraries in temporary directories, tests them in both modes and runs the [worked example](docs/MATHEMATICAL_COMPANIONS.md) twice per mode so that the second process reads what the first saved.

~~~sh
python3 -B verification/replay_mathematical_companions.py
~~~

The example checks the law `[6, -5, 1]` and rejects a truncated snapshot. A separate [transfer test](verification/mathematical_consumer.rs) reconstructs the filter learned at generation seven, uses it to obtain a degree-14 law at generation eight and fits new coefficients on a held-out problem. The [replay script](verification/replay_mathematical_companions.py) also verifies minimality for 50 supplied laws and rejects a changed coefficient in each. See the [research study](research/accumulation/README.md) for the separate experiment measuring unaided discovery and transfer.

## Test all twelve Rust packages

Install Rust 1.100.1 with rustup. The two fetch steps need network access on a fresh machine. The loop then reads the [release manifest](verification/release-packages-alpha15.json) and runs each package's tests, including documentation tests, with its own lockfile.

~~~sh
set -eu
rustup toolchain install 1.100.1 --profile minimal
cargo +1.100.1 fetch --locked --manifest-path profiles/arbitrary-precision/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
python3 -B verification/replay_profile_packages.py --check-manifest
python3 - <<'PYTHON'
import json
from pathlib import Path
import subprocess

packages = json.loads(Path("verification/release-packages-alpha15.json").read_bytes())["packages"]
for flags in ([], ["--release"]):
    for package in packages:
        subprocess.run(["cargo", "+1.100.1", "test", "--offline", "--locked",
                        "--manifest-path", package["manifest"], *flags], check=True)
PYTHON
~~~

On 26 December 2026 at [`1aa6066`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/1aa60664a9dd99078fa2f1bb538bee7e8dc2e2ff), Rust 1.100.1 on Linux x86-64 reported **678 passes in debug and 678 in release**, with none failing. That is 390 for the core, 220 across the six profiles, 25 for the proof verifier, 16 for theorems and nine each for the analytical core, discovery and accumulation.

The earlier count below shows how the total grew. On Linux x86-64 at [`529a4d3`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/529a4d3666f8bfbd2e7678586815b354ca90a392), Rust 1.85.1 reported **626 passes in debug and 626 in release**, with none failing. The table gives the breakdown for one mode and the change since the earlier count at [`78742b2`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/78742b2311392f5046ca0cc94400d14b13d30992).

| Component | Total per mode | At `78742b2` | Change |
| --- | ---: | ---: | ---: |
| Finite core, including 13 documentation tests | 390 | 390 | — |
| Six optional profiles | 173 | 106 | +67 |
| Proof verifier | 22 | 11 | +11 |
| Analytical core | 9 | 9 | — |
| Discovery | 9 | 9 | — |
| Theorems | 14 | 10 | +4 |
| Accumulation | 9 | 9 | — |
| **All twelve packages** | **626** | **544** | **+82** |

Of the 67 added in the profiles, 60 are the factor-free modular contracts in
`integer-lattice`, which went from 25 to 85. The other 22 of the 82 — 7 in the
remaining profiles, 11 in the proof verifier and 4 in theorems — accumulated
between the two commits without this table being revised, so treat any count
here as current only for the commit named beside it. The `78742b2` column was measured in a worktree at
that commit rather than copied from the earlier revision of this file.

The earlier [nine-package count](#what-passed-in-the-full-rerun) listed 503 tests and 13 core documentation tests separately. The three new libraries add 28 passes, including four documentation tests. The 50 reference laws and their altered controls run separately from Cargo's test count. The [release status](docs/RELEASE_STATUS.md#what-has-been-tested) records the package audit, historical Python discovery failures and the post-merge harness fixes.

## Run the build

The first command audits the analytical fixtures, replays a hidden-rank certificate and checks that a changed target is rejected. The second adds regression tests and the fixed synthetic width study. Both commands end with `Build checks passed` on success.

~~~sh
python3 -B check_build.py
python3 -B check_build.py --tests
~~~

On 16 December 2026 at [`a60278d`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a60278d), the second command passed **327 Python tests** in 33.5 seconds on a shared Linux x86-64 host with CPython 3.13.18 and four logical CPUs. The earlier figure, from a clean export of [`e4eb516`](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/e4eb516643ceeae2cd2cce9cced053bfd22baafe) on 12 December 2026, was **283 Python tests** in 51.5 seconds with CPython 3.12.16 on an AMD EPYC 7763. The two runs differ in host, CPython version and test count, so the elapsed times are not comparable. The timings [below](#what-the-measurements-show) use the earlier host and revision. They describe local runs and will vary with load.

| Check | Result |
|---|---|
| [Analytical coverage](qa/analysis/coverage.json) | Replayed 31 archived receipts and checked four newly constructed proofs. All 20 kinds rejected a changed target and malformed evidence. |
| Regression tests | 175 analytical, 147 discovery and strategy, five pivot tests. The 175 analytical tests also passed with Python optimization enabled. |
| Fixed synthetic width study | Evidence matched the archive byte for byte. Replay performed 306 certificate checks across 24 cases and 48 route results. |

To repeat the analytical tests with optimization, use `(cd companions/discovery/analysis && python3 -B -O -m unittest discover)`. That run reported 175 tests in 13.6 seconds. The build also audits archived Lean receipts. See [Lean checks](docs/LEAN_CHECKS.md) for a fresh kernel replay.

### What passed in the December 2026 rerun

Measured at [`a60278d`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a60278d)
on a shared Linux x86-64 host with four logical CPUs, Rust 1.85.1, CPython
3.13.18 and Node.js 22.23.5. The historical table that follows uses a different
host and revision; read each against the commit named beside it.

| Component | Result |
| --- | --- |
| Twelve Rust packages | **606 passed in debug and 606 in release**, none failing. |
| Python build audit | 31 archived receipts and four newly constructed proofs over 20 analytical kinds, each rejecting a changed target and malformed evidence. |
| Python regression suite | **327 tests**: 175 analytical, 147 discovery and strategy, five pivot. The analytical set also passed with `-O`. |
| Fixed synthetic width study | 24 problems, 48 route results, 306 certificate checks; evidence matched the archive byte for byte. |
| [Node proof runtime](companions/proof-runtime/README.md) | **288 tests across 59 files**, none failing, plus two proof-verifier artifact tests and ten discovery tests. |
| Mathematical companions | G7/G8 and held-out transfer, 50 minimal laws, 50 altered laws rejected, in debug and release. |
| [Zeta-23 replay](docs/ZETA23_CASE_STUDY.md) | Node, Python, Python `-O` and native Rust each accepted 88 programs and rejected all 88 altered goals. |
| Zeta-23 through WASI | 88 byte-identical receipts against native, 88 changed-goal rejections and both host errors propagated. |
| Native analytical checker | 48 trace-rank and 48 psd-budget comparisons, six typed refusals, 27 wide PSD comparisons against `Fraction`. |
| Python SDK from source | 19 tests passed. |
| Lean evidence | 13 instance receipts and the executable signed Gram checker receipt; the registry reports 202 contract bindings over 103 source rows. |
| Analytical qualification | 35 goals: 33 established and two conditional Weil directions, with all 35 rejecting an added field. |
| Observable v3 sentinel | 144 attempts in 12 groups, 94 verified and 50 open, replayed in 0.246 s with zero losses. |

The development and held-out campaign partitions are not included. Their stage
allowances are two and eight hours, so they are run from the pinned revision in
the [campaign guide](companions/discovery/CAMPAIGN.md#run-locally) rather
than here.

### What passed in the full rerun

These historical results cover the 12 December revision, before the addition of the three mathematical companions. The [practical examples](README.md#explore-the-engine) show how to use the results. The [performance comparison](docs/PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs) includes elapsed times, exceptions and raw samples.

| Component | Result on Linux x86-64 |
| --- | --- |
| Nine Rust packages | **503 passed in debug and 503 in release** with Rust 1.85.1. Each run covered 377 core tests, 106 across six profiles, nine analytical core tests and 11 proof verifier tests. The core also passed 13 documentation tests. |
| Weighted Gram checks | A separate Python integer and fraction reference agreed on 50,000 comparisons, including overflow and dimension errors. |
| [Node.js 22.24.0](verification/PROOF_CONSTRUCTION_COMPARISON.md#node-proof-runtime) | All 240 runtime, two artifact and 11 spectral tests passed. All 24 construction and replay attempts returned the expected verdict. |
| [Native and WASI verification](docs/END_TO_END.md#replay-the-same-proof-through-wasi) | Each accepted 25 proofs and rejected 19 controls. All 12 conditional cases passed. Independent Python arithmetic agreed on 38 cases in both modes. |
| [Installed Python SDK](docs/END_TO_END.md#install-and-verify-the-delivered-wheel) | 16 tests passed. The installed wheel matched 201 batch requests against individual calls and recovered after a simulated timeout. |
| [Observable search](docs/EXACT_UPGRADES.md#replay-on-the-alpha2-source) | Both partitions replayed. Of 55,296 attempts, 38,451 produced verified answers and 16,845 exhausted the smaller construction budget. All 27,648 high-budget controls verified. |

These are local checks of the pinned source. A hosted cross-platform run, fresh formal verification and [release qualification](docs/RELEASE_STATUS.md) have separate evidence requirements.

### Reproduce a research calculation

Run `python3 -B verification/replay_zeta23.py` with Node.js 22 and Python 3.12. This separate [Zeta-23 regression](docs/ZETA23_CASE_STUDY.md) rebuilds 88 linear programs and compares their portable proofs with the original research run. Node and both Python modes accepted 264 goals and rejected all 264 altered claims. The [native Rust replay](docs/ZETA23_CASE_STUDY.md#add-native-rust-verification) adds 88 acceptances and 88 rejections. These counts apply to the finite filter calculations. The spectral estimates also require the paper's analytic arguments.

### Compare native and installed tools

To compare Python results with the optional native checker, build the dependency-free Rust executable. The explicit target directory keeps the executable path the same even if you have set `CARGO_TARGET_DIR`.

~~~sh
cargo +1.100.1 build --offline --locked --manifest-path companions/analytic-core/Cargo.toml \
  --target-dir companions/analytic-core/target
checker=companions/analytic-core/target/debug/analytic-core
if [ -f "$checker.exe" ]; then checker="$checker.exe"; fi
python3 -B check_build.py --native "$checker"
~~~

To include the installed proof tools on Linux, run the [proof runtime preflight](CONTRIBUTING.md#check-the-proof-tools-and-documentation). Follow [step 2 of the end-to-end guide](docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) to create `$work`, fetch the locked dependencies and test the proof. Then run the first block in step 3 to build the verifier from the Cargo archive and the SDK wheel from its source distribution. Keep the same shell for this combined check.

~~~sh
: "${work:?Run steps 2 and 3 of the end-to-end guide first}"
python3 -B check_build.py --tests --native "$checker" --native-delivery "$work/native"
~~~

## Replay a hidden-rank certificate

The [sample](qa/analysis/samples/29-hidden-rank.goal.json) gives aggregate measurements for a four-dimensional problem. Keep the original question separate from the proposed proof. The proof writer requires a fresh filename.

~~~sh
run_dir=$(mktemp -d)
analysis=companions/discovery/analysis
goal=qa/analysis/samples/29-hidden-rank.goal.json
python3 -B "$analysis/analysis_cli.py" prove "$goal" "$run_dir/fresh.proof.json"
python3 -B "$analysis/analysis_cli.py" verify "$goal" "$run_dir/fresh.proof.json"
~~~

Both reports should say `established`. The first entry in `results` has `feasible` set to `true`, `minimum_rank` equal to 3 and `excluded_through_rank` equal to 2. This is the least rank compatible with the supplied aggregate data. A particular signal can have higher rank.

To reproduce the larger sample, rank and policy studies, run the following command and inspect `$run_dir/new-run/summary.json` alongside the CSV measurements.

~~~sh
python3 -B "$analysis/qualify.py" "$run_dir/new-run"
~~~

`check_build.py` and `qualify.py` exercise different sets of 35 goals. The build audit adds a literal ramp moment, automatic spectral routing and the canonical Weil source to the 31 archived goals. The timing study generates routing examples and the source alongside the same 31 inputs. The rerun at [`a60278d`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a60278d) gave **33 established primary results and two conditional Weil directions**. All 35 proofs survived serialization and all 35 rejected an added field. An earlier revision of this file recorded 34 goals with 32 established.

Match samples by `input_sha256` in `samples.csv` because numbering changes. The hidden-rank examples are 29–31 in the archive and 32–34 in a fresh run. The old receipts remain valid. Fresh proofs can differ, as they did for the two signed combs, the additional Volterra bound and the upper bound for uncertain jets. See the [analytical guide](companions/discovery/analysis/README.md) for limits and [the Rust checker](companions/analytic-core/README.md) for the subset that checks scalar inequalities using caller-supplied premises.

<a id="what-is-new-in-this-candidate"></a>

## What changes in alpha.15

Build the [twelve packages](verification/release-packages-alpha15.json) and [MCP 0.13.0](docs/ALPHA15.md) from the same revision. Reproduce the [projective filling bounds](docs/ISSUE-84.md) and review the limits for [filtered lifts](docs/COMPOSITION-PILOTS.md#contracts-and-boundaries) and [integral compression](docs/INTEGRAL-COMPRESSION.md#larger-finite-blocks-and-replay-work). Follow the [release checklist](docs/ALPHA15_RELEASE_CHECKLIST.md) for staging and installed client tests.

## What changes in alpha.13

Build the [twelve packages](verification/release-packages-alpha13.json) and [MCP 0.11.0](docs/ALPHA13.md) from the same revision. Replay the [50 finite shtuka operations](docs/INTEGRATED-48.md), the [62 calculus operations](docs/SOLVER_CALCULUS.md) and the [18 new compositions](docs/SOLVER_COMPOSITION.md#calculus-compositions). Compare [installed and native measurements](verification/measurements/alpha13/README.md). Record the commit and tree before [staging](docs/ALPHA13_RELEASE_CHECKLIST.md).

## What changes in alpha.11

The [release manifest](verification/release-packages-alpha11.json) covers twelve crates. Use the [standalone solver SDK](docs/ALPHA11.md#external-rust-client) with MCP 0.9.0 to check F2 in Lean. The [measurement guide](verification/measurements/alpha11/README.md) covers the 240 questions and the separate installed replay.

## What changes in alpha.10

The [release manifest](verification/release-packages-alpha10.json) pins twelve Rust packages, including the dependency-free graded core. The [solver](docs/SOLVER.md) stays a private consumer. Pair it with MCP 0.8.0 for 156 default tools or the opt-in ten-tool composition profile. Follow the [release checklist](docs/ALPHA10_RELEASE_CHECKLIST.md) for staging and review.

## What changes in alpha.9

The [release manifest](verification/release-packages-alpha9.json) covers all twelve crates. Rebuild the [verifier](companions/proof-verifier/README.md) before comparing receipts. Its default policy now includes a signed Gram witness. The [arbitrary-precision profile](profiles/arbitrary-precision/README.md) adds divided powers and reduces work in sparse replay. The other ten crates keep the same executable library code.

Install [MCP 0.7.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/v2.0.0-alpha.9/companions/mcp/README.md) from the matching checkout or tested wheel. Its three batch tools bring the full catalog to 154. Use the [alpha.9 comparison](verification/measurements/alpha9/README.md) for the measured effects and the [checklist](docs/ALPHA9_RELEASE_CHECKLIST.md) to qualify a release.

## What changes in alpha.8

The [twelve-package manifest](verification/release-packages-alpha8.json) covers library changes in three packages.

- **Arbitrary precision.** The [`linear` module](profiles/arbitrary-precision/README.md#certify-linear-algebra) adds batch reductions, block quotients, affine minimum support, compact exactness and growing windows.
- **Theorems.** `classify` reports validity and minimality separately. `verify_minimal` settles more cases by trying a second prime.
- **Proof verifier.** An opt-in [sparse linear route](companions/proof-verifier/SPARSE.md) has its own policy.

The multivariate package gains an example. The other eight change only their version. Cargo selects each package’s `CRATE.md` at upload. The [staging workflow](.github/workflows/profile-packages.yml) compares its contents with the extracted archive and executes the documented program. See [the checklist](docs/ALPHA8_RELEASE_CHECKLIST.md).

## What shipped in alpha.4

All [twelve Rust packages](docs/API.md#rust-packages-and-entry-points) shipped at `2.0.0-alpha.4`. Four existing crates gained [native APIs](docs/API.md#native-research-apis-in-alpha8). The [recurrence replay](#run-the-mathematical-companions) exercises three of the libraries together. The [research checkout](docs/RESEARCH_METHODS.md) adds the screened worker, filter construction, ordered product checks and fixtures.

The Python analysis and discovery tools and the Node proof planner remain available in the checkout. The `analytic-core` command handles finite decisions and scalar checks. See [crate preparation](docs/RUST_CRATE_PREPARATION.md) for the offline consumer, archive checks and publication boundary.

The following smoke test uses a new directory for the proof files. It exercises both decisions in the native executable, generates a checked negative result for the Fourier problem and prints a per-node scope report for the sharper spectral bound.

~~~sh
(
set -eu
work=$(mktemp -d)
analysis=companions/discovery/analysis
cargo +1.100.1 build --release --locked --offline --manifest-path companions/analytic-core/Cargo.toml --target-dir "$work/native"
binary="$work/native/release/analytic-core"
if [ -f "$binary.exe" ]; then binary="$binary.exe"; fi
"$binary" signed-comb 8 16
"$binary" signed-comb 8 17
"$binary" hidden-rank 4 1 3 12 84
"$binary" hidden-rank 4 1 3 12 83
printf '%s\n' '{"kind":"signed-comb","spacing_inverse":8,"gap_steps":17,"query":"feasibility/1"}' > "$work/comb.json"
python3 -B "$analysis/analysis_cli.py" prove "$work/comb.json" "$work/comb.proof"
python3 -B "$analysis/analysis_cli.py" verify "$work/comb.json" "$work/comb.proof"
plan="$analysis/examples/graph-weil-sharp.goal.json"
python3 -B "$analysis/proof_graph.py" prove "$plan" "$work/sharp.proof"
python3 -B "$analysis/proof_graph.py" scope "$plan" "$work/sharp.proof"
python3 -B "$analysis/power_windows.py" prove "$work/windows.proof"
python3 -B "$analysis/power_windows.py" verify "$work/windows.proof"
)
~~~

The native answers are `1`, `0`, `3` and `-1` in order. The negative comb proof shows that a degree-30 polynomial would need 33 distinct roots. Its decision is established and its `feasible` field is false. The graph covers one finite matrix. The window report covers two intervals and leaves the uniform tail open.

### Research decisions and experiments

The identifiers follow the December mathematical study. Each link gives the input domain and the evidence required before using the result.

| Study | Feature in this build | Boundary or decision |
| --- | --- | --- |
| E01 | [Positive factor span](companions/discovery/analysis/RANKBOUND.md) | Request `positive_cap: "span-v1"` to check a rational factorization before shrinking the positive-index bound. |
| E02 | [Multiplicity-constrained minimum rank](companions/discovery/analysis/OPTIMALITY.md) | Supply divisibility of individual positive eigenvalue multiplicities as an explicit premise. The general Hermitian reduction remains a written mathematical argument. |
| E03 | [Prime-window audit](companions/discovery/analysis/POWER-WINDOWS.md) and [Weil source](companions/discovery/analysis/WEIL-SOURCE.md) | No infinite conclusion follows from either profile. Formal refinement of the source evaluator remains open. |
| E04 | [Per-node scope report](companions/discovery/analysis/GRAPH.md#inspect-a-checked-claim) | Runtime source dependencies and conditional premises are distinct from an elaborated Lean theorem and its axiom closure. |
| E05 and E08 | [Three-way strategy comparison](companions/discovery/ABLATION.md) | Count ordered attempts and underlying inputs separately. The existing seeds measure regressions. Unseen-family performance remains unmeasured. |
| E06 | [Interval spectral bounds](companions/discovery/analysis/GRAPH.md) | Check positive diagonal weights or enumerate up to 256 sign patterns. The latter has no single portable matrix. |
| E07 | [Shared graph proposals](companions/discovery/analysis/GRAPH.md#evidence-and-reuse) | Count shared nodes separately from persistent hits. Recheck each proof against its own ordered parents. |
| E09 | [Scored polynomial refinement](companions/discovery/strategy/PRODUCT.md) | Optional `refine-scored` can recover a split under a tight map cap at higher work cost. |
| E10 | [Signed Fourier comb](companions/discovery/analysis/COMB.md) | Exact constructions cover all ten feasible inputs. Use `feasibility/1` to obtain the 20 negative decisions. |
| E11 | [Linear program reduction](companions/proof-runtime/domains/linear-program.md) | Verify lifted solutions in the original coordinates. The old search remains available. |
| E12 | [Rational sums of squares](companions/proof-runtime/domains/square-proposal.md) | An optional degree-eight proposal may return no witness. The caller can still supply explicit squares. |
| E13 | [Dyadic Laplace proposals](companions/discovery/analysis/LAPLACE.md) | Exact support checks certify the bounds. Reduced solve counts can come with wider intervals. |
| E14 | [Repeated ordered products](companions/discovery/MOTIFS.md) | The optional study compares repeated motifs with direct and balanced schedules at different reuse counts. |
| E15 | [Modular pencil proposals](companions/discovery/analysis/MODULAR-PENCIL.md) | The existing exact checker validates reconstructed coefficients. Rational fallback remains available. |
| E16 | [Fused Gram kernels](docs/API.md#current-gram-evaluation) | One traversal. Signed-weight, ordered-accumulation and overflow controls run in the [Rust tests](tests/gram_schedule.rs). |
| E17 | [Pivot order comparison](verification/PIVOT_POLICIES.md) | Alternative choices lose some bounded cases. The native pivot order stays unchanged. |

## Analytical composition

The composition extension adds caller-owned analytical graphs, same-target spectral fallback, robust Laplace search and a source-to-spectrum check for the complete nine-dimensional canonical Weil matrix at aperture $49/4$. The check regenerates 18,855 prime-power events, builds 19 channel enclosures, includes the full pole, and proves $2.77429\times10^{-27}<\lambda_{\min}<2.77430\times10^{-27}$ in centered Euclidean coordinates. The rational positive-definiteness child replays under the standard Python and Node checkers. This is a finite computational result. Lean verifies the composition principle and algebraic transport given authenticated entry enclosures. Formal refinement of the source evaluator and the cofinal RH implication remain open. [Proof graph](companions/discovery/analysis/GRAPH.md) · [Source derivations](companions/discovery/analysis/WEIL-SOURCE.md)

The build exposes the analytical leaf requests listed in the coverage manifest, 9 typed graph rules, optional discovery policies and four checked-arithmetic Rust functions. The analytics companion sits beside the earlier exact strategy system. It takes independent requests and proof files, checks source identity, groups shared proofs, and exposes the remaining assumptions in the result. Existing proof-v1 callers keep their original languages. The current checkout retains the strategy experiments from alpha.2. The [research inventory](qa/integration/README.md) identifies current checks and their controls.

The most useful new result concerns **what can be known about the rank of a hidden positive matrix when only aggregate information is available**. With dimension $n$, a cap $p$ on the number of positive eigenvalues of $B$, and the three measurements

$$
A\succeq0,\qquad \operatorname{tr}A\le a,\qquad
\operatorname{tr}(A+B)\ge T,\qquad \|A+B\|_F^2\le F,
$$

the candidate calculates the exact minimum possible rank of $A$. It can also prove that the measurements are inconsistent. For $T>0$, the least feasible integer $r$ is the first capacity from $0$ through $n-p$ for which

$$
\min_{0\le x\le\min(a,T)}
\left(\frac{x^2}{r}+\frac{(T-x)^2}{p}\right)\le F .
$$

An empty block can carry only zero trace. An attaining diagonal construction and a separate strict inequality excluding every smaller rank make replay independent of the search. The underlying decomposition uses positive compression on a nonpositive subspace for $B$. The proof covers general finite Hermitian matrices. The executable input is bounded rational data. [Derivation, boundary cases and limitations](companions/discovery/analysis/OPTIMALITY.md)

With $n=4,p=1,a=3,T=12,F=84$, the fixed source lemma certifies zero as a lower bound. Optimizing its common scale certifies two. Optimizing the relative weight certifies three. The diagonal blocks of sizes three and one attain three. Every rank at most two needs at least $85.5$ units of squared Frobenius norm. The strict gap is $1.5$. Changing $F$ to $83$ makes this full set of measurements infeasible.

## What the measurements show

### Rank from measurements or from factors

**Use direct elimination if you have the signal rows and need their rank.** Use `hidden-rank` to decide what the measurements force, or `trace-rank` to derive and check those measurements from factors. For example, [case 31](qa/analysis/samples/31-hidden-rank.goal.json) certifies a minimum of 999,900 in dimension one billion with a 266-byte proof. Both construction and replay use scalars throughout. The median for the pair was 0.175 ms over 101 in-process repetitions of `analysis_cli.construct(goal)` followed by `analysis_cli.replay(goal, proof)` after one warm-up, excluding file I/O.

The [qualification script](companions/discovery/analysis/qualify.py) uses seeds 1789, 8161 and 22717, dimensions 4, 8 and 12 and eight inputs per family, dimension and seed. All **216 rows** matched the [archived comparison](qa/analysis/rank.csv) on input digest, mathematical results and proof size. Times below are fresh in-process medians over each group of 72. The first column of counts compares the new guarantee to the source inequality after optimizing its common scale.

| Family | Stronger rank guarantee | Aggregate minimum equals actual factor rank | Median construction + replay | Median direct factor rank |
|---|---:|---:|---:|---:|
| Orthogonal separated factors | 51 / 72 | 72 / 72 | 0.391 ms | 0.075 ms |
| Mixed signed factors | 15 / 72 | 1 / 72 | 0.667 ms | 0.084 ms |
| Complete cancellation | 0 / 72 | 0 / 72 | 0.400 ms | 0.082 ms |

On mixed inputs, all 15 improved guarantees still fell short of the actual rank. The single exact match was already exact under common scaling. Complete cancellation lets a nonzero signal share all its aggregate bounds with the zero pair. In a [separate control](companions/discovery/analysis/test_rank_extensions.py), splitting positive rows into proportional pairs preserved the matrix but weakened 84 of 216 bounds when the checker counted rows. Certifying the [positive span](companions/discovery/analysis/RANKBOUND.md#certifying-a-smaller-cap-from-the-positive-span) restored all 84.

### Time to replay a proof graph

Each entry is the median of three runs of the Python CLI in fresh processes without a persistent cache. The wall times include startup and file I/O. The `prove` command checks its proposed proof before writing it. The `verify` command starts again from the supplied plan and proof. All three runs produced identical proof bytes for each row.

| Verified target | Prove | Verify | Proof bytes |
|---|---:|---:|---:|
| Strict positivity of a polynomial matrix on $[-1,1]$ | 0.171 s | 0.140 s | 760 |
| First moment below $1/25$ on $[50,125]$ | 0.193 s | 0.121 s | 23,950 |
| Original Weil bracket | 4.286 s | 3.920 s | 29,124 |
| Sharper Weil bracket | 4.520 s | 4.212 s | 6,390 |
| Both Weil brackets in one batch | 4.959 s | 4.470 s | 35,517 |

The [sharper bracket](companions/discovery/analysis/WEIL-SOURCE.md#tight-independent-box-bounds) used positive diagonal weights. Its width was about $1.4372\times10^{-44}$ for the same nine-dimensional source. In the batch, each command rebuilt that source once and returned both individual results unchanged. The two exported rational children passed Python replay. A child by itself checks only the shifted rational matrix. The full graph also checks the source and upper witness.

Run the following from the repository root to compare individual and batch costs. Repeat with a fresh directory for each trial. The two batch reports should each give `source_rebuilds` equal to 1.

~~~sh
(
set -eu
out=$(mktemp -d)
analysis=companions/discovery/analysis
graph="$analysis/proof_graph.py"
for name in positivity moment weil weil-sharp; do
  goal="$analysis/examples/graph-$name.goal.json"
  time python3 -B "$graph" prove "$goal" "$out/$name.proof"
  time python3 -B "$graph" verify "$goal" "$out/$name.proof"
done
printf '[%s,%s]\n' "$(cat "$analysis/examples/graph-weil.goal.json")" \
  "$(cat "$analysis/examples/graph-weil-sharp.goal.json")" > "$out/plans.json"
time python3 -B "$graph" prove-batch "$out/plans.json" "$out/both.proof"
time python3 -B "$graph" verify-batch "$out/plans.json" "$out/both.proof"
wc -c "$out"/*.proof
)
~~~

### Search and arithmetic limits

The fresh `policy-panel.csv` covers three late-coupling coefficients under five policies. Both `refine` and `adaptive` verified all three inputs with two selected coefficients each. The other three policies left them open. The six overlapping [historical rows](qa/analysis/policies.csv) agree on status and selected counts, but the work counters changed. Use the fresh panel for current costs. These related examples measure regressions within one family.

Running `python3 -B verification/compare_pivot_policies.py` checked three pivot orders by independent rational elimination on 21,246 small matrices and 133 stress inputs. The simulated signed 128-bit arithmetic completed 45, 50 and 49 stress inputs for `first`, `width` and `fill`. The latter two lost one and two cases respectively that `first` handled. The [comparison](verification/PIVOT_POLICIES.md) explains why the default remains unchanged.

## Integration across the research programme

| Roadmap item | Working capability | Remaining mathematical or engineering boundary |
|---|---|---|
| EA01 | Rational-order power energies, literal prime-ramp energies through integer endpoint 125 and checked finite first-moment transport | Weighted character centering, general real-order integration, asymptotic and cofinal transfer |
| EA02 | Complete compact interval inertia for bounded rational polynomial matrices, algebraic transitions, zero-contact orders, fixed-metric block discovery, verified cover and restriction, joint residual and successive compression | Arbitrary moving frames, full crossing labels and continuous operator families beyond the declared classes |
| EA03 | Complex Gaussian-rational confluent jets, sharp delayed projection and robust primal–dual bounds | General complex node boxes and analytic-source conversion |
| EA04 | Full verified source enclosure and exact spectral transport at aperture 49/4, plus conditional directional bounds for supplied channels | General apertures, Lean refinement of the source evaluator and cofinal positivity |
| EA05 | Closed-form construction, degree obstructions and cyclotomic replay at periods 16 and 64 | The real-line Poisson and signed-mass implication is recorded separately as conditional. Arbitrary continuous signed measures remain open |
| EA06 | Rational Schur response germs and reciprocal-exponential ray sign or exact cancellation certificates | General meromorphic symbolic quotients and whole complex region zero counts |
| EA07 | Causal exponential Volterra trials, exact error and two independent upper bounds, observable lower witnesses | General infinite kernels and convergence outside the admitted model |
| EA08 | Caller-owned targets, bounded proof graph, typed edges, inherited assumptions, checked persistent reuse and Lean composition principles | Full executable refinement and distributed admission |

On one dense pencil a verified rational metric decomposition exposes three scalar sectors. A second pencil reuses one sector certificate twice. The mixed-sign comb uses an explicit endpoint polynomial for each period. Its verifier retains the 2,048-bit coefficient ceiling and rejects invalid gap or sign evidence. To inspect the nonlinear refinement example, run the following command.

~~~text
python3 -B companions/discovery/strategy_cli.py companions/discovery/strategy/examples/late-coupling.json --policy refine
~~~

## Research sources and attribution

The August 2026 Anthropic zeta paper supplies the rank–trace starting point. Its coefficient parameter already allows a common rescaling, which the comparison includes. The Zeta23 Lean source explicitly records the provenance. The relative weighting, independent scalar optimum and constructive opposing witnesses in this build have separate derivations. Related public work includes a stability refinement of the trace inequality. No historical priority is claimed. [Paper, Lemma 3.2](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf) · [Zeta23 RankTrace](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean) · [Related stability work](https://github.com/learademacher/ai-refines-ai-zeta-bound/blob/main/paper/riemann.tex)

Google DeepMind’s AlphaEvolve and AlphaProof Nexus research motivates bounded search with explicit evaluation, calibration and strong simpler baselines. The new refinement policy uses an exact counterexample to choose the next Jacobian coefficient. The comb verifier independently expands the proposed coefficients. These are deterministic implementations. The build does not invoke external AI models. [AlphaEvolve, May 2026](https://deepmind.google/blog/alphaevolve-impact/) · [AlphaProof Nexus, May 2026](https://arxiv.org/abs/2605.22763)

The November 23 DeepMind work on formalized algorithm search uses verified results shared across teams. Meta's AutoformBot and the Prove2Me work emphasize task dependencies and theorem statements. Those ideas inform the use of identical-goal proof sharing, independently checked children and theorem commitments. The earlier proof DAG architecture already supplied part of this functionality. The November work is a reference for verification practice and contributes no quantum algorithm to this package. [DeepMind, 23 November](https://deepmind.google/blog/finding-faster-quantum-algorithms-with-agents-and-formal-verification/) · [AutoformBot](https://ai.meta.com/research/publications/autoformbot-formalizing-mathematics-at-scale/) · [Prove2Me](https://arxiv.org/abs/2608.28433)

The OpenAI mathematics repository practice of publishing formalizations with information about attempts and compute motivates the separate evidence and timing files. Anthropic's Fermat formalization motivates explicit intermediate theorem types and axiom closure checks. Reports of other large formalizations were reviewed for workflow ideas. None grants automatic proof authority to the local checker or changes the project’s mathematical admission status. [OpenAI, 6 October](https://openai.com/index/sharing-ai-progress-in-mathematics/) · [Anthropic, 4 September](https://www.anthropic.com/research/formalizing-fermats-last-theorem)

## Earlier verification record

These counts describe the earlier integrated snapshot. The current build prints its actual regression counts. The expanded release checks also test the new profiles and both installed Rust binaries.

| Check | Result |
|---|---|
| Analytical CLI | 31 receipts replayed, including 29 established primary results and two conditional Weil directions. Each sample also rejected an unknown field |
| Python | 50 analytical tests passed in ordinary and optimized modes. 65 inherited and updated discovery/strategy tests passed |
| Lean | 11 new general theorems compiled with fatal warnings and passed stock leanchecker replay. The previous ten strategy statements received an archived evidence audit |
| Rust | 362 core, 93 optional-profile, six proof-verifier, four discovery-helper and four new scalar tests passed |
| Native agreement | 48 trace-rank and 48 scalar-compression cross-checks plus three typed refusal checks passed. Existing verifier replay established 25 portable proofs and rejected 19 controls |
| Node | 217 runtime, two artifact and ten spectral tests passed |
| Previous strategy suite | 51 earlier answers recomputed against the independent oracle with 51 altered witnesses rejected |

The original test-discovery invocation for the Python strategy suite lost package-relative imports. The packaged check uses fully qualified module names. A preliminary Lean receipt copy was taken before the final kernel replay completed. The completed receipts were copied again and all three new module audits passed. Native cross-runtime tests establish agreement on the tested instances. The formal modules cover mathematical principles and scalar inequalities, including zero capacities. The complete matrix-to-scalar reduction, source integrations and executable checker refinement remain outside those general Lean proofs. [Analytical proof audit](companions/discovery/analysis/formal/README.md) · [Optimization proof audit](companions/discovery/analysis/optimality-lean/README.md) · [Inherited suite](qa/base/README.md)

## Provenance and outstanding work

| Source | Git commit | Git tree |
|---|---|---|
| [Encabulator 2](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa) | 488b503371d1d573824d6c4b9493afd468dec7fa | 24cbf774bccb938875b2f7c09977b2480762d5e1 |
| [Zeta23](https://github.com/HMarcusWH/zeta-23-lean/tree/f6471f0e2027e2aaaca1315e0768826ee01e5840) | f6471f0e2027e2aaaca1315e0768826ee01e5840 | 89aef9e06243f00bd8c904f26c28a6906a3539d9 |

The build also uses the preceding local Strategy source archive with SHA-256 4908f6ea01784c6ae17971deaf8c7cfa150a12f0a84a9ec27fec78bd3d5474b9. The 202 upstream contract rows and package versions describe the original alpha.1 release. Analytical rules have their own explicit dispatch and documentation. The original proof runtime and verifier retain their registered theorem inventory. Existing earlier studies and dormant research branches provide context only.

The alpha.9 verifier keeps its `serde_json` pin at `1.0.157`. The [publication record](docs/RELEASE_STATUS.md#alpha9-release-evidence) links the staging, qualification, research integration and registry checks for the released commit. For a new version, follow the [archive preparation guide](docs/RUST_CRATE_PREPARATION.md) and [release checklist](docs/ALPHA10_RELEASE_CHECKLIST.md).
