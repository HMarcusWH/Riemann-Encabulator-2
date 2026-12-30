# Primary Lean source audit

Twelve upstream declarations cover the primary anchors that previously lacked an audit at the exact revision.
The audit reads the three Git blobs from [zeta-23-lean at d649f57](https://github.com/HMarcusWH/zeta-23-lean/tree/d649f57310bb05a306d3d488ba019e4ab45b0b20)
and checks their identities against the [theorem map](../../theorem_map.json).
It compiles the modules with Lean 4.33.0-rc2 and then with `--trust=0`.
Both runs must reproduce the same [declarations and axiom lists](axioms.txt) in order.
The [registry](../../lean_source_receipts.json) records the source identity and expected axioms of every declaration.

## Reproduction

Use a fresh [Mathlib checkout](https://github.com/leanprover-community/mathlib4/tree/51e6992efd06126df61a496bebf8f49482a4e129)
with the eight locked dependencies. Use the same compiler as its toolchain file.
Set `RE2` and `ZETA` to the absolute repository paths. The latter must contain the pinned objects.
Run these commands from Mathlib.

```sh
lake exe cache get Mathlib.Data.Matrix.Mul Mathlib.Data.Real.Basic Mathlib.Algebra.Order.Chebyshev  Mathlib.Tactic.Positivity Mathlib.Tactic.Linarith Mathlib.Tactic.NormNum Mathlib.Tactic.Abel  Mathlib.Tactic.Ring Mathlib.Algebra.BigOperators.Ring.Finset Mathlib.Algebra.Order.BigOperators.Group.Finset
lake env python3 -IB "$RE2/verification/source_audits/alpha13/replay.py" --zeta "$ZETA" --mathlib .
```

From RE2 run `python3 -B verification/lean_registry.py --output target/lean-registry.json`.
Each contract reports the identities of its primary sources and any missing exact matches.
An exact source audit checks the upstream declaration and its axioms. The relation field and separate implementation
evidence still govern the contract. No Rust refinement or new instance-level theorem follows from this audit.
