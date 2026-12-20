#!/usr/bin/env bash
# Reproduce every computational artifact in this workspace.
set -euo pipefail
cd "$(dirname "$0")"
LEAN="${LEAN:-../../.mcp-local/lean/lean-4.35.0-linux/bin/lean}"
for m in unconditional assume-h1-delta1 assume-h1-all; do
  python3 -I adapters/devissage.py "$m" > "experiments/devissage-$m.json"
done
python3 -I adapters/coniveau.py > experiments/coniveau-support.json
python3 -I tests/test_workspace.py
"$LEAN" lean/BSSkeleton.lean
"$LEAN" lean/BSCountermodel.lean
