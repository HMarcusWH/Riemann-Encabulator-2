# Finite metric-adjoint residual iteration

The actual operator has domain and codomain metrics Gx and Gy. To find the
adjoint direction v, solve `Gx v=Aᵀ Gy e` using the already verified metric
factors. The step computes `w=Av` and verifies the identity
`vᵀGx v = eᵀ Gy w`. A fixed nonnegative step h uses the actual directional
guard `h ||w||²≤2||v||²`. A uniform certificate independently checks the
exact form `C Gx−AᵀGyA` for positive semidefiniteness. Under this certificate,
`h C≤2` suffices for all residuals.

The exact adaptive step uses `h=||v||²/||w||²` when the direction is nonzero.
The original identity and positive definiteness imply a positive denominator.
At a zero direction, the exact stationary residual is retained. The API checks
the actual after-norm against the expanded loss and accumulates the losses
only on the supplied finite trace. If an iterate is supplied, independently
check `e=b−Ax`, the adjoint equation and the actual iterate update.

For a nonzero vector z in the metric-adjoint kernel, `zᵀGy Av=0`.
The original contraction with z is invariant on accepted steps. The squared
Cauchy–Schwarz bound gives the exact floor `(zᵀGy e₀)²/(zᵀGy z)`.
These finite checks do not require a complete kernel basis unless claiming
all blind components. Rank-one obstruction, distinct dense metrics,
exact step endpoint, stationary inconsistency, and wrong input checks
are covered. Source authority is the local finite derivation and the
classical Landweber identity. Master v1.8 S01 supplies the operation scope.
