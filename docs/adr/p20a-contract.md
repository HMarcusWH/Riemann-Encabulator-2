# P20a exact determinant and certified rank

**E0 and E1 proposal.** This draft specifies standalone finite rational linear algebra. Implementation depends on an integrated and qualified P16b.2 arithmetic profile, admission of the P20a scope fragment, and review of the contract and proofs below. The v1.8 build specification places P20a at the first level after P16b.2 and makes it a prerequisite of P20b. D1 experiments provide capacity observations for the proposed arithmetic. The production workspace and error budgets still require a decision. [Execution plan](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/NEXT_EXTRACTION_PLAN.md)

## E0 contracts

Use a logical read-only matrix of exact reduced rationals with a positive denominator and explicit dimensions $m,n$. Validate the shape and all address and length arithmetic before accessing entries. A flat row-major view with an exact $mn$ entry count is sufficient for the first implementation. Integrate with the admitted P16b.2 scalar and scratch interfaces. Zero rows or columns are valid and preserve the declared logical dimensions.

| Proposed operation | Domain and successful result |
| --- | --- |
| `determinant_with_workspace` | Square input. Return the reduced exact determinant in original rational coordinates. The empty determinant is $1$. A singular square input returns $0$. |
| `rank_with_certificate` | Any rectangular input. Return the exact rank and a rank certificate verified against the supplied matrix. The rank lies between zero and $\min(m,n)$. |
| `check_rank_certificate` | Any rectangular input with a supplied rank certificate. Accept exactly the shape-valid certificates that meet the mathematical conditions below. Report certificate rejection and arithmetic or workspace failure distinctly. |
| Square nonsingularity | If exposed, use a separately documented full-rank query. It may stop once it proves the square rank and requires no reduced determinant output. |

Successful outputs require complete exact evaluation under the declared budgets. A nonsquare determinant call is a shape error. Declared limits cover malformed shape, insufficient workspace, intermediate capacity, and unrepresentable result. A failed exact division is an invariant failure. Rank deficiency occurs only after the eligible pivot search completes within the budget. Output workspace is validated before arithmetic begins. A later error invalidates all proposed result data. Scratch may have been modified. Keep the 1.x views, scalar types, errors and certificate behaviors available through their existing API.

General solving and nullspace construction belong to P20b. Finite-field pivot advice and determinant reconstruction follow the separately qualified P20m.1 route. A minimal triangular solve used to construct the P20a rank witness is internal to this package.

## E1 source and proof obligations

