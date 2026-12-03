# P18b finite conservation and calibration source replay

Source admission uses archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf`
and tree `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. The relevant paper is
[XXIX v0.2][paper], Git blob `e215aaa56ff5a643e6ffdcf20202dc9309575496`,
Theorem 3.2 and §§4–6. The native source uses the real density and the full
underlying dyadic width to define its center. Its removal uses the union of
targets and spent partners. The production API takes an exact supplied mass
and scalar counts or charges. These are the admitted finite parts.

| Pinned module | Git blob | Audited declarations |
| --- | --- | --- |
| [FiniteSelectorEnergy][selector] | `438b9f71480b92645c66ad49f113d33b738366ae` | `posSq_sub_le` for independently supplied valid heights |
| [ParityDeficitProduct][opposed] | `08c20e108596c26a77870d6099ef26dcca6dfc65` | `quadrant_remainder` for all real pairs |
| [RoughNodeCharges][charges] | `26e27912a46aebfa95a23fb468cfa2c8c6b10ebe` | `charge_sub_survivors` on a native finite set partition |
| [NativeCells][native] | `eb36685e6882ffce7e30ccbf0c545f2bafce6cf5` | `count_conservation`, `survivorCharge_eq_counts`, `deviation_difference`, `deviation_sum`, `weighted_deficit_transfer`, `native_energy_bracket` |
| [NativeFullTransfer][transfer] | `bfb7868535759aa48467b0346c42599a4a67d76e` | `native_raw_energy_upper` for positive polarity and native count heights |
| [TwoShellCalibration][calibration] | `16bf6c6e265c16069e02a1ba7df6d93537daff96` | `two_shell`, `weighted_finite` with nonnegative weights |

[P18bAudit.lean](P18bAudit.lean) independently derives centered conservation
and the weighted local transfer for either fixed polarity. These two derived
statements use scalar data and valid explicit heights. They specialize to
rational inputs by the ordered embedding of rationals into reals.

The six pinned modules compiled with Lean `4.33.0-rc2` on
`x86_64-unknown-linux-gnu`, compiler commit
`d8b18978322de05a8f3dba51ef03cf5461676c17`. All nine dependency checkouts
matched the archive Lake lock. The default and `--trust=0` wrapper receipts
matched byte-for-byte, with SHA-256
`19775656bd82a0fe34e94a114fee25927c8e000cd74cc56b1897d35330a7923a`.
Each declaration in the [receipt](theorem-receipt.txt) reports `propext`,
`Classical.choice`, and `Quot.sound`.

## Replay

Use the [P18a replay setup](../p18a/source.md#fresh-compiler-evidence) to
validate the pinned archive tree, Lean compiler, and dependency commits.
From this directory, set `P18B_ARCHIVE` to the archive checkout,
`P18B_MATHLIB` to the matching compiled Mathlib checkout, and put the pinned
Lean executable on `PATH`. The Mathlib cache must include
`Mathlib.NumberTheory.Chebyshev`.

```bash
set -euo pipefail
bundle=$(pwd)
archive=$(realpath "${P18B_ARCHIVE:?set the pinned Zeta23 checkout path}")
mathlib=$(realpath "${P18B_MATHLIB:?set the pinned compiled Mathlib checkout path}")
work=$(mktemp -d)
pin=24895bed922d8a24ed8937c1cac56547260d4ddf
src=Zeta23/OPICARound6/PrimeFactorPaths
test "$(git -C "$archive" rev-parse "$pin^{tree}")" = 8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2
mkdir -p "$work/$src"
cp "$bundle/P18bAudit.lean" "$work/"
paths=$(find "$mathlib/.lake/packages" -path '*/.lake/build/lib/lean' -type d | LC_ALL=C sort | paste -sd:)
export LEAN_PATH="$work:$mathlib/.lake/build/lib/lean:$paths"
cd "$work"
options=(-Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000 "--root=$work")
for spec in \
  FiniteSelectorEnergy:438b9f71480b92645c66ad49f113d33b738366ae \
  ParityDeficitProduct:08c20e108596c26a77870d6099ef26dcca6dfc65 \
  RoughNodeCharges:26e27912a46aebfa95a23fb468cfa2c8c6b10ebe \
  TwoShellCalibration:16bf6c6e265c16069e02a1ba7df6d93537daff96 \
  NativeCells:eb36685e6882ffce7e30ccbf0c545f2bafce6cf5 \
  NativeFullTransfer:bfb7868535759aa48467b0346c42599a4a67d76e; do
  module=${spec%%:*}
  path="$src/$module.lean"
  git -C "$archive" show "$pin:$path" > "$path"
  test "$(git hash-object "$path")" = "${spec#*:}"
  lean "${options[@]}" -o "$src/$module.olean" "$path"
done
lean "${options[@]}" P18bAudit.lean > audit.log
lean --trust=0 "${options[@]}" P18bAudit.lean > audit-trust-zero.log
cmp audit.log audit-trust-zero.log
cmp audit.log "$bundle/theorem-receipt.txt"
```

Run `cargo test --locked --test selector_transfer` from the repository root
for production comparisons against direct scaled-integer formulas. The tests
enumerate all signed and removed subsets for labeled populations of up to
five, use both fixed polarities, and independently expand the two-dimensional
calibration coordinates for rational grids.

[selector]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/FiniteSelectorEnergy.lean
[opposed]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/ParityDeficitProduct.lean
[charges]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/RoughNodeCharges.lean
[native]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/NativeCells.lean
[transfer]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/NativeFullTransfer.lean
[calibration]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/TwoShellCalibration.lean
[paper]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/Paper_XXIX_Signed_Mobius_Survivor_Energies_Opposed_Parity_Stopping_Covers_v0_2_PROOFREAD.pdf
