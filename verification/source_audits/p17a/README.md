# P17a pinned Lean replay

The P17a audit compiled `Zeta23/ExceptionalZero/ProbeGramNegativity.lean`
and its 14 Zeta23 imports from the archive commit
`24895bed922d8a24ed8937c1cac56547260d4ddf`. The audited source has Git blob
`ecc4b574a657c3e90331440a18cbfdefe32faa70` at both that pin and the original
extraction commit `d649f57310bb05a306d3d488ba019e4ab45b0b20`. Its direct
imports are `Zeta23.ZeroSide` and `Zeta23.ExceptionalZero.Defs`. The
input manifest records the pinned local closure and its direct Mathlib
requirements. [Pinned source][source] · [Input manifest](source-inputs.json)

The compiler reported exactly `propext`, `Classical.choice` and
`Quot.sound` for every audited declaration. The wrapper's output matched
byte for byte at default trust and with `--trust=0`. The sorted transitive
import inventory for the source has 4,637 modules. The Lean source takes
finite complex vectors, with the fixed-by-conjugation hypotheses
`star x = x` and `star y = y` in the energy theorem. The strict result also
requires a positive real weight and a nonzero Gram determinant. P17a
specializes this source to finite real-rational inputs and exact arithmetic.
[Audit wrapper](P17aAudit.lean) · [Compiler receipt](theorem-receipt.txt)

Use the official Lean v4.33.0-rc2 x86_64 Linux compiler and the exact
mathlib checkout prepared in the [P16b.2 replay](../p16b2/README.md).
The command block starts from this directory. Set `P17A_MATHLIB_DIR` to
that checkout, and add the pinned compiler's `bin` to `PATH`. All 15
Zeta23 sources are retrieved into a new temporary directory and
hash-verified before compilation. Mathlib imports use the official cache.

```bash
set -euo pipefail
bundle=$(pwd)
audit_work=$(mktemp -d)
mathlib_dir=$(realpath "${P17A_MATHLIB_DIR:?set the pinned mathlib checkout path}")
test "$(git -C "$mathlib_dir" rev-parse HEAD)" = 51e6992efd06126df61a496bebf8f49482a4e129
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
cp "$bundle/P17aAudit.lean" "$audit_work/"
export P17A_AUDIT_WORK="$audit_work" P17A_AUDIT_BUNDLE="$bundle"
export MATHLIB_CACHE_DIR="${MATHLIB_CACHE_DIR:-$audit_work/cache}"
mapfile -t externals < <(python3 -B -c \
  'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["external"]))' \
  "$bundle/source-inputs.json")
test "${#externals[@]}" -eq 21
(
  cd "$mathlib_dir"
  lake exe cache get "${externals[@]}"
  lake env bash -c '
    set -euo pipefail
    cd "$P17A_AUDIT_WORK"
    export LEAN_PATH="$P17A_AUDIT_WORK:$LEAN_PATH"
    python3 -B "$P17A_AUDIT_BUNDLE/materialize.py" "$P17A_AUDIT_BUNDLE/source-inputs.json"
    lean --root="$P17A_AUDIT_WORK" P17aAudit.lean > audit.log
    lean --trust=0 --root="$P17A_AUDIT_WORK" P17aAudit.lean > audit-trust-zero.log
  '
)
cd "$audit_work"
cmp audit.log audit-trust-zero.log
grep -v 'P17A_IMPORT ' audit.log > theorem-receipt.txt
cmp "$bundle/theorem-receipt.txt" theorem-receipt.txt
sed -n 's/^.*P17A_IMPORT //p' audit.log | LC_ALL=C sort -u | \
  grep -Fxv 'Zeta23.ExceptionalZero.ProbeGramNegativity' > source-import-closure.txt
test "$(wc -l < source-import-closure.txt)" -eq 4637
sha256sum --check <<'SHA'
abd757b18721dafe3a655303a2859a4d6cd28d799d73945ae2e8c4e39222150d  audit.log
69f16f0a20249e53723cd03c6bfbe707f4d3199e03a292c277a62d4357ce782c  theorem-receipt.txt
3a025a111930b2e5948ddea1aa0bffac6898e3fd7260c47c6b6cabd636c82ebd  source-import-closure.txt
SHA
```

The archive's `ZeroSide.lean` compilation emitted four deprecation warnings
for `Set.mem_setOf_eq`. Both wrapper runs completed with no warnings.

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/ExceptionalZero/ProbeGramNegativity.lean
