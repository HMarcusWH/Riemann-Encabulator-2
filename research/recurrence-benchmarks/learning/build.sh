#!/usr/bin/env bash
# Run from this benchmark directory with the path to the checkout.
set -eu
export CARGO_TARGET_DIR="$PWD/tmp/target"
export TMPDIR="$PWD/tmp"
mkdir -p tmp
checkout=$(realpath "$1")
extra=()
if [[ -n ${CARGO_VENDOR_DIR:-} ]]; then
  vendor=$(realpath "$CARGO_VENDOR_DIR")
  extra=(--config 'source.crates-io.replace-with="vendored-sources"' --config "source.vendored-sources.directory=\"$vendor\"")
fi
cd "$checkout/research/accumulation"
sha256sum --quiet -c LOCK.sha256
sha256sum --quiet -c SEARCH.sha256
cargo +1.85.1 build --locked --offline --release -j1 "${extra[@]}" --manifest-path engine/Cargo.toml
