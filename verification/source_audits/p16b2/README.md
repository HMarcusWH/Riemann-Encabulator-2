# P16b.2 pinned Lean replay

The P16b.2 shifted-factor theorem and positive-shift counterexample were
compiled from original Git blob `85ff4116044517fa16079b2eb07c25f130f3fbc5`.
The historical pin `d649f57310bb05a306d3d488ba019e4ab45b0b20` and archive
pin `24895bed922d8a24ed8937c1cac56547260d4ddf` identify the same source
blob and dependency lock. The replay used official Lean v4.33.0-rc2 for
x86_64 Linux, compiler commit `d8b18978322de05a8f3dba51ef03cf5461676c17`,
mathlib revision `51e6992efd06126df61a496bebf8f49482a4e129`, and the eight
inherited package revisions in its lock. [Pinned source][source] · [Pinned lock][lock]

Both declarations depend on `propext`, `Classical.choice` and `Quot.sound`.
The sorted transitive import list has 2,723 entries after removing
the audited source itself from the wrapper's environment. The replay used
the official mathlib cache and rechecked the imported modules with
`lean --trust=0`. The output from default trust and trust zero was
byte-identical. The replay compiled the exact theorem source and used
cached dependency builds. This is source evidence for E1 review.
[Audit wrapper](Audit.lean) · [Compiler receipt](theorem-receipt.txt)

Run these commands from this directory on x86_64 Linux. The working
directory is temporary and the source, compiler and cache stay there.

```bash
set -euo pipefail
audit_bundle=$(pwd)
audit_work=$(mktemp -d)
source_path=Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean
zeta_pin=24895bed922d8a24ed8937c1cac56547260d4ddf
mathlib_pin=51e6992efd06126df61a496bebf8f49482a4e129
release=lean-4.33.0-rc2-linux
cd "$audit_work"

curl -fsSLo "$release.tar.zst" \
  "https://releases.lean-lang.org/lean4/v4.33.0-rc2/$release.tar.zst"
printf '%s  %s\n' \
  48010c7d6264dc992574e9b0e09ece1f9c648e8f5106066b2cdb6834a6a60a6c \
  "$release.tar.zst" | sha256sum --check
tar --zstd -xf "$release.tar.zst"
export PATH="$audit_work/$release/bin:$PATH"
export MATHLIB_CACHE_DIR="$audit_work/cache"
lean --version

mkdir -p "$(dirname "$source_path")"
curl -fsSLo "$source_path" \
  "https://raw.githubusercontent.com/HMarcusWH/zeta-23-lean/$zeta_pin/$source_path"
test "$(git hash-object "$source_path")" = 85ff4116044517fa16079b2eb07c25f130f3fbc5
curl -fsSLo zeta-lake-manifest.json \
  "https://raw.githubusercontent.com/HMarcusWH/zeta-23-lean/$zeta_pin/lake-manifest.json"
test "$(git hash-object zeta-lake-manifest.json)" = af9ef405e4e292f2e0176b12b6cb66f547575314
cp "$audit_bundle/Audit.lean" .

git init -q mathlib4
git -C mathlib4 remote add origin https://github.com/leanprover-community/mathlib4.git
git -C mathlib4 fetch --depth=1 --no-tags origin "$mathlib_pin"
git -C mathlib4 checkout -q --detach FETCH_HEAD
test "$(git -C mathlib4 rev-parse HEAD)" = "$mathlib_pin"
python3 -B - <<'PY'
import json
from pathlib import Path

def pins(path):
    packages = json.loads(Path(path).read_text())["packages"]
    return {package["name"]: package["rev"] for package in packages}

expected = pins("zeta-lake-manifest.json")
inherited = pins("mathlib4/lake-manifest.json")
if len(inherited) != 8 or any(expected.get(name) != rev for name, rev in inherited.items()):
    raise SystemExit("inherited dependency pin mismatch")
PY

export P16B2_AUDIT_WORK="$audit_work" P16B2_AUDIT_SOURCE="$source_path"
(
  cd mathlib4
  lake exe cache get Mathlib.Data.Matrix.Mul Mathlib.Data.Real.Basic \
    Mathlib.Algebra.Order.Chebyshev Mathlib.Tactic.Positivity Mathlib.Tactic.Linarith \
    Mathlib.Tactic.NormNum Mathlib.Tactic.Abel
  lake env bash -c '
    set -euo pipefail
    cd "$P16B2_AUDIT_WORK"
    export LEAN_PATH="$P16B2_AUDIT_WORK:$LEAN_PATH"
    lean -Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000 \
      --root="$P16B2_AUDIT_WORK" -o "${P16B2_AUDIT_SOURCE%.lean}.olean" "$P16B2_AUDIT_SOURCE"
    lean --root="$P16B2_AUDIT_WORK" Audit.lean > audit.log
    lean --trust=0 --root="$P16B2_AUDIT_WORK" Audit.lean > audit-trust-zero.log
  '
)
cmp audit.log audit-trust-zero.log
grep -v 'P16B2_IMPORT ' audit.log > theorem-receipt.txt
cmp "$audit_bundle/theorem-receipt.txt" theorem-receipt.txt
sed -n 's/^.*P16B2_IMPORT //p' audit.log | LC_ALL=C sort -u | \
  grep -Fxv 'Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness' \
  > source-import-closure.txt
test "$(wc -l < source-import-closure.txt)" -eq 2723
sha256sum --check <<'SHA'
ded582cb4ee5db57687762021157b131ddf6abeb8bc83a1f88b57172fa172088  audit.log
c9966dea7413b5d5b61617221e9a9526c7ffe418f94b1195d8e88378a3a932cb  theorem-receipt.txt
e432b27a88f9f89d00013b43edf02ff9a039b8c26776598300494b82f7321315  source-import-closure.txt
SHA
```

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean
[lock]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/lake-manifest.json
