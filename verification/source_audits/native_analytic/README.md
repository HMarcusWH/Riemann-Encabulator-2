# Finite analytic source replay

`registry.json` maps every mathematical output of the two validated-real adapters to a fully qualified Lean declaration and its source file. Each upstream file is identified by its Git blob at one immutable zeta-23-lean revision. The source definitions, hypotheses, native domains and right-endpoint conventions are recorded with the corresponding output.

The `Native analytic source replay` workflow verifies the exact Rust wire prefixes and rebuilds seven upstream modules using Lean 4.33.0-rc2 with kernel trust level zero. It checks every mapped declaration for unexpected axioms. The allowed axioms are Lean's `propext`, `Classical.choice` and `Quot.sound`. The artifact contains the generated Lean source, kernel output and JSON receipt with per-declaration axioms, exact source revision and SHA-256 digests. Source and Mathlib checkouts and Mathlib dependency revisions are checked before the hosted run issues its receipt.

Three additional theorems in `Audit.lean` derive the arithmetic normalization of the literal ramp, the pointwise Bernoulli bound `|B3| ≤ 1/8` and the resulting scaled integral radius `s(s+1)x^(-s-2)/48` for positive real parameters. The integral bound preserves the signed endpoint as a separate exact term. The registry also pins the upstream independent Euler–Maclaurin consumer and its archived axiom log for the inclusive endpoint jump.

The pinned explicit-formula file identifies the relation to the infinite zero and archimedean sums. Those sums are outside the finite native evaluator and its kernel targets. Native parsing, checked arithmetic and outward rounding are covered by the Rust package tests. A machine-checked proof relating Rust execution to the Lean functions remains open.

From the repository root, an existing checkout of the pinned Zeta sources suffices for the source checks. For a full replay use the pinned Mathlib checkout and toolchain with the required modules in its cache.

```sh
audit="$PWD/verification/source_audits/native_analytic/audit.py"
zeta=/absolute/path/to/zeta-23-lean
mathlib=/absolute/path/to/mathlib4
work=/absolute/path/to/new-replay-directory
python3 -B -I "$audit" check --upstream "$zeta"
python3 -B -I "$audit" cache --upstream "$zeta" > "$work-imports.txt"
cd "$mathlib"
mapfile -t roots < "$work-imports.txt"
lake exe cache get "${roots[@]}"
lake env python3 -B -I "$audit" replay --upstream "$zeta" --mathlib "$mathlib" --work "$work"
```
