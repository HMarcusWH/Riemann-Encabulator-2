# P22c whole-complement core shift certificate

The checker specializes Paper XXVIII Theorem 10.2 to finite real rational
matrices. It accepts a symmetric physical form $H$ in Euclidean ambient
coordinates, a proposed core basis $B$, a coordinate map $C$, and exact
bounds $0\le \eta\le\epsilon/4$. The returned verified result establishes
positive semidefiniteness of $H+\epsilon I$ for the supplied finite form.
[Paper XXVIII, §10.2](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/Paper_XXVIII_Exact_Moment_Slice_Parity_Sequences_Cofinal_RH_Criteria_v0_2_PROOFREAD.pdf) · [Lean source correspondence](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/ArithmeticFrontier/SourceColumnCore.lean#L67)

## Checked premises

1. Form the physical Gram $G=B^T B$ and verify that it is positive definite.
   Verify the exact coordinate identity $GC=B^T$ on every coordinate. These
   two checks establish $P=BC=BG^{-1}B^T$ as the unique orthogonal projector
   onto the column span of $B$.
2. Compute the full residual $H-B(CH)$ and its squared Frobenius norm. Verify
   $\|(I-P)H\|_F^2\le\eta^2$. The operator norm is at most the Frobenius norm,
   and the residual includes the entire discarded sector.
3. Form $B^THB+(11\epsilon/12)G$ and verify positive semidefiniteness by P21b
   congruence and rank. This verifies the actual physical norm in the core
   represented by $B$. The same factor and scratch storage is used for the
   Gram verification and the shifted core.

Write an arbitrary ambient vector as $x=p+q$ with $p=Px$, $q=(I-P)x$.
Symmetry, the core bound and the full residual bound imply

$$
\langle(H+\epsilon I)x,x\rangle\ \ge\
\frac{\epsilon}{12}\|p\|^2 - 2\eta\|p\|\|q\|
+(\epsilon-\eta)\|q\|^2 .
$$

If $\epsilon=0$ the lower bound is zero because $\eta=0$. Otherwise
$\epsilon-\eta\ge3\epsilon/4$ and
$\eta^2/(\epsilon-\eta)\le\epsilon/12$. Completing the square gives the
conclusion. A failed premise is a failed sufficient certificate for the
supplied data. The interface distinguishes exact arithmetic and workspace
failures from mathematical rejection.

## Limits and replay

For ambient order $n$ and core order $r$, the checker needs $r^2$ rationals
for the Gram and shifted core, $rn$ rationals shared between $CH$ and $B^TH$,
and one caller-owned P21b output and scratch set of order $r$. It streams
full residual entries without allocating an ambient square work matrix.
Products, residual norms and verification use checked native rational
arithmetic. The total cost is $O(n^2r+nr^2+r^3+n^2)$ bounded exact scalar
operations. The caller's scratch is checked before work starts. A later
resource or arithmetic failure can leave partial work values. An empty core
or empty ambient space has the usual empty Gram and factor conventions.

The tests independently check acceptance and shifted ambient principal
minors on 1,377 two-by-two rational forms. Other controls use a nonunit
physical Gram, forged projector coordinates, dependent columns, a genuine
cross residual at its permitted limit, and zero bounds. The diagonal form
$\operatorname{diag}(0,-100)$ with projection onto the first coordinate has
zero cross block and squared full residual $10,000$. The certificate rejects
it at $\epsilon=1$.

```sh
cargo +1.85.1 test --offline --locked --test test_core_shift
cargo +1.85.1 test --offline --locked --release --test test_core_shift
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```
