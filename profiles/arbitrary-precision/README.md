# Arbitrary-precision integers and rationals

[crates.io · 2.0.0-alpha.6](https://crates.io/crates/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.6) · [Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/API.md#rust-packages-and-entry-points) · [API 2.0.0-alpha.6](https://docs.rs/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.6/riemann_encabulator_arbitrary_precision/) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/PERFORMANCE.md#rust-benchmarks)

Use this profile when an exact calculation exceeds the finite core's integer range. You choose the magnitude budget. Operands and intermediate results must fit it. The library stores integers and reduced rationals on the heap using Rust's Num crates. Switching to this profile is explicit.

## Try a 129-bit integer

Add this dependency to `Cargo.toml` under `[dependencies]`. Import the library as `riemann_encabulator_arbitrary_precision`.

```toml
riemann-encabulator-2-arbitrary-precision = "=2.0.0-alpha.6"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_arbitrary_precision::{Arithmetic, ArithmeticError};

fn main() {
    let n = "340282366920938463463374607431768211456";
    let narrow = Arithmetic::new(128).unwrap();
    assert_eq!(narrow.parse_integer(n), Err(ArithmeticError::Capacity));

    let wide = Arithmetic::new(192).unwrap();
    let x = wide.parse_integer(n).unwrap();
    let next = wide.add_integer(&x, &1.into()).unwrap();
    assert_eq!(next.to_string(), "340282366920938463463374607431768211457");
}
```

The value is 2¹²⁸, the first power of two that needs 129 magnitude bits. Either sign uses the same budget.

## Choose a budget

Use `Arithmetic::new` for the bit bound. Comparison and arithmetic can return `ArithmeticError::Capacity` if a cross product or least common denominator is too wide, even when the final answer is small.

Multiplication cancels common factors before forming rational products, and addition scales through the denominator gcd. Euclidean division returns a nonnegative remainder for either nonzero divisor sign. For a bounded deployment, set an allocation limit independently of the bit budget.

Use `Arithmetic::with_work_limit` for a session that also meters operations. Every arithmetic call costs one unit and integer parsing costs the number of input bytes, with a minimum of one. A call with insufficient units returns `MeteredArithmeticError::WorkLimitExceeded` and preserves the remaining budget. A call that reaches the arithmetic consumes its charge even on arithmetic failure, which the wrapper returns as `MeteredArithmeticError::Arithmetic`. The bit budget still covers operands and required intermediates. The meter counts mathematical work. A separate timeout can bound elapsed time.

<a id="find-a-changing-ratio-in-alpha4"></a>

## Find a changing ratio in alpha.6

Pass a slice of `BigInt` observations and a mutable work meter to `ratio::discover_ratio`. For `[1, 1, 2, 6, 24, 120]` the fit gives `P(n) = n + 1` and `Q(n) = 1`. Use `law.next(5, &terms[5], &mut meter)` to obtain 720. The module’s Rustdoc example runs with `cargo test --doc`.

The search tries degrees 0 through 3 in order. Degree `d` needs at least `2d + 2` observations. A unique normalized solution must fit every transition and have nonnegative denominator coefficients with `Q(0) = 1`. Access the ascending coefficients through `numerator()` and `denominator()`. A fit applies to the supplied data. Check any claim about unseen indices separately.

`Ok(None)` covers insufficient, ambiguous or incompatible input. Work exhaustion and capacity errors propagate. The meter charges for conversions and arithmetic operations. Heap use also depends on integer size. Forecasts are exact rationals, so check integrality before conversion.

## Verify from a checkout

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cbb997244dcb46af16a4e8b8de13667f37c80113/docs/OPTIONAL_PROFILE_PACKAGES.md).

```sh
cargo +1.100.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked
cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked --release
python3 -I verification/md01_reference.py
python3 -I -O verification/md01_reference.py
```

The dependency lock pins Num BigInt, Integer, Rational and Traits and the Autocfg build dependency. See the upstream [Num project](https://github.com/rust-num) for licenses and source.
