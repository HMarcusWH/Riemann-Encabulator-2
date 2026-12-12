# Proposed S04 finite inversion and symbolic prime weights

## Finite rational Dirichlet inversion

The supplied rational arrays represent positive indices $1$ through
$N$ at slots $n-1$. The inverse is relative to that finite horizon.
The empty array gives the empty identity. For $N>0$, require
$f(1)\ne0$. At index $n$, the $d=1$ contribution in
$(f*g)(n)=\sum_{d\mid n} f(d)g(n/d)$ is $f(1)g(n)$.
Every other argument of $g$ is strictly smaller than $n$. Therefore
the identity coefficient and previous solved values determine the
unique next coefficient.

The constructor traverses solved indices in increasing order and
propagates $f(d)g(k)$ to the later slot $dk$ for
$2\le d\le\lfloor N/k\rfloor$. Before index $n$ is solved, that slot
contains precisely the contributions with $d>1$ and $dk=n$. The
quotient bound proves the product and index are representable. The
independent checker enumerates divisor pairs at every supported index.
Swapping the two factors gives the same checked algebraic sum by
commutativity, so the accepted identity concerns both orders.

Construction uses $O(N\log(N+1))$ checked rational operations and
constant auxiliary storage beyond the inverse buffer. Checking allocates
no workspace and uses $O(N\sqrt N)$ divisor tests and the associated
finite divisor count of checked scalar updates. Shape and unit defects
precede writes. Discard construction output following late arithmetic
failure. The checker returns false for a mismatched exact coefficient.
[Classical Dirichlet inversion](https://dlmf.nist.gov/27.5)

`DivisorPairs::prepare` precomputes the smaller divisor of each pair for
one fixed horizon, in ascending order for each positive index. It takes
$N+1$ caller offsets and one entry for each pair, with a square divisor
counted once. `DivisorPairs::verify_inverse` replays the same terms in the
same checked arithmetic order as the direct verifier. The function and
inverse must have the prepared horizon and satisfy the original unit check.

## Canonical prime-log linear forms

A form is an immutable borrowed sequence of distinct increasing genuine
prime keys and nonzero canonical rational coefficients. To justify
symbolic equality of real prime logarithms, take the difference of two
forms and clear denominators by a positive integer. An equality to zero
then exponentiates to a finite product of distinct primes with integral
exponents equal to one. Unique factorization forces all exponents to
vanish. This proves equality by corresponding canonical coefficients.
Merge sorted keys and add rational coefficients for addition, deleting
each zero. Rational scaling acts coefficientwise. The supported
operations are linear addition, rational action and equality.

Trial division checks a key or factor only while the potential divisor
is at most the quotient by that divisor. A divisor first discovered
after all smaller factors were removed is prime. After trial factors
end, any remaining factor greater than one is prime by the same
quotient criterion. Thus the symbolic logarithm of $n$ is the list of
its genuine prime exponents. The von Mangoldt form has one copy of
the base prime at a positive prime power and is zero otherwise.
Summing the latter over the divisors of $n$ counts each prime-power
divisor once and yields the full symbolic logarithm. One has the
empty form. A complete prime table instead marks every composite at
its smallest prime factor, whose square is at most that composite.

`PrimeTable::logarithm_into` factors each supplied index against the
same verified increasing table. Coverage through the original integer
square root proves that a remaining factor is prime. Each request applies
its own index, term and work limits, charging examined primes and factor
removals. The trial-division API remains available for single queries or
an index outside the table's coverage.

The conditional twist helper checks the candidate prime, positive
exponent, supported prime power and supplied character value in
$\{-1,0,1\}$. If eligibility is unknown the result is an explicit
unknown. An eligible power receives coefficient $1-\chi^k$ on the
verified prime key. Substitution gives zero at an even unramified
power and one at an eligible power with supplied ramified value zero.
This conditional calculation requires the matching source progression
and actual character when used as a model of its arithmetic weights.

Provided resource limits separately cap the positive integer index,
actual nonzero terms, and charged visits. The prime table charges
its index scans and composite markings. Trial paths charge candidate
divisors and factor removals, and linear operations charge merge or scale
visits. This work count is separate from the cost of each wide exact
coefficient operation. Discard output following a late failure.
[Paper XXXIV, Lemma 2.1](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-29/Paper_XXXIV_Fixed_Twist_Positive_Energy_Zero_Confinement_v1_0_1_PROOFREAD.pdf)

## Bounded uncentered ramp and ordered queries

For rational $x\ge0$, require a verified prime table through $\lfloor
x\rfloor$ within the index limit. The coefficient on key $p$ is
$\sum_{p^k\le x}(x/p^k-1)$. Write this coefficient as $xA_p-B_p$,
with $A_p=\sum_{p^k\le x}1/p^k$ and $B_p$ the event count. A prime
power equal to the point contributes exactly zero. Zero coefficients
are removed before applying the output term limit.

A stream keeps the reciprocal sum, event count and last processed
power for each prime. With increasing queries the quotient bound
identifies every newly included power exactly once. The last accepted
state and point are updated only after all checked arithmetic and
output materialization complete. Staging and live storage each use
one slot per verified prime. The next query can retry after a rejected
output with the previous accepted point and state intact. Work charges
each visited prime and included event. It also checks the actual
number of nonzero output terms. The single-query routine uses the
same event order with initial per-prime zero state.

This exact formula is the finite uncentered rational coefficient
ledger on the supplied horizon. Centering and analytic normalization
of other source functions require separate premises.

## Symbolic weighted half-history

Let exact rational weights vanish outside $1\le n\le M$ and set
$H=\lfloor M/2\rfloor$. The direct symbolic von Mangoldt pairing
visits every prime power at most $M$. For each positive outer index $d$,
the inner test is $W(d)=\sum_{c\le M/d}w(dc)\log_{\rm sym}(c)$.
The coefficient of prime $p$ in $W(d)$ counts the weight once for
each positive prime power $p^k$ dividing $c$. The implementation
enumerates exactly those triples by increasing prime power and its
positive multiples $c$, followed by $1\le d\le\lfloor M/c\rfloor$.
Since $\log_{\rm sym}(1)=0$, each nonzero inner contribution has
$c\ge2$ and $d\le H$.

The Möbius divisor sum inverts the symbolic divisor identity
coefficientwise, giving the direct pairing as $\sum_{d\le H}\mu(d)W(d)$.
At cutoff $Y=\lfloor\sqrt H\rfloor$ the same finite hyperbola identity
as P23c gives the short and triple forms. The integer triple
coefficient at $d$ collects all ordered products $abc=d$ with
$a,b\le Y$ and genuine Möbius signs. The implementation extracts
the direct coefficient independently by visiting the actual prime
powers, and checks its equality to the full symbolic Möbius
convolution and the short/triple reconstruction.

The complete prime table covers $M$. Each of the Möbius and
triple-coefficient workspaces has length $H$. A preflight resource
charge bounds the sieve and pair scans. Actual triple occurrences,
prime-power visits, inner multiples and outer updates are charged
separately. Each canonical output has its own selected term limit
and capacity. Shape and initial work checks precede writes. Failure
after evaluation begins invalidates mutable buffers. The formal source
uses real logarithms and weights; the finite prime-key coefficients
evaluate to those logarithms via unique factorization, with the
source's exact positive support and vanishing log of one.
[Formal half-history identity](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/MobiusHyperbola.lean#L293)

Lean 4.33.0-rc2 with mathlib
`51e6992efd06126df61a496bebf8f49482a4e129` replays the pinned source file
with `--trust=0`. The half-history declaration reports `propext`,
`Classical.choice`, and `Quot.sound`.

Independent review applies to these proposed finite contracts, their
source correspondence and the integrated evidence. The proposal records
the authored domains and current implementation for that review.
