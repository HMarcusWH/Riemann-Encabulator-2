# Encabulator proof runtime

This opt-in companion constructs and independently replays finite proofs over exact rational inputs. It uses Node.js 22 or later and its built-in `BigInt` arithmetic. The companion has no package dependencies.

## Run a proof

From this directory, generate the certificate and verify it against a separately supplied conclusion.

```sh
node cli.mjs plan affine-quadratic examples/affine-quadratic.input.json > affine-proof.json
node cli.mjs verify affine-proof.json examples/affine-quadratic.goal.json
node --test
```

The affine example verifies a unique global minimum at `(1, 2)` with value `-9/2`. It includes redundant constraints and an ambient Hessian with a negative direction outside the feasible space. The verifier accepts a proof file by itself and prints the conclusion it recomputed. Supplying a goal also checks that the proof establishes the proposition the caller intended.

| Planner family | Input | Verified conclusion |
| --- | --- | --- |
| `affine-quadratic` | Symmetric Hessian, linear term, equality constraints and right-hand side | Exact unique global minimizer and its value |
| `signed-gram` | Two rational vectors and a positive rational coefficient | Non-positive-semidefiniteness of their specific signed Gram block, with the witness and energy |
| `positive-definite` | Exact symmetric matrix and optional rational `shiftedFactor` | Positive definiteness of that matrix |

Each family has an input and independently written expected goal under `examples/`. For `positive-definite`, a supplied shifted factor selects the residual-bound rule. A matrix alone selects constructive exact LDL. Both strategies prove the same typed proposition. A failed search for a supported witness returns `NO_CERTIFICATE`. Parse failures, failed checks and exhausted resource budgets are distinct from a verified proposition.

## What replay checks

**Affine quadratic.** The problem is to minimize \(f(x)=x^THx/2+c^Tx\) over real \(x\) satisfying \(Ax=b\). The verifier checks the point against the original constraints. It proves that the supplied columns \(Z\) span the entire constraint kernel by checking \(AZ=0\), a nonsingular minor of \(Z\) and a nonsingular minor of \(A\) whose sizes sum to the ambient dimension. It reconstructs \(Z^THZ\) from the supplied unit lower-triangular \(L\) and positive diagonal \(D\), and verifies \(Z^T(Hx+c)=0\). Along any feasible displacement \(h\), the objective difference is then \(h^THh/2\), strictly positive for nonzero \(h\). For a singleton feasible space, the basis and restricted factors are empty.

**Signed Gram block.** For the two inputs \(u,v\) and \(c>0\), the verifier reconstructs \(B=c(uu^T-vv^T)\), the Gram determinant \(\Delta=(u\cdot u)(v\cdot v)-(u\cdot v)^2>0\), and \(w=(u\cdot u)v-(u\cdot v)u\). It checks the resulting value \(w^TBw=-c\Delta^2<0\) by exact arithmetic. The claim is about this block, and replay checks that the matrix in the proposition is the matrix in the proof. [Lean source](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/ExceptionalZero/ProbeGramNegativity.lean)

**Positive definite.** The direct rule checks \(A=LDL^T\) and the shape and signs of the factors. The shifted-factor rule checks \(\tau>0\) and \(\lVert A-\tau I-RR^T\rVert_F^2<\tau^2\). The strict bound controls the possible negative contribution of the residual in every nonzero direction. [Lean soundness theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICARound4/ArithmeticFrontier/FiniteCertificateSoundness.lean)

## Portable format and trust boundary

`verify.mjs` exports `encodeProof`, `decodeProof` and `verifyProof`. `planner.mjs` exports `planProof` and constructors for the three families. Verification only needs `verify.mjs` and `exact.mjs`, plus `cli.mjs` for a command-line verifier. It never imports the planner or trusts its computations. The checker recomputes exact arithmetic, premises, and the final proposition.

The `riemann-encabulator/proof-v1` document contains `format`, `steps`, `conclusion` and `statement`. Each step supplies `id`, `rule`, ordered `premises` referring to earlier steps, and a rule-specific `witness`. Premises must have the rule's expected types and refer to the same checked objects where the mathematical rule requires it. The conclusion must reach every step. The verifier rejects unrecognized rules and supplied statements that differ from the recomputed result.

The wire encoding uses UTF-8 JSON with lexicographically sorted keys, two-space indentation and one final LF. Use `encodeProof` to write the format, including on Windows. It gives the verifier one portable representation and makes repeated keys and ambiguous numeric spellings invalid. Exact numbers are strings such as `"0"`, `"15"` and `"-3/7"`. Fractions have a positive denominator and are reduced, with `/1` omitted. Dimension limits are 24, rational input numerators and denominators are capped at 256 decimal digits, checked rational intermediates have a 16,384-bit limit, and proofs have at most 64 steps and 1 MiB of encoded text.

These are finitely checkable claims about the explicitly supplied rational data. The format currently covers a fixed set of inference rules. Its mathematical trust base is the arithmetic code and those rules. The two linked Lean declarations document source mathematics for particular rules. An end-to-end Lean export or formal verification of this JavaScript verifier remains separate work.

## Exact finite mathematics

The [domain modules](domains/README.md) provide callable exact algorithms and
certificate checks for real algebraic roots, rational functions, rational
polynomial factorization and triangular systems, optimization, graph
certificates, linear dynamics, finite probability, tensor contraction,
planar geometry, and rational homology.
