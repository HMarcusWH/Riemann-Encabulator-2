# Encabulator proof runtime

Construct and replay finite proofs over exact rational inputs. Run this private package from a checkout or install a locally packed copy. It uses Node.js 22 or later, built-in `BigInt` arithmetic and no package dependencies.

[First proof](#run-a-proof) · [Check a separate goal](ADMISSION.md) · [Finite calculations](domains/README.md) · [Research methods](domains/research.md) · [Streaming requests](MACHINE.md) · [Pinned providers](PROVIDERS.md)

## Run a proof

From `companions/proof-runtime`, run these commands in Bash to construct a certificate and check it against the separately supplied example goal. The temporary directory keeps the checkout clean.

```sh
work=$(mktemp -d)
node cli.mjs plan affine-quadratic examples/affine-quadratic.input.json > "$work/affine-proof.json"
node cli.mjs verify "$work/affine-proof.json" examples/affine-quadratic.goal.json
node --test
```

The affine example verifies a unique global minimum at `(1, 2)` with value `-9/2`. It includes redundant constraints and an ambient Hessian with a negative direction outside the feasible space. The verifier accepts a proof file by itself and prints the conclusion it recomputed. Supplying a goal also checks that the proof establishes the proposition the caller intended.

| Planner family | Input | Verified conclusion |
| --- | --- | --- |
| `affine-quadratic` | Symmetric Hessian, linear term, equality constraints and right-hand side | Exact unique global minimizer and its value |
| `signed-gram` | Two rational vectors and a positive rational coefficient | Non-positive-semidefiniteness of their specific signed Gram block, with the witness and energy |
| `positive-definite` | Exact symmetric matrix and optional rational `shiftedFactor` | Positive definiteness of that matrix |
| `spectral-core-shift` | Exact symmetric matrix, core columns, shift `epsilon` and optional leakage bound `eta` | Full-space quadratic lower bound by `-epsilon` times squared Euclidean norm |
| `spectral-complement-budget` | Exact symmetric matrix, core columns, shift `epsilon` and positive budget `gamma` | Full-space quadratic lower bound by `-epsilon` times squared Euclidean norm |
| `linear-program` | Exact objective `objective`, equality matrix `constraints`, and right-hand side `rhs` | An attained minimum and its value, infeasibility, or unboundedness below when the bounded search finds a witness |
| `linear-inconsistency` | Exact `system` and optional `witness.left` | The original system has no solution |
| `sum-of-squares` | Exact ascending `coefficients` and either supplied `witness.squares` or [`proposal: "bounded"`](domains/square-proposal.md) | The polynomial is nonnegative on the real line |
| `singular-schur` | Exact symmetric `matrix` and optional `witness` with predecessor LDL, kernel vector and scale | A strict negative direction of that matrix |
| `stopping-cover` | Exact stopping-tree `problem` and optional `witness.cover` | Each root-to-leaf path has one eligible stopping node at or below the cost limit |
| `strict-high-path` | Exact stopping-tree `problem` and optional `witness.path` | An original root-to-leaf path has every eligible cost strictly above the limit |

The `examples/` directory includes input files and independently written expected goals. For `positive-definite`, a supplied shifted factor selects the residual-bound rule. A matrix alone selects constructive exact LDL. Both strategies prove the same typed proposition. A failed search for a supported witness returns `NO_CERTIFICATE`. Parse failures, failed checks and exhausted resource budgets are distinct from a verified proposition. Pass `{ systems }` to `planLinearProgramProof` to set the existing exact solve budget. Call `certifyLinearProgram(input, witness)` to package a supplied primal-dual, Farkas, or improving-ray certificate.

LP search first [groups positive multiples of nonzero columns](domains/linear-program.md) and keeps the lowest unit cost in each group. Every returned proof still includes the full input. Use `planLinearProgramProof(input, { systems: 256, reduceColumns: false })` for the original search order. Supplying a particular optimal point via `certifyLinearProgram` remains useful when there are ties.

On the [96 repeated-column examples](domains/linear-program.md#reproduce-the-comparison), the current planner verified all 96 with two solves per input when reduction was enabled. Searching all columns at the same cap verified one. The [four-route comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/measurements/2026-12-27-followup/parallel.json) separately exercised six fixed targets. All four routes established the collinear Gram example and rejected both wrong targets.

## Research methods and optional filter replay

The [finite research method index](domains/research.md) lists the available
domain operations and their exact scope. For a finite filter optimum, use
the [standalone example](domains/positive-real.md) with
`planPositiveRealOptimum`, a separately retained `positiveRealGoal` and
`admitPositiveRealOptimum` under an explicit `positiveRealPolicy()`.
For a [certified interval](domains/positive-real.md#check-a-portable-interval), use
`admitPositiveRealBounds` and `positiveRealBoundsPolicy()` from the same admission module.
Each policy permits the common problem rule and one conclusion. Matching endpoints
establish an exact value. Distinct endpoints establish only the stated bounds.

Use the [ordered-word checker](domains/ordered-transform.md) for finite-state
and streamed weights. It checks ordered sums directly under its own contract.
The existing Node CLI, `verifyProof`, and `admitProof` keep their previous
admission rules. The native verifier requires explicit policy selection too.

## What replay checks

When the witness is omitted, the linear constructor searches an exact basis of the left kernel for a vector whose dot product with the right-hand side is nonzero. The Schur constructor factors the PSD predecessor, finds the first kernel basis vector with nonzero coupling, and scales it to give full-matrix energy `-1`. Its target includes the exact resulting direction. To prove a different prescribed direction, provide the corresponding witness. Both searches use bounded rational elimination. The tree constructor visits nodes left first, stopping each branch at the first eligible cost at or below the limit. An uncovered leaf supplies the strict high path. It visits each node at most once and uses linear storage. All four constructors pass the result through proof replay. Supplying a witness requests replay of that exact witness.

**Original-coordinate linear inconsistency.** The object `system` contains `variables`, `matrix` and `rhs`. The rule checks $A^T y=0$ and $b^T y\ne0$ for the supplied left vector $y$. Any solution of $Ax=b$ would force $b^T y=0$. Zero rows and zero variables retain their declared dimensions. Call `certifyLinearInconsistency(system, { left })` to package the supplied witness.

**Univariate sum of squares.** Replay compares every coefficient of the declared polynomial with the sum of the supplied squared polynomials. Coefficients are in ascending degree order, with redundant high zeros excluded from the target. The zero polynomial is `["0"]` and admits an empty square list. Call `certifySumOfSquares(coefficients, { squares })` to package the supplied witness. For degree at most eight, `planProof('sum-of-squares', { coefficients, proposal: 'bounded' })` tries to construct an exact identity and passes it through the same replay.

**Singular Schur witness.** For the full symmetric form $H=\begin{pmatrix}A&b\\b^T&c\end{pmatrix}$, replay checks that `predecessorLdl` reconstructs the positive semidefinite leading block $A$, that the supplied vector $z$ satisfies $Az=0$, and that $b^Tz\ne0$. It forms $w=[sz;1]$ from the supplied scale $s$ and confirms $w^THw<0$ by exact arithmetic in the original coordinates. Use `certifySingularSchur(matrix, { predecessorLdl, kernel, scale })`.

**Stopping cover and strict high path.** A stopping-tree `problem` contains `nodes`, `delay` and `limit`. Node zero is the root. A leaf has `kind` and rational `cost`, while a fork also names its two children by index. Each child follows its parent in `nodes` and has one incoming edge. `delay` is an unsigned 32-bit integer. Every leaf is eligible and a fork is eligible from depth `delay` onward. A cover selects exactly one eligible node at or below `limit` on every root-to-leaf path. A strict high path follows actual edges and checks that every eligible node on it has cost above `limit`. Use `certifyStoppingCover(problem, { cover })` or `certifyStrictHighPath(problem, { path })`.

**Affine quadratic.** The problem is to minimize $f(x)=x^THx/2+c^Tx$ over real $x$ satisfying $Ax=b$. The verifier checks the point against the original constraints. It proves that the supplied columns $Z$ span the entire constraint kernel by checking $AZ=0$, a nonsingular minor of $Z$ and a nonsingular minor of $A$ whose sizes sum to the ambient dimension. It reconstructs $Z^THZ$ from the supplied unit lower-triangular $L$ and positive diagonal $D$, and verifies $Z^T(Hx+c)=0$. Along any feasible displacement $h$, the objective difference is then $h^THh/2$, strictly positive for nonzero $h$. For a singleton feasible space, the basis and restricted factors are empty.

**Standard-form linear program.** Replay binds the exact input $\min c^Tx$ subject to $Ax=b$ and $x\ge0$. For optimality it checks primal feasibility, $A^Ty\le c$, and equality of the primal and dual objectives. For infeasibility it checks a supplied Farkas multiplier with $A^Ty\ge0$ and $b^Ty<0$. For unboundedness below it checks a feasible base point and a nonnegative ray $r$ satisfying $Ar=0$ and $c^Tr<0$. The planner searches for primal-dual and improving-ray witnesses, then tries phase-I dual bases for a Farkas multiplier. Every attempted square solve uses the shared `systems` budget. `certifyLinearProgram` also accepts an independently supplied witness for any of the three outcomes.

**Signed Gram block.** When the two vectors are collinear, a strictly negative diagonal entry gives a simpler witness. The planner and verifier choose the first such index $i$ and use the coordinate vector $e_i$. Its quadratic value is $B_{ii}$. With a zero determinant and no negative diagonal, search stops without a certificate. This requires the new `negativeGramCoordinate` rule. The existing determinant-based Lean adapter accepts only the independent-vector rule.

For independent inputs $u,v$ and $c>0$, the verifier reconstructs $B=c(uu^T-vv^T)$, the Gram determinant $\Delta=(u\cdot u)(v\cdot v)-(u\cdot v)^2>0$, and $w=(u\cdot u)v-(u\cdot v)u$. It checks the resulting value $w^TBw=-c\Delta^2<0$ by exact arithmetic. The claim is about this block, and replay checks that the matrix in the proposition is the matrix in the proof. [Lean source](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/ExceptionalZero/ProbeGramNegativity.lean)

**Positive definite.** The direct rule checks $A=LDL^T$ and the shape and signs of the factors. The shifted-factor rule checks $\tau>0$ and $\lVert A-\tau I-RR^T\rVert_F^2<\tau^2$. The strict bound controls the possible negative contribution of the residual in every nonzero direction. [Lean soundness theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean)

**Spectral core shift.** The P22c companion rule proves $H\succeq -\varepsilon I$. The planner constructs the orthogonal projector $P$ from the rational columns of $C$. Replay checks $P^T=P$, $BC=I$ and $P=CB$ using supplied coordinate rows $B$. These imply $P^2=P$ and give the complete range. It checks $\|(I-P)H\|_F^2\le\eta^2$ and $0\le\eta\le\varepsilon/4$ across the entire ambient space. It verifies positive semidefiniteness of $C^THC+(11\varepsilon/12)C^TC$ through a supplied LDL factor with nonnegative pivots. `eta` defaults to `epsilon/4`. [Lean source-core rule](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICARound4/ArithmeticFrontier/SourceColumnCore.lean)

**Whole-complement budget.** The `wholeComplementBudgetShift` rule independently checks orthogonal, full-rank core and complement bases. It verifies $H+\varepsilon I\succeq\gamma I$ on the core and $\lVert Hy\rVert^2\le\gamma(\varepsilon-\gamma/4)\lVert y\rVert^2$ on the complement. Together these imply $H\succeq-\varepsilon I$. To prove a strict bound for a requested shift, verify a lower bound with a smaller `epsilon` and preserve that exact stronger statement in the supplied goal. Native replay requires `wholeComplementBudgetShift` in the supplied policy allowlist.

`lean-adapter-cli.mjs --spectral-checker` generates a compact consumer for `spectral-core-shift`. It defines the projector through the two checked factors and uses the kernel to replay rational symmetry and whole-complement leakage. Compile `lean/EncabulatorSpectralReplay.lean` after `lean/EncabulatorSpectralCore.lean` and make both modules available to Lean for the generated consumer.

For a decomposition $v=p+q$ into the projector range and its orthogonal complement, put $a=\|p\|$, $b=\|q\|$. The core bound gives the $p$-energy estimate and the full leakage bound controls both cross and $q$-energy. The shifted energy is at least $\varepsilon a^2/12-2\eta ab+(\varepsilon-\eta)b^2$, which is at least $\varepsilon(a-3b)^2/12$. The test with a zero cross block and a negative discarded sector exercises why the verifier must measure all of $(I-P)H$. The Frobenius criterion is sufficient and can fail for a matrix that still satisfies the requested bound. Verification concerns the supplied rational H.

## Portable format and trust boundary

The [machine interface](MACHINE.md) accepts streaming NDJSON requests for bounded planning and exact target admission.

`verify.mjs` exports `encodeProof`, `decodeProof` and `verifyProof`, plus `linearPolicy` and `verifyLinearProof(proof, goal, policy)`, which replay closed linear certificates with up to 1,024 variables under [policy version 2](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md#linear-policy-version-2). `planner.mjs` exports `planProof` and proof constructors. Verification works without the planner or linear-program search module. The checker recomputes exact arithmetic, premises, and the final proposition. Use [target admission](ADMISSION.md) when the proof must match an independently supplied canonical goal.

The `riemann-encabulator/proof-v1` document contains `format`, `steps`, `conclusion` and `statement`. Each step supplies `id`, `rule`, ordered `premises` referring to earlier steps, and a rule-specific `witness`. Premises must have the rule's expected types and refer to the same checked objects where the mathematical rule requires it. The conclusion must reach every step. New rule modules ship with the verifier and enter its built-in rule table. Replay rejects unrecognized rules and supplied statements that differ from the recomputed result.

The wire encoding uses UTF-8 JSON with lexicographically sorted keys, two-space indentation and one final LF. Use `encodeProof` to write the format, including on Windows. It gives the verifier one portable representation and makes repeated keys and ambiguous numeric spellings invalid. Exact numbers are strings such as `"0"`, `"15"` and `"-3/7"`. Fractions have a positive denominator and are reduced, with `/1` omitted. Dimension limits are 24, rational input numerators and denominators are capped at 256 decimal digits, checked rational intermediates have a 16,384-bit limit, and proofs have at most 64 steps and 1 MiB of encoded text.

These are finitely checkable claims about the supplied rational data. The arithmetic code and registered rules are the mathematical trust base for JavaScript replay. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) records the available theorem and instance evidence. Refinement of the JavaScript verifier has a separate scope.

## Exact finite mathematics

The [domain modules](domains/README.md) provide callable exact algorithms and
certificate checks for real algebraic roots, rational functions, rational
polynomial factorization and triangular systems, optimization, graph
certificates, linear dynamics, finite probability, tensor contraction,
planar geometry, and rational homology.
