# P22b finite generalized pencils and Sylvester separation

A generalized pair stores a symmetric rational form $H$ and a symmetric
positive definite rational metric $G$ on the same physical coordinates.
`check_generalized_pair` checks the shapes and actual symmetry, then verifies
positive definiteness through the P21b congruence and rank checks. An empty
pair is valid. The verified pair borrows its original forms so the verification
buffers can be reused for the other pair.

## Operator and acceptance

Let the domain and codomain dimensions be $n_e,n_o$. For a rational matrix
$V$ with $n_o$ rows and $n_e$ columns, the value is

$$\mathcal L(V)=H_o V G_e-G_o V H_e.$$

`sylvester_apply_into` evaluates the two products in that order using a
caller-owned $n_o n_e$-entry rational work matrix. Define $d=n_o n_e$. The
dense reference writes the row-major coefficient at row $in_e+j$, column
$kn_e+l$ as $(H_o)_{ik}(G_e)_{lj}-(G_o)_{ik}(H_e)_{lj}$. When either
dimension is zero its coordinate order is zero. A common shift of the
forms by a scalar times their respective metrics leaves $\mathcal L$ fixed.

For the proof over the reals, set $S_e=G_e^{-1/2}H_eG_e^{-1/2}$ and
$S_o=G_o^{-1/2}H_oG_o^{-1/2}$, both self-adjoint. Under the invertible
change $W=G_o^{1/2} V G_e^{1/2}$ the equation becomes $S_o W-W S_e=0$.
Diagonalizing these two symmetric forms gives one scalar equation in each
coordinate, with coefficient the difference of the corresponding generalized
eigenvalues. Therefore injectivity is equivalent to disjoint generalized
spectra, including multiplicities. An empty side implies vacuous disjointness.
Rank of a finite rational matrix agrees over the rationals and reals, since
both are given by the largest nonzero minor. Square roots and spectral values
are needed only in this proof.

`separation_certificate` constructs and checks full rank of the dense
operator, or constructs a nonzero original-coordinate kernel witness from the
verified rank dependencies. To construct the latter, pick a free column of
the operator, set its coefficient to $-1$, set the selected column coefficients
to the corresponding dependency vector, and set all other free coordinates
to zero. The public kernel checker independently contracts the original
forms against the resulting rectangular witness. The public separation
checker reconstructs the operator and verifies the supplied full-rank
certificate in its original coordinates. Arithmetic or scratch exhaustion
has a separate result from either mathematical decision.

## Capacity and evidence

The matrix-free application takes $O(n_o^2n_e+n_o n_e^2)$ bounded exact
arithmetic and needs $d$ output and $d$ scratch rational entries. The
independent direct kernel checker uses no scratch and takes $O(d^2)$.
The caller gives the maximum dense order on every dense route. The size
preflight checks $d^2$ before materialization. A dense decision needs $d^2$
operator rational cells, $d$ rational kernel storage, and the P20a square
rank workspace. The exact rank route runs in $O(d^3)$ bounded integer and
rational operations. A dense rejection from the explicit order limit leaves
all work buffers untouched. Arithmetic failures can leave partial work data.

The tests compare dense columns with matrix-free applications to every basis
matrix in a nonsymmetric rectangular coordinate shape. A hand-evaluated
double contraction supplies an exact physical-coordinate fixture. Separate
controls use known generalized eigenvalues with nonidentity metrics and
invertible rational changes of basis. The tests verify a nontrivial kernel
vector, stale and zero witnesses, stale rank evidence, symmetry and metric
premises, physical common shifts, empty cases, and checked dense limits.

```sh
cargo +1.85.1 test --offline --locked --test test_exact_sylvester
cargo +1.85.1 test --offline --locked --release --test test_exact_sylvester
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```

This standalone contract uses the classical self-adjoint Sylvester argument
above. The exact limiting fixture in Paper XXVII §3.3 uses the even frame
`(5, -8, 3)` and the odd frame `(5, -16, 9)` in coordinates `1, 2, 3`.
Compressing `diag(1, 4, 9)` and the Euclidean metric gives `(H_e,G_e)=(362,98)`
and `(H_o,G_o)=(1778,362)`. The independent Fraction replay and Rust
certificate recover `181/49` and `889/181` and verify disjointness for these
two limiting pencils. Upstream Lean coordinate bridges retain separate review.

## Polynomial separation

`polynomial_separation_into` constructs the two determinant polynomials
$P(t)=\det(H_e-tG_e)$ and $Q(t)=\det(H_o-tG_o)$ and proposes a Bézout
identity $A(t)P(t)+B(t)Q(t)=c$ with nonzero constant $c$. The degree
bound for each determinant comes from its dimension. A degree-$n$ claimed
polynomial is checked against the original pencil at $n+1$ distinct
exact points, so the two polynomials agree identically. The checker then
replays the entire Bézout polynomial coefficient by coefficient. A common
root would force $c=0$. The self-adjoint argument above therefore proves
the original Sylvester map is injective, including empty and repeated
within-pencil cases. All determinant samples use the same sign convention.

`check_polynomial_separation` accepts external witnesses through those same
independent checks. Its returned `SeparatedPencils` borrows both checked
physical pencils. `check_solution` certifies uniqueness only after checking
the proposed matrix against the supplied right-hand side in the original
coordinates. Use `polynomial_separation_workspace_size` to size the sample,
coefficient, and scratch buffers. Where the polynomial route returns no
certificate or exceeds arithmetic capacity, the dense rank and collision
replay remains available under its original limits.

[Research source map](../RESEARCH_EXTRACTION_MAP.md)
