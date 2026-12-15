#!/usr/bin/env bash
set -euo pipefail
repo=$(realpath "$1")
out=$(realpath -m "$2")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export CARGO_TARGET_DIR="$work/target"
for part in theorems discovery/rust; do
  cargo +1.85.1 build --lib --locked --release --offline --manifest-path "$repo/companions/$part/Cargo.toml"
done
rustc +1.85.1 --edition 2021 -O -C overflow-checks=yes -Dwarnings worker.rs -o "$work/worker" \
 --extern riemann_encabulator_discovery="$CARGO_TARGET_DIR/release/libriemann_encabulator_discovery.rlib" \
 --extern riemann_encabulator_theorems="$CARGO_TARGET_DIR/release/libriemann_encabulator_theorems.rlib"
python -B cases.py "$work/worker" "$out" "$(git -C "$repo" rev-parse HEAD)"
