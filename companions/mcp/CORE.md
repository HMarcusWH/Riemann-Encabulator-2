# Finite Rust core over MCP

Start with the [installer and client guide](README.md). Call `engine_status` to check the native backend. Use `tools/list` for current input schemas and read `encabulator://examples/{name}` for runnable arguments. The JSON blocks below are the arguments to send to each named tool.

## Run the cookbook

Call `core_cookbook` with `{}` to list all 65 [cookbook programs](../../docs/COOKBOOK.md) by ID, section, task and repository path. Then call it again with one ID.

```json
{"recipe":"first-calculation"}
```

Look for `"verified":true` and `"stdout":"5/6\n"`. You also get the Rust source and expected output. The installer compiles the marked programs from the trusted checkout. Each named call runs its compiled program with the original assertions and compares the captured output with the guide. The only selectable input is the recipe ID. Try `canonical-schur-witness` or `exact-system-with-obstruction` next.

For the contract behind a calculation, search `core_contracts` with `{"query":"Schur"}`. Give a returned ID to `core_replay` as `contract_id` to run mapped reference tests, or use `{"contract_id":"all"}` for the whole reference suite. This requires the reference backend. A passing example or test demonstrates the stated finite case.

## Compute with your own inputs

The 27 operations below accept data directly. The [core API](../../docs/API.md#core-operations) describes the underlying Rust functions and workspaces.

- Supply JSON integers between −9007199254740991 and 9007199254740991, or canonical strings such as `"42"` and `"-3/5"`. Use reduced fractions with positive denominator. Write `"1"` for a whole number. Scalar results are exact strings. Counts, indices and Möbius values are JSON integers.
- Matrices are nonempty rows of equal length with at most 24 rows and 24 columns. Indices start at zero except for ordered eigenvalues and arithmetic functions on the positive integers. Polynomial coefficients run from constant term upward.
- The core checks signed 128-bit rational components. Tree costs, weighted Gram calculations and `core_polynomial` use 64-bit components. Intermediate overflow, malformed inputs and invalid domains give tool errors. In that case there is no usable result. Check the [exact alternatives](README.md#exact-alternatives-after-a-tool-error) before changing any inputs.
- Each native request is limited to 256 KiB and each complete native response to 512 KiB, including its JSON envelope. A response over the limit returns a single error. The caller never receives a partial certificate.
- Read `verified` when present. A completed check can return `false` for a bad witness or an unmet sufficient condition. For example, failure of a proposed shift certificate leaves the actual sign of the shifted matrix open.

### Recover inertia counts after overflow

Try `core_inertia` with this matrix. Both entries fit signed 128-bit arithmetic, but squaring the off-diagonal entry during elimination exceeds its capacity.

```json
{"matrix":[[1,"100000000000000000000"],["100000000000000000000",1]]}
```

Expect `isError: true`, code `ARITHMETIC_CAPACITY_EXCEEDED`, stage `arithmetic` and one alternative with method `leading_principal_minors`. Input conversion and independent rank checks can also exhaust capacity. The worker checks applicability by exact elimination without pivoting under a separate 4,096-bit width and 500,000-operation budget. It reserves 1 KiB for the follow-up request envelope.

For a **symmetric rational matrix** in the original order, let $D_0=1$ and let $D_k$ be the determinant of its top-left $k$ by $k$ block. Require every $D_k$ to be nonzero. Call `exact_matrix` once for **each** order listed in the recommendation, here 1 and 2.

```json
{"operation":"determinant","matrix":[[1]]}
```

```json
{"operation":"determinant","matrix":[[1,"100000000000000000000"],["100000000000000000000",1]]}
```

Read each exact `value` as a rational. The results are $1$ and $1-10^{40}$. Starting with $D_0$, the signs are $+,+,-$. Each scalar pivot is $D_k/D_{k-1}$. By invariance of inertia under congruence, each sign change counts one negative eigenvalue and each preserved sign counts one positive eigenvalue. This gives **one positive, one negative and zero nullity**. Save all determinant inputs and outputs if you need to replay the calculation.

A full determinant alone is insufficient in general. Stop the sign calculation if any minor vanishes. For example, `[[0,1],[1,0]]` is nonsingular and has a zero first minor. On overflow the worker records `ZERO_LEADING_MINOR` and separately checks the `symmetric_block_pivots` route. If offered, use the original matrix unchanged. Here is a case with an off-diagonal entry just beyond the signed 128-bit range.

```json
{"operation":"inertia","matrix":[[0,"170141183460469231731687303715884105728"],["170141183460469231731687303715884105728",0]]}
```

The portable `exact_matrix` calculation returns one positive, one negative and zero nullity. Each congruence splits off a nonzero diagonal pivot when available. If every diagonal entry is zero, a nonzero off-diagonal entry $b$ gives a two-by-two block with eigenvalues $b$ and $-b$. Continue on the symmetric Schur complement. An all-zero remainder contributes its dimension to nullity.

Both methods recover counts only. Neither supplies a checked native permutation, lower factor or block diagonal factor. A width or work stop (`CHECK_LIMIT`) or oversized request (`REQUEST_LIMIT`) leaves the result undetermined.

### Construct a certificate and check it independently

1. Call `core_linear` with an inconsistent system.

   ```json
   {"matrix":[[0,1,1],[0,2,2]],"rhs":[3,7]}
   ```

   Expect rank 1, two kernel columns and the obstruction `["-2","1"]`. The output `kernel` is a matrix whose columns form a basis, with one empty row per input column when nullity is zero. Omit `rhs` to compute only rank, certificate and kernel. Changing `rhs` to `[3,6]` gives a checked solution.

2. Call `core_rank_check` with the original matrix and the three fields from `certificate`.

   ```json
   {"matrix":[[0,1,1],[0,2,2]],"row_indices":[0],"column_indices":[1],"coefficients":["0","1"]}
   ```

   The minor must be invertible. The flat coefficients represent a rank by nullity matrix in row order expressing all free columns through the pivot columns. Free columns follow their original order. Expect `verified=true`. Change the final coefficient to `"2"` for a rejection.

3. Call `core_witness_check` to check the obstruction against the original right-hand side.

   ```json
   {"kind":"obstruction","matrix":[[0,1,1],[0,2,2]],"rhs":[3,7],"witness":["-2","1"]}
   ```

   The row vector annihilates the matrix and its product with the right-hand side is 1. Substituting `[3,6]` for `rhs` now gives `verified=false`. Use `kind="solution"` with an actual solution to check the original equations.

### Find a negative direction

Call `core_schur` with a symmetric predecessor of order at most 23, a border column and its corner.

```json
{"matrix":[[2,0],[0,0]],"coupling":[4,0],"corner":0}
```

The regular case gives response `["2","0"]`, Schur scalar `"-8"` and witness `["-2","0","1"]`. Check the direction by supplying **the entire bordered form** to `core_witness_check` without `rhs`.

```json
{"kind":"negative","matrix":[[2,0,4],[0,0,0],[4,0,0]],"witness":["-2","0","1"]}
```

A regular nonnegative scalar gives no direction from this construction. Changing the coupling to `[4,2]` takes the resonant branch. Its checked obstruction yields a direction with energy `"-16"`.

### Matrix and spectral tools

| Tool | Inputs and result |
| --- | --- |
| `core_inertia` | Give a symmetric `matrix` for positive, negative and zero counts. Reorder both axes by `permutation` to recover $L D L^T$ from `lower` and `block_diagonal`. |
| `core_characteristic` | Give an order $n$ square `form` and $n+1$ distinct `points` for verified coefficients of $\det(A-tG)$. The constant is $\det A$. With no `metric`, $G=I$. A supplied positive definite metric requires a symmetric form. |
| `core_eigenvalue` | Supply symmetric `form`, positive definite `metric`, one-based `index`, `lower` and `upper`. The initial closed interval must enclose the selected eigenvalue. Set `steps` to 0–64, default 8. An exact hit gives a closed index range in `tie`. |
| `core_shift` | Check positive semidefiniteness of $H+\varepsilon I$ using `form` $H$, independent `basis` columns $B$, `coordinates` $C$ with $B^TBC=B^T$, `leakage_bound` $\eta$ and `shift` $\varepsilon$. The check includes $\lVert(I-BC)H\rVert_F\leq\eta$ and $0\leq4\eta\leq\varepsilon$. |
| `core_residual` | Give an $m$ by $n$ `operator`, positive definite `domain_metric` and `codomain_metric` of orders $n$ and $m$, and a length $m$ `residual`. Omit `step` for adaptive minimization. A fixed step must pass the descent check. A stationary residual may be nonzero. |

### Gram forms, moments and interpolation

| Tool | Inputs and result |
| --- | --- |
| `core_gram` | Give equal-length `x` and `y` with 1–256 entries, and optional `weight` $c$ defaulting to 1. Compute Gram entries and check the canonical direction and its energy in $c(xx^T-yy^T)$. Read `strict_negative` separately. |
| `core_weighted_gram` | Supply signed `weights`, `x` and `y` of the same length up to 256. Check the ordered minor sum against twice the determinant. Energy is the weighted square sum of $x+s y$ for `scale` $s$, default 1. |
| `core_moments` | Give an odd window of 3–255 `coefficients`. Compute `count` centered moments starting at zero, default 3 and maximum 24. Return the checked projection adjusting the three central positions and its moments. |
| `core_moment_jet` | Give an odd window of 1–255 `coefficients` and `moment_order` $r$ from 0 to 24. Lower moments must vanish. The ordinary derivative has order $2r+1$ with $(2\pi)^{2r}$ removed. The Taylor result also divides by $(2r+1)!$. |
| `core_hermite` | Give distinct `nodes`, positive `multiplicities` totaling at most 24, and grouped `values`. At each node supply $p^{(k)}/k!$ in order starting at $k=0$. Returns checked coefficients and normalized confluent determinant. |
| `core_laplace` | Give distinct positive `nodes` and positive `multiplicities` totaling at most 24. The default `power` convention uses $t^k e^{-at}$ at node $a$. Set `convention` to `derivative` for the factor $(-1)^k$. Returns Gram matrix and determinant. |
| `core_kernel_energy` | Give matching `nodes` and signed `weights`, plus `coefficients` for $p$, each list of length 1–24. Computes weighted energy for $p(x_i x_j)$. Supply both `kernel` and nonnegative `delta` to check a comparison matrix entrywise and obtain a finite energy error budget. |

For a piecewise integral, call `core_integral` with two meshes and an optional signed weight on the same interval. Each mesh has strictly increasing knots and one coefficient list per cell, up to 24 cells and 24 coefficients per cell. A cell $[a,b]$ uses the local variable $(x-a)/(b-a)$.

```json
{
  "left":{"knots":[0,1],"cells":[[0,1]]},
  "right":{"knots":[0,"1/2",1],"cells":[[1],[2]]},
  "weight":{"knots":[0,1],"cells":[[-1]]}
}
```

The result is `{"integral":"-7/8"}`. Interior knots may differ between the three meshes.

### Finite arithmetic and stopping trees

- `core_dirichlet` takes `left` and `right` on $1,\ldots,N$ with $1\leq N\leq256$. Supply matching `weights` for a weighted sum. Omit both `right` and `weights` to construct and verify the inverse of `left`, which must then start with a nonzero value.
- `core_hyperbola` accepts `weights` on the same index range. It computes the Möbius values, the cutoff $\lfloor\sqrt N\rfloor$ and all three [hyperbola terms](../../src/mobius.rs) and verifies $U=2E-T$.
- `core_tree` takes up to 1023 `nodes`, a `limit` and optional `delay` from 0 to 1023. Each leaf is `[cost]` and each fork is `[cost,left,right]`. The root is node 0. Child indices must be integers greater than their parent index. Every other node must have exactly one parent.

Try `core_tree` with `{"nodes":[[2,1,2],[1],[3]],"limit":2}`. The stopping cover is `[0]`. Set `delay` to 1 to make the root ineligible. The value becomes `"3"` and the checked high path is `[0,2]`. Leaves remain eligible at every depth.

### Polynomials, Laurent series and sparse data

| Tool | Inputs and result |
| --- | --- |
| `core_polynomial` | Use 1–256 ascending coefficients in `values`. Choose `evaluate` with `point` and ordinary derivative `order` from 0 to 256, `differentiate` for the first derivative, or `add` and `multiply` with a second list `other`. For `interpolate`, put distinct nodes in `values` and samples in `other`. Zero has degree `null`. |
| `core_laguerre` | Supply `degree` from 0 to 24 and positive `delta` (default 1). Returns checked monic coefficients and the scaled norm squared. |
| `core_laurent` | Use `add`, `subtract`, `multiply` with `left` and `right`, or `invert` with `left`. Each series starts at `lower` with up to 128 `coefficients`. Set `exact` to true for a finite polynomial or false for an unknown tail. Both `lower` and the exclusive `cutoff` range from −128 to 128. A request beyond known precision fails. |
| `core_sparse_frequency` | Supply 1–64 `keys`. Each has up to 32 pairs of strictly increasing prime bases up to 65535 and nonzero signed exponents of magnitude at most 1000000. The empty key denotes one. Returns the canonical product and the first duplicate pair of indices in increasing second-index order, or `null`. |
| `core_atoms` | Give matching `coordinates` and `masses` of lengths 1–256. Equal coordinates merge and zero masses disappear. Returns sorted pairs, positive and negative mass magnitudes and total variation. |
| `core_pick` | Give increasing `poles` and corresponding signed `residues`. The `samples` must avoid every pole. Each list has 1–24 values. Returns a checked real Pick Gram matrix. |
| `core_jensen` | Give matching `weights` and `samples` of length 1–256 and an `order` from 1 to 64. Use nonnegative weights. The default `mode` requires nonnegative samples. Use `positive_part` or `negative_part` to select one side of signed samples. |

For a geometric series call `core_laurent` with the following arguments.

```json
{"operation":"invert","left":{"lower":0,"coefficients":[1,-1],"exact":true},"cutoff":4}
```

The inverse of $1-x$ has coefficients `["1","1","1","1"]` below exponent 4. The result marks the unknown tail with `"exact":false` and `"known_below":4`.

To check the inverse, pass the returned object as `left` and multiply by the original series.

```json
{"operation":"multiply","left":{"lower":0,"coefficients":["1","1","1","1"],"exact":false,"known_below":4},"right":{"lower":0,"coefficients":[1,-1],"exact":true},"cutoff":4}
```

Expect `["1","0","0","0"]` with `"exact":false`. This proves the product agrees with one through exponent 3. A cutoff of 5 asks for an unknown coefficient and fails. You can reuse a result directly when its lower exponent and coefficient count fit the input limits. The optional `known_below` field must be `null` for exact series or equal to `lower` plus the coefficient count for a truncated series.
