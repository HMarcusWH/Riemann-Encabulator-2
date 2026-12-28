#!/usr/bin/env bash
# Run from a clean, trusted RE2 checkout with a matching installed MCP wheel.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(git rev-parse --show-toplevel)
cd "$root"
suite=${1:?select rust, workflows, discovery, proof, structure or studies}
out=${2:?use a new absolute output directory outside the checkout}
[[ $out == /* && ! -e $out && $out != "$root"/* ]]
test -z "$(git status --porcelain --untracked-files=no)"
mkdir "$out"
git rev-parse HEAD 'HEAD^{tree}' > "$out/revision"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export CARGO_NET_OFFLINE=true CARGO_BUILD_JOBS=1 ENCABULATOR_SOURCE="$root"
records="$root/verification/measurements/2026-12-27"
base="$out/controls"
control() {
    mkdir -p "$base"
    git worktree add --quiet --detach "$base/$1" "$2"
}
# Keep reports and the resolved commit of each historical control.
finish() {
    for tree in "$base"/*; do
        if [[ -f "$tree/.git" ]]; then
            git -C "$tree" rev-parse HEAD > "$tree.commit"
            git worktree remove "$tree"
        fi
    done
}
trap finish EXIT
record() {
    local key=$1
    shift
    echo "$key" >&2
    "$@" > "$out/$key"
}
case "$suite" in
rust)
    for tc in 1.85.1 1.100.1; do
        for n in smoke 1 2 3 4 5; do
            flag=--measure
            if [[ $n == smoke ]]; then flag=--smoke; fi
            record "lattice-$tc-$n" cargo +"$tc" run --offline --locked --release --manifest-path profiles/integer-lattice/Cargo.toml --example lattice_benchmark -- "$flag"
        done
    done
    for pair in alpha1:488b503 alpha3:c30854a alpha8:d15cdbb pre:71b0f1b; do
        key=${pair%:*}
        control "$key" "${pair#*:}"
        flags=(--common-only)
        if [[ $key == alpha1 ]]; then flags=(); fi
        python -B verification/compare_core.py "$base/$key" . --pairs 16 --out "$out/$key-core.json"
        python -B verification/compare_optional_profiles.py "$base/$key" . --pairs 16 "${flags[@]}" --out "$out/$key-profiles.json"
    done
    python -B verification/benchmark_reference.py
    python -B verification/run_benchmarks.py
    cp target/benchmarks/math.json "$out/current-math.json"
    ENCABULATOR_PROBE_TARGET="$PWD/target" RUSTUP_TOOLCHAIN=1.85.1 python -B verification/run_benchmarks.py --p24-trials 5
    cp target/benchmarks/math.json "$out/p24-math.json"
    python -B verification/replay_mathematical_companions.py
    (cd companions/analytic-core
     cargo +1.100.1 build --release --locked --target-dir target
     python -B cross_check.py target/release/analytic-core ../discovery/analysis --compare-individual)
    cargo +1.100.1 test --release --all-features --locked --manifest-path profiles/arbitrary-precision/Cargo.toml --test linear -- --ignored --nocapture certified_rank_at_two_thousand
    export ENCABULATOR_PROBE_TARGET="$out/production"
    python -B verification/p20a/verify_production.py --release
    rustc +1.85.1 --edition=2021 -O verification/p20a/production_probe.rs --extern "riemann_encabulator=$out/production/release/libriemann_encabulator.rlib" -L "dependency=$out/production/release/deps" -o "$out/probe"
    record pivot.json python -B verification/compare_pivot_policies.py --rust-probe "$out/probe"
    record pivot-python.json python -B verification/compare_pivot_policies.py
    control pr58 244dd76
    python -B verification/run_native_api_benchmarks.py --trials 6 --baseline "$base/pr58" --pairs 32 --json "$out/native.json"
    python -B verification/run_native_api_benchmarks.py --trials 6 --baseline "$base/pr58" --pairs 32 --json "$out/native2.json"
    ;;
workflows)
    control pr58 244dd76
    control pre 71b0f1b
    control earlier d5c6fc4
    for n in 8 16; do
        record "audit-$n.json" python -IB verification/measure_research_audit.py --baseline "$base/pre" --planner --pairs "$n"
    done
    record tensor.json python -IB qa/integration/tensor-transfer/self_study.py --base "$base/earlier" --pairs 16
    cargo +1.100.1 build --release --locked --bin encabulator-linear --manifest-path "$base/earlier/companions/mcp/native/Cargo.toml" --target-dir "$out/old"
    record six.json python -IB qa/integration/beilinson-soule/reduction/compare_linear.py "$out/old/release/encabulator-linear" "$ENCABULATOR_LINEAR" --repeat 6
    record analytical.json python -IB verification/research/benchmark_analytical_replay.py --baseline "$base/pr58"
    for group in affine routes; do
        for pass in 1 2; do
            record "$group-$pass.json" python -IB verification/research/benchmark_paired_replay.py "$group" --baseline "$base/pr58"
        done
    done
    for name in benchmark stage_benchmark recurrence_benchmark audit_recurrence benchmark_checked_batches; do
        record "$name.json" python -IB "companions/mcp/tests/$name.py"
    done
    record limits.json python -IB companions/mcp/tests/audit_recurrence.py --limits
    record batch.json python -IB companions/mcp/tests/benchmark_recurrence_batch.py --repeats 4
    for mode in guide typed unconstrained; do
        record "$mode.txt" python -IB companions/mcp/tests/listing_benchmark.py "$mode"
    done
    for pass in 1 2; do
        record "screen-$pass.json" python -IB "$records/research/compare_screen.py"
    done
    record planner.json python -IB "$records/research/compare_planner.py"
    for count in 6 20; do
        record "selection-$count.json" python -IB research/recurrence-benchmarks/route_selection.py --count "$count"
    done
    for i in 1 2 3 0; do
        record "fresh-$i.json" python -IB research/recurrence-benchmarks/fresh_routes.py --rotation "$i" --rows "$out/attempts-$i.csv"
    done
    ;;
discovery)
    d=companions/discovery
    python -B "$d/study_span.py" --out "$out/span.json"
    python -B "$d/strategy_study.py" --output "$out/order.json" --timings "$out/order-times.json"
    python -B "$d/analysis/qualify.py" "$out/qualification"
    for split in sentinel development heldout; do
        for phase in run replay; do
            python -B "$d/campaign_v3.py" "$phase" "$split" --out "$out/campaign" --workers 2
        done
        record "$split.txt" python -B "$d/study_report.py" "$split" --out "$out/campaign"
    done
    python -B "$d/study_ablation.py" --out "$out/ablation"
    python -B "$d/study_timing.py" --out "$out/timing.json"
    python -B "$d/study_products.py" --out "$out/products.json"
    python -B "$d/study_products.py" --motifs --out "$out/motifs.json"
    python -B "$d/compare_discovery.py" --out "$out/dots.json"
    python -B "$d/compare_discovery.py" --native-helper "$HELPER" --out "$out/native-dots.json"
    python -B "$d/replay_synthetic_study.py" qa/analysis/synthetic-width-v2.evidence.json
    python -B "$d/synthetic_width_benchmark.py" --study "$out/synthetic" --check-baseline
    ;;
proof)
    control alpha1 488b503
    control alpha3 c30854a
    control pre 71b0f1b
    control pr58 244dd76
    control filters 187d206
    record node-1.json node verification/compare_node_proofs.mjs "$base/alpha1"
    for key in alpha3 pre; do
        record "node-$key.json" node verification/compare_node_proofs.mjs "$base/$key" --include-complement
    done
    record construction.json node verification/compare_proof_construction.mjs "$ENCABULATOR_VERIFIER"
    record lp.jsonl node "$records/proof/paired_lp.mjs" "$base/pre"
    for repo in "$base/pr58" "$root"; do
        (cd "$repo/companions/proof-runtime" && node --test domains/linear-program-rays.test.mjs)
    done
    python -IB verification/check_lean_rust_gram.py "$out/gram" --lean "$GRAM_LEAN"
    python -B verification/compare_research_routes.py --output "$out/research-routes.json"
    python -B verification/research/filter_panels.py --out-dir "$out/panels"
    record filters.json python -IB "$records/proof/paired_filters.py" --baseline "$base/filters" --candidate "$PWD" --panels "$out/panels"
    python -B verification/research/filter_panels.py --refine --out-dir "$out/refined"
    # Proposal generation uses NumPy. Recheck the saved bounds with only the standard library.
    python -IB verification/research/filter_resolution.py "$out/refined" --out "$out/separation.json"
    python -IBS verification/research/filter_resolution.py "$out/refined" --verify "$out/separation.json"
    python -B qa/integration/filter/regenerate.py --host "$HELPER" --out "$out/cases"
    python -IB verification/research/delivery.py --cases "$out/cases" --panels "$out/refined"
    python -IB verification/test_sparse_linear.py --measure
    python -IB "$records/proof/native_sparse.py" "$ENCABULATOR_VERIFIER"
    python -IB verification/test_zero_product.py --benchmark
    python -IB verification/test_zero_product.py --end-to-end
    python -IB verification/test_flag_descent.py --benchmark
    python -IB qa/integration/beilinson-soule/relations/affine_bench.py
    python -IB qa/integration/beilinson-soule/relations/elliptic_compare.py "$BS" --full
    ;;
structure)
    export RUSTUP_TOOLCHAIN=1.85.1
    for name in banks implicit wide dense; do
        python -IB "$here/rebind.py" "$name" "$root" "$out/$name"
    done
    cd "$out/banks/research/autonomous"
    python -IB spectral/run.py "$out/spectral"
    python -IB ode/experiment.py "$out/ode" "$CLUE"
    python -IB ode/check.py "$out/ode" --save
    cp analysis.py "$out/banks/banks/"
    mkdir "$out/banks/banks/spectral"
    ln -s "$out/spectral" "$out/banks/banks/spectral/evidence"
    python -IB "$out/banks/banks/analysis.py"
    ;;
studies)
    python -IB research/kits/replay.py --full
    python -IB research/recurrence-benchmarks/audit.py
    record lie.json python -IB research/theorems/lie_v2.py
    record sequence.json python -IB verification/research/sequence_followup.py
    cp -R research/recurrence-benchmarks "$out/experiments"
    cd "$out/experiments"
    (cd learning && python -IB run.py "$root" fresh && python -IB audit.py "$root" fresh && python -IB compare.py results fresh && python -IB coverage.py fresh)
    (cd poly && python -IB run.py "$root" fresh && python -IB audit.py "$root" fresh)
    (cd short && bash run.sh "$root" && python -IB audit.py)
    (cd universal && mv results old && mv repeat old-rep && bash run.sh "$root" results && bash run.sh "$root" repeat && python -IB audit.py)
    bash controls/run.sh "$root"
    cd "$root"
    unset ACC_BIN
    cp -R research/theorems research/accumulation "$out/"
    (cd "$out/theorems"
     python -IB "$records/research/capture_study.py" "$out/generated" replay.py --offline
     python -IB scale/acquire.py "$out/scale")
    (cd "$out/accumulation"
     python -IB "$records/research/capture_study.py" "$out/primary" reproduce.py --offline
     python -IB lean/replay.py)
    ;;
*) echo "Unknown suite $suite" >&2; exit 2 ;;
esac
git -C "$root" rev-parse HEAD 'HEAD^{tree}' | cmp "$out/revision" -
