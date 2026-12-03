# Arbitrary precision

This opt-in profile provides owned signed integers and reduced rationals for operations that exceed the bounded core's exact capacities. It uses the Rust Num integer and rational representations. Callers set a maximum magnitude in bits through `Arithmetic::new`. The bound applies to operands and checked arithmetic results. Comparison and arithmetic can return a capacity error if a required cross product or least common denominator exceeds the bound. There is no implicit fallback from the core.

Multiplication cancels common factors before forming rational products, and addition scales through the denominator gcd. Euclidean division returns a nonnegative remainder for either nonzero divisor sign. The allocation-backed profile is classified as heavy arithmetic. Its budget measures magnitude. Allocator enforcement and wall-clock limits are deployment concerns.

```sh
cargo +1.85.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
cargo +1.85.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked --release
```

The dependency lock pins Num BigInt, Integer, Rational and Traits and the Autocfg build dependency. See the upstream [Num project](https://github.com/rust-num) for licenses and source.
