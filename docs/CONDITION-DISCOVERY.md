# Find and apply a convergence condition

For which integer pairs does a weighted shift on a direct sum have a filtered inverse? The
[two-state example](../companions/solver/examples/composition/parametric.json) alternates two weights
$a,b$ while sending level $n$ to $2n+1$. Every orbit stops exactly when $ab=0$. Otherwise a single
impulse already needs infinite support. In the product the strict increase makes each output
coordinate a finite sum, so there is no restriction on the weights.

## Reproduce the result

Use Python 3.12 and the matching solver. No Python dependencies are required for these checks.

```sh
cargo build --release --locked --manifest-path companions/mcp/native/Cargo.toml --bin encabulator-solver
solver="${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
tool=companions/discovery/composition.py
q=companions/solver/examples/composition/parametric.json
work=$(mktemp -d)
python3 -IBS "$tool" solve --request "$q" --solver "$solver" --out "$work/result"
python3 -IBS "$tool" check --request "$q" --proof "$work/result/proof.json"
printf '%s\n' '{"a":0,"b":7}' > "$work/point.json"
python3 -IBS "$tool" specialize --request "$q" --proof "$work/result/proof.json" \
  --assignment "$work/point.json"
```

Look for `instance.status=satisfied`. Replace the point with `{"a":2,"b":7}` to get `refuted`.
An assignment outside a merely sufficient region returns `open`. For a supported formal request,
set `objective.formal=true` before planning and give solve, check and specialize
`--lean /absolute/path/to/lean`. Use the [pinned compiler](BOARDMAN-LEAN.md).
The verifier renders a fresh statement, checks its declarations and compares the receipt.
It never compiles source supplied by a caller.

On MCP use `--profile solver-composition` and call `engine_status` with
`{"guide":"condition:parametric"}`. Keep the request. Pass it to `composition_plan` and
`composition_solve`, then send the original request and the returned proof back with
`action="check"`. A checker-only installation can do the last step. Formal solve and review
run offline. The `condition:` names below are also [standalone requests](../companions/solver/examples/conditions).

## What the proof says

| Example | Check | Exact scope |
|---|---|---|
| `whole_limit` | Select `boardman_whole_limit_v1` on the actual limit, checking exactness, zero colimit and zero derived cycles | Sufficient for strong convergence to that limit. The W diagnostic can remain nonzero. Forced 8.2 and 8.13 retain their own premises. |
| `transient` | Follow the successor on 1–32 states with a positive integral affine level map per state | On the direct sum each directed cycle must lose an edge. A transient zero cannot kill a live cycle. On the product the inverse exists for all weights. |
| `torsion` | Analyze the block $D$ with rows $(A,A)$ and $(A,A+2I)$, filtered equivalent to $\mathrm{diag}(A,2I)$ | Even a successful pivot leaves repeated 2-torsion. The sum is incomplete and the product is complete. |
| `block_n`, `block_nn` | Take determinants on every infinite residue class after a finite head | On a sum every positive power of $n$ must have zero coefficient and the constant must be a unit. The two examples give $a=b$ versus $a=b=0$, both with $c=\pm1$. The product has no such restriction. Head groups remain part of the target. |
| `shear_squares`, `shear_finite` | Check the image for each stage or a product-difference obstruction after the last zero | The square cutoff is the first square at least $n$, plus one. With a last zero, alternating values force $3y+1$ to be divisible by every power of four. Equal ranks alone say nothing about image stabilization. |
| `affine` | Check every coefficient of $D(u)B(u)=0$, then an integral kernel basis and lifts | Sufficient for exactness of these free integral maps on the submitted region. Failure to find a lift does not decide exactness. |
| `crossing` | Check a strictly decreasing nonnegative potential on the supplied graph | A bound on chains in that graph. Coverage of the actual differentials remains an obligation. A cycle leaves this search open. |

The condition objective binds the ring, filtration, target, assembly and order of quantifiers.
Use at most eight distinct integer parameters, four for affine pairs. The level variable `n` is reserved.
A polynomial is an integer or a list of at most 16 terms `[coefficient,[factors...]]`, with up to eight
factors per term. Repeated names denote the same variable. Coefficients have absolute value at most
one million. The determinant routine supports up to 16 head levels and eight tail matrices of common
size at most six. For affine maps give constant and successive linear coefficients as row-major
matrices, up to four rows and columns. Assembly is `product` except that shifts and polynomial blocks
also allow `sum`. The current family arithmetic uses at most 63 magnitude bits.

The output formula is a conjunction of zero and unit tests. An empty conjunction holds everywhere.
An `empty` verdict proves that no assignment works. Either can fulfill a request to *discover* the
condition. Inspect `equivalence`, the assignments and outstanding obligations separately. A failed
witness search or exhausted allowance leaves the question open. No global minimality is claimed.

The [Rust producer](../companions/solver/src/conditions/mod.rs) and [independent reviewer](../verification/check_composition_conditions.py)
use different algorithms for cycle detection, determinants and integral lifting. The shift and shear
laws have generated Lean instances. Polynomial, affine and crossing certificates are computational.
Other all-index inputs require [graded comparison proofs](BOARDMAN-LEAN.md) in Lean, including
the target comparison and support laws. No arbitrary program, finite prefix or theorem name can
supply those premises.

## Regression panels

Run `python3 -IBS companions/solver/tests/test_conditions.py "$solver" /absolute/path/to/lean` for the
new families and formal controls. Run `python3 -IBS verification/measurements/pr64/closure.py` separately
for the original 48 questions. Only those exact archived proof digests retain the old checker and
registry identities. Every node and conclusion is checked anew.
