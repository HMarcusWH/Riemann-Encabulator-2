# Research and MCP measurements, 27 December 2026

[Benchmark report](../README.md) · [Study protocols](../../../../research/PROTOCOLS.md) · [Solver guide](../../../../docs/RECURRENCE_SOLVERS.md)

The [merged checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a598844914bbc272e6ca3da66e9015ff86b64d77) supplied the drivers and workers except where a historical pin is explicit. The original inputs and prior scores were public. These reruns check reproducibility on those inputs. Earlier AI submissions were rescored without generating new answers. The archived reports keep their original observations.

## Recurrence solvers

[Fresh measurements](recurrence.json) · [Inputs, scoring rules and archived runs](../../../../research/recurrence-benchmarks/README.md)

| Task | Checked result | Rerun timing |
| --- | --- | --- |
| 200 dense and binomial systems | Bounded search verified 140. Adding the full pass recovered 60. Direct Hankel and rational Berlekamp–Massey (BM) each verified 200. | Median of eight batches including proof. Hankel 1.421 s, BM 1.430 s, search with fallback 3.628 s. |
| 100 changing ratios and seven archived examples | Both ratio routes proved all 107 laws and forecast all 48 withheld terms on each. Both constant-coefficient controls failed every first prediction. | Median paired fit and decision time for the 100 shifts. Direct ratio 1.168 ms, native ratio 6.918 ms. |
| 500 short prefixes | The supplied positions enabled 250 proofs with either solver. Extending from the model on misses recovered all 500. | Median on the compatible 250. Refitting known powers 56.03 µs, ordinary solve 55.84 µs. |
| Every starting state | Both full-input methods verified all 200 models twice. | Sum of per-case medians in ms. Direct 10.86 and 11.53, probe and fit 24.02 and 24.79. |
| Learning across batches | Retrained default, wide Hankel and BM verified all 1,000 primary systems and both 200-system follow-ups. Retrained screening alone verified 909 on the primary panel. | Primary search, proof and update totals. Default 13.550 s, wide Hankel 6.319 s, BM 10.642 s. |

The sparse and corruption controls passed. All 15,850 learning attempts matched after removing clocks. The checker matched 11,650 control decisions and 1,400 proofs. It rejected 2,800 altered proofs and 351 valid but nonminimal annihilators. Dense, ratio, short-prefix and first all-state outputs also matched after removing clocks. Dense batches showed large variation. The two fastest medians there are too close to rank reliably.

## MCP and transfer

[Worker samples, stages, catalogue sizes, paired runs and strategy controls](mcp.json) · [Planner protocol](../../../../companions/mcp/PLANNER.md)

- The median of 40 isolated calls after warming eight tools was **518.54 ms**. It includes worker startup and serialization. Server startup and transport are outside that measurement. Three separate client tests passed over standard I/O and local HTTP, along with 18 planner tests. The separate startup probe measured **1,087.32 ms** for the configured catalogue. The full typed listing contained 151 tools in 232,498 compact JSON bytes. Replacing all output schemas with open objects gave 212,833 bytes.
- The 128-item PSD budget batch cost 2.860 ms per item through the Python worker and 3.125 ms through the native bridge. The single Python worker call cost 396.003 ms. Both linear-program sizes established their proofs.
- On the archived final panel both arms verified all 50 answers, including 20 recoveries apiece. The support screen ruled out 22 refits and two transfers succeeded. With independent case replay, the planner took 2.20 s and direct fitting took 1.84 s. Across five alternating pairs with and without the support screen, batch medians were 2.253 s screened and 2.538 s unscreened. The ten direct controls had a 1.932 s median. A repeat gave 2.110 s screened, 2.347 s unscreened and 1.785 s direct. The difference between supplying a method and omitting it includes source checks.
- The [planner-only comparison](compare_planner.py) loaded the earlier planner from `bafe91a` with the current dependencies. Its source is identical to the module in `71b0f1b`. One warm-up pair and six measured pairs alternated order on the same panel. All reports agreed. Median time for both routes together, before separate case replay, was 2.793 s earlier and 2.049 s current. The median of paired earlier/current ratios was 1.27. The [checkout comparison](../README.md) instead loads each revision’s dependencies in a fresh process.
- Across 240 seeded models, both arms solved every unrestricted trial. Both solved the same 75 under restricted budgets and left 165 open. A separate offline strategy comparison tested seven methods on six inputs in each of three scopes. Independent controls found no false promotions among 53 checked outcomes. The automatic route checked all 18 inputs, with sample-only answers retaining their limited scope.

