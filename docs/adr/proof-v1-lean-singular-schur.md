# Lean replay of a singular Schur witness

The proof-v1 `singularSchurWitness` rule accepts a real symmetric matrix with a
one-coordinate shell, a nonnegative predecessor LDL factorization, a kernel
vector with nonzero shell coupling, and a scale giving negative energy.
The [Lean bridge](../../companions/proof-runtime/lean/EncabulatorSingularSchur.lean)
uses the original matrix coordinates. Pad the predecessor kernel vector with a
zero to obtain $k$, and write $e$ for the final coordinate vector. The consumer
checks the following identities using the exact rational data.

- The top-left principal block reconstructed from the independent target is
  $L D L^T$, with nonnegative diagonal entries, and is positive semidefinite.
- $A k = c e$, with $c\ne0$, $k^T e=0$ and $e^T e=1$.
- The target direction is $w=s k+e$. Symmetry gives
  $w^T A w=e^T A e+2sc$. Lean checks its equality to the target energy and
  its strict negativity.

The same Lean target definition serves both the signed Gram and singular Schur
routes. The caller supplies the matrix, witness and value independently. The
constructor's kernel and scale enter the generated proof, where Lean checks
the derived coordinates. The reference case has predecessor rank one, kernel
$(1,-1)$, scale $-2$, and energy $-1$ for the full three-dimensional matrix.

The upstream [one-shell classification](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound3/KernelSafeSchur.lean)
uses the orthogonal projection onto the predecessor kernel. This finite witness
may use any supplied kernel vector with nonzero coupling. Its proof uses the
pinned Mathlib dot-product identity recorded in the manifest.

With the project's [pinned Lean and Mathlib environment](proof-v1-lean-adapter.md#replay-the-two-reference-instances),
run the following command using a fresh output directory.

```sh
node verification/replay_lean_adapter.mjs --singular-schur /path/to/pinned-mathlib4 /path/to/new-output
```

The [receipt](../../verification/lean_singular_schur_instance_receipt.json)
and [kernel report](../../verification/lean_instance_reports/singular-schur-receipt.txt)
record the reference instance. Archival checks attest the specific generated
source and report. Release qualification and implementation refinement each
require separate evidence.
