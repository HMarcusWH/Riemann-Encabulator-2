# Linear closure, nonlinear observations and approximation

This is a post-disclosure mathematical extension. See PROTOCOL.md for the scope, AMENDMENT.md and first-run.log for the failed original scalar check. The approximation grid was specified after seeing the switched experiment. Its bounds below are deterministic. The companion Rust crate uses the PR 22 closure implementation. SymPy constructs an exact polynomial lift and an independent row orbit. Rust receives the lifted coefficients only. The modeler supplies the monomial language. This experiment does not infer that language.

## Two different minima

Let b be a column of linearly independent functions on a set X. Suppose b(T_i x)=A_i b(x) and f(x)=C b(x) for each allowed map and readout. No commutation is required. Form the increasing spaces U_h spanned by rows of C times all products of up to h matrices. The recurrence U_{h+1}=U_h+Σ_i U_h A_i proves that equality at consecutive horizons implies unrestricted closure. Discarding a dependent row cannot discard a new independent continuation if all basis continuations are retained. Let W have independent rows spanning the limiting space. There are matrices G_i,R with W A_i=G_i W and C=R W. Thus W b(x) supports all updates and observations. Conversely any family of scalar coordinates with linear updates and linear readout must span every word observable. Its dimension is at least dim U, even if the coordinates are nonlinear functions on X. The same lower bound at horizon h is dim U_h. To attain that finite bound one may read out each requested word separately. A finite span before stabilization need not admit closed exact updates at all horizons.

For smooth functions on all real n-space one can ask instead for a **linear measurement of x** supporting arbitrary decoding of each requested word. Its minimum size is the dimension of the span of all gradients over all points and words. Necessity follows because all directions in the measurement kernel must annihilate every function's directional derivative, even if a decoder has no regularity. Sufficiency follows by integrating on line segments parallel to the common nullspace. For homogeneous quadratic forms those gradients span the stacked Hessian row space. This result alone says nothing about implementing an autonomous update on the linear measurement. In particular an energy observable has one nonlinear coordinate and may require n linear measurements. No statement is made about unrestricted encodings with arbitrary computation.

## Composition

If V G_i=J_i V and R=H V then V W A_i=J_i V W and C=H V W. Compose any number of layers by induction. The same calculation holds locally for type-compatible maps between different spaces with source and target projections at each edge. Stacking additional observables replaces a row space by a sum, followed by closure. A smaller certificate must still give a spanning upper identity and lower witnesses for the original word family. Dropping either output recovery or a generator can make composition false. For example the sum of squares closes under rotation and reflection, but a shear changes it by a cross term and a square. Knowledge of energy alone cannot determine this change. For nonlinear representations the same substitution works with commuting maps instead of matrix identities. Finite polynomial lifts need explicit closure. Under x ↦ x², observing x produces the independent powers x^(2^j) on the reals. No finite linear-update observable representation exists in that example.

## Calculated systems and counterexamples

Take P to rotate coordinates, D to flip the sign of x₀, T to add x₁ to x₀ and b to list all quadratic monomials. Each tested pair is noncommuting. For n=3,4,5,6 the successive final ranks were

|Maps and readouts|3|4|5|6|Explanation|
|---|---:|---:|---:|---:|---|
|P,D energy|1|1|1|1|Invariant norm squared|
|P,D first square|3|4|5|6|All squares|
|P,T first square|6|10|15|21|All quadratic monomials|
|P,D energy and adjacent product|4|5|6|7|Norm and n edge products|

The minimum linear measurement rank is n throughout. The n=6 coupled horizon ranks are 1,3,6,9,12,15,18,20,21,21. All 16 certificates have a nonzero independent minor and each changed generator was rejected. Results include word witnesses and reduced matrices. Column order in times.json is n, label, symbolic setup, native process round trip, internal closure, independent span, remaining checks, all durations in ns. Totals in milliseconds were 892.65, 40.71 (including 1.19 internal), 348.77 and 433.64. Direct per-instance runtime comparisons are sensitive to start-up and software choices. For lift size m, rank k and g generators, an incremental row basis costs O(g k m² + g k² m) field operations for dense updates and elimination. This is an algorithmic bound. The supplemental symbolic routine repeatedly recomputes ranks.

In the scalar P-only restriction, twelve of sixteen unguarded G10 outputs differ from the certified minima. The amended routing check passed all sixteen by 14 direct solves and two earlier law lookups. There were zero learned-program wins here. The sequence is periodic since P^n=I. Checking all residual residues and a nonzero leading minor certifies the minimum. This is a negative result for added capability on this family.

## Arbitrarily small leakage

Replace T by T_e=I+e E_{01}. For every nonzero real e the exact switched span still fills the quadratic lift. Rotation powers include their own inverses, so conjugates include every oriented adjacent shear. The orbit spans each square. Subtracting the two known square terms from its sheared version yields the adjacent product since 2e is nonzero. Keeping one index fixed, shearing the other advances it around the cycle. Subtract the prior product and divide by e until all pairs occur. In contrast e=0 needs only n squares.

For e≥0 approximate each shear by identity. For any word of length h and ||x||∞≤1, the predicted first coordinate has magnitude at most 1 and the true one at most (1+e)^h. Telescope the product difference one factor at a time to bound the coordinate error by (1+e)^h−1. Factoring the difference of squares gives an observable error at most (1+e)^(2h)−1. Repeating the same shear on the all-ones input gives the lower bound (1+h e)²−1. At fixed h the error tends to zero as e→0. No fixed positive e yields a uniform-in-time bound for this approximation.

Run python3 -IB rep/tail.py to check tail.json. For each word the true row is componentwise at least the approximate nonnegative row, so both linear factors attain their maximum absolute value at the all-ones vector. Exhaustive rational evaluation verified 8,176 word cases including h=0..8 across four sizes and four leakage values. The general proof uses no enumeration. This is an approximation test with a rigorous error envelope, never a certificate of exact equality.
