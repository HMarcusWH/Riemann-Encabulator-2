# Proposed P17 and X01 production contracts

## Checked transverse Gram witness

Let $x,y$ be equal-length real rational vectors and $c$ a rational
weight. Set $a=x^Tx$, $b=y^Ty$, $g=x^Ty$, and $\Delta=ab-g^2$.
The canonical direction $w=ay-gx$ has projections $x^Tw=0$ and
$y^Tw=\Delta$. The exact quadratic of the supplied rank-two form on
any vector $v$ is $c((x^Tv)^2-(y^Tv)^2)$. In particular the
canonical directional energy is $-c\Delta^2$. Sum of squared
two-coordinate minors gives $\Delta\ge0$, and strict negativity
holds exactly for $c>0$ and $\Delta>0$.

The verifier rechecks the supplied Gram entries, determinant,
canonical coordinates, contractions, and exact energy and flag.
Canonical equality prevents replacing the direction by another that
has the same projections. The accepted token borrows the actual
vectors and checked direction. Empty and collinear input retain
their exact algebraic output with an unasserted strict flag. Shape
and invariant checks precede output writes. Failure during the
coordinate loop invalidates the output. The constructor and verifier
take linear checked arithmetic and constant additional space.

Embed the rational Euclidean data into the real subspace of the
formal complex source. Complex conjugation fixes those coordinates
and the formal Hermitian contraction becomes the implemented
ordinary transpose contraction. The local proof covers the explicit
arbitrary-vector quadratic and the verifier's coordinate checks.
[P17a proof and source audit](p17a-gram-contract.md) · [Lean receipt](../../verification/source_audits/p17a/theorem-receipt.txt)

## Codimension-one completion and verified quadratic

For a nonempty symmetric rational matrix and valid pivot $p$,
the vectors $e_i-e_p$ span the sum-zero subspace. Evaluating their
bilinear form gives $A_{ij}-A_{ip}-A_{pj}+A_{pp}$. Symmetry
permits scanning one triangle, with all pivot pairings zero
algebraically. A nonmatching outcome carries the exact nonzero
pairing and its indices.

When the restriction vanishes, $a_i=A_{ip}-A_{pp}/2$ satisfies
$A_{ij}=a_i+a_j$. The diagonal uniquely determines the coefficients,
so any valid pivot gives the same answer. The independent checker
verifies all original entries without a pivot and returns absence for a
mismatch. The constructor uses the first $N$ scratch slots and
commits output only after that reconstruction passes. A late
failure can change scratch. Read-only verification is pure.

The factorization through the two columns $\mathbf{1}$ and $a$
gives rank at most two. A constant zero coefficient gives rank
zero and a constant nonzero coefficient gives rank one. On the
verified coefficients the quadratic is
$2(\sum_i x_i)(\sum_i a_i x_i)$. A zero first factor gives zero
before the second checked contraction. Verification and construction
take quadratic checked work, with linear quadratic evaluation and
constant extra workspace beyond the constructor's staging and output.
[P17b proof and source audit](p17b-completion-contract.md) · [Lean receipt](../../verification/source_audits/p17b/theorem-receipt.txt)

## Gram margins, background checks, and rank-one fallback

On a checked strict transverse direction, the companion $u=bx-gy$
has energy $c\Delta^2$, and the negative direction has squared norm
$a\Delta$. The two directions span the block's two-dimensional range
and have zero mutual signed pairing. Their signs and the orthogonal
kernel give inertia $(1,1,N-2)$. The exact positive Rayleigh magnitude
is $c\Delta/a$. For symmetric background $E$, the Frobenius
inequality gives the sufficient strict comparison
$\|E\|_F^2<(c\Delta/a)^2$. Equality leaves that comparison inconclusive.
The direct background and full-target quadratics remain separate
checked values in the actual supplied coordinates.

At zero determinant the block acts on at most one dimension. Test a
nonzero spanning input vector and return a rank-one certificate
exactly when its actual quadratic is strictly negative. An all-zero
span or a nonnegative induced form yields absence. The normalized
margin requires the strict two-direction premises. The companion
constructor commits its output only after its staged coordinate
and energy checks. Work is linear for isolated witness or normalized
margin, and quadratic for dense background or full target.
[X01 local Gram derivation](x01-gram-and-two-translate.md#gram-margin-and-degeneration) · [P17a G01 derivation](p17a-gram-contract.md#proposed-e0-contract-for-the-small-g01-certificate)

## Real equal-diagonal inertia and checked witness

The actual matrix must have shape two by two and entries
$[[d,c],[c,d]]$. In the two independent directions $(1,1)$ and
$(1,-1)$ its eigenvalues are $d+c$ and $d-c$. The unordered values
agree with the formal spectral factors $d\pm |c|$ in the real
coupling domain. Their signs yield exact inertia by comparison
even when the two sums or determinant cannot be materialized
in the checked profile. Positive semidefiniteness holds exactly
when both signs are nonnegative.

For a negative diagonal use $(1,0)$. At zero diagonal with nonzero
coupling use $(-c,1)$. For positive diagonal with a negative
determinant use $(-c,d)$. Substituting these into the original
quadratic yields respectively $d$, $-2c^2$ and $d(d^2-c^2)$,
all strictly negative on their respective domains. The independent
checker requires equality to the actual evaluated energy and
strict negativity. All methods are pure and use constant
auxiliary space. A checked scalar operation may fail even when
sign comparison succeeds.
[X01 finite proof](x01-gram-and-two-translate.md#real-equal-diagonal-form) · [Lean receipt](../../verification/source_audits/x01/theorem-receipt.txt)

The packaged shared fixtures use dense exact rational energy and
pairing models and independent row reduction for completion rank.
The full P17 supplementary corpus replays 2,472 Gram and 2,254
completion cases through the public crate. The authored domains
and evidence remain proposed for independent review.
