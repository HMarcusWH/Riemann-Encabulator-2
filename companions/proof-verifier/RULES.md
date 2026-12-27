# Portable rule contracts

Literal and problem steps introduce inputs with no premises. Each derived step names earlier checked inputs of the required rule types. Composite
rules bind shared inputs by their exact step identities. A successful replay
recomputes the final proposition, checks the proof's declaration, and compares
the entire result with the independently supplied goal. The proof-v1 format
establishes closed propositions. The caller policy can disable any rule or
lower a resource limit. The [conditional format](CONDITIONAL.md) can import a
closed result and derive a new conclusion under explicit caller-authorized hypotheses.

| Rules | Result and accepting check |
| --- | --- |
| `rationalScalar`, `rationalVector`, `rationalSymmetricMatrix` | Exact literal facts with canonical reduced rationals, bounded dimensions, and entrywise symmetry for matrices. |
| `quadraticProblem`, `linearProgramProblem` | Exact original-coordinate problems with matched variables, constraint rows and right-hand sides. A linear program uses equality constraints and nonnegative variables. |
| `rationalLinearSystem`, `rationalPolynomial`, `stoppingTreeProblem` | Exact original linear system with explicit dimensions, trimmed polynomial over the rationals, or finite root-zero binary tree with unique parent and increasing child indices. |
| `positiveByLdl`, `positiveByShiftedFactor` | Positive definiteness from unit lower-triangular congruence with positive diagonal, or a positive shift exceeding the full Frobenius residual. |
| `affineFeasibility`, `kernelBasis` | A point satisfying the original equations and a complete independent constraint kernel. Original-coordinate rank and basis minors give the complementary rank bounds. |
| `positiveOnKernel`, `stationaryOnKernel`, `uniqueGlobalMinimum` | Positive restricted Hessian and zero restricted gradient for the same problem, point and kernel. The exact quadratic difference is strictly positive in every nonzero feasible direction. |
| `negativeGramCoordinate` | From a checked signed Gram block, reconstruct the first strictly negative diagonal, its unit vector and that exact quadratic value. The rule takes a null witness and fails if every diagonal is nonnegative. |
| `signedGramBlock`, `explicitGramWitness`, `negativeQuadraticForm` | The exact signed rank-two block and its canonical witness. Replay verifies the positive Gram determinant and strictly negative full quadratic value. |
| `orthogonalCore`, `wholeComplementLeakage`, `shiftedCorePsd`, `spectralCoreShift` | A lower bound for the full symmetric form. Require the exact projector and complete image, the Frobenius bound on the entire discarded part, and the shifted form on the core's physical metric. |
| `linearProgramCertificate` | Optimality from feasible primal and dual data and equal exact values, infeasibility from `Aᵀy ≥ 0` and `bᵀy < 0`, or unboundedness from a feasible point and a strictly improving nonnegative kernel ray. |
| `linearInconsistency` | Inconsistency of the original system from `Aᵀy = 0` and `bᵀy ≠ 0`. |
| `sumOfSquares` | Nonnegativity on the real line from the full exact coefficient identity for a sum of rational polynomial squares. |
| `singularSchurWitness` | Strict negativity of the full one-shell form. Check the original predecessor's positive-semidefinite congruence, `Az = 0`, coupling `bᵀz ≠ 0`, and the energy at `(scale·z, 1)`. |
| `stoppingCover`, `strictHighPath` | A stopping cover selects one eligible node on every root-to-leaf path with cost at most the limit. A strict high path follows actual edges to a leaf and exceeds the limit at every eligible node. Fork eligibility starts at the declared delay. |
| `positiveRealFilterProblem`, `positiveRealFilterOptimum` | Explicitly enabled closed filter certificates. Check one normalized polynomial and one global sign against a box lower bound for each allowed sign. |
| `positiveRealFilterBoundsV1` | Derive a rational interval from the same problem rule, with an exact factorization, a Bernstein cover and a contact decomposition for each sign. Requires separate opt-in. |

The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) records pinned source
declarations, audited bridge evidence, and exact trust-zero instance replays.
It distinguishes a checked Lean proposition from replay of the Rust executable.

The [native signed Gram scalar check](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/native-signed-gram-refinement.md)
has a separate implementation refinement. Its complete Rust decision
expression is translated to Lean and checked for all canonical rational
inputs. The receipt binds the translation, its Rust call site and the
checked equivalence theorem.

The same byte, shape, step and rational limits apply to all listed rules. The
aggregate work budget is charged before rational parsing and arithmetic, proof
steps and explicit tree witness passes. Both the native command and WASI build
use the same rule table and source-identity construction.

The independent [Python Fraction oracle](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/check_proof_v1.py)
reconstructs every conclusion in this table from canonical proof and goal
files. It enumerates complete stopping paths, checks LP complementary
slackness and reconstructs the physical core restriction from the original
matrix. Run `python verification/check_proof_v1.py proof.json goal.json` to
print the recomputed proposition. The Rust executable additionally applies
the caller's policy and work meter and emits an admission receipt.

