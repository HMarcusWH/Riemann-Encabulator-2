# Rust benchmarks on merged RE2

[Measured source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a598844914bbc272e6ca3da66e9015ff86b64d77) · [Results and machine](results.json) · [Protocols and earlier measurements](../../../../docs/PERFORMANCE.md)

The 27 December 2026 run used a shared Linux x86-64 host with an AMD EPYC 9V74, CPython 3.12.16 and one logical CPU per timed process. Other jobs ran on this machine. Treat these numbers as observations of these inputs. Build times, checkout setup and archived timings are outside the comparisons.

## Version comparisons

Each entry gives the median percentage change in elapsed time across equally weighted workloads. Negative means faster on the merged commit. The [core samples](paired-core.json) cover ten fixed workloads, five capacity probes and four Gram cases. The [profile samples](paired-profiles.json) cover 29 common operations from six profiles.

| Baseline | Core, 19 workloads | Profiles, 29 workloads |
| --- | ---: | ---: |
| Alpha.1 (`488b503`) | -0.87% | -57.43% |
| Alpha.3 (`c30854a`) | -0.15% | -0.01% |
| Alpha.8 (`d15cdbb`) | +0.12% | -0.73% |
| Pre-audit (`71b0f1b`) | -0.15% | +0.27% |

The core library sources match alpha.3, alpha.8 and the pre-audit commit. The sole profile source change since the pre-audit commit was a Rustdoc line. The final row therefore shows how much the timings can move without a change to the arithmetic. Each panel uses Rust 1.85.1 in release mode. Lockfiles follow the individual checkouts. Alpha.1 also includes five layout controls within the candidate process. Their results are separate from the 29-operation comparison.

The alpha.1 comparison captures changes across several releases. The wide Hilbert-32 determinant took 130.38 ms at the baseline and 8.27 ms on the merged build. All 16 pairs favored the merged build, with a median paired change of −93.66%. The Sylvester checker and producer also favored it in every pair. Small suite medians can hide large variation. Even the pre-audit control ranged from −9.11% to +31.10% on individual profile workloads.

A is the baseline and B is the merged checkout. Each executable completed one discarded warm-up. The 16 measured pairs alternated which executable ran first. The arrays under `A_ns` and `B_ns` retain the ordered batch durations. Take the median batch duration on each side per pair, then the median B/A ratio across pairs. Subtract one and multiply by 100. The comparison driver rounds each workload's change to two decimal places before taking the suite median. Divide a batch time by `calls_per_batch` for a per-call time. The five layout controls use `additional_calls_per_batch`.

Recalculate the four pairs of suite medians from this directory with Python 3.12.

```python
from pathlib import Path
from statistics import median
import json

for suite, size in (("core", 19), ("profiles", 29)):
    panel = json.loads(Path(f"paired-{suite}.json").read_bytes())
    for baseline, report in panel["reports"].items():
        a, b = report["A_ns"], report["B_ns"]
        assert a.keys() == b.keys() == panel["calls_per_batch"].keys() and len(a) == size
        changes = []
        for name in a:
            assert len(a[name]) == len(b[name]) == 16
            ratios = [median(y) / median(x) for x, y in zip(a[name], b[name], strict=True)]
            changes.append(round(100 * (median(ratios) - 1), 2))
        assert median(changes) == report["median_paired_change_pct"]
        print(suite, baseline, median(changes))
```

## Current workloads

