# P17b pinned Lean replay

The audit compiled `Zeta23/CCM/CodimOneMatrixCompletion.lean` and its 23
project imports from archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf`
and tree `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. The audited source has
Git blob `a43c36055ce25fd521c512f7d018fa1b47e5351e` at that pin, the 1.x
research pin `d649f57310bb05a306d3d488ba019e4ab45b0b20`, and the A42
manuscript pin `317958bb495e2fe603c047480342d24fb0932519`. Its immediate
imports are `Zeta23.CCM.DictionaryAnalysis` and
`Mathlib.LinearAlgebra.Matrix.Rank`. [Pinned source][source] · [Inputs](source-inputs.json)

The compiler reported exactly `propext`, `Classical.choice`, and
`Quot.sound` for all five audited declarations. The audit output matched
byte for byte at default trust and with `--trust=0`. Lean's sorted
transitive import inventory contains 4,797 modules excluding the audited
module. The completion theorem uses transpose symmetry over complex
matrices, a pivot on a finite decidable index type, and vanishing
real-coefficient bilinear pairings of all pivoted basis differences.
The proposed P17b contract specializes this to exact real-rational
entries. [Audit wrapper](P17bAudit.lean) · [Compiler receipt](theorem-receipt.txt)

From this directory, set `P17B_MATHLIB_DIR` to the exact Mathlib checkout from
the [P16b.2 replay](../p16b2/README.md) and prepend the pinned Lean compiler's
`bin` to `PATH`. The shared [source materializer](../p17a/materialize.py)
retrieves and hash-verifies the listed Zeta23 sources in a temporary
directory, then compiles them in dependency order with the upstream Lean
options. Mathlib imports use the official cache.

```bash
set -euo pipefail
bundle=$(pwd)
materializer=$(realpath ../p17a/materialize.py)
audit_work=$(mktemp -d)
mathlib_dir=$(realpath "${P17B_MATHLIB_DIR:?set the pinned mathlib checkout path}")
test "$(git -C "$mathlib_dir" rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
cp "$bundle/P17bAudit.lean" "$audit_work/"
export P17B_AUDIT_WORK="$audit_work" P17B_AUDIT_BUNDLE="$bundle" P17B_MATERIALIZER="$materializer"
export MATHLIB_CACHE_DIR="${MATHLIB_CACHE_DIR:-$audit_work/cache}"
mapfile -t externals < <(python3 -B -c \
  'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["external"]))' \
  "$bundle/source-inputs.json")
test "${#externals[@]}" -eq 32
(
  cd "$mathlib_dir"
  lake exe cache get "${externals[@]}"
  lake env bash -c '
    set -euo pipefail
    cd "$P17B_AUDIT_WORK"
    export LEAN_PATH="$P17B_AUDIT_WORK:$LEAN_PATH"
    python3 -B "$P17B_MATERIALIZER" "$P17B_AUDIT_BUNDLE/source-inputs.json"
    lean --root="$P17B_AUDIT_WORK" P17bAudit.lean > audit.log
    lean --trust=0 --root="$P17B_AUDIT_WORK" P17bAudit.lean > audit-trust-zero.log
  '
)
cd "$audit_work"
cmp audit.log audit-trust-zero.log
grep -v 'P17B_IMPORT ' audit.log > theorem-receipt.txt
cmp "$bundle/theorem-receipt.txt" theorem-receipt.txt
sed -n 's/^.*P17B_IMPORT //p' audit.log | LC_ALL=C sort -u | \
  grep -Fxv 'Zeta23.CCM.CodimOneMatrixCompletion' > source-import-closure.txt
test "$(wc -l < source-import-closure.txt)" -eq 4797
sha256sum --check <<'SHA'
f298cb48353d00c5c921cad34128f82fadcda3ebaaa2893f34712e6228fac32c  audit.log
bb5ee6da7073edeb48be31d591351a5d36e4b3be64773dc56f4096cc4523531f  theorem-receipt.txt
e12565f07881f1cf2de863281d98829fd854371d3e20c70cd4b4bb6cd7075aa2  source-import-closure.txt
SHA
```

The archive build emitted four deprecation warnings from `ZeroSide.lean`
and one simplifier warning from `DictionaryAnalysis.lean`. Both wrapper
runs completed cleanly.

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/CodimOneMatrixCompletion.lean
