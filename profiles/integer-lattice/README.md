# Integer lattice companion

This bounded S11 preview checks submitted Smith normal form certificates over the integers. `verify_smith` checks the diagonal sign and divisibility order, integer right inverses for both square transformations, and every entry of `U A V = D` against the original rectangular matrix. An integer right inverse proves unimodularity because the product of the two integer determinants is one. The verifier uses caller-owned storage for `U A` and checked `i128` products and sums.

```bash
cargo +1.85.1 test --manifest-path profiles/integer-lattice/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/integer-lattice/Cargo.toml --offline --locked --release
```

A checked certificate supports integral right-hand-side compatibility, integer image index and kernel cardinality over `Z/m`, including composite moduli. For the latter, each free coordinate has `m` choices and each constrained diagonal coordinate has `gcd(m, d_i)` choices. Counts that exceed `u128` return a capacity error. `is_residue_unit` supplies the exact unit predicate used by later residue-ring consumers. A false certificate is a rejection of the certificate.

This package covers the submitted-transformation checker and derived queries from build specification v1.8 §13.6. Smith construction, HNF, transform logs, solution and full kernel witnesses, modular normal forms, and S12 polynomial operations remain open. No heap, floating-point arithmetic, or external dependencies are required.
