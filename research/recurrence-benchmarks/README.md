# Reproduce the recurrence comparisons

[Alpha.9 results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce the current and original studies](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#which-version-ran)

Start with [Which recurrence solver should I use?](../../docs/RECURRENCE_SOLVERS.md) for worked problems or [matched timings](../../docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs) for the comparison tables. This directory contains the benchmark drivers, measured inputs or generators, per-case results and mathematical checks. The original measurements used [dc1c653](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/dc1c65393cf2e6f25d27aaace2162cd1d4782001). Keep the drivers from this directory when reproducing that earlier engine.

The [27 December rerun](../../verification/measurements/2026-12-27/research/README.md) measured the same tasks after the audit. Most drivers accept a current engine checkout. The dense driver requires the original commit. Its accumulation source tree matched the merged tree byte for byte. Preserve that revision check and use a separate checkout for it.

| Experiment | Inputs and question | Evidence |
|---|---|---|
| [Dense laws](dense/README.md) | 120 dense and 80 binomial laws. Why did the bounded search miss 60? | [Trial summaries](dense/results/summary.json) and [program compatibility](dense/results/diagnostics.json) |
| [Polynomial coefficients](poly/README.md) | 100 shifts from four related families plus seven archived examples. Can a fit predict the next 48 terms? | [All forecasts by method](poly/results/cases.csv), [summary](poly/results/summary.json) and an identity proof for the model boundary |
| [Every initial state](universal/README.md) | 100 system pairs with identical scalar observations. Can we infer a minimum law valid across all starting states? | [First run](universal/results/summary.json) and [repeat](universal/repeat/summary.json) with exact rank checks |
| [Short prefixes](short/README.md) | 500 graph models. Can transferred coefficient positions replace missing observations? | [250 pairs of distinct continuations](short/ambiguous.json) and [results including incompatible cases](short/summary.json) |
| [Sparse laws and corruption](controls/README.md) | Can a longer law use fewer terms? Can a corrupted observation still fit exactly? | [Structural check](controls/sparse.json) and [model rejection](controls/corruption.json) |
| [Learning across batches](learning/README.md) | 1,000 primary inputs and two follow-ups of 200 each. Which gains require the full solver? | [Measured outcomes](learning/results/summary.json), [known-law coverage](learning/coverage.json) and [replication](learning/replication.json) |

## Follow-up experiments

The following comparisons are separate from the six archived studies above.

- [Screening and full exact recovery](FRESH_ROUTES.md) repeats the 1,000 primary cases and adds two new 200-model panels. Screening alone verified 1,171 of 1,400 laws. Direct Hankel and rational Berlekamp–Massey each verified all 1,400 and took less time than screening with fallback on each panel.
- [Selection by scope](../../companions/discovery/LAWS-AND-OBSERVATIONS.md#matched-route-benchmark) compares automatic routing against individual methods on all states, a single orbit or a finite prefix. The [20-case controls](../../verification/measurements/2026-12-27-followup/route_selection20.json) count prefix fits and correct continuations separately.

## Check the records locally

From the repository root on Linux, use Bash, Git, Python 3.12 with venv support, GNU coreutils, rustup and a host linker. The first run downloads the compiler and dependencies. The temporary directory keeps the checkout clean.

```bash
set -eu
work=$(mktemp -d)
rustup toolchain install 1.85.1 --profile minimal
python3 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install --only-binary=:all: sympy==1.14.0 mpmath==1.3.0
export CARGO_TARGET_DIR="$work/target"
export ACC_BIN="$CARGO_TARGET_DIR/release/accumulate"
cargo +1.85.1 build --locked --release --jobs 1 --manifest-path research/accumulation/engine/Cargo.toml
"$work/venv/bin/python" -IB research/recurrence-benchmarks/audit.py
```

Look for `All six recurrence comparisons checked`. The finite research CI job runs this audit with the same worker it uses for screened search. The audit checks stored predictions, mathematical witnesses, counterexamples and timing summaries. It reruns both controls and rebuilds the dense tables in a temporary directory. It does not rerun timed searches or set speed thresholds. The original measurements used one logical CPU per driver on a shared AMD EPYC 9V74 host.

## Measure a new run

Keep the current benchmark drivers and use a separate engine checkout. In the same shell, prepare a disposable copy so the short-prefix script can write its CSV and JSON files without changing the historical record.

```bash
export CHECKOUT="$work/engine"
git worktree add --detach "$CHECKOUT" dc1c65393cf2e6f25d27aaace2162cd1d4782001
cp -R research/recurrence-benchmarks "$work/experiments"
source "$work/venv/bin/activate"
python -m pip install --only-binary=:all: python-flint==0.9.0
cargo +1.85.1 build --locked --release --jobs 1 --manifest-path "$CHECKOUT/research/accumulation/engine/Cargo.toml"
cd "$work/experiments"
```

Follow the instructions in the experiment directories. Choose a CPU available to your process for `taskset`. When finished, return to the original repository and run `git worktree remove "$CHECKOUT"` after keeping any new results you need.

**Compare within each table.** Dense times are medians of batch totals. The short and universal panels sum per-case medians for their totals. The ratio comparison summarizes per-case fit medians. Startup, compilation and writing the reports are outside the timed loops. Different methods can have different success criteria or information. Those differences are part of the results.
