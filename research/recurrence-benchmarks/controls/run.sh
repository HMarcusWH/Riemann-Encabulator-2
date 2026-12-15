#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source_dir=$(cd "${1:?Supply the path to the engine checkout}" && pwd)
acc="$source_dir/research/accumulation"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
if [[ -z "${ACC_BIN:-}" ]]; then
    cargo +1.85.1 build --locked --release --target-dir "$temp/worker" \
        --manifest-path "$acc/engine/Cargo.toml"
    export ACC_BIN="$temp/worker/release/accumulate"
fi
rustc +1.85.1 --edition 2021 --crate-name theorems --crate-type lib \
    "$source_dir/companions/theorems/src/lib.rs" -o "$temp/libtheorems.rlib"
rustc +1.85.1 --edition 2021 "$here/sparse.rs" \
    --extern theorems="$temp/libtheorems.rlib" -o "$temp/sparse"
"$temp/sparse" > "$temp/sparse.json"
PYTHONPATH="$acc" "${PYTHON:-python3}" -B "$here/corruption.py" > "$temp/corruption.json"
for test in sparse corruption; do
    diff -u "$here/$test.json" "$temp/$test.json"
    echo "$test passed"
done
