# Integral compression of filtered cochains

This guide covers `integral_schur`, which acts within each block of a complex. If the differential couples different periods, use [causal compression](CAUSAL-COMPRESSION.md). To work with relations or a periodic cyclic tower, see the [composition examples](SOLVER_COMPOSITION.md#compare-three-integral-questions).

A cancellation should remove a contractible pair without losing a class at any filtration level. For example, take the integral differential

$$
D=\begin{pmatrix}1&1\\1&3\end{pmatrix}.
$$

With the upper left entry as pivot, the residual map is multiplication by $2$. Its cokernel is $\mathbb Z/2$. For the right-hand side $(0,1)$ the row $(-1,1)$ annihilates both columns modulo two and takes value one on the right-hand side. Compression succeeds and image membership fails. The two results are independent.

The [example request](../companions/solver/examples/composition/integral_schur.json) repeats this complex for every $n\in\mathbb Z$, with source weights $(n,n)$ and target weights $(n,n+|n|+1)$. The delay has no common upper bound. See the [parity calculation](ZETA23-TRANSFER.md#the-unit-pivot-example) for the actual nonsplit transition.

## Run and replay

Use matching Rust and Python sources from the same checkout. This workflow needs no server.

```sh
export CARGO_TARGET_DIR="$PWD/target"
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml
solver="$CARGO_TARGET_DIR/release/encabulator-solver"
tool=companions/discovery/composition.py
request=companions/solver/examples/composition/integral_schur.json
work=$(mktemp -d)

"$solver" compose-plan --request "$request"
python3 -IB "$tool" expect --request "$request" --rule integral_schur_v1 \
  --strategy smith > "$work/expectation.json"
python3 -IB "$tool" solve --request "$request" --solver "$solver" --out "$work/case"
python3 -IB "$tool" check --request "$request" --expect "$work/expectation.json" \
  --proof "$work/case/proof.json"
```

Keep the original request and expectations independently. The final command runs without the producer. Read `conclusion.reduced` for the new weights and matrices. The three ordered nodes in `proof.json` carry the original Smith form and response, the contraction, then the transport result.

For kernel replay set `objective.formal` in the original question before construction. Pass the installed Lean 4.37.1 binary directly. The [translator](../verification/check_composition_schur.py) generates a fresh proof from validated integers and checked maps. It compares the rebuilt receipt to the supplied one. The verifier never executes source code from a certificate.

```sh
lean="$HOME/lean/bin/lean"
python3 -IB - "$request" > "$work/formal.json" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    q = json.load(f)
q["objective"]["formal"] = True
json.dump(q, sys.stdout)
PY
python3 -IB "$tool" solve --request "$work/formal.json" --solver "$solver" \
  --lean "$lean" --out "$work/checked"
python3 -IB "$tool" check --request "$work/formal.json" \
  --proof "$work/checked/proof.json" --lean "$lean"
```

### Through an MCP client

Start `encabulator-mcp --profile solver-composition` from a [matching installation](END_TO_END.md#check-a-solver-connection). Run the `compress_integral` prompt or make the following calls.

1. Call `engine_status` with `{"guide":"composition:integral_schur"}`. Its `arguments.request` is the same question as `examples.integral_schur` in `encabulator://composition/v1`. Save that question before planning.
2. Pass the guide's entire `arguments` to `composition_plan`. Check the original response, contraction and transport slots and any missing obligations.
3. Pass the same arguments to `composition_solve`. For a checked inline answer read `verification.conclusion`. In this example `cancelled=1`, `smith_diagonal=["1","2"]` and `image_member=false`. The reduction objective succeeds.
4. On an installation with the check action available, call `composition_solve` with `action="check"`, the saved `request` and the entire `proof`. The returned object should match the producer's `verification`. The reviewer can run without the native solver.

For a second test leave the coefficient matrix `[["2"]]` on its own, give both generators weight zero, set `index` and `pivot` to `null`, and use `rhs=["4"]`. This time the vector is in the image but there are no admissible cancellations. The [client tests](../companions/mcp/tests/test_schur_mcp.py) check both outcomes. For `objective.formal=true` keep the question unchanged and perform construction and review offline.

## Supply your own complex

Replace `objects.subject` in the example. The contract binds one cochain complex and one source degree per request. Basis order matters. Degree labels start at zero. For instance, this subject asks the engine to select the admissible pivots of a rectangular map.

```json
{
  "kind": "integral_schur",
  "ring": "Z",
  "weights": [[0, 0, 0], [0, 0]],
  "differentials": [[["2", "3", "4"], ["4", "6", "8"]]],
  "degree": 0,
  "pivot": null,
  "rhs": ["1", "2"],
  "index": null
}
```

No individual matrix entry is a unit. The combination $-2+3=1$ produces one Smith unit, leaving a zero map from rank two to rank one. Restricting the pool to `{"rows":[0],"columns":[0]}` leaves the factor two in place.

| Field | Meaning and bounds |
|---|---|
| `weights` | One row per free group, 2–16 groups, at most 128 generators per group and 384 generators overall. Empty groups are allowed. A generator lies in decreasing $F^s$ exactly when its weight is at least $s$. |
| `differentials` | One matrix from each group to the next. Target rows and source columns, with canonical decimal strings. The adjacent products must vanish. A zero target has no rows. A zero source has an empty row for each target coordinate. |
| `degree` | The source degree $j$ of the differential to compress. The engine changes the adjoining differentials as well. |
| `pivot` | `null` selects all coordinates. An explicit selection has equally long, nonempty lists of distinct row and column indices in the desired order. Selection limits the eligible submatrix. It does not force deletion. |
| `rhs` | `null` skips membership. Otherwise give a vector in degree $j+1$. The response solves or separates it in the original integer matrix. This is a question about a single block. |
| `index` | `null` means one finite complex. Otherwise choose `direct_sum`, `product` or `completion` in `assembly` and supply `linear` and `absolute` arrays shaped like `weights`. A coordinate then has weight $a+bn+c\lvert n\rvert$. The three coefficients are JSON integers of magnitude at most $10^9$. |

The arithmetic ceiling is the smaller of the request's `max_bits` and 4,096 bits. Large matrices may require the [larger offline budgets](SOLVER_COMPOSITION.md#limits-and-delivery). A formal run also depends on the kernel finishing within its resource limits. A budget stop has no mathematical verdict.

## Larger finite blocks and replay work

Keep all rows of a peeled core. Removing rows can change the Smith factors.
Use a full composition request with [integral Schur compression](../companions/solver/examples/composition/integral_schur.json)
or the [source-to-couple example](../companions/solver/examples/composition/contracted_convergence.json).
For the latter, replace `objects.problem.source` with the finite Schur subject, including `index: null`.
Use `encabulator-solver compose-solve --request request.json`. The separate
`integral-solve` command accepts a direct subject of one of the five integral provider kinds.

For the synthetic 31×27 one-pivot case in [the regression suite](../companions/solver/tests/test_schur_composition.py),
try `limits.construct_work` and `limits.replay_work` of 10,000,000 each offline.
Keep `limits.max_bits` at 4,096 and allow sufficient output space, for example
`limits.max_result_bytes` of 8,388,608. Costs depend on the filtration and the matrices.
Offline work limits can each reach 1,000,000,000. The MCP profile retains its smaller limits.

For two adjacent maps, supply all three groups in `weights` and both matrices in
`differentials`. Set `degree` to 0 or 1 to choose the map to compress. The regression
with ranks 37, 115 and 115 allows 200,000,000 construction units, 100,000,000 replay
units and 8 MiB of result space. Sparse replay skips zero products while charging
the same dense work bound.

An open result with `missing: ["budget"]` can contain a valid reduction in the checkpoint.
The five-node rule must also replay the source and reduced Smith sections at every
filtration jump and bind the remaining evidence. On a Schur interruption, inspect
`limit` on the interrupted trace event for `construct_work`, `replay_work` or `max_bits`.
A rejected charge leaves the last successful balance intact. Retrying from the checkpoint
counts prior work and rechecks the saved reduction. A fresh request starts with a fresh budget.
Independent Python replay has its own cost. A successful native candidate still needs review.

### Resume an interrupted composition

Using the shell variables from [Run and replay](#run-and-replay), lower the example's
construction budget to force a stop. Save the `encabulator/composition-resume-v1`
receipt from standard output separately from the case directory. Resume with the
original, higher budget and check the new proof.

```sh
python3 -IB - "$request" > "$work/low.json" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    q = json.load(f)
q["limits"]["construct_work"] = 1
json.dump(q, sys.stdout)
PY
python3 -IB "$tool" solve --request "$work/low.json" --solver "$solver" \
  --out "$work/open" > "$work/receipt.json"
python3 -IB "$tool" resume --case "$work/open" --receipt "$work/receipt.json" \
  --request "$request" --solver "$solver" --out "$work/resumed"
python3 -IB "$tool" check --request "$request" --proof "$work/resumed/proof.json"
```

Only `limits` may change. Use a fresh output directory and the same checker version.
The checkpoint carries work already spent and any completed leaves. An interrupted
Smith calculation with no completed leaf starts again within the remaining budget.

## How to read the result

- `objective_met` means that at least one pair was cancelled. A checked result with zero pairs records the basis change and retained complex. This does not exclude other reductions outside that pool or grammar.
- `image_member` reports the separate right-hand side question, or `null` when omitted. A negative response supplies a row and modulus. Modulus zero denotes exact annihilation and detects a free obstruction.
- `smith_diagonal` lists the nonzero invariant factors of the original selected differential. The Smith form of one map need not compute the homology of a longer complex.
- `transport` records isomorphisms for the source and retained complex. A claim of strong convergence also needs a designated target, the conditional convergence hypotheses and vanishing of the relevant obstructions. The reduction alone makes no such claim.

## What the proof checks

For every nonzero entry the difference in output and input weights must be nonnegative on both integer rays. With differences $\Delta a,\Delta b,\Delta c$, this is exactly $\Delta a\ge0$ and $\Delta c\ge|\Delta b|$. Checking any fixed set of indices could miss a later violation. The native implementation ranks distinct triples lexicographically by $(a,c,b)$ to order the blocks. The actual inequalities are checked separately. The internal `contraction.reduced.weights` and `blocks[].weight` use those ranks. The root restores the original weights and both slopes.

[Smith reduction](../companions/solver/src/schur/smith.rs) runs on the whole differential for the response and separately on each equal-weight part of the selected pool for cancellation. In the transformed bases the cancellable block $A$ is lower triangular with unit diagonal. The checker verifies both products with its inverse. Uncancelled coordinates, including nonunit factors and any kernel, remain in the complex. In the original bases the homotopy uses the selected columns of $V$ and rows of $U$ around this inverse.

The [Rust contraction](../companions/solver/src/schur/contraction.rs) and [independent Python reviewer](../verification/check_integral_schur.py) check every degree, including the neighbors. With $p$ projection, $i$ inclusion and $h$ the homotopy, the identities are

$$
d'=pdi,\qquad pd=d'p,\qquad di=id',\qquad pi=1,\qquad
1-ip=dh+hd,\qquad h^2=hi=ph=0.
$$

All maps preserve the filtration. Applying the same maps to the subgroups $F^s$ makes the squares for all inclusion maps commute. The quotient proof takes cycles modulo actual boundaries, including the shift of the connecting map. It then transports page differentials, sequences modulo product differences and the outer transitions of the whole-plane obstruction. The formal instance checks the original integer map, both inverse pairs for the full Smith transformation, its diagonalization, any requested response, and the total filtered contraction. Both arithmetic checkers separately verify the ordered pivot choice and Smith divisibility.

The `integral_schur` solver uses independent blocks with fixed integer matrices. Each output block reads exactly one input block. This preserves finite support and defines maps on products without an infinite correction series. In the completed sum every quotient by a fixed filtration level has finite support. The [completion theorem](../companions/boardman/lean/Completion.lean) identifies that model with the inverse limit of the direct-sum quotients. The filtration on each block is eventually zero, with no uniform bound required.

The [causal family](CAUSAL-COMPRESSION.md) instead uses the prefix filtration over nonnegative periods. Even a single lag in the input can require an inverse with arbitrarily long memory. Its proof reconstructs each prefix and verifies the limiting map. Changing between these two input models requires justifying the indexing, filtration and support conditions.

## Implementation and qualification

| Stage | Implemented evidence |
|---|---|
| SC00 | [Zeta-23 source inventory](ZETA23-TRANSFER.md) and explicit quotient and truncation hypotheses. |
| SC01–SC04 | [Integral matrices](../companions/solver/src/schur/matrix.rs), filtered Smith units, inverse and residue witnesses, reconstruction of singular and rectangular inputs. |
| SC05 | [Filtered contractions](../companions/boardman/lean/FilteredContraction.lean), including composition of successive contractions. |
| SC06 | [Indexed assembly](../companions/boardman/lean/IndexedCompression.lean) and completion with natural maps on the inverse system. |
| SC07 | [Quotient layer isomorphisms](../companions/boardman/lean/CompressionLayers.lean) using both transferred Zeta-23 results. |
| SC08–SC10 | Actual exact couples, compatible target filtrations and [page, derived-limit and whole-plane group isomorphisms](../companions/boardman/lean/ObstructionIso.lean). |
| SC11 | [Rust composition](../companions/solver/src/composition/integral.rs), [three registered operations](../companions/solver/data/composition.json), offline review and the [MCP profile](../companions/mcp/README.md#compose-several-checked-steps). |
| SC12 | Fresh instance generation, transitive axiom checks and the qualification commands below. |

```sh
cargo test --locked --release --manifest-path companions/solver/Cargo.toml --test schur
python3 -IB companions/boardman/tests/test_schur_lean.py "$lean"
python3 -IB companions/solver/tests/test_schur_composition.py "$solver"
python3 -IB companions/solver/tests/test_schur_formal.py "$solver" "$lean"
export ENCABULATOR_NATIVE="$CARGO_TARGET_DIR/release/encabulator-mcp-native"
python3 -IB companions/mcp/tests/test_schur_mcp.py
```

The [independent lattice oracle](../companions/solver/tests/test_schur_composition.py) enumerates all 625 two-by-two matrices with entries from $-2$ to $2$ and right-hand side $(1,2)$. It finds 81 with zero cancellations, 440 with one and 104 with two. Exactly 248 contain the requested vector in their image. The [formal controls](../companions/solver/tests/test_schur_formal.py) separately break the homotopy, torsion, filtration and obstruction to check that Lean rejects each mutation.
