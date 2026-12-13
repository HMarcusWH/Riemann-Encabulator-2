# Arbitrary precision

This opt-in profile provides owned signed integers and reduced rationals for operations that exceed the bounded core's exact capacities. It uses the Rust Num integer and rational representations. Callers set a maximum magnitude in bits through `Arithmetic::new`. The bound applies to operands and checked arithmetic results. Comparison and arithmetic can return a capacity error if a required cross product or least common denominator exceeds the bound. There is no implicit fallback from the core.

For the published `2.0.0-alpha.1`, add this crates.io dependency to your application's `[dependencies]` table. The Rust library name is `riemann_encabulator_arbitrary_precision`.

```toml
riemann-encabulator-2-arbitrary-precision = "=2.0.0-alpha.1"
```

The integrated `main` checkout contains the `2.0.0-alpha.2` candidate. The source-test commands below exercise the revision you have checked out.

Multiplication cancels common factors before forming rational products, and addition scales through the denominator gcd. Euclidean division returns a nonnegative remainder for either nonzero divisor sign. The allocation-backed profile is classified as heavy arithmetic.

Use `Arithmetic::with_work_limit` for a session that also meters operations. Every arithmetic call costs one unit and integer parsing costs the number of input bytes, with a minimum of one. A call with insufficient units returns `MeteredArithmeticError::WorkLimitExceeded` and preserves the remaining budget. A call that reaches the arithmetic consumes its charge even on arithmetic failure, which the wrapper returns as `MeteredArithmeticError::Arithmetic`. The bit budget still covers operands and required intermediates. Allocator enforcement and wall-clock limits are deployment concerns.

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md).

```sh
cargo +1.85.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
cargo +1.85.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked --release
python3 -I verification/md01_reference.py
python3 -I -O verification/md01_reference.py
```

The dependency lock pins Num BigInt, Integer, Rational and Traits and the Autocfg build dependency. See the upstream [Num project](https://github.com/rust-num) for licenses and source.
