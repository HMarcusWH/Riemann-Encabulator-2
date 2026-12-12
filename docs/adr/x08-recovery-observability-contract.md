# X08 exact recovery and blind subspaces

A joint Euclidean measurement uses $A=[P;C]$ with a row for each component
of both supplied blocks. The target is a state functional $\ell$ written in
its original coordinates. `minimum_norm_recovery_into` works with a prepared
P20b system for $A^T$. It either verifies a minimum-norm estimator or verifies
a state direction invisible to the measurements with nonzero target. These
are finite real-rational versions of the joint recovery and noise arguments.
[Corrected Native Source Transforms, Theorems 11.2–11.3](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Corrected_Native_Source_Transforms_Double_Exponential_Localization_Weil_OPICA_2026-10-24_v0_2_PROOFREAD.pdf)

## Recovery and amplification

The verified independent rows of $A^T$ give a basis $B$ of the actual range
of $A$. Solve its positive definite Gram equation $B^TBc=\ell[J]$, where
$J$ are the selected original state coordinates, and propose $r=Bc$.
The constructor stores $y$ with coefficients $c$ in those original columns
and zeros elsewhere. Independently check $A^Tr=\ell$ and $r=Ay$.
Any two solutions differ by a vector in $\ker A^T$, which is perpendicular
to the range of $A$. Thus this solution is the unique minimum-Euclidean-norm
estimator. Its squared amplification is $r^Tr$. If the proposed solution
fails the original equations, the prepared P20b system supplies an exact
obstruction $Az=0,\ell^Tz\ne0$. Checked capacity outcomes stay distinct from
mathematical unrecoverability.

For data $u$ and a declared Euclidean radius $\epsilon\ge0$, the conditional
squared budget is $(r^Tr)\epsilon^2$. The numerical-data checker can verify the
actual premise $\|u-Ax\|^2\le\epsilon^2$ and the squared error against that
budget. The proof uses $r^Tu-\ell^Tx=r^T(u-Ax)$ and Cauchy–Schwarz. This is
an individual exact budget for the supplied finite estimator and data.

The recovery constructor needs caller outputs of $m,n,n$ rational entries
for the estimator, range coordinates, and obstruction. For a known rank $r$
its additional scratch is $r^2+r$ rational entries and $r$ indices. These
bounds exclude upstream storage for the prepared P20b system. The reduced
Gram can exceed the checked arithmetic capacity before recovery is completed.

`prepare_minimum_norm_recovery` holds the verified system and the factor of
$B^TB$ in $r^2$ caller rationals and $r$ pivot indices. Repeated `apply_into`
calls use $r$ additional scratch entries. Each call checks its original
target against both recovery equations or replays the original-coordinate
obstruction. The preparation borrows the original measurement and factor
storage for its lifetime, so a different measurement requires a new factor.

## Observation Grams and horizon

For a fixed state matrix $T$ of order $n$, sensor map $O$, and horizon $h$,
`observation_gram_into` constructs

$$G_h=\sum_{j=0}^{h-1}(OT^j)^T(OT^j).$$

Each term's quadratic form is the square of a Euclidean norm, so its kernel
intersection is exactly $\ker G_h$. This needs no self-adjointness of $T$.
The constructor streams one observation row and one successor row, using
$n^2$ output and at most $2n$ rational scratch entries. It skips source-row
scratch for zero rows or a zero horizon. Rank and complete kernel evidence
use square P20a work areas, and worst-case $n^2$ rational output for the
basis. The external basis checker verifies its exact dimension, independent
column rank and every original Gram product.

The horizon-zero Gram is zero and every state lies in its kernel. The
persistent conclusion uses the separate finite Cayley–Hamilton argument.
At $h\ge n$ all higher powers of the same $T$ are linear combinations of
$I,T,\ldots,T^{n-1}$, so the verified kernel is the simultaneous kernel for
all powers. This also handles a zero-dimensional state space. For $h<n$
the recorded result is a prefix result. The nonnormal matrix
$\begin{bmatrix}0&1\\0&0\end{bmatrix}$ observed by $(1,0)$ has a state invisible
at the first sample and visible at the next.
[Paper XIX, Proposition 6.1 and Corollary 6.2](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIX_Grouped_Signed_Spectral_Residues_Source_Visibility_2026-10-29_v0_2_PROOFREAD.pdf)

The tests cover exact recovery with amplification $10^4$, duplicate rows,
inconsistent and empty measurements, failed noise premises, a streamed Gram
compared to an explicit independent observation stack, a blind negative mode,
and the nonnormal prefix counterexample. Pinned manuscript blobs were checked
against the finite statements above. The implementation establishes contracts
for supplied rational matrices. Native source and analytic conditioning claims
retain their separate review.

```sh
cargo +1.85.1 test --offline --locked --test test_exact_recovery
cargo +1.85.1 test --offline --locked --release --test test_exact_recovery
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```
