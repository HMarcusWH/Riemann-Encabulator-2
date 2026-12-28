#!/usr/bin/env bash
# Run in the full installed wheel's virtual environment, with test dependencies.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../.."
: "${ENCABULATOR_NATIVE:?set the path to the release MCP worker}"
solver=${ENCABULATOR_SOLVER:?set the path to the release solver}
old=${1:?pass the alpha.9 encabulator-linear executable}
out=${2:?use a fresh absolute output directory}
[[ "$out" == /* && ! -e "$out" && "$out" != "$PWD"/* ]]
mkdir "$out"
tests=companions/solver/tests
git rev-parse HEAD 'HEAD^{tree}' > "$out/revision"
cargo run --release --locked --offline --manifest-path companions/solver/Cargo.toml \
    --example measure > "$out/rust.json"
python -IB "$tests/end_to_end.py" "$solver" > "$out/methods.log"
tail -1 "$out/methods.log" > "$out/methods.json"
python -IB "$tests/composition_campaign.py" "$solver" > "$out/composition.json"
campaign() {
    local tag=$1 suffix=$2
    shift 2
    python -IB "$tests/new_problem_campaign.py" "$solver" --alpha9-linear "$old" \
        --export "$out/questions$suffix" "$@" > "$out/$tag.json"
    python -IB "$here/transport.py" "$out/$tag.json" "$out/questions$suffix" > "$out/wire$suffix.json"
}
campaign primary ""
campaign control -b --seed 20261228 --samples 1
git rev-parse HEAD 'HEAD^{tree}' | cmp "$out/revision" -
python -IB "$here/solver.py" "$out" > "$out/solver.json"
