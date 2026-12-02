# X14 finite half-aperture and structured-minor evidence

The source archive is commit `24895bed922d8a24ed8937c1cac56547260d4ddf`, tree
`8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. Exact blobs were verified for
[Paper A25][a25] and the three [Lean source files][filtered] below.

| Pinned source | Git blob | Finite material |
| --- | --- | --- |
| [A25, Exact parity inertia and moment filtration][a25] | `91c8d1d06f2453383fd05deff7d7945869d9f6b9` | Definition 4.5, Theorem 4.6, Lemmas 5.1, 5.4 and 9.4. |
| [SourceMomentFilteredInertia.lean][filtered] | `ca5e5382585722fa6106569e2c2bd0370420d584` | `evenFilteredCarrier_sourceHalf_split`, `oddFilteredCarrier_sourceHalf_split`. |
| [CanonicalAndreiefInertia.lean][andreief] | `6f8ce9984f1745f97bfca613cf24ef31a63f4178` | `jacobi_alternating_split`, with the continuous integral identity kept in the source context. |
| [CanonicalCenteredIndexPoincare.lean][poincare] | `978bdb9640417df8d076693343a815da3ed42710` | `sum_normSq_le_four_mul`, `sum_normSq_lt_four_mul` for zero-sum centered coefficients. |

The [fresh Lean wrapper](X14Audit.lean) ran against the locally rebuilt
pinned source closure. Its default and zero-trust [receipts](theorem-receipt.txt)
match byte for byte. The six selected native declarations report
`propext`, `Classical.choice` and `Quot.sound`.
The implemented Cauchy–Binet identity is the classical finite matrix
identity for `Cᵀ diag(w) C`; the second determinant on a selected row
set is multiplied by the product of those row weights. It preserves
signed weights. The continuous Andréief argument requires integration
hypotheses and has no finite sampling counterpart here.

For Jacobi, whenever every leading minor is nonzero, the shared factor
has scalar pivots in original order. In the leading block of size `k+1`,
write `G = L diag(d) Lᵀ`. Then `v_k = D_k L^{-T} e_k` on that block and
`D_(k+1) = D_k d_k`. Therefore `G v_k = D_(k+1) e_k` on the leading block.
This identifies the adjugate column, proves triangular independence and
orthogonality to every earlier column, and gives energy `D_k D_(k+1)`.
The implementation checks that original block equation. Sign alternation
is an additional checked predicate, as in A25 Lemma 5.4.

In the real Poincaré specialization the zero sum gives the central value
as the negative off-center sum. Weighted Cauchy–Schwarz with weights
`n²−1/4` and exact reciprocal sum `4−4/(2K+1)` gives the bound and
strictness on nonzero inputs. The executable check uses the exact supplied
coefficients and squared norms. Its index map is distinct from the
half-aperture sign and the physical basis chart.

## Replay

Run from the Rust repository root. The native replay uses the
exact archive and cached Mathlib roots given in the [source review](../source_audits/V18_ADMISSION.md).

```bash
python3 -B verification/source_audits/replay_native_admission.py \
  --archive "$ENCABULATOR_PINNED_RESEARCH_CHECKOUT" \
  --mathlib "$ENCABULATOR_PINNED_MATHLIB" \
  --lean "$ENCABULATOR_PINNED_LEAN" --subset x14 \
  --output "$ENCABULATOR_X14_REPLAY_DIRECTORY"
cmp verification/x14/theorem-receipt.txt "$ENCABULATOR_X14_REPLAY_DIRECTORY/theorem-types-and-axioms.txt"
```

Replay the finite comparison separately.

```bash
python3 -B verification/x14_reference.py
python3 -BO verification/x14_reference.py
cargo test --locked --test structured_minors
cargo test --locked --release --test structured_minors
```

The [Fraction oracle](../x14_reference.py) uses repeated direct Laurent
convolution, permutation determinants, direct cofactor columns and exact
squared norm sums. The committed `69` cases in `tests/fixtures/x14_structured.tsv`
have SHA-256 `17b3efd88afced60429dc5df7670bcd485781d9d5c626ad6dd79c6139fa0b971`.
The production tests also compare verified filtered dimensions against X02,
check the signed and empty minor cases, and exercise bad leading minors,
capacity and exact work-limit rejection.

[a25]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Exact_Parity_Inertia_Moment_Filtration_Finite_Sign_Rigidity_Weil_CCM_2026-10-24_v0_2_PROOFREAD.pdf
[filtered]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/SourceMomentFilteredInertia.lean
[andreief]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/CanonicalAndreiefInertia.lean
[poincare]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/CanonicalCenteredIndexPoincare.lean
