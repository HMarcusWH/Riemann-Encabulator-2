# Source-bound analytic enclosures

Import `enclosePinnedSourceIntegral(bytes, admission, request)` and
`verifyPinnedSourceIntegral(bytes, admission, request, result)` from
`@riemann-encabulator/proof-runtime/domains/source`. Supply the expected
`{id,sha256}` independently. The entire input byte snapshot must match the
digest and the canonical UTF-8 JSON encoding. The source schema fixes the
coordinate conventions. Encode each source as the UTF-8 bytes of compact `JSON.stringify` output, using the exact field order below and no terminal newline. For example, `{"schema":"encabulator-rational-cells/v1","id":"demo","knots":["0","1"],"coefficients":[["2"]]}` describes the constant 2 on the unit interval. The caller supplies the integration target separately. Proof-v1 documents and the Python SDK's polynomial-source schema each use their own encoding.

| Contract | Canonical source fields in order | Request |
| --- | --- | --- |
| S03 rational cells | `schema:"encabulator-rational-cells/v1", id, knots, coefficients` | `{kind:"piecewise-cell-integral",lower,upper}` |
| S07 grouped higher poles | `schema:"encabulator-real-higher-poles/v1", id, terms` | `{kind:"higher-pole-integral",knots}` |
| X04 shifted monic norm | `schema:"encabulator-shifted-monic-laguerre/v1", id, degree, delta` | `{kind:"shifted-monic-laguerre-norm",start,terms}` |

Use canonical rational strings for rational numbers. The output preserves
the source identity and requested window or partition and supplies exact
rational lower and upper bounds. Verification recomputes these bounds.

**Piecewise cells.** Each polynomial uses ascending powers of
$t=(x-a)/(b-a)$ on its own cell. The implementation clips each cell to
the requested window, integrates its primitive, and applies its original
Jacobian. Knot values at jumps have measure zero. A window outside the
supplied grid is rejected. Compare the [S03 contract](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/s03-x09-x20-contracts.md).

**Higher poles.** A term is `[pole,order,signedResidue]`, representing
$r/(\mu-x)^k$. Terms with the same pole and order are grouped, including
exact cancellations. Any remaining pole on the closed interval, including
at either endpoint, rejects the computation. For $k>1$ the primitive is
$r/[(k-1)(\mu-x)^{k-1}]$. For $k=1$ the term is monotone on each
pole-free cell and its endpoints bound the whole-cell range. Summing
interval contributions preserves signed residues. Compare the
[S07 convention](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/s07-higher-poles-contract.md).

**Shifted monic Laguerre.** Write $a=2\delta>0$. The polynomial is
$a^{-n} L_n(a(x-T))$ with $L_n$ monic. Its squared norm on $[T,\infty)$
with weight $e^{-ax}$ equals $e^{-aT}(n!)^2/a^{2n+1}$.
For $x=aT\ge0$, compute the positive Taylor sum $S_N$ for $e^x$. When
$x/(N+2)<1$, the omitted terms are bounded by the first omitted term
times $1/(1-x/(N+2))$. Taking reciprocals encloses the exponential factor.
For larger arguments the upper bound $1/S_N$ and lower bound zero still
apply. See the [X04 norm calculation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/x04-x15-x19-contracts.md).

Each source is limited to 16,384 bytes. The cell and pole partitions allow
at most 64 intervals. Cell polynomials and Laguerre degrees allow degree 24.
The pole inventory allows 64 terms with orders 1 through 24. Exponential
orders range from 1 through 64. Input rational components allow 256 decimal
digits and intermediate rational components use the runtime's 16,384-bit cap.
Output bounds retain their derived exact widths.

These are enclosures of the mathematical functions specified by the authenticated
bytes. Identifying an external function with that model, including completeness of
an external pole inventory, requires its own evidence. The S03, S07 and X04
fragments have entries in the [production selection](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/production-selection.json).
Independent release admission follows the project's review procedure.
