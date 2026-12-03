# Limitations

## Choosing a component

| Component | Mathematical and operational boundary |
| --- | --- |
| Bounded Rust core | Exact integer and rational operations on represented finite inputs. Each function has a shape, capacity and scratch contract. A valid mathematical result may exceed the capacity of an intermediate. The caller budgets input sizes and storage. [Numerics](NUMERICS.md) · [Errors and workspace](guide/08-errors-and-resources.md) |
| Optional Rust profiles | Separate crates provide metered arbitrary precision, Gaussian rational arithmetic, directed rational enclosures and other finite domains. Validated interval claims apply to the entire supplied box or cell under the operation's stated premises. [Profile guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md) |
| Portable proof tools | A verifier replays a finite proof against a separately supplied goal and resource policy. Closed proofs and conditional spectral derivations have distinct results. A conditional result records the hypotheses the caller must establish. [Rule contracts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md) |
| Formal evidence | Source links, kernel-checked instances and general typed-checker results have different scopes. The implementation proof for the native signed-Gram terminal decision assumes normalized rationals. A whole-program proof for the Rust verifier and its parser remains open. [Lean coverage](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) |

The core and profiles operate on supplied mathematical data. To use a conclusion about an external model, establish the correspondence, error and domain assumptions for that model. Cryptographic side-channel resistance, hardware certification and worst-case latency fall outside the qualification scope. The 2.0 candidate is an unpublished prerelease. [Release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md)

## Exact rational certificate boundary

The core's rational shifted-factor checker treats a failed inequality as inconclusive. For a nonzero vector, zero energy refutes strict positive definiteness and is compatible with positive semidefiniteness. Each routine checks the particular finite matrix and supplied factor or witness. If a checked intermediate exceeds capacity, the call returns an arithmetic error. The optional validated-real profile has a separate checker for a family of symmetric interval matrices. [Core certificate example](guide/04-certificates.md) · [Uniform interval certificates](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/validated-real/README.md#uniform-interval-systems)

## Ordinary polynomial boundary

Polynomial operations take exact ascending finite coefficients. Ordinary
and repeated-node interpolation produce degree-bounded rational polynomials.
The centered moment projection acts on its supplied finite coefficient window.
The coefficient metric measures a monomial coordinate image. Physical
metrics and rational-cell integration each have their own guides and exact
premises. [Moments and jets](guide/09-moments-and-jets.md) · [Rational cells](guide/14-piecewise-energy-and-laplace.md)

## Abstract block-matrix boundary

The inherited block checks verify the specific supplied finite equality.
The successor core constructs exact rank, range and kernel witnesses,
and separately verify a canonical response for a symmetric singular matrix.
Positive definiteness, invertibility and complete eigenvalue information
require their own checks. Arithmetic and resource errors carry no mathematical
verdict. [Linear systems](guide/10-linear-systems.md) · [Canonical Schur operations](guide/11-canonical-schur.md)

## Finite tree boundary

The tree APIs accept supplied static finite binary trees with root-zero,
parent-before-child indexing. They reject shared children and disconnected
topology. Threshold predicates and constructive cover/path checks use the
same topology and delay convention. The signed integer Charges branch
returns checked finite witnesses. Adaptive observation processing and
analytic cofinal results are outside these contracts. See the [finite
tree guide](guide/07-finite-trees.md).

## Qualification and measurement boundary

An archived test run records what its particular revision and inputs exercised. Package reconciliation checks archive identity across hosts. A benchmark on fixed examples describes those examples and includes result-checking overhead. The proposed release also requires separately authenticated scope approval, protected-verifier qualification, independent E6 review and the owner's decision. [Performance protocol](PERFORMANCE.md) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md#hosted-production-qualification-v1)

## Operational interpretation

Consult [numerical contracts](NUMERICS.md#execution-and-secret-data-boundary) for the execution and secret-data boundary, and [errors and resources](guide/08-errors-and-resources.md) before integrating runtime-sized inputs.