Classify the rational rank, determinant and elementary row arguments as classical finite algebra. The precise specialization, selected elimination invariant and independent certificate proof below are local justification. Scalar Defect §3, Papers XII and XVII on confluent matrices, and Paper XXVI §§5–6 and Appendix A supply research context and potential structured controls. I checked the available Scalar Defect, XII and XVII text for the relevant rank or determinant context. The manuscript-specific source projections and XXVI section audit remain open. The default operations rely on the standalone proofs. Preserve original attribution when a later extraction uses upstream algebra or implements a manuscript-specific result. [Research source map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md) · [Pinned manuscript archive](https://github.com/HMarcusWH/zeta-23-lean/tree/24895bed922d8a24ed8937c1cac56547260d4ddf/papers)

### Positive row clearing

Set $d_i$ to the least common multiple of the positive denominators in row $i$, with empty LCM one. Form the integer matrix $C=DA$ with $D=\operatorname{diag}(d_i)$. Check every $d_i$ and exact scaling operation before consuming the row. The diagonal is invertible over $\mathbb Q$, so the rank agrees with $A$. For square input, $\det A=\det C/\prod_i d_i$. Reduce the original-coordinate fraction under the approved scratch budget. Cancelling numerator factors against successive $d_i$ can reduce the denominator-product width. A rank request never needs this product. If an individual row cannot be cleared within budget, report the corresponding capacity failure under this production profile.

### Fraction-free pivot invariant

Scan coefficient columns in ascending order. For each column choose the first nonzero active entry in current row order and exchange its row into the next pivot position. A zero active column is skipped. Keep original row IDs, pivot column IDs and row exchange parity. Retain the previous nonzero pivot with initial value one. Each active row has zero in every earlier column. Elimination made the earlier pivot coordinates zero below their pivots, and a column was skipped only after its active entries were all checked to be zero. Exchanges among active rows and linear combinations of those rows preserve the earlier zeros. The full invertible row operation therefore needs writes only at the pivot column, which is set to zero below the pivot, and at trailing columns. Update every trailing column even when the row's elimination factor is zero, because the scale still changes.

Let $R,J$ be the original row and column IDs already selected, in pivot order, and $W=C[R,J]$. The active entry at original row $i$ and column $j$ is the ordered bordered minor

$$b_{ij}=\det C[(R,i),(J,j)].$$

The empty prefix has determinant one and the initial active entries are the entries of $C$. If the next chosen pivot is $(p,q)$, the pivot $b_{pq}$ is exactly the determinant of the extended selected minor. Condensation gives

$$\det W\,\det C[(R,p,i),(J,q,j)] = b_{pq}b_{ij}-b_{iq}b_{pj}.$$

For a proof, eliminate the already selected block $W$ over $\mathbb Q$. Its $2\times2$ Schur complement on rows $(p,i)$ and columns $(q,j)$ has entries $b_{uv}/\det W$. The determinant of the union block is $\det W$ times the determinant of that complement. Expanding proves the identity and hence exact divisibility in $\mathbb Z$. The same identity with an empty prefix is the ordinary $2\times2$ determinant formula. Selecting nonzero pivots makes every divisor in the induction nonzero. An active row move changes the order of the remaining IDs while leaving the already selected ordered blocks intact. This proof applies under the stated row pivot policy.

The active entries divided by $\det W$ are the uneliminated residuals of the columns after resolving their values on the selected rows. If all active entries of a column vanish, its entire column is a linear combination of the selected columns. That dependence survives subsequent pivots. Pivot columns remain independent because their selected square block has nonzero determinant. When all columns have been considered, the selected columns therefore span the original column space and their count is the rank. Exhaustion of the active rows gives the same conclusion since the selected rows already form a full-height pivot block.

For a square full-rank matrix all coefficient columns were selected in the original order. The final pivot is $\det C$ in the selected row order, so apply the accumulated row permutation sign before undoing row scales. If a square matrix has fewer than $n$ pivots, its determinant is zero. Test this case independently of exact-division and workspace errors.

### Independent rank certificate

The certificate contains distinct original zero-based indices $I$ and $J$ of length $r$, and a rational matrix $Y$ with shape $r\times(n-r)$. Require $0\le r\le\min(m,n)$ before computing $n-r$ or any certificate extent. Validate both index lists, their uniqueness and bounds, and the dimensions of $Y$. Let $F$ list the complement of $J$ in ascending order, then check both conditions on the supplied original rational coordinates.

1. The pivot block $A[I,J]$ is invertible. Use a separately justified checked ordinary rational elimination on the minor for the initial verifier. Its deterministic row pivot, nonzero divisions and bounded arithmetic have their own acceptance tests.
2. The selected columns span all free columns, verified by the exact equality $A[:,J]Y=A[:,F]$.

Invertibility implies independence of the full selected columns, so rank is at least $r$. The column-span check gives the upper bound $r$. If $r=0$, the empty block is invertible by convention and the column-span check reduces to entrywise zero. If $r=n$, the span equation has zero free columns and the verified lower bound is sufficient. Independent minor verification and multiplication use bounded scratch and return capacity failure if their exact arithmetic exceeds it.

The producer extracts $I,J$ from the selection order. The transformed pivot rows restricted to $J$ form an upper triangular block with nonzero diagonal. Solve this block against the transformed free columns by exact triangular substitution. At termination all residual rows vanish. The invertible row operations applied to all columns imply that the resulting $Y$ satisfies the original column-span equality. Before returning a rank certificate, run the independent checker on the actual $I,J,Y$ and original input. The generic solver API does not enter this construction.

## Workspace and capacity review

- Check the matrix-cell count $mn$, index budget for active row IDs and selected pivot IDs, row-scale terms, and output count $r(n-r)$. If exact rank is unknown at preflight, use a checked upper bound over $0\le r\le\min(m,n)$ or an explicitly separated factorization and output phase. Derive separate workspace formulas for independent minor replay and original-coordinate dot products. The adopted profile must state which areas can be reused and the peak sizes when they coexist.
- Fraction-free elimination takes $O(mn\min(m,n))$ exact integer operations after denominator clearing. Rank construction and verification additionally cost triangular solves, minor elimination, and $O(mr(n-r))$ rational multiply/add operations. Include bit growth and workspace preflight in the measured resource envelope. Keep the first implementation allocation free in the bounded core.
- For an integer-cleared matrix with $|C_{ij}|<2^w$ and minor order $s\ge1$, the Hadamard row norm bound gives $|\det M_s|<s^{s/2}2^{sw}$. An integer magnitude bit ceiling is $sw+\lceil(s/2)\log_2 s\rceil$. The conservative $s(w+\lceil\log_2 s\rceil)$ can be computed without floating point. The order-zero minor is exactly one and requires one magnitude bit. These ceilings cover stored values where the bordered-minor invariant holds. Budget the two multiplication products and the signed subtraction separately. If the stored operand magnitudes are below $2^B$, the product magnitudes are below $2^{2B}$ and the update magnitude is below $2^{2B+1}$. Independently account for LCM, exact division, determinant scale reduction, rational output and verifier width.
- State observed maxima separately from proven bounds. Evaluate deterministic first-nonzero and a bit-length pivot alternative only after defining matching exact workloads and verification. Retain an explicit capacity failure when an intermediate can exceed the selected budget even though the reduced determinant or rank is small.

## Independent controls and exit requirements

Use independent `Fraction` row reduction for rank and rational determinants, a direct Leibniz oracle for small squares, and known closed-form determinants on integer and rational Hilbert and Vandermonde families. Include sparse, dense and structured fixtures with checked sizes. Compare determinant-only and rank-only workspace and resource behavior. Require ordinary and optimized Python replay and actual pinned Rust checks.

| Control | Required check |
| --- | --- |
| Signed pivot and positive row clearing | $A=\begin{bmatrix}0&1/2\\2/3&1/5\end{bmatrix}$ clears with scales $(2,15)$. The integer determinant is $-10$, the rational determinant is $-1/3$, and rank is two. |
| Skipped columns | $A=\begin{bmatrix}0&1&2&1\\0&2&4&0\\0&-1&-2&3\end{bmatrix}$ has rank two. Select $I=(0,1)$, $J=(1,3)$, $F=(0,2)$ and $Y=\begin{bmatrix}0&2\\0&0\end{bmatrix}$. |
| Missing upper-rank proof | An order-one minor of the $2\times2$ identity proves only a lower bound. Reject rank one even when the submitted coefficients match on the selected row. |
| Rank-zero forgery | Reject an empty selected minor and coefficient block for $A=[0\;1]$. Accept rank zero for a zero matrix and for matrices with an empty axis. |
| Result capacity independent of rank | With $D>1$, $A=\operatorname{diag}(1/D,1/D)$ clears to the identity. Rank two succeeds whenever its own witness and scratch fit, even at a determinant output extent too small for $1/D^2$. |
| Product scratch independent of answer | $\begin{bmatrix}N&N-1\\N+1&N\end{bmatrix}$ has determinant one with order-$N^2$ intermediate products. Test sufficient and one-step-insufficient product scratch. |
| Empty and singular shapes | Verify $\det(0\times0)=1$, rank zero on $0\times n$ and $m\times0$, nonsquare determinant rejection, and determinant zero for an exactly singular square. |
| Tampered matrix and certificate | In the skipped-column fixture, change the last entry of column $2$ from $-2$ to $-1$. The selected minor stays invertible. The original column-span equality fails with the supplied $Y$. For a rank-one certificate with $I=J=(0)$ and $Y=[0]$, replace $\operatorname{diag}(1,0)$ with the zero matrix. The span equation still holds and the selected minor becomes singular. Require rejection in both controls. |
| Invalid certificates and execution state | Exercise a rank exceeding $\min(m,n)$, duplicate and out-of-range indices, incomplete $Y$, wrong dimensions, recovered minor sign, corrupted exact quotient, and separately exhausted verifier scratch. |

E0 review approves the logical input, successful result, failure and mutation contract, capabilities and capacity assumptions. E1 review independently checks the row-clearing and bordered-minor proof, the implemented pivot order, sign convention, and both directions of the exact rank certificate. Before implementation enters the selected successor scope, bind the reviewed operation IDs, source classification, fixture/control ownership and toolchain evidence to the exact fragment. Production exit also requires independent constructor/checker checks, measured capacity, documentation and integrated technical qualification. [Qualification epochs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md)

## Experimental rank certificate replay

The prototype uses the fraction-free pivot sequence to choose the original
row and column indices of a minor. It computes the free-column dependencies
from the same transformed system. A separate checker recomputes invertibility
of the selected minor and reconstructs each original free column. The replay
compares 1,625 matrix cases with independent `Fraction` results and checks
tampered evidence. The host producer reserves matrix buffers during
elimination. The checker takes caller-provided storage for the minor.
Production memory and error contracts remain open.
[Experimental replay](../../verification/p20a/README.md)

## Production implementation

The checked `wide::Rational128Matrix` view is shared across these operations.
All work buffers in the library are caller-owned and all required lengths
are checked before the first scratch write. The original matrix remains
immutable. Scratch contents after an arithmetic or invariant failure are
unspecified. The returned rank certificate borrows its original index arrays
and exact rational dependency block from the supplied workspace.

| Operation | Exact capacity | Required workspace |
| --- | --- | --- |
| `determinant_with_workspace` | Native signed 128-bit elimination and rational result | $n^2+n$ `i128` entries |
| `determinant_2048_with_workspace` | Heavy signed 2,048-bit magnitude elimination and rational result | $n^2+n$ `Integer2048` entries |
| `is_nonsingular_with_workspace` | Native elimination and a Boolean square rank result | $n^2$ `i128` entries |
| `rank_with_certificate` | Native elimination and checked rational certificate construction and replay | $mn$ `i128`, $m+p$ indices and $pn$ rational entries, where $p=\min(m,n)$ |
| `check_rank_certificate` | Checked rational verification in the original coordinates | $r^2$ rational entries at supplied rank $r$ |

If either dimension of a rank problem is zero, construction needs no scratch.
The producer shares its rational workspace between $r(n-r)$ dependency
entries and $r^2$ independent checker entries. This totals $rn\le pn$. The
native and heavy determinant paths run the same Bareiss recurrence and fold
row-scale recovery over its exact, checked results. Native arithmetic is the
lower-cost default. The separate heavy entry point supports intermediate or
result lengths beyond native capacity. It uses fixed 64-bit limbs with an
active length and no allocator. For example, the order-32 Hilbert determinant
needs a 1,966-bit denominator and 1,056 caller-owned heavy workspace entries.
A capacity error remains possible if a required intermediate exceeds the
chosen backend even when the exact final result is small.

The production replay checks both determinant capacities and verifies both
rank bounds on 1,625 independent `Fraction` fixtures. It also checks the
heavy order-32 Hilbert determinant against the independent exact factorial
formula. [Production replay](../../verification/p20a/README.md#production-replay)

## Proposed production qualification

The proposed `p20a-certified-elimination` fragment owns native and fixed
width determinants, square nonsingularity, independent rank certificates and
the `Integer2048` representation. The ordinary and optimized Python replay
regenerates one committed exact matrix fixture and one integer word fixture.
The Rust integration target exercises matching case identities on both
profiles and the original elimination target supplies malformed-witness,
size, row-scale and arithmetic-capacity controls. The standalone production
probe additionally checks actual returned row/column indices and every exact
free-column dependency from Python. The Hilbert-32 case binds the complete
reduced decimal fraction as well as native capacity, the 1,966-bit
fixed-width result, and the explicit 1,056-entry heavy workspace.

`Integer2048` represents zero with no active magnitude words and a clear
sign. For a nonzero signed input, widening takes the unsigned magnitude so
`i128::MIN` is representable, then places successive 64-bit words in order
of increasing weight. The active prefix ends at the highest nonzero word.
Narrowing uses the active length, sign and exact primitive bounds. A result
whose magnitude occupies higher words gives `None`; it does not clamp or
wrap. These invariants suffice for the exposed canonical representation,
word slice, magnitude width and signed display contracts. The heavy
determinant is the current verified route for the order-32 fixture when the
native width cannot represent the same operation. The scope, resource
evidence and compiler observations await independent admission.
