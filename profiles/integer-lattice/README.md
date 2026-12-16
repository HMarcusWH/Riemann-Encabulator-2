# Integer lattices and exact linear systems

[crates.io · 2.0.0-alpha.5](https://crates.io/crates/riemann-encabulator-2-integer-lattice/2.0.0-alpha.5) · [Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/API.md#rust-packages-and-entry-points) · [API 2.0.0-alpha.5](https://docs.rs/riemann-encabulator-2-integer-lattice/2.0.0-alpha.5/riemann_encabulator_integer_lattice/) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/PERFORMANCE.md#rust-benchmarks)

Use Smith form to test divisibility, solve integer or modular systems and recover kernel bases. Use row Hermite form to compare row lattices. The `no_std` library constructs and checks certificates with signed 128-bit arithmetic and caller-owned storage.

## Check whether an integer solution exists

Add this dependency to `Cargo.toml` under `[dependencies]`. Import the library as `riemann_encabulator_integer_lattice`.

```toml
riemann-encabulator-2-integer-lattice = "=2.0.0-alpha.5"
```

Save this example in `src/main.rs` and run `cargo run`.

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

Multiplying the row by −1 makes the Smith diagonal positive. The verified form certifies that `−6x = 18` has an integer solution and `−6x = 2` does not. In application code, distinguish a rejected certificate (`Ok(None)`) from an error before using the verified object.

## Choose a certificate

| Operation | Exact result |
|---|---|
| `construct_smith` | Rectangular diagonal \(D\) with positive invariant factors and integer transforms \(U,V,U^{-1},V^{-1}\) satisfying \(U A V=D\) |
| `verify_smith` | A verified Smith form against the original matrix |
| `construct_hermite` | Row Hermite form \(H=UA\) with \(U,U^{-1}\) |
| `verify_hermite` | Verified rank, left equivalence, and row Hermite normalization |
| `construct_smith_log`, `verify_smith_log` | Smith factors and a replayable chronological elementary row/column log |
| `construct_hermite_log`, `verify_hermite_log` | Row Hermite form and a replayable chronological row log |
| `VerifiedSmith::solve_integral_into` | A particular integral solution or an exact divisibility or zero-row obstruction |
| `VerifiedSmith::kernel_basis_into` | A complete saturated basis of the integer kernel |
| `verify_integral_obstruction` | Independent replay of an obstruction against the original matrix and right-hand side |
| `VerifiedSmith::solve_modular_into` | All congruence solutions in verified Smith coordinates, with an explicit original-coordinate lift |
| `verify_modular_obstruction` | Independent replay of a modular obstruction against the original system |

The Smith constructor applies Euclidean row and column transformations to the active submatrix. A nonzero remainder strictly decreases the positive pivot. Once the pivot row and column are clear, an entry that fails divisibility is added into the pivot row to start another Euclidean reduction. A finalized pivot divides every entry of the remaining submatrix. Later unimodular operations preserve that divisibility, giving the positive divisibility chain.

The Hermite constructor uses row operations and handles successive pivot columns. Pivot columns strictly increase, pivots are positive, and entries above each pivot lie in the range from zero inclusive to the pivot exclusive. Zero rows follow the nonzero rows. For a column-lattice form, transpose the input, compute its row Hermite form, and transpose the resulting form and transform.

Both constructors accumulate transforms on the same axis as the operation and undo that operation on the opposite axis for the inverse. The checkers independently verify the integer inverse identities and the full products against the input. They accept a supplied certificate without running either constructor.

After Smith verification, solve \(Dy=Ub\) by exact division in the nonzero diagonal coordinates and choose zero for the free coordinates. A nonzero residual in a zero row or a failed divisibility condition gives a row of \(U\) as an obstruction. The solution is \(x=Vy\). The free columns of \(V\) give the full integral kernel because \(V\) is unimodular. A basis of the rational nullspace with denominators cleared independently can generate a proper sublattice.

The verified Smith form also supplies the image index, compatibility of right-hand sides, and exact kernel cardinality over \(\mathbb Z/m\), including composite \(m\). A free coordinate contributes \(m\) choices and a nonzero diagonal entry \(d_i\) contributes \(\gcd(m,d_i)\). Use `modular_kernel_factors_into` when the product exceeds `u128`. `is_residue_unit` tests invertibility of a scalar, including signed minimum input and composite moduli.

For a modular right-hand side, each diagonal congruence \(d_i y_i=t_i\pmod m\) is compatible when \(g_i=\gcd(d_i,m)\) divides \(t_i\). Dividing by \(g_i\) gives a unit equation modulo \(m/g_i\), whose smallest solution determines the coset within \(\mathbb Z/m\). Residue arithmetic supports the full `u128` modulus range. The checked multiplication path handles small intermediate products directly. Double-and-add computes a remainder when the unbounded product would exceed the integer width. Lifting by the verified right transform maps the complete product of cosets to the original system.

## Integral homology

For two adjacent integer boundaries `A: Z^n → Z^m` and `B: Z^p → Z^n`,
`construct_homology` checks the full composition `A B = 0`, constructs both
original-coordinate Smith forms and verifies them before returning
`ker(A)/im(B)` as a free rank and finite cyclic invariant factors. A second
caller can replay the returned `HomologyCertificate` with `verify_homology`.

If `U A V = D` and `r = rank(A)`, columns `r..n` of the unimodular
`V` are an integer basis of the saturated cycle lattice. The first `r`
rows of `V⁻¹ B` vanish by the chain identity, so its remaining rows are
the incoming boundary in cycle coordinates. Unimodular row changes and
zero-row padding preserve the positive Smith factors of that map. The
positive factors greater than one are the torsion orders and the free rank
is `n - rank(A) - rank(B)`. Use `cycle_basis_into` for the saturated basis
in the original chain coordinates.

Supply the Smith output buffers for both original shapes, one scratch
slice of at least `max(m*n, n*p)` integers, and an elementary-transform
limit per boundary. The checker recomputes the original chain composition
with bounded signed dot products. A valid mathematical complex can exceed
this profile's checked intermediate capacity. Construction checks both
output shapes and the chain before any writes.

## Resources

For \(r\) rows and \(c\) columns, the Smith constructor takes \(rc\) scratch entries, \(2r^2+2c^2\) transform entries, and \(\min(r,c)\) diagonal entries. The Hermite constructor takes \(rc\) form entries and \(2r^2\) transform entries. Each charged transformation updates the work matrix and both transform buffers. The supplied limit counts nontrivial transformations. The constructors can also scan columns, pivot rows, and remaining blocks between transformations. Growth in the transforms can exceed the growth in the invariant factors. Capacity or work limit failures carry no mathematical verdict, and callers must discard partial constructor outputs.

### Compact transformation certificates

The compact constructors use the same Euclidean reductions as the dense
constructors. Smith uses one matrix-sized work slice plus the diagonal.
Hermite uses one matrix-sized output slice. Both write one `TransformStep`
per nontrivial operation into a caller-owned buffer. Initialize it with
`TransformStep::PADDING` and submit exactly `&log[..summary.steps]`.

Independent replay copies the original matrix into matrix-sized scratch,
applies the ordered operations, compares every claimed entry and checks
normalization. A swap or sign change is self-inverse. A subtraction between
distinct lines has an integer inverse given by the opposite addition.
These identities establish the unimodularity of the entire logged change
of coordinates. Hermite replay permits row steps only. Padding, out-of-range
indices, and same-line shears are rejected even if they would leave a
particular zero matrix unchanged.

The transformation limit counts steps. A step touches at most the length
of its selected row or column. Constructor log storage is proportional
to the number of steps. A short log buffer yields
`Lattice(LatticeError::Capacity)`. Exceeding the transformation limit yields
`WorkLimit`. Arithmetic uses checked signed 128-bit products, sums and
negations. Discard partial outputs after a late failure. Successful
verification returns the rank of the claimed normal form. Consumers that
need explicit changes of basis for solving or kernel extraction can use
the dense certificate APIs.

For example, the matrix `[1, i128::MIN]` reduces to `[1, 0]` with one
logged column subtraction using coefficient `i128::MIN`. Its dense forward
transform would contain positive 2^127, outside this profile's scalar range.

The companion is heap-free and dependency-free. The modular solver uses
integer Smith reductions. An independently constructed Howell form has a
separate contract.

## Verification

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/OPTIONAL_PROFILE_PACKAGES.md).

```bash
cargo +1.85.1 test --manifest-path profiles/integer-lattice/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/integer-lattice/Cargo.toml --offline --locked --release
```

The regression suite compares Smith factors with independent determinantal minors, checks inverse transforms, and tests noncommuting right updates, saturated kernels, canonical Hermite forms, zero-dimensional inputs, and resource exhaustion. It also compares full modular solution families with brute-force enumeration, checks obstruction witnesses against the original input, and exercises full-width modular arithmetic and factored counts. The S11 profile remains subject to source review and production admission under v1.8 §13.6.
