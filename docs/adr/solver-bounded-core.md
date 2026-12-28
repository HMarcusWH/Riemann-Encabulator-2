# Bounded operations for finite based complexes

This specification covers four allocation-free modules in the core. The solver
also checks the meaning of the source objects, their hypotheses and the size of
the requested conclusion. An individual matrix identity certifies only its
stated equality. No module admits a mathematical claim to a project.

## Graded coordinates

Use cohomological degrees internally. Apply checked negation to a homological
degree, then checked addition of the shift. Either intermediate may overflow
even if a combined expression fits. Index a tensor pair (i,j) by i times the
width of the right basis plus j. First check the product dimension in usize,
then both bounds. Division with remainder recovers the pair for nonempty
bases, so distinct pairs cannot collide. For a homogeneous map of shift k
every nonzero target row i and source column j must satisfy
target[i] − source[j] = k. Compare in i64 to avoid overflowing the difference.

## Signed actions

The permutation is the list of original positions in output order. Scan its
inversions, each of which crosses two factors once. Each crossing contributes
−1 exactly when both original degrees are odd. Two crossings of the same pair
cancel. For ordinary permutation parity use odd degrees everywhere. The
alternating face deletes position i with sign (−1)^i. Positions are distinct
even when labels repeat. In the increasing complement scan, the jth selected
element crosses exactly subset[j] − j omitted elements. This gives the sign of
the selected list followed by its complement. Validate the whole subset and
exact output length before writing. A failed operation leaves output unchanged.

## Chain identities

A map from A to B has rows indexed by B. For each requested entry of the
composite, sum the products along the common index using checked Rational128
operations. An empty inner sum is zero. Test the zero composite entrywise,
test d_B f = f d_A by matching the two sums, and test f − g = d_B h + h d_A
using the same convention. The latter two use total square differentials.
These equalities characterize the respective identities because equality on
each basis column implies equality by linearity. Callers must also establish
the relevant degrees and square-zero conditions for the chain interpretation.
A nonzero mismatch returns false. Invalid shape or unrepresentable
intermediate arithmetic returns an error.

## Filtered coordinates

For the decreasing filtration the level of a vector is the largest p for
which it is in F^p. A map shifts filtration by at least k exactly when each
nonzero matrix entry raises level by at least k. Necessity follows by testing
one basis vector, sufficiency by linearity. On page r the cohomological
differential has bidegree (r,1−r). Subtract it for the incoming source and add
it for the outgoing target. Compute in i64 then check each result fits i32.
A returned coordinate describes a required location. It gives no information
about whether that location is populated, zero or unknown.

## Reproduction

Run `cargo test --locked --test graded_core --test graded_reference` from the
checkout. The expected rows in `tests/fixtures/graded-core.tsv` are also
evaluated by `verification/graded_reference.py` with Python integer and
rational arithmetic. The caller supplies all storage. No external runtime,
solver state, heap or randomness is used by these four core modules.

