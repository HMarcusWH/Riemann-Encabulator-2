# Independent six-moment comparison in SymPy

This is a custom Python implementation of the six-moment question in the Alpha 13 comparison. It imports SymPy and the Python standard library. The script takes the problem data alone and derives the nodes, masses, contact polynomials, next moments and bounds. It contains no expected answers and reads no RE2 evidence. The method was selected with knowledge of the problem and its reference analysis. This is a test of mathematical reproducibility with a scripted alternative. It does not measure autonomous discovery, formal verification or built-in MCP support.

## Problem and proof

Assume a finite nonnegative measure supported in [0,5] whose moments of orders zero through five are 4, 9, 25, 81, 289 and 1089. Bound the infinite sum of moments divided by successive powers of 8, starting at index zero. On the whole support the geometric ratio is at most 5/8. The series therefore integrates to the integral of the kernel K(x) = 8/(8−x), with tail from N bounded by 4(5/8)ᴺ/(1−5/8).

1. Use the given moments to solve for monic orthogonal polynomials P of degrees three and two. The weights w are respectively 1 and x(x−5). The latter differs by a constant sign from the usual nonnegative Lobatto weight x(5−x).
2. Use their roots as interior nodes. Add both endpoints for the second rule. Solve for the masses, check their positivity and reconstruct all six moments with each rule.
3. For each rule set H = wP². The polynomial D = K(1 − H/H(8)) has degree at most five, so its integral is determined by the six moments. The script checks the exact identity K − D = KH/H(8), denominator positivity and the absence of the wrong sign on the whole interval. Nonnegativity of the measure transfers these inequalities to the integrals.
4. The residual vanishes at every corresponding witness node. Both bounds are attained. Convex mixtures preserve all six constraints and realize every intermediate value.

The two exact bounds are 122/21 and 215/37. Their difference is 1/777. The witnesses give different next moments of 4225 and 4243. The algebra and inequalities are checked by SymPy. The geometric-series, measure and convexity arguments are given here in prose.

## Reproduce

The recorded environment was CPython 3.12.16 with SymPy 1.14.0. Two independent processes returned byte-identical JSON. Use a Python environment with this dependency installed and run from this directory.

```sh
python -IB sharp_moments.py > /tmp/observed-moments.json
cmp result.json /tmp/observed-moments.json
```

The Python and SymPy versions are part of the JSON record. Compare the mathematical fields if versions differ. The script requires assertions enabled.

The SymPy interfaces used are documented under [equation solving](https://docs.sympy.org/latest/guides/solving/), [polynomial manipulation](https://docs.sympy.org/latest/modules/polys/reference.html) and [inequality reduction](https://docs.sympy.org/latest/guides/solving/reduce-inequalities-algebraically.html).

## Twelve component comparisons

The companion script uses the formulae and example parameters from B01–B12 in the single-PR kit's mathematical bridges and implementation guide. The methods are supplied explicitly. Each case checks or evaluates a representative component. The scope is narrower than the proposed end-to-end workflows. In particular, there is no generic witness transport, proof replay or upstream solver for the supplied assumptions here. Each value in the output arrays is printed as a string to preserve exact expressions.

| Case | Fields in components.json, in order | Scope of this script |
|---|---|---|
| B01 | Determinant, quadratic energy, changed border pairing | The unmodified border also has zero pairing. |
| B02 | Curvature-canceling coefficient, determinant | Check the positive complement and determinant signs at ±1/10. The cubic factor exhibits the crossing. |
| B03 | Minimum mass, withheld prediction, true value, three-row prediction | Exact fixed-support linear programming and linear algebra. |
| B04 | Transform at 2, filtered residue, Gram determinant | The Laplace transform is computed directly. The Laurent residue concerns its meromorphic continuation. |
| B05 | Unshifted rank, shifted rank, displacement rank, even and odd dimensions | Dense 11-dimensional model. Check positivity above the half-margin on the projected image. |
| B06 | Flattening rank, annihilator | Three atom terms give the rank upper bound. The matching flattening rank proves equality. Every atom satisfies the polynomial. |
| B07 | Four decisions on (0,7), (1,0), (2,0), (1,1) | The shift condition ab = 0 is given. SymPy integrates the constant square and evaluates the conjunction. |
| B08 | Two eigenvalue expressions, grid-based bound | On [−1,1] the exact minimum is 1, stronger than the reference grid estimate 1/2. |
| B09 | Whole sum, remainder starting at four | The infinite-index formula is given. |
| B10 | Three centered moments and three prefix ranks | Compute directly from the nodes. This tests the finite linear algebra only. |
| B11 | Largest predecessor estimate, geometric tail from eight | Check the supplied majorant decreases, then sum the geometric bound. The lagged inverse and its induction are assumed. |
| B12 | Mixed integral, two signed outputs, solution set of 2x = 1 over integers | The degree signs are given. |

Two independent Python processes produced byte-identical component reports. To repeat the run, use the same environment as above.

```sh
python -IB component_examples.py > /tmp/observed-components.json
cmp components.json /tmp/observed-components.json
```
