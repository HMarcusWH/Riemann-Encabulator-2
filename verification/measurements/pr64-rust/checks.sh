#!/usr/bin/env bash
# Supplemental functional checks. No elapsed time enters the matched measurements.
set -euo pipefail
export CARGO_NET_OFFLINE=true CARGO_BUILD_JOBS=1
cd "${1:?candidate checkout}"
out=${2:?new absolute directory outside the checkout}
[[ "$out" == /* && ! -e "$out" && "$out" != "$PWD"/* ]]
test -z "$(git status --porcelain)"
mkdir "$out"
git rev-parse HEAD 'HEAD^{tree}' > "$out/revision"
export CARGO_TARGET_DIR="$out/target" ENCABULATOR_PROBE_TARGET="$out/production"
python -B verification/benchmark_reference.py
python -B verification/replay_mathematical_companions.py
cargo +1.100.1 build --release --locked --manifest-path companions/analytic-core/Cargo.toml
python -B companions/analytic-core/cross_check.py "$out/target/release/analytic-core" \
    companions/discovery/analysis --compare-individual
cargo +1.100.1 test --release --locked --all-features \
    --manifest-path profiles/arbitrary-precision/Cargo.toml --test linear -- \
    --ignored --nocapture certified_rank_at_two_thousand
python -B verification/p20a/verify_production.py --release
rustc +1.85.1 --edition=2021 -O verification/p20a/production_probe.rs \
    --extern "riemann_encabulator=$out/production/release/libriemann_encabulator.rlib" \
    -L "dependency=$out/production/release/deps" -o "$out/probe"
python -B verification/compare_pivot_policies.py --rust-probe "$out/probe" > "$out/pivot.json"
python -B verification/compare_pivot_policies.py > "$out/pivot-python.json"
python -IB - "$out" <<'PY'
import json
from pathlib import Path
import sys

out = Path(sys.argv[1])
ref = Path("verification/measurements/2026-12-27/rust/pivot.json")
def read(path):
    panel = json.loads(path.read_bytes())
    for group in ("small", "stress"):
        for values in panel[group].values():
            values.pop("elapsed_ns")
            values.pop("peak_traced_bytes", None)
    return {key: panel[key] for key in ("small", "stress")}, panel.get("rust_first_row_checks")

expected, count = read(ref)
if read(out / "pivot.json") != (expected, count) or read(out / "pivot-python.json") != (expected, None):
    raise ValueError("Pivot results changed. Inspect the witnesses and capacity decisions.")
print(f"{count} first-pivot witnesses and both Python policy panels agreed")
PY
test -z "$(git status --porcelain)"
git rev-parse HEAD 'HEAD^{tree}' | cmp "$out/revision" -