- [Fixed and P24 samples](fixed.json) include three checked batches of 1,000 calls per ordinary case. Each compiler run accepted 27,000 calls and produced the 3,000 expected division-by-zero refusals. The `current` run used Rust 1.100.1. The separate `p24` run used 1.85.1 throughout. P24 independently checked all five timed operations, including the native Hilbert-32 capacity stop and successful 2,048-bit computation. Its wide determinant median was 11.68 ms over five trials. These separate runs do not establish a compiler speed comparison.
- [Exact solves](d1.json) used four warm-up rounds followed by twelve measured rounds with rotating lane order. Dixon had the lowest median checked solve time on five of six workloads. On the two-right-hand-side metric pencil, packed Bareiss took 9.42 µs and Dixon 12.46 µs. The [H13 residuals](d1-scalar.json) passed all 1,152 measured repetitions. Checked i128 had the lower median time on each of the three shifts. These are isolated verification probes. The source digests differ from the historical D1 receipts.
- [Pivot policy comparison](pivot.json) timed the Python implementations. The Rust probe reproduced all 21,246 first-pivot control witnesses. On the separate 133 stress cases, choosing by width recovered six i128 capacity failures and lost one case that the original order finished. The first-pivot policy remains unchanged.
- The release rank test certified rank 1,998 for the seeded 2,000 × 2,000 sparse matrix in 19.21 s and took 24.15 s through independent checking. This is one observation against the 60 s test limit. The production oracle matched 1,625 rational fixtures and the Hilbert-32 case. The out-of-tree math consumer passed both build modes, including 50 minimal laws, 50 altered-law rejections and a corrupted snapshot. The [analytic cross-check](../../../../companions/analytic-core/README.md#reference-checks) reproduced all 216 primary responses in batch and individual mode.

In [results.json](results.json), `current` and `p24` give the ordinary median batch duration divided by 1,000 in ns per call. `p24_median_ns` gives the median per capacity probe. D1 stores the sixth smallest of twelve checked solve times after rounding each per-iteration value up to whole ns. Scalar D1 stores the ordinary median of twelve per-iteration times in ns. The D1 raw files retain the solve and residual batches with iteration counts, plus the independent recheck batches for solves.

### Fixed integer-lattice examples

The [fixed profile report](fixed-modular.json) contains the checked outputs and per-batch durations for the existing 24 regression fixtures. Each compiler ran the smoke test once, then five release repetitions of three batches per case on CPU 6. Every repetition returned the expected 63,000 accepted decisions and 9,000 premise refusals. The two toolchains produced the same decisions. For each case, take the median duration of its three batches in each run, take the median of those five values and divide by 1,000 for nanoseconds per call. No new inputs or search methods were introduced.

To reproduce the results from the measured checkout, use the [profile commands](../../../../docs/PERFORMANCE.md#factor-free-modular-algebra) with Rust 1.85.1 and 1.100.1 in turn. Use a release build for both modes and fresh processes for all five repetitions. The compiler runs were sequential and do not give a paired speed comparison.

## Repeat from a full clone

Start at the repository root with Git history, Python 3.12, Rust 1.85.1 and 1.100.1, and the locked profile dependencies cached. Use the same CPU for both sides of each pairing. The commands below run the comparisons sequentially. The original host used CPU 1 for every core comparison and for the pre-audit profile comparison. CPU 0 handled all three release profile comparisons and D1. On Linux, prefix a command with `taskset -c CPU_NUMBER` to select an available logical CPU.

```bash
set -eu
out=$(mktemp -d)
echo "Results in $out"
git worktree add --detach "$out/new" a598844914bbc272e6ca3da66e9015ff86b64d77
cd "$out/new"
export CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true
for row in alpha1:488b503 alpha3:c30854a alpha8:d15cdbb audit:71b0f1b; do
  key=${row%:*}
  git worktree add --detach "$out/$key" "${row#*:}"
  python -B verification/compare_core.py "$out/$key" . --pairs 16 --out "$out/$key-core.json"
  flags=(--common-only)
  if [ "$key" = alpha1 ]; then flags=(); fi
  python -B verification/compare_optional_profiles.py "$out/$key" . --pairs 16 \
    "${flags[@]}" --out "$out/$key-profiles.json"
  git worktree remove "$out/$key"
done
```

The measured revision has a compiler-selection defect. By default the combined command builds the core with 1.100.1 and P24 with 1.85.1, then rejects their different identities. On that exact revision set the compiler explicitly for the combined run. The [driver correction](../README.md#can-the-combined-rust-report-run-on-the-repository-toolchain) keeps the identity check and follows the active toolchain. A separate clean checkout of that correction passed all 30 batches and five P24 probes with each compiler.

```bash
python -B verification/benchmark_reference.py
python -B verification/test_benchmark_report.py
python -B verification/run_benchmarks.py
cp target/benchmarks/math.json "$out/current-math.json"
RUSTUP_TOOLCHAIN=1.85.1 python -B verification/run_benchmarks.py --p24-trials 5
cp target/benchmarks/math.json "$out/p24-math.json"
python -B verification/replay_mathematical_companions.py
(
  cd companions/analytic-core
  cargo +1.100.1 build --release --locked --offline --target-dir target
  python -B cross_check.py target/release/analytic-core ../discovery/analysis --compare-individual
)
cargo +1.100.1 test --release --all-features --offline --locked \
  --manifest-path profiles/arbitrary-precision/Cargo.toml --test linear \
  -- --ignored --nocapture certified_rank_at_two_thousand
export ENCABULATOR_PROBE_TARGET="$out/production"
python -B verification/p20a/verify_production.py --release
rustc +1.85.1 --edition=2021 -O verification/p20a/production_probe.rs \
  --extern "riemann_encabulator=$out/production/release/libriemann_encabulator.rlib" \
  -L "dependency=$out/production/release/deps" -o "$out/probe"
python -B verification/compare_pivot_policies.py --rust-probe "$out/probe" > "$out/pivot.json"
```

Follow the [D1 solve](../../../../docs/adr/d1-timing.md) and [D1 scalar](../../../../docs/adr/d1-scalar-timing.md) dry checks on the measured checkout. Use the reviewed dry-run protocol and implementation digests for each respective measured command. The D1 scalar driver requires the CPU model specified in its protocol. New samples include the protocol and source hashes, fixture identifiers and dry controls. Keep the original receipts when repeating a run.
