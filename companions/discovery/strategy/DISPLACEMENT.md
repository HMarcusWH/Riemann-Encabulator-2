# Exact displacement discovery and solving

The input contains the original square rational matrix and right-hand side. It contains no matrix family, grid, node labels or coordinate orders. These routines implement the Sylvester displacement identity \(MA-AN=UV^\top\). They use the general displacement framework of Bostan, Jeannerod, Mouilleron and Schost, with exact elementary algorithms for the particular families below. Their general fast multiplication and randomized regularization algorithms are outside this implementation. A candidate is admitted only after separate replay of the full identity, original residual and nonsingularity.

## Recover diagonal operators from a raw matrix

Let \(A\in\mathbb Q^{n\times n}\) have no zero entry, and set \(B_{ij}=1/A_{ij}\), with reciprocal taken entrywise. A rank-two factorization \(B=pr^\top+qs^\top\) determines a scaled Cauchy representation by a rational shear. Choose \(t\) so that both \(q'_i=q_i+tp_i\) and \(r'_j=r_j-ts_j\) are everywhere nonzero. A row of \([p,q]\) and a column of \([r,s]^\top\) cannot be zero because \(B\) has no zero entries. Thus at most \(2n\) values of \(t\) are forbidden. In particular at least one of \(2n+1\) successive distinct choices works. Computing the forbidden roots explicitly avoids trial factorizations.

