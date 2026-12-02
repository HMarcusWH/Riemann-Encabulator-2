# Proposed P23c and X16 finite arithmetic contracts

## Finite Dirichlet convolution

The inputs and output have the same finite length $N$. Positive index $n$
occupies slot $n-1$, and the supplied weights extend by zero outside
$1\le n\le N$. Empty inputs return the empty convolution and zero weighted
sum. For every $a$ the traversal enumerates $1\le b\le\lfloor N/a\rfloor$,
so $ab$ is representable and supplied. Each ordered positive pair with
$ab=n$ corresponds to the divisor $a$ and quotient $n/a$. Grouping by
$n$ gives both the convolution coefficients and the weighted identity.
The Lean weighted theorem ranges over a square of positive indices with
zero weight on products beyond the horizon. Restrict its double sum to
the quotient traversal, and embed the supplied rational coefficients
and weights into the reals.

Work is $\sum_{a=1}^N\lfloor N/a\rfloor$ checked pair updates, plus
initialization for the mutable result. The accumulation order is increasing
first index and then second index. Shape failure precedes writes. Checked
width failure after initialization invalidates the output. The weighted
result is pure. A fixed-width intermediate can fail before mathematical
regrouping or cancellation would reduce the final fraction.
[Formal weighted convolution](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/MobiusHyperbola.lean#L19)

## Genuine Möbius values and finite hyperbola terms

The sieve begins with $\mu(1)=1$ and marks each untouched index greater
than one. Before processing an index for primality, that marker holds
exactly when no smaller prime divides the index. Processing a prime
toggles the sign of each of its multiples, assigning $-1$ on first
contact, and sets every square multiple to zero. A zero value remains
zero by both operations. By induction on the processed primes, a
nonzero entry has the sign of the number of processed distinct prime
factors. The quotient bound on the prime square and the multiples
loops preserve the integer and slice extents. At termination this gives
the complete genuine table. Work is bounded by the prime harmonic
multiple sum plus square markings and linear scans.

For weights supported on $1\le n\le N$, use $Y=\lfloor\sqrt N\rfloor$,
$s=\mu 1_{n\le Y}$ and the constant-one arithmetic function $\mathbf 1$.
Products of two indices strictly above $Y$ exceed $N$. The tail square
therefore vanishes on the selected support, including after convolution
with $\mathbf 1$. Expanding it and using $\mu*\mathbf 1=\delta_1$ gives
$\mu=2s-s*s*\mathbf 1$ on the support. The recipe returns the direct
full, short, and triple sums separately. Applying the same rational
weights and summing gives $U=2E-T$. The inner triple traversal counts
all positive $c$ with $abc\le N$ using bounded multiples. Both inner
Möbius signs appear. Exact zero terms can be skipped. At $N=0$ the
three sums and the cutoff are zero and the sieve accepts an empty table.

The worktable length is exactly $N$ and the shape check precedes writes.
The table remains the genuine sieve after later arithmetic failure in
the sums. Work beyond the sieve is one linear scan and at most
$\sum_{1\le a,b\le Y}\lfloor N/(ab)\rfloor$ signed updates, with constant
auxiliary storage. The published finite Lean identity has real-valued
weights whose extension vanishes beyond $N$. Use the exact embedding of
the supplied rationals and ordered finite support to compare the
computed terms. The two positive mathematical statements concern the
finite sums and their identity.
[Formal hyperbola](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/MobiusHyperbola.lean#L199)

## Supplied polynomial kernel and finite-grid error

For signed rational weights $v_i$, nodes $z_i$ and coefficients $c_k$,
expand each cell of $p(z_i z_j)=\sum_k c_k z_i^k z_j^k$. Reorder the
finite sums and factor by index to obtain
$\sum_{ij}v_i v_j p(z_i z_j)=\sum_k c_k(\sum_i v_i z_i^k)^2$.
The streamed moments use one scratch slot per supplied coefficient.
The zero polynomial and empty grids give zero energy. The effective
degree trims trailing zero coefficients. Fixed-width products and
partial sums remain checked in their documented order.

For an arbitrary supplied square grid $K$, let $\delta\ge 0$. The
checker reads each logical grid entry, including every corner and
diagonal, and checks $-\delta\le K_{ij}-p(z_i z_j)\le\delta$. The triangle
inequality bounds the difference of the two full signed quadratics by
$\delta\sum_{ij}|v_i||v_j|=\delta(\sum_i|v_i|)^2$. An entry violation
returns the negative decision. A supplied separated rank-one or corner
correction enters this contract through the complete grid that is
actually checked. This local finite proof supplies the exact bound;
Paper XXV provides contextual motivation and a separate analytic
approximation problem.

Shapes require matching node and weight counts, one moment slot per
supplied coefficient, and a square grid of matching order. Invalid
shapes leave the moment workspace untouched. A later error invalidates
its content. With $N$ nodes and degree $d$, checked arithmetic uses
$O((N+1)(d+1))$ moment work and $O(N^2(d+1)+N)$ dense verification work,
plus the coefficient scan. The dense verifier is pure and uses constant
extra space.
[Paper XXV §7](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXV_Signed_Mobius_Mellin_Moment_Compression_FINAL_v1_0.pdf)

## Finite divisor defects and selected energy

Use the supplied dense positive-index horizon with explicit zeros for
omitted coefficients. Define $d=\delta_1-\mathbf 1*x$. Multiplying the
identity by $\mu$ gives $\mu*d=\mu-x$. All rearrangements through any
given horizon use finite divisors of supported indices. A checker that
verifies this identity has checked the unique defect: the coefficient of
$d(n)$ is $\mu(1)=1$, and all other terms use strictly smaller defect
indices. The Lean formulation uses complex coefficients. The exact
rational embedding preserves equality, and the squared absolute value of
a real rational equals its square.

For the caller's checked unique set of positive indices the energy is
$\sum_{k}d(k)^2/k$. An initialized Boolean mark per supported index
detects duplicates and validates index membership, in any supplied
order. The explicit empty selection has zero energy. The finite raw
pulse multiplier returns the product $SD$ for nonnegative supplied
$S$ and $D$. A physical raw-residual comparison requires the matching
pairing, scale and orthogonality data. The cited Paper XVI pulse family
establishes that comparison on its stated scope of indices at most 2047.

Construction and inversion verification each take $O(N\log(N+1))$
checked operations. Verification uses one signed-byte sieve and one
rational convolution slot per supported index. Selected energy uses
$O(N)$ mark initialization and $O(M)$ checked operations for $M$
selected terms. Shape errors precede writes. Discard mutable results
on late failures as documented by each routine.
[Formal inversion](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound2/TruncationControls.lean#L2322)

## Squarefree omission

Require $k$ positive and in the supplied support, $x(k)=0$, squarefree
$k$, and every positive divisor of $k$ in the checked unique selection.
The generated Möbius value of a positive integer is nonzero exactly
when it is squarefree; this includes one. The inversion at $k$ has
absolute value one. Since each coefficient $\mu(k/d)$ has magnitude at
most one, its magnitude is bounded by $\sum_{d\mid k}|d(d)|$, where
$d(d)$ denotes the defect at that divisor. Weighted Cauchy–Schwarz
bounds the square of that sum by the product of the divisor sum and
the divisor defect energy. Extra selected terms contribute nonnegative
energy. This certifies the positive lower bound $1/\sum_{d\mid k}d$
for the supplied finite selection. This arithmetic argument applies
independently of the source-specific raw residual.

The implementation enumerates divisor pairs through the integer square
root, with checked signed divisor sum and full selection coverage. It
then uses the genuine sieve and recomputes defects from supplied
coefficients. The separate label mask, Möbius table, and defect slots
each have length $N$. Shape errors precede writes; discard workspaces
on late failures. A missing premise yields an error. Success binds the
omitted index, divisor sum, actual selected energy and exact lower bound.
[Formal squarefree defect bound](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound2/TruncationControls.lean#L2331)

The exact Rust, Fraction, and source replays support the proposed
contracts. Independent E0 and E1 mathematical and scope review, current
technical evidence and eventual admission apply to the selected
production bundle.
