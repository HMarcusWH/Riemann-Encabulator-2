# X11 finite rank-one spectral transport

A transported source uses actual operators $A$ on domain $E$ and $B$ on
codomain $F$, and verified positive definite physical metrics $G_E,G_F$.
`check_self_adjoint_operator` checks the defining identity $GT=T^TG$ in
these coordinates. Transport acceptance checks an invertible $D:E\to F$,
its supplied adjoint by $G_ED^\dagger=D^TG_F$, the oriented equation
$BD-DA=gf$, and the transported source row by $hD=f$. The last equation
identifies $h=fD^{-1}$. The rank is one only when both factors of the
outer product are nonzero. [Paper XIX, §§2–3](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIX_Grouped_Signed_Spectral_Residues_Source_Visibility_2026-10-29_v0_2_PROOFREAD.pdf)

## Whole eigenspaces and complementary transport

`check_spectral_inventory` checks each distinct supplied rational level $\beta$
and a full-column-rank basis $K_\beta$ satisfying $BK_\beta=\beta K_\beta$.
It checks mutual physical orthogonality and that the dimensions sum to the
original dimension. Their direct sum therefore spans the actual state space
and each basis spans its entire eigenspace. The constructor uses verified
X06 projection for

$$P_\beta=K_\beta(K_\beta^TG_FK_\beta)^{-1}K_\beta^TG_F.$$

A whole-level residue is $hP_\beta g$. Input visibility is tested on all
coordinates of $P_\beta g$. Output visibility is equivalent to $hK_\beta\ne0$,
which is checked on the actual basis. To prove the dichotomy, set
$C=D(A-\beta I)D^{-1}$ and $M=B-\beta I$, so $M=C+gh$. If $hP_\beta\ne0$,
applying the defect to a vector in $\ker M$ with nonzero $h$ places $g$ in
$\operatorname{im} C$. It follows that $\operatorname{im} M\subseteq
\operatorname{im} C$. Self-adjointness of $M$ gives
$(I-P_\beta)g\in\operatorname{im} M$, whence $P_\beta g\in\operatorname{im} C$.
If the residue is zero, $CP_\beta g=0$ as well. Self-adjointness of $A$ and
similarity imply $\ker C\cap\operatorname{im} C=\{0\}$, so $P_\beta g=0$.
Either blind channel gives zero residue directly. The implementation retains
each operator level and its multiplicity in the verified inventory even when
its scalar residue vanishes. [Paper XIX, Lemma 5.1 and Theorem 5.3](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIX_Grouped_Signed_Spectral_Residues_Source_Visibility_2026-10-29_v0_2_PROOFREAD.pdf)

The complementary transport checker binds a separately verified reverse map
to the original physical adjoint $D^\dagger$ and the swapped spaces. Its
reverse generator is $-G_E^{-1}f^T$ and its reverse source is $g^TG_F$.
These are the signed factors obtained by taking the adjoint of the defining
identity. Each direction may use the same finite resolvent and whole-level
checks. The check preserves the factor normalization even when a reciprocal
rescaling would leave the outer product unchanged.

## Strict resolvent and tie-safe identity

At a regular rational $z$, solve or independently check $(B-zI)x=g$ and
$m(z)=hx$. P20a determinants check

$$\det(A-zI)=(1-m(z))\det(B-zI).$$

The grouped evaluation is $\sum_\beta (hP_\beta g)/(\beta-z)$, with the
complete inventory determining the strict domain. A separate below-spectrum
check requires $z<\beta$ for every supplied verified level in a nonempty
space. A tie uses the whole eigenspace projector. A determinant identity at
any shift uses the bordered matrix

$$\begin{bmatrix}B-zI&g\\ h&1\end{bmatrix}.$$

Its determinant equals $\det(B-zI-gh)=\det(A-zI)$ by elimination on the
scalar one and similarity. The difference between the codomain determinant
and the bordered determinant equals $h\operatorname{adj}(B-zI)g$ everywhere.
This check is defined at every operator level.

## Source-normalized coefficient identity

For $N\ge1$, `normalized_affine_transfer` checks each coordinate of
$6a+(2N-1)\delta=0$, then uses the actual supplied linear correction row
$\chi$ to form $\alpha=1-\chi(\delta)$ and $\Gamma=1-\chi(a)$. The exact
result satisfies $6\Gamma+(2N-1)\alpha=2N+5$. This finite specialization
checks the supplied predecessor vectors and linear functional. Constructing
the native predecessor vectors or identifying the physical source correction
at an aperture retains the manuscript's source requirements.
[One-Coefficient Cross-Parity Rigidity, Theorems 4.2 and 5.2](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/One_Coefficient_Cross_Parity_Rigidity_Weil_CCM_2026-09-23_FINAL.pdf)

## Bounded work and controls

Transport uses square integer nonsingularity scratch. Inventory uses the
square P20a rank workspace, reusing rational cells to form $G_FK_\beta$.
Projection uses the P20a rectangular rank and X06 scratch of the largest
level. `prepare_eigenspace_projection` borrows one verified inventory and
binds its complete level basis and metric into a reusable X06 projector.
Its rank and factor storage stay borrowed. Each call to `project_into`
uses separate temporary vectors and checks the original metric projection.
Strict determinant verification needs $n^2$ rationals and $n^2+n$
native integers. The constructor also needs $n$ pivot indices. Replace $n$
by $n+1$ for the bordered determinant check. All arithmetic and output
extents are checked. A late error can invalidate partially written work.
The zero-dimensional convention has an empty inventory, determinant one
and zero strict response. Its below-spectrum query has no lower level.

Independent controls include a fully repeated level with an individual blind
basis coordinate, nonisometric and non-Euclidean metric transport, visible
and invisible ties, both one-sided blind channels, a nonnormal forgery,
wrong adjoint and defect signs, incorrect source normalization, and corrupted
collinearity whose scalar pairing appears valid. Complete source-level
applications also require the native analytic hypotheses of their own
research records.

```sh
cargo +1.85.1 test --offline --locked --test test_spectral_transport
cargo +1.85.1 test --offline --locked --release --test test_spectral_transport
cargo +1.85.1 check --offline --locked --lib --target thumbv7em-none-eabi
```