## Positive-real filter optimum

Enable `positiveRealFilterProblem` and `positiveRealFilterOptimum` for this proof.
The first step has no premises. Its witness is the problem object. Use
`kind = positiveRealHingeV1`, integer `rows` in 1 through 4096, integer
`columns` in 1 through the permitted dimension, a flat `rowMajor` array of
reduced rational strings, and a sorted nonempty subset of `["-1", "1"]` as
`signs`. Every sign is a string. Each row is processed separately and all
rows share one work meter.

The second step consumes the first. Its witness includes the coefficients
`a`, a single allowed `sign`, the `boundary` method, the proposed optimum
`value` and an ordered `lower` array. Use one `{sign, box}` for every sign in
the original problem. A box lists pairs of zero-based row indices in strictly
increasing order and rational weights in (0,1]. An omitted index means zero.

For a real polynomial with constant coefficient 1, check a nonnegative real
part on the circle. Method `l1` requires the sum of absolute nonconstant
coefficients to be at most one. Method `chebyshev` covers [-1,1] with dyadic
subintervals and bounds variation from the midpoint using the derivative
bound $\sum_{j>0} j^2 |a_j|$. A negative sample rejects the certificate.
An undecided interval after depth 18 returns a resource limit.

For each allowed sign $s$, minimize $\sum_i \max(0,s(Ba)_i)$ over these
normalized polynomials. A feasible witness for a single sign attains the
claimed value $q$. Each sign also needs a dual lower bound. Form $b=sB^Tu$
from its box and require $T-qI$ to be positive semidefinite, with
$T_{ij}=b_{|i-j|}$. Exact Schur elimination checks this condition, including
the vanishing cross terms required at a zero pivot. The verifier derives
all pivots internally.

For any feasible polynomial, the Fejér–Riesz factorization of its nonnegative
real part supplies a trace-one positive semidefinite Gram matrix $X$. Taking
the real part gives a real symmetric Gram with $a_j=2\sum_i X_{i,i+j}$ for
$j>0$. The box pairing $b^Ta=\operatorname{tr}(TX)$ is at least $q$ and
at most the hinge cost. Equality with the feasible witness establishes the
optimum over the permitted signs. This finite argument depends on the
factorization theorem. A Rust receipt covers the supplied finite matrix. Source
construction and kernel replay require their own evidence.

The caller supplies `{type: "positiveRealFilterOptimum", problemSha256, value}`
separately. Hash the canonical problem bytes, including their final LF.
The rational value is an input subject to the digit limit. The problem
occurs once in the proof. Only this compact statement is copied into the
receipt. Run `python verification/check_proof_v1.py --allow-filter proof.json goal.json`
to check the same certificate with the independent oracle.

## Positive-real filter bounds

The `bounds-policy` command enables exactly `positiveRealFilterProblem` and
`positiveRealFilterBoundsV1`. The caller's goal contains `type` set to
`positiveRealFilterBoundsV1`, `problemSha256`, `lower` and `upper`. Use canonical
rational strings for $0\le L\le U$. The same closed proof format, matrix,
ordered signs, exact arithmetic meter and wire ceilings apply. A lower endpoint
equal to the upper endpoint proves the exact optimum while retaining this
interval statement type.

The second step consumes the original problem. Its witness has six fields.
`value` is $L$, `upper` is $U$, and `lower` contains one item per sign. The
chosen `sign` and the normalized Chebyshev coefficients `a` must attain hinge
cost $U$ on the supplied matrix. The `boundary` object certifies nonnegativity
on $[-1,1]$ as follows.

| Field | Required content |
|---|---|
| `kind` | `bernsteinV1` |
| `left` and `right` | Nonnegative integer powers $p$ and $q$ of $1+x$ and $1-x$ |
| `square` | Nonempty array for $S(x)$ in ascending powers with nonzero leading coefficient. Use `["1"]` for no square factor. |
| `residual` | Array for $R(x)$ in ascending powers padded to exactly $d-p-q-2\deg S$ coefficients where $d$ is the column count |
| `tree` | Left-first preorder string of at most 4,095 binary digits. `1` bisects, `0` verifies a leaf. Maximum depth is 30. |

Replay checks the entire coefficient identity
$\sum_j a_j T_j(x)=(1+x)^p(1-x)^q S(x)^2 R(x)$. It converts $R(2t-1)$
to the Bernstein basis on $[0,1]$ and applies exact de Casteljau subdivision
at each split. Every leaf must have nonnegative Bernstein coefficients.
A negative coefficient on a proposed leaf defeats this certificate even when a
finer subdivision might succeed. The verifier rejects missing or trailing nodes.

