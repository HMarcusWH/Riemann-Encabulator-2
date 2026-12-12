# Modular proposals for polynomial inertia

The optional [modular proposer](modular_pencil.py) accepts one [spectral-inertia goal](SPECTRAL.md). It writes an ordinary analytical proof after the standard checker has reconstructed the exact characteristic polynomial, coverage and conclusion. All existing commands keep their default proposal method.

Run from this directory. Choose a new proof path.

~~~sh
goal=../../../qa/analysis/samples/01-spectral-inertia.goal.json
python3 -B modular_pencil.py "$goal" fresh-modular.json --compare
python3 -B analysis_cli.py verify "$goal" fresh-modular.json
python3 -B -m unittest -v test_modular_pencil
~~~

The terminal report's `proposal` field records `method`, `used_primes`, `skipped_primes`, `max_primes` and any `fallback` reason. The optional `--compare` also constructs and replays the default proof and requires byte equality. Timings use process CPU nanoseconds and exclude file I/O and the final byte comparison. Method and timing fields stay outside the proof.

## Construction and limits

For the symmetric polynomial matrix $H(t)$, clear input denominators with their least common multiple $D$. Write $B=DH$. If $c_k$ is row $k$ of the characteristic polynomial of $H$, the corresponding row of $B$ is $D^k c_k$ with integer coefficients. Let $L$ be the maximum, over the entries of $B$, of the sum of absolute coefficients. Expanding each principal minor gives

$$
\big|[t^j]D^k c_k(t)\big|
\le \binom nk k! L^k
\le n!\max(1,L)^n.
$$

Choose `--max-primes` from 1 to 16, default 16. The proposer considers that many entries from a fixed table of distinct 30-bit primes and skips each divisor of $D$. If $D$ exceeds 480 bits, or the usable product cannot exceed twice the displayed bound, it immediately uses the ordinary rational proposal. No partial reconstruction becomes evidence.

For each selected prime the proposer computes characteristic coefficients of $B(t)$ by Faddeev–LeVerrier in the finite field at $t=0,\ldots,nd$. It interpolates row $k$ from $kd+1$ values by Newton differences. All table primes exceed the degree and matrix-size limits, so the divisors are invertible. Every row retains its full length in each field. In particular, a leading coefficient may disappear modulo one prime without losing its slot. Chinese remaindering and a centered lift recover the unique signed integers in range. Divide by $D^k$ and trim trailing zeros over the rationals.

Both paths use the same isolation and inertia code. The verifier still checks every required rational determinant, including for modular proposals. A false coefficient offset by the product of every used prime survives those residue comparisons and fails the exact check. [Tests](test_modular_pencil.py) also cover 40 seeded pencils, denominator-prime skips, exhausted budgets, a vanished leading term, repeated eigenvalues, a permanent kernel, degree drops and rejection before output. Ordinary [spectral limits](SPECTRAL.md) and analytical envelope byte limits apply.

## Local comparison

These are local medians of 11 paired construction and replay runs on CPython 3.12.16, x86-64, after one warm-up per method. Order alternated between runs. The diagonal cases use $[-2,2]$ and $p=1073741789$. Each comparison required byte-identical proofs.

| Pencil | Usable primes used | Default CPU ms | Optional CPU ms |
|---|---:|---:|---:|
| Three copies of $t^2-2$ | 1 | 6.492 | 5.650 |
| Diagonal $(2,2,0)$ with zero linear and quadratic matrices | 1 | 3.497 | 2.103 |
| Diagonal $((1-2t)/p,1)$ | 3 | 1.183 | 1.231 |
| Six copies of $t^4$ | 1 | 104.420 | 55.681 |
| Archived [case 01](../../../qa/analysis/samples/01-spectral-inertia.goal.json) | 1 | 6.820 | 5.831 |

The three-prime example took slightly longer. These exploratory cases illustrate why the choice remains explicit. They provide no timing guarantee for other goals or machines.
