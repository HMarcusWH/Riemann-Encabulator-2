# Integer lattices and linear systems

[crates.io · 2.0.0-alpha.11](https://crates.io/crates/riemann-encabulator-2-integer-lattice/2.0.0-alpha.11) · [API](https://docs.rs/riemann-encabulator-2-integer-lattice/2.0.0-alpha.11/riemann_encabulator_integer_lattice/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5257eb355431faec522a10ff2ce3fcf37c37d0d7/profiles/integer-lattice/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5257eb355431faec522a10ff2ce3fcf37c37d0d7/docs/PERFORMANCE.md#rust-benchmarks)

Solve integer or modular systems, compute kernel bases and compare row lattices. The library constructs and checks Smith and Hermite certificates using signed 128-bit arithmetic and caller-owned storage. It also works over a composite modulus whose factorization is out of reach, eliminating, extracting a generator of the unit ideal, pinning a pair to rank one and folding a geometric evaluation matrix into two scalings and a Hankel band, without computing a normal form or naming a prime. It also bounds a two-sided rank from one-sided measurements and decides which measurement is guaranteed to reach half of it, certifies that a residue has a claimed multiplicative order in every residue field of a composite modulus, reporting the divisor to split on when it does not, and shifts an exponent held as digits into a central window certified position by position, for exponents far past any machine integer.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2-integer-lattice = "=2.0.0-alpha.11"
```

## Test divisibility with a Smith certificate

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_integer_lattice::{verify_smith, IntegerMatrix, SmithCertificate};

fn main() {
    let a = IntegerMatrix::new(1, 1, &[-6]).unwrap();
    let minus = IntegerMatrix::new(1, 1, &[-1]).unwrap();
    let plus = IntegerMatrix::new(1, 1, &[1]).unwrap();
    let certificate = SmithCertificate {
        left: minus,
        left_inverse: minus,
        right: plus,
        right_inverse: plus,
        diagonal: &[6],
    };
    let smith = verify_smith(a, certificate, &mut [0]).unwrap().unwrap();
    assert_eq!(smith.integral_rhs_compatible(&[18]), Ok(true));
    assert_eq!(smith.integral_rhs_compatible(&[2]), Ok(false));
}
```

The same matrix admits an integer solution for a right-hand side of 18 and rules one out for 2.

Keep the original matrix with the certificate. Verification checks the transformations against that input.

[Factor-free modular algebra](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/README.md#factor-free-modular-algebra) · [Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.11) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5257eb355431faec522a10ff2ce3fcf37c37d0d7/docs/API.md#rust-packages-and-entry-points)