Then
\[
B_{ij}=p_i r'_j+q'_i s_j
      =q'_i r'_j(x_i-y_j),\qquad
x_i=\frac{p_i}{q'_i},\quad
y_j=-\frac{s_j}{r'_j}.
\]
It follows that \((x_i-y_j)A_{ij}=\alpha_i\beta_j\), where \(\alpha_i=1/q'_i\) and \(\beta_j=1/r'_j\). The discovered \(\operatorname{diag}(x)\) and \(\operatorname{diag}(y)\) are the original-coordinate Sylvester operators. Cross equality of nodes is impossible for this exact zero-free chart. Two row nodes are equal exactly when the corresponding nonzero factor rows are proportional, as follows by cross multiplication and cancellation of the shear. The same holds for columns. Repeated nodes preclude a unique solve in this class and the implementation refuses this chart. This test catches failure of the relevant mathematical property even when the reciprocal rank is exactly two.

Conversely, an ordinary nondegenerate scaled Cauchy matrix of order at least two has reciprocal rank exactly two. Writing \(1/A_{ij}=(x_i-y_j)/(\alpha_i\beta_j)\) supplies a two-term factorization, and distinct nodes give a nonzero two-by-two minor. The chart test is therefore complete for this precise class, subject to resource bounds. It is invariant under independent row and column permutations and nonzero row and column scaling. It is not complete for arbitrary operators, confluent data or higher Cauchy-like displacement rank. No mathematical priority claim is attached to the reciprocal factorization argument.

The constructor obtains the first two independent reciprocal columns via one nonzero entry and a two-by-two minor. It expresses every column by that minor and checks every entry while streaming through the original matrix. This costs \(O(n^2)\) rational operations at quadratic input size, with \(O(n)\) auxiliary scalars beyond the parsed original. Peaks depend on fraction widths. The chosen shear certifies existence and supports a reproducible chart. It need not minimize arithmetic width.

### Compose displacement with interpolation

To solve \(Az=b\), put \(Q(t)=\prod_j(t-y_j)\). The desired scalar rational function \(F(t)=\sum_j \beta_jz_j/(t-y_j)\) has numerator \(P(t)\) of degree less than \(n\), with
\[
P(x_i)=Q(x_i)b_i/\alpha_i .
\]
Distinct row nodes give a unique interpolation problem. At a column node, \(P(y_j)=\beta_jz_jQ'(y_j)\), so distinct column nodes permit exact residue extraction. Conversely the resulting \(P\) and residues agree as rational functions because the difference of the numerators has degree below \(n\) and vanishes at all \(y_j\). This establishes existence and uniqueness for every right-hand side. Using \(L(t)=\prod_i(t-x_i)\), the solver evaluates
\[
P(y_j)=L(y_j)\sum_i \frac{Q(x_i)b_i}{\alpha_i L'(x_i)(y_j-x_i)}
\]
without expanding polynomial coefficients. This uses \(O(n^2)\) rational operations and \(O(n)\) auxiliary scalars. Forming a formal inverse would add storage. Independent replay proves the same solve by testing distinctness, the full original diagonal displacement matrix and original \(Az=b\). It does not recompute the interpolation formula.

## Cyclic-shift charts

A Toeplitz matrix \(T_{ij}=d_{i-j}\) satisfies \(Z_0T-TZ_1=UV^\top\), where \(Z_\phi\) is the cyclic down-shift with wrap value \(\phi\). The difference vanishes away from the top row and final column, giving a two-column generator. The map on matrices is injective because \(Z_0T=TZ_1\) would imply \(0=Z_0^nT=TZ_1^n=T\). Hankel data become Toeplitz under reversal of the columns. For a general reordering \(T=RAC\), the verified original operator pair is \(M=R^{-1}Z_0R,\ N=CZ_1C^{-1}\), with the original factor pair \(R^{-1}U,CV\). Column reversal and arbitrary allowed permutations therefore preserve the intended original system. The solver lifts its result through \(C\), and replay checks the original residual on unpermuted data.

An additional route proposes row and column orders from repeated values. A candidate main-diagonal value occurs once in each row and column. The pairing of those positions aligns the columns to rows. A candidate adjacent-diagonal value then defines a directed path with \(n-1\) edges, or a symmetric undirected path represented by \(2(n-1)\) directed edges. A full Toeplitz check binds the proposed orders to the raw matrix. A collision, non-path or favourable-looking partial signature does not establish a chart. The search is deterministic and budgeted. It is incomplete if repeated values have unrelated multiplicities. Neither the unpermuted nor the reordered case assumes persymmetry implies positive definiteness.

### Bordered Toeplitz execution

For a leading block \(T_k\), maintain solutions for the current right-hand side and the neighbouring column data \(p_k=(d_{i-k})_{0\le i<k}\) and \(q_k=(d_{i+1})_{0\le i<k}\). Write \(f_k=T_k^{-1}p_k\) and \(g_k=T_k^{-1}q_k\). With bottom row \(r_k=(d_{k-j})_{0\le j<k}\) and bottom corner \(d_0\), the append formula is
\[
s=d_0-r_k f_k,\qquad
z=(b_k-r_k x^{(k)})/s,\qquad
x^{(k+1)}=(x^{(k)}-f_kz,\ z).
\]
The right border updates \(g_{k+1}\) via the same formula with right-hand side \((q_k,d_{k+1})\). The top border updates \(f_{k+1}\) using the lower-right \(T_k\) and right-hand side \((d_{-k-1},p_k)\). The formulas cost \(O(k)\) per step and form no full inverse. This is nonsymmetric Levinson bordering, derived here from block elimination.

The route requires nonsingular leading principal blocks in the discovered order. A zero pivot does not prove singularity of the full matrix. For example, \(\begin{pmatrix}0&5\\3&0\end{pmatrix}\) is Toeplitz and invertible, yet it refuses the first leading pivot. The pivoted conventional solvers resolve it. A dominant chart can be verified nonsingular by the maximum-coordinate argument in \(O(n^2)\) work. Otherwise replay independently checks nonzero determinant modulo a specified prime with intact denominators, or computes the submitted nonzero determinant by rational elimination. The modular check can take cubic work. Checking arithmetic statistics is distinct from checking the certificate.

## Competing routes, resource costs and limits

- The conventional fraction-free solve clears row denominators including the right side, checks every Bareiss division and pivots by row swaps. The independently checked solution certifies the original rational system. The bounded Dixon control uses a finite list of candidate primes, Gauss–Jordan inversion modulo one good prime, balanced p-adic digits and Euclidean rational reconstruction. It checks the original residual before returning, so reconstruction completeness under the digit cap is not assumed.
- Prime evidence uses independent finite-field elimination and prime and denominator checks. Nonzero determinant after reduction suffices. A zero modular determinant is no proof of singularity in the rational field. Multiple bad primes or failure to reconstruct before the digit limit leaves the option unresolved.
- Time discovery, execution and verification separately. Constructor work counts normalized rational operations and charged structural checks. Integer routines also charge integer operations through the same envelope. A charged comparison, division, GCD, modular inverse or normalized rational multiply is not a uniform bit-complexity unit. Peak width is a tracked normalized/integer maximum, not a byte count. Measure Python allocation separately if comparing memory. Packed generators are \(O(n)\) values for both chart classes, but the original input remains quadratic and the permutation detector stores a quadratic incidence table.
- The verifier uses an independent standard-library path and receives only the original local system and certificate. The search cannot admit unsupported charts. The certificate proves the unique solution and the checked representation, not the method's work counters. Nonsquare and underdetermined systems, general confluent or high-rank displacement, and singular-system certificates are outside this module's fragment.

Run the pilot tests from the candidate directory containing the discovery package.

~~~text
python -B -m unittest -v discovery.strategy.test_displacement
~~~

If running from the companion directory itself, use the matching package path as provided in the main lab notes. The tests include altered solutions and generators, a composite modulus, noncanonical values, repeated Cauchy axes, a single adverse late cell, hidden independent permutations and a solvable zero-leading-pivot example. The node search and structured solve are exact and use Python's standard library. The local runtime did not contain Python FLINT or SymPy. The bounded stock-Python Dixon control does not represent the speed of mature compiled integer arithmetic.

## Sources

- [Bostan, Jeannerod, Mouilleron and Schost, *On Matrices with Displacement Structure*, §1 and §3, 2017](https://cs.uwaterloo.ca/~eschost/publications/BoJeMoSc17.pdf).
- [Press et al., *Numerical Recipes in C*, §2.8, nonsymmetric Levinson recursion exposition](https://qiweb.tudelft.nl/sysman/media/NumericalRecipesInC.pdf#page=117).
- [Bareiss, *Sylvester's Identity and Multistep Integer-Preserving Gaussian Elimination*, 1968](https://doi.org/10.1090/S0025-5718-1968-0226829-0).
- [Dixon, *Exact Solution of Linear Equations Using P-Adic Expansions*, 1982](https://eudml.org/doc/132821).
- [FLINT exact rational linear systems, maintained compiled comparison target](https://flintlib.org/doc/fmpz_mat/solve.html).
