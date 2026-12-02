# Exact complex companion

This C22a preview provides bounded Gaussian rational arithmetic, an exact Hermitian matrix view, and construction and verification of its dense realification. The package uses the local finite core's `Rational128`. It requires caller-owned matrix storage and uses no heap, floating-point arithmetic, or external dependencies.

```bash
cargo +1.85.1 test --manifest-path profiles/exact-complex/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/exact-complex/Cargo.toml --offline --locked --release
```

For `H = A + iB`, Hermitian symmetry gives `A = Aᵀ` and `B = −Bᵀ`. `realification_into` builds the symmetric matrix `[[A, −B], [B, A]]` for coordinates ordered as `[Re(z), Im(z)]`. `is_realification` checks every entry of a supplied real matrix against `H`. Construction uses `4n²` caller-owned entries and constant auxiliary storage. Shape errors leave the output untouched. The empty matrix is supported.

The associated real linear map is multiplication by `H` with real and imaginary parts separated. Each complex eigenspace therefore gives a real eigenspace of twice its dimension. A consumer can check the realification, verify a congruence certificate with the finite core, then halve each even real inertia count. This uses the finite core's existing certificate and workspace contracts.

Scalar operations use the checked rational capacity, including intermediate-width limits. Overflow is distinct from division by zero. Complex values have no ordering. This package covers the C22a scalar and Hermitian-realification foundation. The selected complex consumers and production admission remain open under build specification v1.8 §13.5.4 and §14.7.
