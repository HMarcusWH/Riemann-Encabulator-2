# Mathematical verification of analytical certificate rules

The five propositions in [Targets.lean](Targets.lean) were elaborated under warnings-as-errors and their UTF-8 bytes were committed locally by SHA-256 before the proof bodies were written. The commitment is [Targets.sha256](Targets.sha256), also pinned in the replay driver. It binds the types used here. A local hash alone gives no independent timestamp or third-party statement review.

## Scope

| Theorem | Exact conclusion and limits |
|---|---|
| completion | An identity on two arbitrary real inner-product spaces. The form of the block matrix expands into the two vector squares and three slacks of a joint residual estimate. The coefficient γ and pointwise budget r can be arbitrary reals. |
| whole_complement | If γ is positive, the core has floor γ, and each complementary direction y has a budget between the joint residual and the shifted ceiling, the original block quadratic form is nonnegative on every pair x,y. No commutation or invertibility is used. |
| dual_bound | For a finite family of vectors in any real inner-product space, any real linear combination gives a Gram lower bound on the squared norm of a target. Equality holds precisely when the combination equals the target. Linear dependence is allowed. |
| contraction_error | For a map T on a normed additive commutative group satisfying the declared contraction bound with 0 ≤ q < 1 and a supplied fixed point u, the distance from x to u is at most the residual norm divided by 1−q. Existence of u and the contraction bound remain premises. |
| shell_factor | For any finite family of real shell weights and a real core weight summing to one, the final scalar factor in the nested compression argument is at most 4k/(2k+1). This includes k=0. Orthogonal decomposition, operator estimates and convergence of the infinite sequence require separate proof. |

The real block theorem uses squared norms of By and Cy. In an orthogonal decomposition with self-adjoint C these are exactly the quadratic values of B*B and C². The budget may be an arbitrary function of y. A matrix inequality with a positive semidefinite budget operator supplies one such function. The maps in Lean are algebraic linear maps, so the result applies to bounded real operators and finite matrices by forgetting continuity. Strict positivity needs a margin.

For the dual theorem, take the synthesis vector w to be the finite sum of real coefficients times their witnesses. The difference between the squared target norm and the claimed lower bound is exactly the squared norm of w−r. A complex implementation can represent complex coefficients by two real coefficients on each pair of vectors v, iv using the real part of the inner product. The correspondence for a particular complex observation convention, analytic integrals, support and numerical enclosures remains a separate obligation.

These are general mathematical rules. Executable parsing, object identity, basis conversion, arithmetic, residual construction, uniform interval checks and the concrete software implementations remain outside the Lean statements. The formalization uses elementary Hilbert-space identities and the classical contraction estimate. The joint budget extends the earlier Encabulator compression study. Historical priority is unassessed.

## Replay

From this directory, audit the retained bytes and logs with Python 3.

~~~text
python -B replay.py audit
~~~

For an independent local run use Lean 4.33.0-rc2 at compiler revision d8b18978322de05a8f3dba51ef03cf5461676c17, provide its actual executable with the matching leanchecker beside it, and prepare the [pinned dependencies](dependencies.json) as prebuilt Lake packages. A new receipt directory must be unused.

~~~text
python -B replay.py run PATH_TO_LEAN PATH_TO_LAKE_PACKAGES NEW_RECEIPT_DIRECTORY
python -B replay.py audit NEW_RECEIPT_DIRECTORY
~~~

The replay script adapts the previous strategy proof driver. It checks package Git revisions, elaborates the target file alone, appends the proof bodies from [Proofs.txt](Proofs.txt), compiles with fatal warnings, and replays the newly compiled local module with the stock Lean checker in a separate process. The five exact axiom reports are matched against propext, Classical.choice and Quot.sound. A fresh dependency rebuild is appropriate when the prebuilt objects themselves need independent qualification. The stock replay uses the same proof assistant and imported dependencies. The offline audit checks consistency of the archived receipts. Neither amounts to an alternative kernel or a formal verification of the software.

The first development compile encountered coefficient-order simplification, a triangle inequality argument mismatch and a reciprocal simplification issue. All were corrected within the proof bodies without changing the committed propositions. The validated run records the toolchain, phase timings and input hashes in [runs.json](verified/runs.json). No compiled objects are needed in this source directory.
