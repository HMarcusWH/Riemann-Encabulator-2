#!/usr/bin/env bash
# Requires Python 3.12 with python-flint 0.9.0, Rust 1.85.1, and the engine checkout.
set -eu
root=$(realpath "$1")
cd "$(dirname "$0")"
mkdir -p tmp
export CARGO_TARGET_DIR="$PWD/tmp/target" CARGO_BUILD_JOBS=1 CARGO_NET_OFFLINE=true
for part in theorems accumulation; do
 cargo +1.85.1 build --lib --locked --release --offline --manifest-path "$root/companions/$part/Cargo.toml"
done
rustc +1.85.1 -O -C overflow-checks=yes --edition 2021 worker.rs -o tmp/worker \
 --extern riemann_encabulator_theorems="$CARGO_TARGET_DIR/release/libriemann_encabulator_theorems.rlib" \
 --extern riemann_encabulator_accumulation="$CARGO_TARGET_DIR/release/libriemann_encabulator_accumulation.rlib"
python -B cases.py "$(git -C "$root" rev-parse HEAD)"
