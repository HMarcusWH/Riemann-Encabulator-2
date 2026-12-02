# P18 proposed production scope

The proposed packages bind the actual wide-rational implementations in `selector`, `survivor`, and `calibration`. The finite statement, input domain, output and resource contracts are recorded in the [P18 specification](p18-selector-transfer-contract.md). P18a depends on the wide arithmetic package. P18b uses the same fixed polarity, bound type and checked selector arithmetic.

## Polarity and shared diagnostics

`Polarity::try_from` accepts `1` for `Positive` and `−1` for `Negative`. Other `i8` values return `Failure::Polarity`. Signed selector energy has a signed change with a nonnegative budget. Distance, opposed remainder, calibration, and transfer use nonnegative comparisons.

| Variant | Producer condition |
|---|---|
| `Shape` | Parallel finite inputs differ in length. |
| `Polarity` | The supplied signed selector code lies outside `{−1, 1}`. |
| `Height` | A supplied height is negative or fails to bound a required magnitude. |
| `NegativeWeight` | A nonnegative-weight operation receives a negative weight. |
| `CountConservation` | The supplied counts fail the original, removed and surviving partition. |
| `ChargeConservation` | A raw or removed charge fails its count's magnitude or parity test, or the charges fail their checked partition. |
| `Arithmetic(WideError)` | A required exact arithmetic operation or the signed range check fails. |

The diagnostics preserve the typed arithmetic error. The APIs return their result by value and take immutable source collections. Their finite operations use constant auxiliary storage. The scalar counts and charges characterize a supplied partition. Actual label coverage and nonreuse have separate population-ledger checks.

## Source and exact evidence

The P18a fragment maps the selector and opposed-sign formulas to the declarations authenticated in the [P18a source audit](../../verification/p18a/source.md). P18b uses the scalar conservation and transfer bridge and the two-shell residual theorems from the [P18b source audit](../../verification/p18b/README.md). The adapters preserve exact rational embedding, apply one polarity per family, retain local absolute removal costs, and use the supplied mass without clipping the center.

The [Fraction oracle](../../verification/p18_production_reference.py) independently evaluates the fixed production fixtures. The two Rust targets check the actual public functions and emit a marker only after comparing their complete result or typed failure. The seven [retained selector and transfer tests](../../tests/selector_transfer.rs) also exercise scaled-integer formulas, label partitions and capacity controls.

```bash
python3 -B verification/p18_production_reference.py
python3 -B -O verification/p18_production_reference.py
cargo test --locked --test p18a_production_reference --test p18b_production_reference --test selector_transfer -- --nocapture --test-threads=1
cargo test --locked --release --test p18a_production_reference --test p18b_production_reference --test selector_transfer -- --nocapture --test-threads=1
```

The cumulative Python reference lane calls `p18_production_reference.run(root)` once. The existing [selector and transfer recipe](../guide/algebra-certificates.md#compare-selected-energy-and-transfer) composes both packages and is mapped by P18b. A cumulative proposal includes the two fragments, their referenced bytes and the shared guide's single package-path owner.
