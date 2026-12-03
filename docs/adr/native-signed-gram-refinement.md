# Refinement of the native signed Gram scalar check

The `negativeQuadraticForm` branch in the Rust proof verifier computes the
quadratic energy `e` and the proposed positive magnitude `m = c d²`. It
passes their canonical rational representations to
`companions/proof-verifier/src/gram_energy.rs`. The checked theorem for
this decision is

\[
  \forall e,m:\mathbb Q,\qquad
  \mathrm{accepts}(e,m)=\mathrm{true}
  \quad\Longleftrightarrow\quad e<0\ \land\ e=-m.
\]

Both numerator signs, the unsigned numerator magnitudes and the two
positive denominators are compared directly. This small, loop-free leaf
has no arithmetic whose result can overflow. It introduces no rational
allocation. Earlier bounded parsing, multiplication and dot products may
return a resource error before the decision is reached.

## What is kernel checked

`verification/check_lean_rust_gram.py` reads the whole shipped Rust leaf.
Its translation accepts exactly the declared imports and signature, pure
component projections, same-domain equality, and Boolean conjunction.
It maps the two rational parameters to Lean's reduced `Rat` representation
and emits the comparisons in source order. The proof in
`verification/lean/refinement/GramEnergyProof.lean` checks both directions
for every pair of canonical rationals. A check on the Rust call site binds
the extraction to the energy and magnitude used by the normal rule branch.
Four altered Rust functions translate to Lean counterexamples covering
each of the two signs, the magnitude comparison, and the denominator
comparison. Unsupported syntax fails translation.

## Assumptions of the translation

The represented value uses the reduced numerator and positive denominator
of `num-rational 0.4.2`. The model treats numerator sign, unsigned magnitude
and equality on the positive denominator as their mathematical counterparts
in `num-bigint 0.4.6`. The check enforces the locked package versions and
registry checksums. The trusted boundary includes those projections and
comparisons, the small translator, the Rust compiler and Lean's kernel.
Rust evaluation of pure Boolean conjunction short-circuits and has the
same truth value as the translated Boolean conjunction. This pilot uses a
closed expression grammar in place of a general Rust frontend.

The theorem's inputs begin after exact arithmetic has supplied two valid
canonical rationals. The parser, arithmetic backend, dot product, DAG,
and executable compilation each retain their own assurance obligations.
The existing Lean proof of signed Gram semantics and its concrete instance
checks remain separate evidence.

## Replay

```sh
python3 -B -I verification/check_lean_rust_gram.py /tmp/native-gram-replay
```

Use the pinned Lean 4.33.0-rc2 compiler at revision
`d8b18978322de05a8f3dba51ef03cf5461676c17`. The checker uses only Lean's
standard library and runs with trust zero. It records the Rust source,
lockfile, translator, generated definition, independent proof and control
hashes alongside the axiom report in `receipt.json`. The hosted Lean
workflow retains this directory with the exact revision's other evidence.
