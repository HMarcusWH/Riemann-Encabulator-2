# X12 exact sparse prime frequencies

A sparse key represents $\prod_p p^{e_p}$ with strictly increasing verified
prime bases and nonzero signed integer exponents. The empty key represents
one. Fundamental uniqueness of integer prime factorization applied after
clearing negative exponents proves that two such keys are equal exactly when
their term sequences are equal. The checker uses no numerical logarithms or
floating phase comparisons.

`check_sparse_frequency` validates all terms. A per-key term limit bounds
storage and a caller-owned trial budget bounds the odd divisors tested for
primality. Trial division through the square root is complete because every
composite integer at least two has a factor no larger than its square root.
The implementation tests $d\le p/d$ to avoid square overflow. Large unknown
prime inputs may exhaust the declared budget. A comparison budget separately
bounds the pairs inspected by `find_duplicate_frequency`.

`multiply_frequencies_into` merges two verified keys in prime order, adds
exponents of shared primes with checked arithmetic, and omits zeros. It
checks the exact output length and all sums before writing the canonical
product into caller storage. Product construction takes linear work in the
input lengths. First duplicate detection can take quadratically many
comparisons in the number of supplied keys, with each comparison linear in
the smaller key length. No allocator is needed.

The tests compare small products with independently materialized integer
numerators and denominators, exercise composite inputs and missing trial
budget, and check duplicate keys, cancellation, signed minima and output
failure. These keys encode exact multiplicative frequencies. Truncated
coefficient Laurent series use the separate `laurent` contract. Formal
coefficient expansion of a sparse Laurent determinant remains optional
scope with separate expansion budgets and verification.

```sh
cargo +1.85.1 test --offline --locked --test test_sparse_frequency
cargo +1.85.1 test --offline --locked --release --test test_sparse_frequency
```
