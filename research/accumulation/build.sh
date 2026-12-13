#!/bin/sh
set -eu
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/engine/target}"
attempt=1
while ! cargo build --locked --release -j1 --manifest-path engine/Cargo.toml "$@"; do
  [ "$attempt" -lt 8 ] || exit 1
  echo "Recorded build failure $attempt" >&2
  attempt=$((attempt+1))
done
