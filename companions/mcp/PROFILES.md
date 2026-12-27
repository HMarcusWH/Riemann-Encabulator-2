# Native mathematical profiles over MCP

The [full installer and client guide](README.md) covers setup. The native executable links all six Rust profiles. Start the server with the default `--profile full` to advertise their tools. The narrower [MCP profiles](README.md#protocol-and-limits) select other tool families. These 26 tools take mathematical data directly. They accept no file paths, source code or commands.

## Check the connection

In a connected MCP client, ask the assistant to call `arbitrary_ratio` with `{"samples":[1,1,2,6,24,120]}`. Expect `status: "candidate"`, numerator `["1","1"]`, denominator `["1","0"]` and next term `"720"`. This fits \(a_{n+1}=(n+1)a_n\) to the observed transitions. The forecast assumes the law persists.

The tool checks \(Q(n)a_{n+1}=P(n)a_n\) so a zero term must propagate. For degree \(d\) it needs at least \(2d+2\) samples. It requires a unique fit on the first \(2d+1\) transitions, \(Q(0)=1\), nonnegative coefficients of \(Q\) and agreement on every remaining transition. A forecast may be fractional. For instance, samples `[2,1]` give `"1/2"`. A `no_match` result leaves ratios outside this search open.

The same arguments are available at `encabulator://examples/arbitrary_ratio`. Substitute any tool name below in the URI to get its runnable example. To try the installed executable without a client, run this command from the installation directory’s parent.

**Full Linux or WSL2 installation**

```sh
./.mcp-local/venv/bin/encabulator-mcp --example arbitrary_ratio
```

If the server reports a missing native engine, check that the client launches the full installation. A source build can also set `ENCABULATOR_NATIVE` to the absolute path of its compiled `encabulator-mcp-native` executable in the server environment.

## Supply exact inputs

- Use JSON integers from −9,007,199,254,740,991 through 9,007,199,254,740,991. Use decimal strings for larger values and strings such as `"-7/12"` for fractions. Denominators must be positive. Floats and scientific notation are rejected.
- Matrices are rectangular lists of rows, with 1 to 12 rows and columns. Complex entries are `[real, imaginary]` pairs. Real intervals are `[lower, upper]` pairs with both endpoints included.
- Indices start at zero. Polynomial coefficients run from constant upward unless explicit exponent vectors accompany them.
- Expect decimal strings for wide integers and reduced strings for rational outputs. Ranks, dimensions, exponents and small counts may be JSON integers.
- Checked arithmetic can reach its limit even when the final answer is small. A capacity or domain error gives no mathematical verdict. A successful response may report a failed certificate, an incompatible system, an inconclusive bound or a missing candidate.

## Choose a tool

| Rust profile | MCP tool | What the call computes |
| --- | --- | --- |
| [Arbitrary precision](../../profiles/arbitrary-precision/README.md) | `arbitrary_arithmetic` | Add, subtract, multiply, divide or compare rationals. Use `gcd` or Euclidean `div_rem` on integers. |
| | `arbitrary_ratio` | Search degrees 0 through 3 for a uniquely determined polynomial ratio on 2–128 integer samples starting at index zero. |
| [Finite combinatorics](../../profiles/finite-combinatorics/README.md) | `finite_threshold` | Compute the determinant of the indicator matrix for \(y_j < x_i\). Both nonincreasing lists must have equal length up to 512. |
| | `finite_mobius` | Sum Möbius values over \(k^2 < n < (p/q) k^2\) for each index below a power-of-two height from 4 to 4096, with \(1 < p/q \leq 5/4\). |
| | `finite_sphere` | Construct and replay a densest squared-norm bucket, then unrank one member. Require \(m \geq (r b)^d\), where \(r\) is `max_ratio`, \(b\) is `alphabet` and \(d\) is `dimension`. |
| [Exact complex](../../profiles/exact-complex/README.md) | `complex_arithmetic` | Compute a Gaussian rational sum, difference, product, quotient, reciprocal, conjugate or squared norm. |
| | `complex_gram` | Return the adjoint, check \(A^*A\) and check its real block form. |
| | `complex_solve` | Check a particular solution to \(Ax=b\) or an obstruction \(y^*A=0,\ y^*b\ne0\). |
| | `complex_inertia` | Count positive, negative and zero eigenvalues of a Hermitian matrix via its checked real congruence. |
| | `complex_laplace` | Compute and check a Gram matrix for right-half-plane Laplace nodes with multiplicities. Return the exact determinant in the monomial or factorial basis. |
| | `complex_poles` | Group and cancel terms of the form \(w/(z-p)^k\), then compute and check normalized Taylor coefficients at the supplied center. |
| | `complex_pick` | Construct a checked signed Pick matrix at complex samples away from the listed real poles and return its inertia. |
| [Multivariate](../../profiles/multivariate/README.md) | `multivariate_polynomial` | Evaluate a sparse rational polynomial in 1–4 variables and return all first partial derivatives. Add or multiply by an optional second polynomial and apply a checked linear substitution before evaluating. |
| | `multivariate_residue` | Add or multiply ordinary polynomials modulo an unsigned 64-bit integer \(m\geq2\), using up to 256 canonical residues per input. The zero result is `[]`. |
| | `multivariate_roots` | Check root multiplicities and replay a quotient over a residue ring. Each difference of two distinct listed roots must be a unit. |
| | `multivariate_weight` | Compute a normalized monomial weight modulo a checked prime power, with at most four exponents. |
| [Validated real](../../profiles/validated-real/README.md) | `validated_interval` | Enclose square root, exponential, natural logarithm, sine, cosine, square or reciprocal. Sine and cosine accept intervals in \([-1,1]\) radians. |
| | `validated_system` | Bound all solutions across a family of interval systems using a trial vector, approximate inverse and optional positive coordinate weights. |
| | `validated_positive_definite` | Check uniform positivity of a symmetric interval family around \(F^T F+sI\) with positive shift \(s\). Supply the lower triangle row by row, including its diagonal. |
| | `validated_rectangle` | Enclose sums, products, squared norms, reciprocals, exponentials and principal square roots of complex intervals, given as pairs of real intervals. |
| | `validated_integral` | Return the mass of \(u^d e^{-a u}/d!\) on the nonnegative ray, with bounds on a finite window and its right tail. |
| | `validated_dynamics` | Enclose a polynomial map on a box, check invariance and optional trajectory boxes, and return a Lipschitz bound when a contraction is certified. |
| [Integer lattice](../../profiles/integer-lattice/README.md) | `lattice_hermite` | Construct or replay the row Hermite form \(H=UA\) and the inverse of \(U\). |
| | `lattice_smith` | Construct or replay \(D=UAV\), obtain the saturated integer kernel and optionally solve an integral or modular system. |
| | `lattice_homology` | Check that outgoing times incoming is zero, verify both Smith forms and return the free rank and finite cyclic orders. |
| | `lattice_module` | Intersect homogeneous congruences row by row, return generating columns and optionally extract a vector whose projected coordinates generate the unit ideal. |

## Work through a modular system

Ask for `lattice_smith` with the following arguments.

```json
{"matrix":[[2,4]],"rhs":[2],"modulus":6}
```

1. Check `verified` for the Smith form and `solve.status` for compatibility. The Smith diagonal is `["2"]` and a particular solution is `["1","0"]`. The adapter also checks the solution against each original row using exact Python integers, so intermediate products can exceed the native component width. Look for `solve.verified`.
2. Read `solve.smith_coordinates`. Each coordinate equals `residue + step * k` for \(0 \le k < \text{count}\). Here there are \(2\times6=12\) solutions. To obtain the original coordinates multiply by `certificate.right` and reduce modulo 6.
3. Preserve the original matrix and send the returned `certificate` as an extra argument. The checker verifies the supplied transforms and diagonal before solving. Altering the diagonal to `["3"]` makes `verified` false. The same replay pattern works for `lattice_hermite` and `lattice_homology`.
4. Restore the certificate and change the right-hand side to `[1]`. The congruence is incompatible because \(2x+4y\) is always even. The tool returns a checked witness and divisor. Omit `modulus` to solve over the integers, or omit both `rhs` and `modulus` to request only the form and kernel.

The `lattice_module` tool uses a different representation. Each entry of `columns` is one generator. The `indices` are the successive index reductions. The `row_soundness` check verifies that all generators satisfy all rows. Any returned `primitive` vector passes both the projected unit-ideal test and the original homogeneous equations. These checks do not independently establish completeness of the generated module.

## Check a polynomial and a uniform bound

For \(3 + 2y + x^2\) at \((4,5)\), call `multivariate_polynomial` with these arguments.

```json
{"coefficients":[3,2,1],"exponents":[[0,0],[0,1],[2,0]],"point":[4,5]}
```

Expect value `"29"` and partial values `"8"` and `"2"`. Each nonzero coefficient corresponds to one exponent vector. List the vectors in strictly increasing lexicographic order. Use two empty arrays for the zero polynomial. The limits are 128 terms and total degree 256.

For all symmetric matrices with diagonal 2 and a shared off-diagonal entry between −1/4 and 1/4, call `validated_positive_definite`.

```json
{"lower_triangle":[[2,2],["-1/4","1/4"],[2,2]],"factor":[[1,0],[0,1]],"shift":1}
```

Here \(F=I\) and \(s=1\). The squared Frobenius error bound is `"1/8"`, strictly less than \(s^2\), so the entire family is certified positive definite. Widening the off-diagonal interval to `[-1,1]` yields `inconclusive`. This indicates the sufficient test failed. It does not imply a counterexample exists.

## Interpret interval checks

Try `validated_dynamics` on \(x-x^2\) over \([0,1]\).

```json
{"components":[[{"coefficient":1,"exponents":[1]},{"coefficient":-1,"exponents":[2]}]],"domain":[[0,1]],"trajectory":[[[-1,1]]]}
```

The exact range is \([0,1/4]\), but interval subtraction encloses it in \([-1,1]\). The returned `invariant=false` means that enclosure failed to certify inclusion in the starting box. The next box contains the enclosure, so `trajectory_verified=true`. A `null` Lipschitz bound likewise leaves contraction undecided.

For principal square roots, `validated_rectangle` reports `inconclusive` if the box touches the nonpositive real axis, including zero. For exponentials, the Taylor tail bound requires \(|x| < \text{steps}+2\) at the real endpoints, except where the library uses its bound for \(x\le -127\). Increasing `steps` can satisfy the tail condition but may also exhaust the checked arithmetic width.

## Limits and coverage

The two arbitrary-precision tools default to 4,096 bits, with a maximum of 16,384 bits and a per-call allowance of 100,000 arithmetic and decimal parsing units. Other rational operations use checked signed 128-bit components. Integer normal forms allow up to 10,000 elementary transformations per matrix. The sphere plan allows 500,000 packed table entries and 5,000,000 transition checks. Requests and results must also fit the [MCP server limits](README.md).

The table lists the callable workflows for these profiles. The linked Rust libraries also provide lower-level operations such as raw sphere count tables, specialized matrix and Krylov certificates, prepared factorial-unit tables, normal form transformation logs and source-bound integral evidence. Use their APIs when a workflow needs those details.
