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
| `signedGramBlock`, `explicitGramWitness`, `negativeQuadraticForm` | The exact signed rank-two block and its canonical witness. Replay verifies the positive Gram determinant and strictly negative full quadratic value. |
| `orthogonalCore`, `wholeComplementLeakage`, `shiftedCorePsd`, `spectralCoreShift` | A lower bound for the full symmetric form. Require the exact projector and complete image, the Frobenius bound on the entire discarded part, and the shifted form on the core's physical metric. |
| `linearProgramCertificate` | Optimality from feasible primal and dual data and equal exact values, infeasibility from `Aᵀy ≥ 0` and `bᵀy < 0`, or unboundedness from a feasible point and a strictly improving nonnegative kernel ray. |
| `linearInconsistency` | Inconsistency of the original system from `Aᵀy = 0` and `bᵀy ≠ 0`. |
| `sumOfSquares` | Nonnegativity on the real line from the full exact coefficient identity for a sum of rational polynomial squares. |
| `singularSchurWitness` | Strict negativity of the full one-shell form. Check the original predecessor's positive-semidefinite congruence, `Az = 0`, coupling `bᵀz ≠ 0`, and the energy at `(scale·z, 1)`. |
| `stoppingCover`, `strictHighPath` | A stopping cover selects one eligible node on every root-to-leaf path with cost at most the limit. A strict high path follows actual edges to a leaf and exceeds the limit at every eligible node. Fork eligibility starts at the declared delay. |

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
