# Issue 84 · Projective fillings over extensions

**The exact value is $B_8(81)=5$.** Both cycles in [issue 84](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/84) have five-term integral fillings over the base field. They remain minimal over every extension. The [Smith checks](../verification/test_check_linear_smith.py) concern the boundary matrices and their invariant factors. They do not certify a minimum number of terms.

## Reproduce the result

Run the [independent checker](../verification/check_projective.py) from a checkout with standard-library Python 3.11 or later. The first command checks the entire 81-element case. The second includes the 64-element case and the nine small fields.

```sh
python3 -IBS verification/check_projective.py
python3 -IBS verification/check_projective.py --all
python3 -IBS verification/test_projective.py
```

With the matching wheel installed, `python3 -IB -m encabulator_mcp._engine.verification.check_projective --all` runs the same checks from outside the checkout. The JSON report records the dimensions, ranks, census, projected search and fixed points. The geometric arguments below explain the passage to arbitrary extensions.

## Objects and conventions

Use the [one-prime paper, section 10](https://github.com/HMarcusWH/beilinson-soule-vanishing/blob/4faa6c6002895ad6aec7c4adcccb6ef2390dbceb/contributions/one-prime/paper.tex#L238-L246). Write $P_j(K)$ for the projective linear group coinvariants of the $j$th exterior power of the rational vector space on the projective line. The boundary $d_j$ deletes one point at a time with alternating signs, beginning with plus. Over a finite field, averaging the cone over every point of the projective line gives an equivariant contraction in positive degrees.

For each integral cycle of at most eight signed pentads, minimize the number of six-point orbits with nonzero rational coefficients in a filling over the algebraic closure. The maximum of the minima is $B_8(q)$. A coefficient of $-2$ costs two letters in the input and one term in the filling.

Send an ordered triple to infinity, zero and one. Sort the remaining points and keep the sign of the permutation. Try all triples. The least resulting tail identifies the orbit. Two signs for the same tail detect an odd stabilizer, which kills the orbit over the rationals. Number the surviving orbits from zero in lexicographic order. Encode field elements by polynomial coefficients in base $p$, constant term first. The moduli for 81 and 64 are $t^4+t+2$ over the field of three elements and $t^6+t+1$ over the field of two elements. Infinity has code $q$.

Write $A_i$ for the oriented pentad in row $i$ and $C_j$ for column $j$ of $d_6$. The reconstructed dimensions for 81 are 13, 61 and 542, and the ranks of the two boundaries are 13 and 48. The [matrix tests](../verification/test_projective.py) compare the signed columns to digests from the separate determinant-based construction.

## The two proposed witnesses

Exact column addition gives

$$
2A_7-2A_{11}+3A_{52}-A_{58}
= -2C_{210}+C_{78}-2C_{79}-C_{516}-C_{541},
$$

$$
2A_{29}-2A_{33}+A_{46}+3A_{52}
= -2C_{514}-C_{409}-C_{100}+2C_{108}-C_{541}.
$$

For example, the first filling has tails $(3,11,15),(2,9,38),(2,9,42),(4,31,35),(10,17,24)$ in the displayed order. This already rules out the proposed minimum of six for each witness. An upper bound for **all** inputs requires the census.

## Complete upper bound

Sort the letters of a reduced cycle by coordinate. Split after four letters, leaving at most four on the right. Each half permits repeated coordinates. Its boundary must equal the negative boundary of the other half. For row $i$ let $m_i$ be the greatest absolute entry in that row of $d_5$. Every half-boundary entry lies between $-4m_i$ and $4m_i$. Encode the boundary additively by multiplying by $8m_i+1$ and adding the next entry. Reduction modulo the last radix recovers the last entry uniquely. Division and induction prove injectivity.

Join equal absolute codes, restoring relative signs, including both choices at zero. Shorter inputs with zero boundary are included directly. To save memory the checker splits the alphabet at the midpoint. Either all four left indices are in the lower half or every right index is in the upper half. Only the restricted side needs a lookup table. Check every resulting cycle and identify opposite signs.

| Signed length | 1–3 | 4 | 5 | 6 | 7 | 8 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nonzero cycles up to sign | 0 | 15 | 32 | 729 | 1,366 | 14,504 | 16,646 |

The 15 doubles follow by scaling. The checker requires exact set equality between the remaining 16,631 primitive vectors and the keys in [F81.txt](../qa/integration/beilinson-soule/projective/F81.txt). Each line lists nonzero `index:coefficient` pairs for a cycle and a filling, separated by a vertical bar. Every product is checked on every coordinate. The stored fillings have sizes one through five with counts 536, 7,232, 5,975, 2,769 and 119. Only existence is needed here.

## A lower bound valid over every extension

For any extension $F$ inside $E$, an $F$-subline is a projective translate of the base projective line. Three distinct points determine a unique such subline. Indeed a projectivity taking a base triple to a base triple is defined over the base by uniqueness on ordered triples. This also preserves base orbits and their stabilizers for configurations of at least three points.

Two base faces of a six-point configuration would share four points, so they would lie on the same subline. Consequently a foreign six-point term contributes at most one base coordinate after projection. Orbits killed by odd stabilizers can only reduce that number. Thus any extension filling of cost at most four would project to a combination of at most four columns of the augmented dictionary $[d_6\mid I_{61}]$.

The following cycle has signed length eight and an explicit upper bound of five.

$$
z=A_3-A_{11}-A_{13}+A_{31}+A_{34}-A_{36}+A_{41}+A_{52}
=C_{69}-C_{70}-C_{137}-C_{157}+C_{216}.
$$

Start with $-z$ and track the rows seen at least once and exactly once. Every row seen exactly once must recur. Branch on every unused column containing the smallest such row. Discard a branch with more than $6r$ singleton rows when $r$ slots remain. No column covers more than six. The independent census checker visits 1, 33, 883, 56 and 0 nodes at depths zero through four after pruning. No node has all singleton rows cancelled. Even the augmented dictionary fails at four, proving the lower bound over every extension.

## Which cycles are rigid?

In a strictly shorter filling, separate base and foreign terms. The foreign boundary is a nonzero base cycle, the difference between the target and the base contribution. Its coordinate support is at most the number of foreign terms. If it admitted a base filling with that many terms, substitution would contradict strict improvement.

For 81, every cycle with at most three coordinates is a multiple of $C_{541}=-5A_{52}+A_{60}$. Exactly 59 of the 35,990 triples of $d_5$ columns have rank two, precisely those containing 52 and 60. All others have rank three. Any strict improvement on an input of length at most eight therefore needs four foreign terms and no base term. Only the two proposed witnesses among primitive inputs on at most four coordinates use five terms in the supplied table. For each, the checker excludes base fillings through four by the singleton search, testing exact span and allowing every unused next column whenever the singleton set is empty.

Each of four foreign terms must supply a different required base face. Write such a term as a base pentad with an added outside point. Each other face has a unique rational four-point block. Two such blocks within a five-point face would share three points, forcing a base face. An orbit of four points appearing exactly twice, with opposite signs on one pentad and nowhere else, must therefore cancel within that same term. A surviving block remains nonzero after adding the outside point, since a stabilizer must preserve the unique block. Matching the two blocks must preserve the base subline and fix the outside point.

The checker enumerates all permutations, tests the fourth image after triple normalization and finds every base fixed point. Each matching has one or two base fixed points. The matched blocks are distinct, so the projectivity is nonidentity. Its homogeneous fixed-point equation is quadratic, hence one base root puts both roots over the base, counting multiplicity. There is no outside fixed point. The labels 11 on pentad 7 and 14 on pentad 29 suffice. Labels 10 and 13 on pentad 52 give additional checks. This proves rigidity for all inputs of signed length at most eight over the field of 81 elements.

For 64 the [5,135 primitive inputs](../qa/integration/beilinson-soule/projective/F64.txt) give $B_8(64)\le4$. The checker excludes three base terms for $A_3-2A_8+A_{13}-3A_{22}-A_{30}$. Every triple of $d_5$ columns is independent, so three foreign terms cannot improve a filling. The [twelve length-ten examples](../qa/integration/beilinson-soule/projective/F64-crossings.txt) each cost five, with the same isolated-pair test excluding four foreign terms. Thus $B_8(64)=4$ and $B_{10}(64)\ge5$.

For $q=11,16,17,19,23,25,27,29,31$, let $r$ be the rank of $d_6$, equal to the dimension of the cycle space. Every cycle uses at most $r$ independent boundary columns in some filling. For each coordinate set $I$ of size $s < r$, compute the dimension $d$ of the cycle space supported on it. If positive, find $s$ independent boundary columns of rank $s-d$ outside $I$. Their span then contains the entire cycle space on $I$ by rank-nullity. This proves the required replacement property for every cycle. The additional subspace checks are needed for 25, 29 and 31.

## Replaying the layers

The [Lean module](../companions/solver/lean/ProjectiveRigidity.lean) proves the geometric and support implications, including projection for columns satisfying its explicit orbit hypotheses. The finite enumeration, matrix ranks, matching lists and filling certificates are checked by Python. The numerical results are computer-assisted proofs. No asymptotic upper bound or general vanishing theorem follows from this finite calculation.

```sh
python3 -IB companions/solver/tests/test_projective_rigidity.py "$ENCABULATOR_LEAN"
python3 -IBS verification/test_affine_incidence.py
python3 -IB companions/mcp/tests/affine_incidence.py
python3 -IB companions/mcp/tests/projective_handoff.py
```

The first command takes the pinned Lean executable. The last two use a matching installed wheel and native provider in `ENCABULATOR_NATIVE`. The [installed linear guide](../companions/mcp/LINEAR.md#projective-support-examples) describes the six MCP examples and how to replay them with the producer removed.