## Study reruns

**[Generated laws](theorems.json).** The registry replay verified 384 judgments. Five automatic methods ran three times on 71 tasks, giving 1,065 endpoint measurements. The native recursive arm proved 50 and the hybrid proved 51. The median of the per-task endpoint medians was 0.789 ms and 0.535 ms respectively. These include unsuccessful attempts. Four cross-domain transfers checked. The fixed assisted and unassisted submissions each proved six of eight. The 24 generated trajectory proofs checked in Lean. The scale experiment repeated its local, finite and prefix searches and its explicit and implicit comparisons twice. Each scale array sums per-case nanoseconds separately for the two passes.

**[Method accumulation](accumulation.json).** All 26 deterministic outputs and interventions matched. On the same final 50 models the original C policy verified 29 before learning, 35 after one generation and 34 after ten. At generation ten it took 524 ms. Full Hankel took 284 ms and BM 303 ms, each verifying all 50. Times sum proposal, scoring and maintenance phases once per arm. The screened policy in the newer learning experiment uses a different budget. The separate Lean replay passed all 11 files and 13 axiom audits. All six follow-up kits passed with extended checks enabled.

**[Original structure discovery](structure-alpha2.json).** The native dependency hashes require [alpha.2](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.2). All four proof archives and the non-time fields of 6,048 measurement rows matched. In the original 72 matrices all ranks matched, while 17 controls retained their operator-order discrepancy. Strict reductions succeeded in 46 of 61 eligible cases. Paired timings use only cases with correct rank and both correct answers. Each ratio divides portfolio time by challenger time. The `best` challenger takes the faster available plain or partition route for that pass.

On the 40 implicit tensor cases all nine routes agreed. Comparing each side’s fastest option per case, no case favored assistance in both passes. The median paired assisted/conventional ratios were 1.446 and 1.455. Independent checks rejected all 280 altered witnesses or outputs. The second benchmark process exceeded the original 180 s timeout. We kept the first pass, retried only the second with the same library, inputs, run number and 512 MiB memory limit on CPU 5, and checked both sets of predictions and the case table against the archive. The retry took 160.7 s under an extended 360 s timeout and overlapped part of the client tests.

The explicit study checked 18 signed-cycle streams in two passes through 2²⁸ vertices. The largest planted case had rank four. The geometric means of assisted/ordinary time were 1.075 and 1.291 on the five eligible low-rank cases through 2²⁴. At none of the five eligible sizes was the assisted route faster in both passes. The first build process was killed before recording observations. A clean rebuild supplied both passes.

