# P22a moment basis, metric and source evidence

The source archive is commit `24895bed922d8a24ed8937c1cac56547260d4ddf`, tree
`8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. Exact blob hashes were checked
before auditing these statements and the Paper XXVIII fixture.

| Pinned source | Git blob | Finite material reviewed |
| --- | --- | --- |
| [Paper XXVIII v0.2][xxviii] | `59bb224968252e0b572d856d713c7f6482271058` | §§3–4 chart, parity moment constraints, norm transport, exact sequence and center section. §10.3 and Appendix C exact K=5 Gram. |
| [Paper XXXI v0.3.1][xxxi] | `5c47431e964e5013f16786674ea82cb2ccce270d` | §2 physical norm and the full Gram in nonorthogonal coordinates. |
| [MomentSliceCoordinates.lean][coordinates] | `f99044a3e42168395d13272c4a6c720044dddaa7` | `fixedEvenMomentSeed`, `fixedOddMomentSeed`, their membership statements, `fixedSeedGram_re_ge`, `fixedSeedGram_re_le`, and native chart normalization. |
| [ParityMomentBridge.lean][bridge] | `acecc7d2cd78bf2178c67b03019de40fcb2eab79` | `centeredMoment_shift`, `oddToEvenMomentShift_injective`, `oddToEvenMomentShift_range_eq_center_ker`, `evenMomentCenterEval_surjective`, `fixedMomentParityShortExact`, and `centeredMomentShift_fixedSeedDiagonal`. The namespace is `Zeta23.OPICARound4.ArithmeticFrontier` in both files. |

The finite implementation uses exact rational coefficients and supplied
positive `beta`. The source declares complex carrier spaces, and its
normalization depends on an actual aperture. The source definitions and
proof bodies were inspected. The [native audit wrapper](NativeMomentAudit.lean)
was replayed against the pinned archive and locked Mathlib after completing
the shared 567-module import closure. The default and trust-zero
[native receipts](native-theorem-receipt.txt) are byte-identical with SHA-256
`824f375d4053a63afe18a278791064c225cad7a43ca11cd5b39cf14b70237fb8`.
All 12 declarations depend on `propext`, `Classical.choice` and `Quot.sound`.
The receipt establishes the types and axioms of the pinned native statements.
Independent review of their specialization and the complete production
candidate remains pending.

## Local formulas and arithmetic replay

[FiniteMomentAudit.lean](FiniteMomentAudit.lean) checks the finite diagonal
moment transport, center-zero inverse of the scalar index shift,
reproduction of the four moment monomials at squared anchors `1, 4, 9, 16`,
and chart norm weight inequalities. The local proof compiled at default
trust and with `--trust=0` using Lean `4.33.0-rc2` on `x86_64-unknown-linux-gnu`,
compiler commit `d8b18978322de05a8f3dba51ef03cf5461676c17`, and the pinned
Mathlib package lock. The [local receipts](local-theorem-receipt.txt) are
byte-identical with SHA-256
`b85d7186bd101e93ec3de78304e2f9d0cc4d64d918bc9420b195e7449c9c8662`.
They cover these local formulas over real numbers, which specialize through
the rational embedding. The independent Rust tests cover the algorithms.

Run `cargo test --locked --test moment_metric` from the repository root.
The test independently row-reduces the four moment constraints at each
cutoff `0..=20`, checks centered parity and direct moments for all 289
columns, and compares the sparse compressed forms with dense contractions.
The rectangular adjoint has an independently computed exact matrix and a
nontrivial original-pairing check. Both the equality and failure case of an
exact whole-slice physical lower bound are exercised.

The XXVIII fixture uses `K = 5`, the even center section `e` in (27), and the
odd seed `v` in (73). The test first recovers their original coordinates,
then computes `t = T v`. In the production even order `[e, u]`, the paper
frame is `[5u, e]`. Tests compare all three Gram entries and determinant
against (74)–(77) at five distinct positive rational values of `beta`,
sufficient to determine these degree-at-most-four polynomials. The chart
is applied once. The manuscript's separate aperture experiments use
transcendental `beta` and are outside this algebraic reproduction.

For the local Lean audit, validate the toolchain and Mathlib dependency
commits using the [P18a setup](../p18a/source.md#fresh-compiler-evidence).
With the pinned compiler on `PATH` and `P22A_MATHLIB` set to the compiled
Mathlib tree, run from this directory.

```bash
set -euo pipefail
mathlib=$(realpath "${P22A_MATHLIB:?set the pinned compiled Mathlib checkout path}")
paths=$(find "$mathlib/.lake/packages" -path '*/.lake/build/lib/lean' -type d | LC_ALL=C sort | paste -sd:)
export LEAN_PATH="$mathlib/.lake/build/lib/lean:$paths"
work=$(mktemp -d)
options=(-Dpp.unicode.fun=true -DrelaxedAutoImplicit=false -DmaxHeartbeats=800000)
lean "${options[@]}" FiniteMomentAudit.lean > "$work/default.txt"
lean --trust=0 "${options[@]}" FiniteMomentAudit.lean > "$work/trust-zero.txt"
cmp "$work/default.txt" "$work/trust-zero.txt"
cmp "$work/default.txt" local-theorem-receipt.txt
```

To reproduce the native proof receipt, use the same locked Lean and dependencies
from the pinned archive and build `Zeta23.OPICARound5.ParityMomentBridge`,
then run `lake env lean` on the native wrapper at default trust and with
`--trust=0`. Compare the resulting exact types and transitive axioms with the
receipt above.

[xxviii]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/Paper_XXVIII_Exact_Moment_Slice_Parity_Sequences_Cofinal_RH_Criteria_v0_2_PROOFREAD.pdf
[xxxi]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-29/Paper_XXXI_Both_Parity_Power_Comparison_Cofinal_Moment_Slice_Closure_v0_3_1_PROOFREAD.pdf
[coordinates]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/MomentSliceCoordinates.lean
[bridge]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound5/ParityMomentBridge.lean
