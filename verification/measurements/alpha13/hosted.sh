#!/usr/bin/env bash
# Manual Linux measurements. Run in a clean checkout with Python dependencies installed.
set -euo pipefail
panel=$1
out=$(realpath -m "$2")
root=$(git rev-parse --show-toplevel)
cd "$root"
test -z "$(git status --porcelain --untracked-files=no)"
test ! -e "$out"
mkdir -p "$out"
work=$(mktemp -d)
export TMPDIR="$work" CARGO_BUILD_JOBS=2 CARGO_TARGET_DIR="$work/target"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export RUSTUP_TOOLCHAIN=1.100.1
cpu=$(python -IB -c 'import os; print(min(os.sched_getaffinity(0)))')
exec > >(tee "$out/log.txt") 2>&1
{
  date -u
  git rev-parse HEAD 'HEAD^{tree}'
  echo "$panel CPU $cpu"
  uname -smr
  lscpu
  python -V
  python -IB -m pip freeze
  rustc -Vv
  rustc +1.85.1 -Vv
  git ls-files -z '*Cargo.lock' | xargs -0 sha256sum
} > "$out/identity.txt"

baseline=312cd70ce7b1c7e50c802fd6eb198ad41b45606b
old=dc1c65393cf2e6f25d27aaace2162cd1d4782001
archive=f8169b150b069919f16097961994059162c61d1e
case "$panel" in
  native)
    git worktree add --detach "$work/base" "$baseline"
    cargo build --locked --release --bins --manifest-path companions/mcp/native/Cargo.toml
    export ENCABULATOR_LINEAR="$CARGO_TARGET_DIR/release/encabulator-linear"
    export ENCABULATOR_SOLVER="$CARGO_TARGET_DIR/release/encabulator-solver"
    sha256sum "$ENCABULATOR_LINEAR" "$ENCABULATOR_SOLVER" >> "$out/identity.txt"
    python -IB research/kits/shtuka/bench.py --solver "$ENCABULATOR_SOLVER" --out "$out/shtuka.json"
    python -IB qa/integration/beilinson-soule/relations/affine_bench.py > "$out/affine.jsonl"
    python -B verification/compare_research_routes.py --protected
    python -B verification/compare_research_routes.py --output "$out/research.json"
    python -IB verification/research/benchmark_analytical_replay.py --baseline "$work/base" --repeats 6 > "$out/analysis.json"
    for arm in affine routes; do
      python -IB verification/research/benchmark_paired_replay.py "$arm" --baseline "$work/base" > "$out/$arm.json"
    done
    for lib in profiles/arbitrary-precision profiles/finite-combinatorics companions/theorems companions/proof-verifier "$work/base/profiles/arbitrary-precision"; do
      cargo fetch --locked --manifest-path "$lib/Cargo.toml"
    done
    python -B verification/run_native_api_benchmarks.py --trials 5 --baseline "$work/base" --json "$out/native.json"
    cargo run --release --locked --manifest-path profiles/integer-lattice/Cargo.toml --example lattice_benchmark -- --measure > "$out/lattice.txt"
    for round in 1 2 3 4 5; do
      cargo test --manifest-path profiles/arbitrary-precision/Cargo.toml --release --locked --test linear -- --ignored --nocapture --test-threads=1
      cargo test --manifest-path profiles/exact-complex/Cargo.toml --release --locked --test consumers -- --ignored --nocapture --test-threads=1
      cargo test --manifest-path companions/solver/Cargo.toml --release --locked --lib measure_rank_grid -- --ignored --nocapture --test-threads=1
    done
    git worktree remove "$work/base"
    ;;
  structure)
    # This study's manifest identifies the original alpha.2 sources by content.
    git archive "$archive" Cargo.toml Cargo.lock LICENSE NOTICE companions/discovery \
      profiles/arbitrary-precision src research/autonomous | tar -x -C "$work"
    echo "$archive" >> "$out/identity.txt"
    cd "$work/research/autonomous"
    python -IB stage.py
    for part in core implicit wide; do
      cargo +1.85.1 build --locked --release --manifest-path "$part/Cargo.toml"
    done
    /usr/bin/time -v python -IB replay.py --full "$out/full"
    cd "$root"
    ;;
  fresh)
    cargo +1.85.1 build --locked --release -j1 --manifest-path research/accumulation/engine/Cargo.toml
    export ACC_BIN="$CARGO_TARGET_DIR/release/accumulate"
    sha256sum "$ACC_BIN" >> "$out/identity.txt"
    python -IB research/recurrence-benchmarks/audit.py
    python -IB research/recurrence-benchmarks/test_fresh_routes.py -v
    for i in 1 2 3 0; do
      taskset -c "$cpu" python -IB research/recurrence-benchmarks/fresh_routes.py \
        --rotation "$i" --rows "$out/attempts-$i.csv" > "$out/run-$i.json"
    done
    ;;
  recurrence)
    export CHECKOUT="$work/engine"
    git worktree add --detach "$CHECKOUT" "$old"
    echo "$old" >> "$out/identity.txt"
    cp -R research/recurrence-benchmarks "$work/experiments"
    cargo +1.85.1 build --locked --release -j1 --manifest-path "$CHECKOUT/research/accumulation/engine/Cargo.toml"
    export ACC_BIN="$CARGO_TARGET_DIR/release/accumulate"
    sha256sum "$ACC_BIN" >> "$out/identity.txt"
    cd "$work/experiments"
    bash controls/run.sh "$CHECKOUT"
    (
      cd dense
      taskset -c "$cpu" python -IB measure.py "$CHECKOUT" "$out/dense"
      taskset -c "$cpu" python -IB summarize.py "$out/dense"
    )
    (
      cd short
      taskset -c "$cpu" bash run.sh "$CHECKOUT"
      python -B audit.py
      mkdir "$out/short"
      cp summary.json ambiguous.json cases.csv "$out/short/"
    )
    (
      cd universal
      taskset -c "$cpu" bash run.sh "$CHECKOUT" "$out/universal"
      mkdir "$work/compare"
      cp audit.py "$work/compare/"
      cp -r results "$work/compare/results"
      cp -r "$out/universal" "$work/compare/repeat"
      python -IB "$work/compare/audit.py"
    )
    (
      cd poly
      taskset -c "$cpu" python -IB run.py "$CHECKOUT" "$out/poly"
      python -IB audit.py "$CHECKOUT" "$out/poly"
    )
    (
      cd learning
      sha256sum --quiet -c INPUTS.sha256
      bash build.sh "$CHECKOUT"
      taskset -c "$cpu" python -IB run.py "$CHECKOUT" "$out/learning"
      python -IB audit.py "$CHECKOUT" "$out/learning"
    )
    cd "$root"
    git worktree remove "$CHECKOUT"
    ;;
  *) echo "Unknown panel" >&2; exit 1 ;;
esac
test -z "$(git status --porcelain --untracked-files=no)"
date -u >> "$out/identity.txt"
printf '%s\n' "$panel" > "$out/complete.txt"
