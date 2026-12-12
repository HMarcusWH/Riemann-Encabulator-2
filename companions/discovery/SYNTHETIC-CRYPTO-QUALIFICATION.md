# Synthetic cryptography-adjacent qualification (experimental)

This is a fixed, offline test suite for exact arithmetic and planted mathematical
structure. It does not import external key material, ciphertext or live targets.
A result is scoped to its exact problem. Operand width, product width, recovered
observable width, and cryptographic security strength are different quantities.

| Lane | Nominal widths | What is measured |
| --- | --- | --- |
| Exact observable | 16, 32, 64, 128, 256, 512 | Planted coordinate, independently evaluated word, direct and quotient route, exact candidate replay |
| Shared-factor arithmetic | 16, 24, 32, 64, 128, 256, 512 | Known public products with an intentionally shared divisor; exact quotient and product checks, coprime and capacity controls |
| Independent toy baseline | 16, 24, 32 | Fixed tiny semiprime trial division, exact product replay; maximum 65,536 arithmetic calls |
| Independent wider baseline | 64, 128, 256, 512 | Fixed independent-factor product, capped at 4,096 trial divisions; an exhausted search is OPEN, never a proof of hardness |

The first lane is a hidden rational linear observable, not an RSA, ECC or AES
instance. The private-to-the-fixture point is never sent to the discovery
constructor. A separate direct original-coordinate oracle determines the
expected output. Two routes receive exactly the same problem; the separate
verifier checks each candidate. The quotient subgoal is checked against its
original operators and seed row, and its expected dimension is two. Negative
controls include wrong values, substituted goals, ambiguity, inconsistency,
and work/width refusal. These are fixed synthetic controls, not evidence of
performance on unseen cryptographic instances.

The integer fixtures are fixed public numbers generated from four distinct
prime candidates per width using SHA-512-derived starting values and SymPy
nextprime during fixture preparation. Neither SymPy nor a random generator is
required for replay. The consumer validates the exact bit widths, divisibility,
factor-product identities and coprimality. It makes no independent primality
certificate claim for the wide factors. Finding a deliberately shared factor
by GCD is conventional arithmetic, not a novel cryptanalytic result.

## Run

From the checkout root, with Python 3.11+:

~~~sh
python -B companions/discovery/synthetic_width_benchmark.py --out synthetic-width-report.json
python -B check_build.py --tests
~~~

The first command reports constructor operation count, peak normalized rational
width, constructor and replay wall-clock observations and control dispositions.
The second is already called by Analytical integration CI. The Rust integer
lane is part of the existing staged profile consumer, exercised by the optional
profile packaging workflow in debug and release builds; per-case diagnostics
appear on stderr, without changing its stdout success contract.

The Rust meter counts arithmetic calls, not limb operations or CPU cycles.
Fixture construction is excluded from the timed GCD and toy trial loops.
Timing is observational and is not a comparative speedup claim. All cases are
bounded and use no external input.

## Claims

A passing 512-bit planted case is not a 512-bit cryptographic break.
A passing shared-factor case is not a factorization of independently generated
RSA moduli. A bounded exhausted baseline is not a proof of infeasibility.
No result here establishes real-world RSA, ECC, AES or any other cryptographic
key-recovery capability. Qualification requires the exact commit, run logs,
and independently replayed result. No previous release claim is changed.
