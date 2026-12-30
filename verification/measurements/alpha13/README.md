# Reproducing the Alpha 13 measurements

[Measured outcomes](RESULTS.md) · [API and client comparison](SURFACE.md) · [Source and sample digests](samples.json) · [Defect ledger](AUDIT.md) · [Review regressions](REVIEW.md) · [Installed profile listing](samples/installed/listing-guide.md)

To check the committed data, run `python -IBS verification/measurements/alpha13/verify_results.py` from the repository root. It validates file identities, input equivalence, proof identities, outcomes and timing summaries. Run `python -IBS verification/measurements/alpha13/test_results.py` to exercise missing and corrupted observations. To rerun the mathematics, use the commands below.

Use the [calculus walkthrough](../../../docs/ALPHA13.md) to choose a mathematical objective. Use the [release checklist](../../../docs/ALPHA13_RELEASE_CHECKLIST.md) to verify a distribution. These experiments answer narrower questions about mathematical bounds, independent review, resource use and delivery.

| Experiment | Inputs and controls | What to compare |
| --- | --- | --- |
| [B07, B11 and C06](#external-software) | 17 fixed questions, incorrect proofs and changed subjects | Conclusion, open assumptions, exact endpoints, review and delivery |
| [Semantic suite](../../../qa/calculus/test-plan.csv) | 62 operations and 18 compositions, six checks each | Every expected decision, charge, mutation and independent replay |
| [Structured action](#structured-action) | Four dimensions, two independent reference calculations at small sizes | Signed coordinates, bit policy, error radii, setup, action and review |
| [Level 307](#level-307) | One arithmetic window, one canonical source and two objectives | Full versus positive energy, cutoff, finite action and missing positivity |
| [Installed panels](#installed-panels) | Same integrated inputs as [Alpha 12](../alpha12/README.md), separate inherited workloads | Expanded proof digests before throughput |
| [Delivery](#installed-panels) | Seven profiles, two transports, two protocols, four concurrency levels | Coverage, client waits, retries, rejection, loss and process memory |
| [Hosted checks](ci.json) | Reviewed names, conditional jobs and artifact identities | Exact event, source, tested tree, attempt and outcome |

Run from a clean checkout with output outside the working tree. Use Python 3.12, Rust 1.100.1, the [full MCP installation](../../../companions/mcp/README.md) with its matching native binaries, Lean 4.37.1 and the test dependencies. Set `ENCABULATOR_SOURCE` to the checkout and `ENCABULATOR_NATIVE`, `ENCABULATOR_SOLVER` and `ENCABULATOR_LEAN` to the corresponding absolute executable paths. Use the installed Python for the MCP panels. The measurement tools need psutil. The source experiment also uses python-flint. Keep the separate comparison environment described below.

~~~sh
set -eu
d=$(mktemp -d)
printf '%s\n' "$d"
git rev-parse HEAD > "$d/revision.txt"
rustc -Vv > "$d/rust.txt"
python -IB -m pip freeze > "$d/python.txt"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
m=verification/measurements/alpha13
t=companions/solver/tests
p=profiles/arbitrary-precision
export CARGO_TARGET_DIR="$d/target"
cargo build --manifest-path "$p/Cargo.toml" --locked --release --example secant_benchmark --example weil_kernel
bin="$CARGO_TARGET_DIR/release/examples"
~~~

## External software

Read the [original experiment](../2026-12-30-peers/README.md) for what the independent implementation achieved before the RE2 candidate was available. Its 836 lines of mathematical code combine SymPy, FLINT/Arb and Z3. The [software catalogue](../../../research/alpha13-comparisons/catalogue/software.csv) surveys 60 systems. Only implementations that ran the same question can be compared on that question. A catalogue entry, a similar API or the absence of a published certificate cannot establish a performance ranking.

1. Follow the [independent setup](../../../research/alpha13-comparisons/README.md#run-the-competing-implementation) and retain `Z3_LIBRARY`. Run the tests, build, moved replay, sweep and wire checks in their own environment.
2. In a separate environment with the same [comparison dependencies](../../../research/alpha13-comparisons/requirements.txt), install the candidate wheel with `--no-deps`. Set `peer_python` to that interpreter. The comparison uses the pinned Python MCP SDK for both participants. The main release tests use the project's own dependency pins.
3. Run the alternating measurement below. Keep the four online resource refusals separate from a positive inline proof, and a missing premise separate from a refutation. Inspect `questions.json` and `report.json` as well as the build, replay and wire records in each subdirectory.

~~~sh
python -IB research/alpha13-comparisons/paired.py --python "$peer_python" --samples 5 --out "$d/pair"
python -IBS "$t/test_lag_tail.py"
python -IB "$t/calculus_projection.py" "$ENCABULATOR_SOLVER" --out "$d/projected.json"
python -IB "$t/calculus_shared_window.py" "$ENCABULATOR_SOLVER"
~~~

**B07** tests the intersection of two conditions on the same pair of parameters. A feasible support constraint in one space and an energy proof at a different point do not give a feasible joint solution.

**B11** retains the general bound `1/72`. The sharper route chooses signs that simultaneously attain the termwise maxima, sums indices 8 through 63 exactly and also bounds the feedback after the prefix. For input base `B`, summation base `W` and horizon `H`, let `R = (B/W)^H / (1−B/W)`. The lower endpoint adds `R` to the exact prefix. The upper endpoint adds the remaining feedback at most `C (2|a|j+|b|) R / B^j`, with `j = H−floor(H/k)` and the checked inverse gain `C`. This uses the monotone majorant under the rule's explicit hypotheses. The independent reviewer expands the ancestry of each prefix term. The default upper is about **0.00781419402954**, a **43.74%** reduction in the sufficient upper bound. This percentage concerns accuracy. It says nothing about runtime.

**C06** integrates the missing interval as well as the projected cells. At level 28 the projected quotient upper is **0.271897180877**, including **0.010989153208** from the extra term. Full and positive-part energies differ. Replacing the former by the latter and rebuilding dependent values must still fail. The synthetic spectral pair admits a finite check. A request to promote it to a canonical source must retain its open obligation. The compact layout shares reviewed energy and projection evidence across children and checks both parents at the join.

## Structured action

~~~sh
python -IB "$m/structured.py" "$bin/secant_benchmark" --samples 5 --out "$d/secant"
~~~

The [frozen row references](../../../qa/calculus/secant.json) cover 257, 1,025, 4,097 and 34,423 coordinates. The driver checks every row against power sums and a packed product and checks the dense sum through 1,025. Keep the initial run separate from the warm repeats. The reporting campaign uses 20 measured repeats. Inspect work, maximum width, digest, scratch and review before comparing times. A 34,423-square dense allocation is unnecessary. The synthetic secant exercise and the canonical source below have different coefficients.

## Level 307

Generate the centered action and arithmetic evidence separately. The [source driver](../../../companions/discovery/weil_action.py) uses the Rust mode accumulator and a bounded continuous tail. The [independent reviewer](../../check_weil_action.py) reconstructs the event weights, archimedean contribution and normalization and multiplies the structured operator using FLINT.

~~~sh
python -IB verification/weil_contract.py --out "$d/q.json" --modes 17211 --log-integer 94249
python -IB "$m/monitor.py" --out "$d/source-usage.json" --pin "$bin/weil_kernel" \
  --pin "$d/q.json" --track "$d/action.json" -- python -IB companions/discovery/weil_action.py \
  "$d/q.json" --kernel "$bin/weil_kernel" --out "$d/action.json" > "$d/source.json"
python -IB "$m/monitor.py" --out "$d/window-usage.json" --pin "$ENCABULATOR_SOLVER" \
  --track "$d/window.json" -- python -IB "$t/calculus_window_307.py" \
  --produce "$ENCABULATOR_SOLVER" --window "$d/window.json" > "$d/window-build.json"
for goal in finite_action complete_spectral_positivity
do
  python -IB "$m/monitor.py" --out "$d/$goal-usage.json" --pin "$d/action.json" --pin "$d/window.json" \
    -- python -IB "$t/calculus_window_307.py" --review "$goal" --action "$d/action.json" \
    --window "$d/window.json" > "$d/$goal.json"
done
python -IB "$t/weil_controls.py" "$bin/weil_kernel" --extended
~~~

Both reviews must validate their inputs. Only the finite objective is met. **Strict positivity on both complete physical slices remains open.** A verified action on one vector cannot certify the minimum over either full slice. The direct-source proof covers 9,195 prime-power events including the endpoint at 94,249, 68,846 parameters and 34,423 outputs. The arithmetic check covers 1,787,533 cells. Passing `--loose` to both window construction and review retains the earlier weaker S5 control.

### Ordered offline blocks

For a single monitored run, including both objectives and a fresh block export, use the [campaign](window.py). Its `--smoke` option covers 515 coordinates in three blocks, skipping the large objectives.

~~~sh
python -IB "$t/weil_blocks.py" "$bin/weil_kernel"
python -IB "$m/window.py" --solver "$ENCABULATOR_SOLVER" --kernel "$bin/weil_kernel" --out "$d/combined"
~~~

To move the evidence without the constructor, copy `question.json` and the entire `blocks` subdirectory from the campaign. The only required source files in the new environment are [the block reviewer](../../check_weil_blocks.py), [the arithmetic reviewer](../../check_weil_action.py) and [the contract](../../weil_contract.py), together with python-flint 0.9.0.

~~~sh
python -IB verification/check_weil_blocks.py "$d/combined/question.json" "$d/combined/blocks" --max-work 250000000
~~~

The `encabulator/weil-blocks-v1` format assigns coordinate `i` to half-open block `[256j, min(256j+256, n))` for `j = floor(i/256)`. The 34,423-coordinate action uses 135 files of rows. A separate header holds the source. The manifest contains hashes in order and no paths. The reviewer regenerates events, source coefficients and the polynomial products, checks a block at a time and reconstructs the exact expanded proof hash using temporary column files. It retains the operator and products in memory. Blocking bounds the output buffer.

The initial charge is the original source work, one unit per 64 header bytes rounded up and 1,024 units for the manifest. Each block charges its share of the original action, one unit per 64 encoded row bytes rounded up and 64 units for its envelope. The header, blocks and manifest together have an 80,000,000-byte cap. A state records the next index, cumulative work, total radius and largest radius on the `2^−244` grid. The checker recomputes these quantities at every boundary. Losing or substituting a part, changing either seam, reordering rows, changing an error or lowering the limit by one unit invalidates the package.

## Installed panels

~~~sh
python -IB "$m/installed.py" --rounds 5 --out "$d/installed"
python -IB "$m/interfaces.py" --out "$d/interfaces" --jobs 2
python -IB companions/mcp/tests/benchmark_queue.py --sets 3 --out "$d/load.json"
python -IB "$t/zeta_campaign.py" "$ENCABULATOR_SOLVER" --full
python -B verification/run_benchmarks.py --p24-trials 5
python -B verification/run_native_api_benchmarks.py --trials 5 --json "$d/native.json"
~~~

[installed.py](installed.py) checks all four inherited expanded hashes. Three groupings at five repetitions give 60 samples on the same inputs as the archived 36. It also records standalone worker and stage costs, finite shtukas, batching, retrieval, recurrence, the 72-question holdout and listing sizes. Repeat the three [Rust component commands](../alpha12/README.md) five times. Preserve the signed window and prefix coverage, all [semantic controls](../../../docs/ALPHA13_RELEASE_CHECKLIST.md) and the [interface plan](../../../qa/calculus/interface-plan.csv) separately. A benchmark sample never stands in for a missing test.

For pressure tests, compare identical task sets at 1, 2, 4 and 8 clients. The default policy can return `BUSY`. The optional queue admits two additional waiters. Measure user-visible elapsed time including retries and check every expanded result and corrupted proof. Quoting p95 requires at least 20 measurements. The [monitor](monitor.py) samples the process tree about every 50 ms and tracked disk usage about every two seconds. RSS can include shared pages and short peaks can escape sampling. The [separate allocation probe](allocations.py) links a counting observer into a standalone Rust consumer. It counts successful allocations, reallocations at their new size, maximum single request, cumulative requested bytes, peak additional live bytes and retained output bytes during each action. Initial vectors, the later independent checks and allocator overhead are excluded. The timed benchmark and distributed crates do not link the observer. The probe checks every result against the power sums before writing counts.

Use at least five measured repetitions for a median. Keep cold setup, warm arithmetic, isolated checking and transport separate. A change above 15% in an inherited median calls for a repeat on the same host with the same build, inputs and proof policy. Raw measurements on shared machines describe those runs only. Retain the first failed attempt with its diagnosis and rerun the affected panel in a new directory.

## Checking the stored observations

Run `python -IBS verification/measurements/alpha13/verify_results.py` from the repository root, followed by `python -IBS verification/measurements/alpha13/test_results.py`. The [index](samples.json) identifies the source groups, original GitHub artifacts and hashes. The repository uses LF. When a file was originally saved with CRLF the verifier reconstructs those bytes and checks the original hash as well. The verifier compares outcomes, inputs, proof identities and timing summaries. Independent proof construction and checking use the commands above.

Use `python -IBS "$m/allocations.py" --out "$d/heap.json"` under the same Rust toolchain as the synthetic panel. On a self-contained Windows GNU installation, add `--rust-flag=-Clink-self-contained=yes`. This command uses Cargo's dependency paths from a locked build and leaves the observer outside the distribution.

## Supplementary Linux runs

The [latest Linux repeat](RESULTS.md#linux-repeat-on-the-assembled-checkout) records both installations, two panels and a [71-file comparison](samples/linux-repeat/join.json). The offline checker rebuilds both panels from the raw rounds, checks the six file inventories and compares 16 original digests against the files retained here. Comparing all historical and current bytes requires both runs’ workflow archives. Their IDs and SHA-256 values appear under `hosted` and `linux-repeat` in the [sample index](samples.json).

Trigger [Measured mathematical benchmarks](../../../.github/workflows/measured-benchmarks.yml) manually with `release_panels` enabled. `compare_peers` selects independent external tests on the same revision. The supplementary panels use [hosted.sh](hosted.sh). Each runs in a separate clean checkout with an identity file, a log, data files and a completion marker. Keep failed partial artifacts distinct from completed panels.

| Panel | Source | Fresh checks |
| --- | --- | --- |
| `native` | Candidate and [Alpha 12](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/312cd70ce7b1c7e50c802fd6eb198ad41b45606b) | Shtuka, affine support, retained research proofs, analytical and paired replay, native APIs, lattices, linear, complex and rank grids |
| `fresh` | Candidate | Audit of six stored recurrence studies, then fresh screening, Hankel and Berlekamp–Massey runs in four method rotations |
| `recurrence` | [Original engine](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/dc1c65393cf2e6f25d27aaace2162cd1d4782001) with current drivers | Sparse and corruption controls, dense, short prefixes, universal fits, polynomial and learning panels |
| `structure` | [Original alpha.2](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/f8169b150b069919f16097961994059162c61d1e) | The three historical manifests, source digest check and the full structural study including implicit and wide streams |

The structural study reconstructs its original local dependencies in a temporary directory. Its `core`, `implicit` and `wide` lockfiles expect alpha.2. They are outside the 16 current manifests and the twelve distribution packages. Keep their results separate from candidate measurements.
