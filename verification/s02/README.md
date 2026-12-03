# S02 finite signed exchange and weight ledger evidence

The source archive is commit `24895bed922d8a24ed8937c1cac56547260d4ddf`, tree
`8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. Exact Git blobs were verified.

| Pinned source | Git blob | Finite material |
| --- | --- | --- |
| [A03 Paper XX][paper] | `2c0bad68898c18afbfd117bd1e728830662cdbce` | Theorems 3.1, 4.2, 4.3, and 5.2 identify the exchange swap, two channel energies, global constants, and inclusive threshold. |
| [SourceExchangeConcentration.lean][exchange] | `aefba2c8263538763d9c116847d9ace61cc51362` | `native_source_energy_eq_exchange_difference`, `native_source_mixed_concentration_bound`, `native_source_square_concentration_full`, `native_source_square_concentration_half`. |
| [NativeConcentrationBudget.lean][budget] | `f9229021e1b541c6f2f4ce08bb8803b90fd33909` | `native_prime_concentration_budget`, `native_prime_power_regime_partition`, `native_prime_concentration_budget_regime_fallback`. |

The native source uses Fourier window restrictions in a continuous shared
metric and determines the exact active prime history. The executable
finite specialization works with supplied rational matrices, exact checked
positive-definite metrics, and a complete declared finite inventory. The
[Lean wrapper](S02Audit.lean) ran against the locally rebuilt pinned
source closure. Its default and zero-trust [receipts](theorem-receipt.txt)
match byte for byte. Each selected native declaration reports
`propext`, `Classical.choice` and `Quot.sound`. The finite Rational128
correspondence is supported by the derivation below and exact executable
comparisons.

## Finite derivation

Stack the windows into the map `J`, and put the block metric `diag(W,W)`
on its codomain. Exchanging the two window components is an
isometry for that block metric. The energy of the sum or difference is
half its squared norm. Expanding yields `C_plus + C_minus = uᵀ C u` and
`C_plus − C_minus = uᵀ H u`. Cauchy–Schwarz for the stack gives
`|vᵀ H u|² <= (vᵀ C v) (uᵀ C u)`.

For `z = T u`, the exact equation `Gz = Hu` implies `zᵀGz = zᵀHu`.
The mixed bound and checked `C <= cG` give
`(zᵀGz)² <= c (zᵀGz) (uᵀ C u)`. The zero case is immediate, and in the
positive case division by the positive squared norm gives the required
upper bound. For a signed sum, the triangle inequality and weighted
Cauchy–Schwarz use the actual absolute weights in the two scalar budgets.
The operator application keeps signed weights in the right-hand side.

The old/late ledger concludes `sum w_i c_i <= late_mass + 2 old_mass`
from individually checked constants, actual label and threshold matching,
and nonnegative weights. Equality is late. Its domain extends to any
supplied finite rational coordinates and authenticates the supplied
inventory's completeness relative to that declared context.

## Replay

Run from the root of the Rust repository. The native replay uses the
exact archive and cached Mathlib roots given in the [source review](../source_audits/V18_ADMISSION.md).

```bash
python3 -B verification/source_audits/replay_native_admission.py \
  --archive "$ENCABULATOR_PINNED_RESEARCH_CHECKOUT" \
  --mathlib "$ENCABULATOR_PINNED_MATHLIB" \
  --lean "$ENCABULATOR_PINNED_LEAN" --subset s02 \
  --output "$ENCABULATOR_S02_REPLAY_DIRECTORY"
cmp verification/s02/theorem-receipt.txt "$ENCABULATOR_S02_REPLAY_DIRECTORY/theorem-types-and-axioms.txt"
```

Replay the finite comparison separately.

```bash
python3 -B verification/s02_reference.py
python3 -BO verification/s02_reference.py
cargo test --locked --test energy_exchange
cargo test --locked --release --test energy_exchange
```

The independent [Fraction reference](../s02_reference.py) constructs
complete `C` and `H` with dense products, verifies global 2×2 PSD by
actual determinants, evaluates the direct norm of each component, and
forms the inverse of the small source metric via its independent cofactor
formula. It checks signed aggregate actions in two non-diagonal SPD
metrics. The `32` fixtures in `tests/fixtures/s02_exchange.tsv` have
SHA-256 `4e015db29de4f494a8f41add3d2dc3294f6703fe0fa2a0b7a76168f21e20db3d`.
The old/late fixture independently checks threshold equality, the two
masses, the exact weighted concentration and its budget. The Rust controls
also reject a globally insufficient overlapping pair,
a residual with nonnegative diagonals and a negative direction, unequal
metrics at zero weight, bad/incomplete inventory, and negative constants
on a zero-dimensional domain.

[paper]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XX_Exact_Chebyshev_Discrepancy_Concentration_Source_Tests_2026-10-30_v0_2_PROOFREAD.pdf
[exchange]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/SourceExchangeConcentration.lean
[budget]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/NativeConcentrationBudget.lean
