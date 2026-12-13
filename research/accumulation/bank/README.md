# Independent bank · post-disclosure guide

A separate author constructed the bank from the shared task schema and diversity requirements without access to solver source or experimental outputs. A private 256-bit seed initialized domain-separated random streams for models, order and opaque IDs. Each file is a JSON array. Solver inputs are only the train array and a case identifier for routing. The withheld state-space model, coordinates, domain, source, statement and reference belong to the evaluator. Nothing enforces process isolation against a malicious participant.

With Python 3.12 and SymPy 1.14.0, from this directory, set BANK to the path of the revealed raw bank.

```sh
sha256sum -c FROZEN.sha256
D=$(mktemp -d)
python -B gen.py "$D" "$(cat "$BANK/seed")"
cmp "$D/SHA256SUMS" BANK.sha256
(cd "$D" && sha256sum -c SHA256SUMS)
```

The generator passed a second byte-for-byte reconstruction. AMENDMENT.md retains the failed pre-admission run. The original seed was retained. No duplicate retries were needed.

## Exact admission

For integers n≥0 the measured scalar is a(n)=cᵀAⁿx. A candidate v in ascending powers, monic of degree r, must annihilate all shifts including n=0. Write D(z)=det(zI−A). The scalar resolvent is the series Σ a(n)z^(−n−1), equal to cᵀ(zI−A)⁻¹x. Its numerator over D is the polynomial part of D times that series. Cancel the gcd in ℤ[z]. The resulting denominator is the reference. Indeed any recurrence polynomial multiplies the series into a polynomial precisely when all its shifted residuals vanish. It must therefore be divisible by the reduced denominator.

admission.py regenerates the 32 observations from the opposite side. It checks the first d residuals directly, sufficient by Cayley–Hamilton in dimension d. A changed constant term is rejected. The r×r leading Hankel determinant must be nonzero by modular elimination or exact fallback. Every smaller recurrence would make these columns dependent. This checker does not use the resolvent. The order bound 16 makes 32 samples sufficient in principle. Five controls agree for 31 entries and disagree at the last. Removing an observation would make universal identification impossible.

## Model provenance and limitations

The numerical models are generated research fixtures. The links in the private records provide background on matrix walk counts, transition kernels, quantum amplitudes and transfer matrices. No public sample data were copied. For walks, powers sum over intermediate sites. For automata, each column counts labelled next states. For a stochastic matrix scaled by h, division by hⁿ and the initial mass recovers expected rewards. Products of nearest-neighbor spin weights summed over interior sites give the transfer formula. Signed permutations preserve the Euclidean norm, so division by the input and output norms recovers a unitary amplitude. A finite block on square-summable sequences is extended by zero on its orthogonal complement. Multiplication by a quadratic unit has columns (0,1) and (1,j) in basis (1,u) when u²=1+ju. Modular convolution sums the labelled increments in each residue. Symmetric matrices give scalar moments by the spectral theorem. Integer shear conjugation preserves coefficients when the start and readout transform contragrediently.

All ten development families have eight tasks each. All ten final families have five tasks each and are disjoint by definition. Nine subjects and a control stratum are represented. This is transfer within one common representation language. It does not certify unrestricted mathematical transfer. Development contains 77 distinct minimum laws among 80 cases and 14 scalar ranks below state dimension. The 50 final laws are distinct, one matches a development law exactly, and 17 scalar ranks fall below state dimension. A common factor alone is insufficient evidence of a change in problem-solving capability. The supplied models and the solver's proof certificates must justify each transfer separately.