Two fresh [CLUE](https://github.com/clue-developers/CLUE/tree/0576e9b8477bc511e3fea29a3c296c5d30b688aa) passes reproduced all six symbolic ranks, reduced fields and initial states. All twelve mutations failed. The spectral study reproduced the 24,034-byte certificate twice. All 616 finite boundary controls passed.

## Repeat the measurements

To check the recorded medians, input digests and study verdicts without timing a solver, run `python -IB verification/measurements/2026-12-27/research/check.py` from a checkout containing this report.

Use a full Git checkout with tags, the [MCP runtime](../../../../companions/mcp/README.md) and its matching native binaries. These measurements used CPython 3.12.16 on shared x86-64 Linux, separate logical CPUs 4 and 5, Rust 1.85.1 for the research builds, Rust 1.100.1 for the MCP binaries, SymPy 1.14.0, python-flint 0.9.0 and Lean 4.37.1. The original theorem and accumulation reports used Lean 4.35.0. The MCP and CLUE JSON files list their distinct Python dependencies. Cache the locked Cargo dependencies before using offline mode. Choose available CPUs for `taskset`. Load varied substantially, so compare paired measurements within a run.

Run from the checkout containing **this report**. Set `LEAN` to the Lean executable and configure the MCP Python environment for the measured revision.

```bash
set -euo pipefail
records="$PWD/verification/measurements/2026-12-27/research"
out=$(mktemp -d)
export CHECKOUT="$out/measured" RUSTUP_TOOLCHAIN=1.85.1
export CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
git worktree add --detach "$CHECKOUT" a598844914bbc272e6ca3da66e9015ff86b64d77
git worktree add --detach "$out/dense-pin" dc1c65393cf2e6f25d27aaace2162cd1d4782001
cd "$CHECKOUT"
export ENCABULATOR_SOURCE="$PWD"
for name in benchmark stage_benchmark recurrence_benchmark audit_recurrence; do
  taskset -c 5 python -IB "companions/mcp/tests/$name.py" > "$out/$name.json"
done
for mode in guide typed unconstrained; do
  taskset -c 5 python -IB companions/mcp/tests/listing_benchmark.py "$mode" > "$out/$mode.txt"
done
for run in 1 2; do
  taskset -c 5 python -IB "$records/compare_screen.py" > "$out/screen-$run.json"
done
for suite in test_recurrence_planner test_clients; do
  taskset -c 5 python -IB -m unittest discover -s companions/mcp/tests -p "$suite.py"
done
taskset -c 5 python -IB "$records/compare_planner.py"
taskset -c 5 python -IB research/recurrence-benchmarks/route_selection.py --count 6
taskset -c 5 python -IB research/kits/replay.py --full
```

The [dense driver](../../../../research/recurrence-benchmarks/dense/measure.py) requires its original revision. Check the accumulation tree identity before sharing the merged worker. Use disposable copies because some drivers write to their own directories.

```bash
test "$(git rev-parse HEAD:research/accumulation)" = \
  "$(git -C "$out/dense-pin" rev-parse HEAD:research/accumulation)"
cargo build --locked --release --manifest-path research/accumulation/engine/Cargo.toml --target-dir "$out/build"
export ACC_BIN="$out/build/release/accumulate"
cp -R research/recurrence-benchmarks "$out/experiments"
(
  cd "$out/experiments"
  taskset -pc 5 "$BASHPID"
  (cd learning && python -IB run.py "$CHECKOUT" fresh && python -IB audit.py "$CHECKOUT" fresh &&
    python -IB compare.py results fresh && python -IB coverage.py fresh)
  (cd dense && python -IB measure.py "$out/dense-pin" fresh && python -IB summarize.py fresh)
  (cd poly && python -IB run.py "$CHECKOUT" fresh && python -IB audit.py "$CHECKOUT" fresh)
  (cd short && bash run.sh "$CHECKOUT" && python -IB audit.py)
  (cd universal && mv results old && mv repeat old-rep &&
    bash run.sh "$CHECKOUT" results && bash run.sh "$CHECKOUT" repeat && python -IB audit.py)
  bash controls/run.sh "$CHECKOUT"
)
python -IB research/recurrence-benchmarks/audit.py
python -IB qa/integration/test_screened.py
unset ACC_BIN
```

The [capture helper](capture_study.py) keeps temporary results before the upstream scripts clean up. Use new output paths. The theorem tables use `generated/endpoint.csv` and the accumulation tables use `primary/timing.json.gz` and `primary/scores.json`.

```bash
cp -R research/theorems research/accumulation "$out/"
(cd "$out/theorems" &&
  taskset -c 4 python -IB "$records/capture_study.py" "$out/generated" replay.py --offline &&
  taskset -c 4 python -IB scale/acquire.py "$out/scale")
(cd "$out/accumulation" &&
  taskset -c 5 python -IB "$records/capture_study.py" "$out/primary" reproduce.py --offline &&
  taskset -c 5 python -IB lean/replay.py)
```

For the structure study set `CLUE` to a clean local checkout at the pinned revision with its [worker dependencies](../../../../research/autonomous/ode/README.md). If necessary, pass additional Python package directories after `"$CLUE"` in the experiment command.

```bash
mkdir "$out/earlier"
git archive v2.0.0-alpha.2 Cargo.toml Cargo.lock LICENSE NOTICE \
  companions/discovery profiles/arbitrary-precision src research/autonomous | tar -x -C "$out/earlier"
(
  cd "$out/earlier/research/autonomous"
  taskset -pc 4 "$BASHPID"
  python -IB replay.py --quick
  python -IB banks.py --full "$out/banks"
  python -IB spectral/run.py "$out/spectral"
  cp analysis.py "$out/banks/"
  mkdir "$out/banks/spectral"
  ln -s "$out/spectral" "$out/banks/spectral/evidence"
  python -IB "$out/banks/analysis.py"
  python -IB ode/experiment.py "$out/clue" "$CLUE"
  python -IB ode/check.py "$out/clue" --save
  python -IB "$records/capture_study.py" "$out/implicit" implicit/run.py
  python -IB wide/run.py run "$out/wide"
)
```

Retain the output directory separately. Use `git worktree remove` on each detached checkout after saving any additional results.
