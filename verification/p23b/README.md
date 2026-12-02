# P23b signed spectral and Abel source replay

Source admission uses archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf`
and tree `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. The exact
[SignedSpectral.lean][source] Git blob is
`49dc7871c16c1b00b387e68ad1ee48183efa1015`. [Paper XIX v0.2][paper], Git
blob `4d27c9c70d691179526e22c70ec6027ab4d04ec7`, §3 gives the grouped real
resolvent expansion and Remark 3.6 states its derivative at a regular shift.
The production operations take supplied rational atoms. Paper XIX §§4–6
cover richer spectral concepts and give context for the limits of these
finite evaluations.

| Lean declaration in `Zeta23.OPICARound4` | Audited statement |
| --- | --- |
| `signed_response_hasDerivAt` | Finite real signed residues, with every supplied pole avoided. |
| `resolvent_kernel_unit_interval` | The gap-scaled kernel lies in `[0, 1]` below a lower bound for the supplied poles. |
| `signed_kernel_upper`, `signed_resolvent_upper` | Signed kernel sum bounded by half the total variation plus half the signed mass. |
| `signed_response_lt_one_of_budget` | A strict positive-mass budget below the gap certifies a response below one. |
| `signed_prefix_abel` | Finite identity with prefix `P_j = Σ_{i<j} r_i` and explicit endpoint `P_n k_n`. |
| `signed_prefix_nonnegative` | Nonnegative prefixes, adjacent decreases, and nonnegative terminal value imply a nonnegative direct pairing. |

[P23bAudit.lean](P23bAudit.lean) proves that the upper budget in the Lean
statement is the sum of positive parts and that grouping equal poles by
signed addition preserves the finite response and derivative on their
common domain. Exact rational specialization uses the ordered embedding
into the reals.

The pinned source compiled with Lean `4.33.0-rc2` on
`x86_64-unknown-linux-gnu`, compiler commit
`d8b18978322de05a8f3dba51ef03cf5461676c17`, against the archive Lake lock.
The compiler emitted one style warning in the pinned source. The default
and `--trust=0` wrapper receipts match byte-for-byte, with SHA-256
`42984b404f54ee89e628e377a42c2cad75a6f0ec4a9170a3129709aaef73faf7`.
The [receipt](theorem-receipt.txt) records `propext`, `Classical.choice`, and
`Quot.sound` for each checked declaration.

## Replay

Use the [P18a replay setup](../p18a/source.md#fresh-compiler-evidence) to
validate the pinned archive tree, Lean compiler, and dependency commits.
From this directory, set `P23B_ARCHIVE` to the archive checkout,
`P23B_MATHLIB` to the matching compiled Mathlib checkout, and put the pinned
Lean executable on `PATH`. The Mathlib cache must include
`Mathlib.Analysis.InnerProductSpace.Spectrum`,
`Mathlib.Analysis.Calculus.Deriv.Inv`, `Mathlib.Analysis.Calculus.Deriv.Add`,
and `Mathlib.Tactic`.

```bash
set -euo pipefail
bundle=$(pwd)
archive=$(realpath "${P23B_ARCHIVE:?set the pinned Zeta23 checkout path}")
mathlib=$(realpath "${P23B_MATHLIB:?set the pinned compiled Mathlib checkout path}")
work=$(mktemp -d)
pin=24895bed922d8a24ed8937c1cac56547260d4ddf
src=Zeta23/OPICARound4/SignedSpectral
mkdir -p "$work/$(dirname "$src")"
git -C "$archive" show "$pin:$src.lean" > "$work/$src.lean"
test "$(git hash-object "$work/$src.lean")" = 49dc7871c16c1b00b387e68ad1ee48183efa1015
cp "$bundle/P23bAudit.lean" "$work/"
paths=$(find "$mathlib/.lake/packages" -path '*/.lake/build/lib/lean' -type d | LC_ALL=C sort | paste -sd:)
export LEAN_PATH="$work:$mathlib/.lake/build/lib/lean:$paths"
cd "$work"
options=(-Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000 "--root=$work")
lean "${options[@]}" -o "$src.olean" "$src.lean"
lean "${options[@]}" P23bAudit.lean > audit.log
lean --trust=0 "${options[@]}" P23bAudit.lean > audit-trust-zero.log
cmp audit.log audit-trust-zero.log
cmp audit.log "$bundle/theorem-receipt.txt"
```

Run `cargo test --locked --test signed_spectral_abel` from the repository
root. Production grouping is compared against an independent ordered map.
Response and derivative are compared with an expanded rational function and
its symbolic quotient derivative. The Abel formula is compared with direct
scaled-integer dot products including negative kernels and residues. The
fixtures also cover the strict gap boundary, zero groups, large exact pole
ordering, near-pole cancellation, and checked overflow.

[source]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/SignedSpectral.lean
[paper]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIX_Grouped_Signed_Spectral_Residues_Source_Visibility_2026-10-29_v0_2_PROOFREAD.pdf