Each lower item contains `sign`, `box`, `value` and `contacts`. The box uses the
same sparse format as the optimum rule. The sign-specific value $q_s$ is
a rational string. An empty contact list is permitted. Otherwise supply up to
$d$ pairs `[x, mass]` of rational strings, strictly increasing in $x$ on
$[-1,1]$, with positive masses. The checker recomputes every signed box moment
and checks

$$
s\sum_i u_i B_{ij}=q_s\,\mathbf{1}_{j=0}+\sum_k t_k T_j(x_k).
$$

For any feasible normalized competitor $b$, its hinge sum dominates the box
pairing. The right side paired with $b$ equals
$q_s+\sum_k t_k P_b(x_k)\ge q_s$. The checker requires $L=\min_s q_s$.
This argument uses the entire feasible polynomial class even though the
certificate names only finitely many contact points. The bounds apply to the
given finite problem.

## Linear policy version 2

The `linear-policy` command (`linear_policy()` in Rust and the Python SDK,
`linearPolicy()` in `@riemann-encabulator/proof-runtime`) emits
`riemann-encabulator/rust-proof-policy-v2`. It enables only
`rationalLinearSystem`, `linearInconsistency`, `linearProgramProblem` and
`linearProgramCertificate`, and adds one limit, `maxLinearDimension`, with a
ceiling of 1,024. Those four rules and the goals `linearSystemInconsistent`,
`linearProgramOptimal`, `linearProgramInfeasible` and `linearProgramUnbounded`
use it in place of `maxDimension`, so a closed linear certificate may have up to 1,024 variables
and constraints. Every other limit, the exact arithmetic meter and the wire
ceilings are unchanged. A version 2 policy must list only linear rules, and
`maxLinearDimension` must lie between `maxDimension` and 1,024.

The version 1 linear limits still apply. The default policy
still refuses a 25-variable system with `resource_limit`. A conditional policy
cannot embed a version 2 closed policy. In Node.js use
`verifyLinearProof(proof, goal, policy)`; in Python run
`python verification/check_proof_v1.py --linear-policy policy.json proof.json goal.json`.
`verification/check_linear_policy.py` checks that all three verifiers establish
the degree-5 packet in `qa/integration/beilinson-soule/obstruction-d5` under
version 2, refuse it under version 1, and reject the same altered packets.

### What each runtime enforces

Admission and resource metering belong to the Rust verifier. The Node.js runtime
and the Python oracle check the mathematics independently, but they do not meter
everything a version 2 policy can restrict. Each declares what it enforces:
`LINEAR_CAPABILITIES` in `verify.mjs` and in `check_proof_v1.py`.

| Limit | Rust | Node.js | Python |
| --- | --- | --- | --- |
| `maxSteps`, `maxWireBytes`, `maxNodes`, `maxDepth`, `maxLinearDimension` | enforced | enforced | enforced |
| `maxInputDigits` | enforced | ceiling only | ceiling only |
| `maxComponentBits` | enforced | ceiling only | unsupported |
| `maxWork` | enforced | unsupported | unsupported |
| `maxDimension` | not applicable | not applicable | not applicable |

- **Enforced.** Any requested value applies.
- **Ceiling only.** A fixed cap equal to the ceiling applies; a tighter value cannot.
- **Unsupported.** The quantity is not metered.
- **Not applicable.** `maxDimension` bounds only nonlinear rules, which version 2 does not admit.

A ceiling-only or unsupported limit set below its ceiling is refused, never
ignored. Node.js throws `UNSUPPORTED_LIMIT`, which admission reports as
`unsupported`. Python raises `PolicyRefusal` with `category` `"unsupported"`. Both name the
limit and the phase `policy`. For strict admission under such a policy, use Rust.
An enforced limit that a packet exceeds is a `RESOURCE_LIMIT` refusal naming the
limit and the phase `proof`, `goal` or `replay`.

The checker's boundary corpus tightens each limit alone on two rows `[10]` with
right sides 1 and 2 and left witness `[1, -1]`. It finds the least value Rust
accepts and compares every runtime at that value and one unit on either side.

| Limit | Least value Rust accepts |
| --- | ---: |
| `maxComponentBits` | 4 |
| `maxDepth` | 6 |
| `maxInputDigits` | 2 |
| `maxLinearDimension` | 2 |
| `maxNodes` | 39 |
| `maxSteps` | 2 |
| `maxWireBytes` | 843 |
| `maxWork` | 20 |

Each outcome, limit name and phase must match the declared capability. One
difference is declared, not hidden: Rust bounds a goal's dimensions while reading
it (phase `goal`), whereas Node.js and Python apply the same ceiling during replay.
No runtime reports the rule at which a refusal happened, so the corpus compares
phases instead.

The WASI launcher has the `linear-policy` command too. On 2026-12-26, a module
built for `wasm32-wasip1` emitted the same bytes as the native command and the
stored packet policy, and `verification/check_rust_proof_verifier.mjs --wasi`
established the degree-5 packet under version 2 and refused it under version 1.
The SDK and WASI share the Rust logic, so they are not independent implementations.
