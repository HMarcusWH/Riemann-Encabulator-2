# P18a pinned Lean source audit

The audit covers the finite selector and opposed-sign statements identified in
master v1.8 §§8.1–8.2 and P18a. The archive commit is
`24895bed922d8a24ed8937c1cac56547260d4ddf`, tree
`8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. Both source blobs were
extracted from the pinned Git tree and hashed before compilation.

| Lean source module | Git blob |
| --- | --- |
| [FiniteSelectorEnergy][selector] | `438b9f71480b92645c66ad49f113d33b738366ae` |
| [ParityDeficitProduct][opposed] | `08c20e108596c26a77870d6099ef26dcca6dfc65` |

| Declaration | Audited specialization |
| --- | --- |
| `posSq_sub_le` | Both input magnitudes are bounded by the supplied height. The bound is on the absolute change in squared positive-part energy. |
| `signed_weight_energy_comparison` | A common polarity of absolute value one, varying valid heights and arbitrary signed weights. The error budget uses absolute weights. |
| `weighted_energy_comparison` | The energy comparison with nonnegative weights, where the budget uses the weights themselves. |
| `weighted_sq_distance_le` | Nonnegative weights and a common polarity of absolute value one. The contracted quantity is the squared distance between selected values. |
| `quadrant_remainder` | With charge `e − o` and discrepancy `e + o`, the one-sided squared energy minus the opposed product is in `[0, (e + o)²]`. This holds for all real pairs. |
| `weighted_absolute_remainder` | The finite sum of absolute remainders is bounded by the weighted squared discrepancies under nonnegative weights. |
| `forced_coefficient` | A coefficient satisfying the universal remainder bound equals four. The source proof specializes to `(1, −1)`. |

Exact rational inputs specialize the real statements through the ordered
embedding of rationals into reals. Both finite comparisons use one shared
polarity per sum. Polarity reversal for the opposed product swaps `e` and
`o`, negating the charge while preserving the discrepancy.

The [audit wrapper](P18aAudit.lean) also proves a local derived statement,
`P18aAudit.opposed_product_eq`. It identifies the opposed product with the
positive part of the one-sided charge square minus the discrepancy square.
In the opposed quadrant the difference of squares gives the product
directly. In the other cases the product vanishes and the pinned remainder
bound says the square difference is nonpositive.

## Fresh compiler evidence

Both pinned modules compiled in a new temporary directory using Lean
`4.33.0-rc2`, compiler commit `d8b18978322de05a8f3dba51ef03cf5461676c17`,
on `x86_64-unknown-linux-gnu`. The Mathlib checkout and its eight package
checkout commits matched the [archive Lake lock][lock]. The replay used
existing compiled Mathlib dependencies and wrote no shared cache files.

The wrapper ran at default trust and with `--trust=0`. Both exited zero,
and the [compiler receipts](theorem-receipt.txt) matched byte-for-byte.
The seven pinned declarations and one local derived declaration each report
exactly `propext`, `Classical.choice` and `Quot.sound`. The receipt SHA-256
is `bf4984ce9eda085610067559bdea5f114315d48e07459ad91d290379a5fd6fd1`.

For replay, use an archive checkout containing both pinned blobs and the
matching Lean executable and compiled Mathlib checkout. The [P16b.2 replay
setup](../source_audits/p16b2/README.md) describes the toolchain and cache.
Set `P18A_ARCHIVE` and `P18A_MATHLIB` to the respective absolute paths and
prepend the pinned compiler's `bin` to `PATH`. Run from this directory.

```bash
set -euo pipefail
bundle=$(pwd)
archive=$(realpath "${P18A_ARCHIVE:?set the pinned Zeta23 checkout path}")
mathlib=$(realpath "${P18A_MATHLIB:?set the pinned compiled Mathlib checkout path}")
work=$(mktemp -d)
pin=24895bed922d8a24ed8937c1cac56547260d4ddf
src=Zeta23/OPICARound6/PrimeFactorPaths
test "$(git -C "$archive" rev-parse "$pin^{tree}")" = 8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2
git -C "$archive" show "$pin:lake-manifest.json" > "$work/lake-lock.json"
python3 - "$work/lake-lock.json" "$mathlib" <<'PY'
import json
from pathlib import Path
from subprocess import check_output
from sys import argv

lock = json.loads(Path(argv[1]).read_bytes())
mathlib = Path(argv[2])
for item in lock["packages"]:
    name = item["name"]
    path = mathlib if name == "mathlib" else mathlib / ".lake" / "packages" / name
    actual = check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()
    if actual != item["rev"]:
        raise SystemExit(f"{name} checkout differs from the archive Lake lock")
PY
lean --version | grep -F 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
mkdir -p "$work/$src"
cp "$bundle/P18aAudit.lean" "$work/"
paths=$(find "$mathlib/.lake/packages" -path '*/.lake/build/lib/lean' -type d | LC_ALL=C sort | paste -sd:)
export LEAN_PATH="$work:$mathlib/.lake/build/lib/lean:$paths"
cd "$work"
options=(-Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000 "--root=$work")
for spec in FiniteSelectorEnergy:438b9f71480b92645c66ad49f113d33b738366ae ParityDeficitProduct:08c20e108596c26a77870d6099ef26dcca6dfc65; do
  module=${spec%%:*}
  path="$src/$module.lean"
  git -C "$archive" show "$pin:$path" > "$path"
  test "$(git hash-object "$path")" = "${spec#*:}"
  lean "${options[@]}" -o "$src/$module.olean" "$path"
done
lean "${options[@]}" P18aAudit.lean > audit.log
lean --trust=0 "${options[@]}" P18aAudit.lean > audit-trust-zero.log
cmp audit.log audit-trust-zero.log
cmp audit.log "$bundle/theorem-receipt.txt"
```

This audit supports the proposed finite prototype. Rust behavior and source
admission have their own verification gates.

## Rust prototype replay

From the repository root, run `python3 -B verification/p18a/replay.py`.
The replay builds the existing locked package and standalone `no_std`
[selector](selector.rs) with Rust 1.85.1. Debug and optimized runs compare all
1,618 fixtures with the [unbounded rational reference](replay.py). The
prototype uses the existing bounded rational type. Unrepresentable required
intermediates return a typed arithmetic error.

The scalar change factors the difference of squares. The weighted remainder
compares magnitudes before squaring and applies weights before multiplication.
The fixtures cover cases where these choices preserve exact results with the
existing rational representation. The expected output SHA-256 is
`c606eec5216491376bcd320caa0b57629825fb2882aa5479f9277ffbaadb0905`.

[selector]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/FiniteSelectorEnergy.lean
[opposed]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/ParityDeficitProduct.lean
[lock]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/lake-manifest.json
