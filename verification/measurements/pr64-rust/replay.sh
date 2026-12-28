#!/usr/bin/env bash
# Run only against trusted, clean local checkouts. Build products stay separate.
set -euo pipefail
export CARGO_NET_OFFLINE=true CARGO_BUILD_JOBS=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
here=$(cd "$(dirname "$0")" && pwd)
base=$(cd "${1:?alpha.9 checkout}" && pwd)
cd "${2:?candidate checkout}"
out=${3:?new absolute directory outside both checkouts}
[[ "$out" == /* && ! -e "$out" && "$out" != "$PWD"/* && "$out" != "$base"/* ]]
test "$(git -C "$base" rev-parse HEAD)" = d6bd63f748196c6728807f4a00d954a2ed86b5ff
test -z "$(git status --porcelain)"
test -z "$(git -C "$base" status --porcelain)"
mkdir "$out"
python -IB -c 'import os
if len(os.sched_getaffinity(0)) != 1:
    raise SystemExit("Pin this run to a single available CPU with taskset")'
git rev-parse HEAD 'HEAD^{tree}' > "$out/revision"
export CARGO_TARGET_DIR="$out/target"
python -B verification/compare_core.py "$base" . --pairs 16 --out "$out/core.json"
python -B verification/compare_optional_profiles.py "$base" . --pairs 16 --common-only --out "$out/profiles.json"

for tc in 1.85.1 1.100.1; do
    for pass in smoke 1 2 3 4 5; do
        mode=--measure
        if [[ "$pass" == smoke ]]; then mode=--smoke; fi
        cargo +"$tc" run --offline --locked --release --manifest-path profiles/integer-lattice/Cargo.toml \
            --example lattice_benchmark -- "$mode" > "$out/lattice-$tc-$pass.tsv"
    done
    flags=()
    if [[ "$tc" == 1.85.1 ]]; then flags=(--p24-trials 5); fi
    RUSTUP_TOOLCHAIN="$tc" python -B verification/run_benchmarks.py "${flags[@]}"
    cp target/benchmarks/math.json "$out/fixed-$tc.json"
done
for driver in timing scalar_timing routed; do
    python -B "verification/run_d1_$driver.py" --json "$out/$driver-dry.json"
    # Both hashes must match the published protocol and implementation before timing.
    python -IB - "$driver" "$out" <<'PY'
from pathlib import Path
import json, subprocess, sys
name, work = sys.argv[1], Path(sys.argv[2])
old = json.loads(Path(f"verification/measurements/alpha9/samples/{name}.json").read_bytes())
dry = json.loads((work / f"{name}-dry.json").read_bytes())
flags = []
for key in ("protocol_sha256", "implementation_sha256"):
    if dry[key] != old[key]:
        raise ValueError(f"{name} {key} changed. Review before defining a new protocol.")
    flags.extend(["--" + key.replace("_", "-"), old[key]])
subprocess.run([sys.executable, "-B", f"verification/run_d1_{name}.py",
                "--measure", *flags, "--json", work / (name + ".json")], check=True)
PY
done
for pass in 1 2; do
    RUSTUP_TOOLCHAIN=1.100.1 python -B verification/run_native_api_benchmarks.py --trials 6 \
        --baseline "$base" --pairs 32 --json "$out/native-$pass.json"
done

cargo +1.100.1 build --lib --release --locked --offline
rustc +1.100.1 --edition=2021 -O -Dwarnings "$here/graded.rs" -o "$out/graded" \
    --extern "riemann_encabulator=$CARGO_TARGET_DIR/release/libriemann_encabulator.rlib" \
    -L "dependency=$CARGO_TARGET_DIR/release/deps"
"$out/graded" > "$out/graded.tsv"

# Rebuild for a longer profile confirmation. Keep the extra layout controls out
# of both executables in the matched comparison.
python -IB - "$base" "$out" <<'PY'
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path("verification").resolve()))
import compare_optional_profiles as profiles

base, out = map(Path, sys.argv[1:])
work = out / "confirmation"
work.mkdir(exist_ok=True)
src = Path.cwd()
roots = {"base": base, "candidate": src}
result = profiles.compare(roots, work, 64, common_only=True)
(out / "confirm.json").write_text(json.dumps(result))
exe = profiles.prepare(src, work, "candidate", include_extra=True)
counts = profiles.COMMON | profiles.EXTRA
profiles.sample(exe, counts)
samples = [profiles.sample(exe, counts) for _ in range(16)]
(out / "layouts.json").write_text(json.dumps(samples))
PY

test -z "$(git status --porcelain)"
git rev-parse HEAD 'HEAD^{tree}' | cmp "$out/revision" -
python -IB "$here/report.py" --collect "$out" > "$out/RESULTS.md"
