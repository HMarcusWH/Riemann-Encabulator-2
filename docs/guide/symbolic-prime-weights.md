# Finite Dirichlet inversion and symbolic prime weights

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 12](12-finite-arithmetic.md)

### Compute the finite inverse and materialize an exact prime-log form

Supply one exact rational coefficient per positive index. The all-ones
function on the first four indices inverts to the first four Möbius values.
Separately, `symbolic_log` factors a positive integer and writes the
prime exponents as coefficients on formal prime logarithms. A verified
prime table also supports the uncentered ramp at a rational point.

<!-- recipe: symbolic-prime-weights -->
```rust
use riemann_encabulator::{
    dirichlet::{dirichlet_inverse, verify_inverse},
    prime_log::{
        prime_table_into, symbolic_log, symbolic_ramp, PrimeLogError as Error,
        PrimeLogLimits, PrimeLogTerm,
    },
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let f = [Q::ONE; 4];
    let mut inverse = [Q::ZERO; 4];
    dirichlet_inverse(&f, &mut inverse)?;
    assert!(verify_inverse(&f, &inverse)?);
    println!("inverse = {} {} {} {}", inverse[0], inverse[1], inverse[2], inverse[3]);

    let limits = PrimeLogLimits { max_index: 12, max_terms: 5, max_steps: 128 };
    let mut terms = [PrimeLogTerm::EMPTY_SLOT; 5];
    let logarithm = symbolic_log(12, limits, &mut terms)?;
    assert_eq!(logarithm.terms().len(), 2);
    let [two, three] = logarithm.terms() else { unreachable!() };
    println!("log(12) = {} L_{} + {} L_{}", two.coefficient, two.prime, three.coefficient, three.prime);

    let mut marks = [false; 12];
    let mut keys = [0; 5];
    let primes = prime_table_into(&mut marks, &mut keys, limits)?;
    let ramp = symbolic_ramp(Q::from_i128(4), primes, limits, &mut terms)?;
    let [two, three] = ramp.terms() else { unreachable!() };
    assert_eq!(three.coefficient, Q::new(1, 3)?);
    println!("ramp(4) = {} L_{} + {} L_{}", two.coefficient, two.prime, three.coefficient, three.prime);
    Ok(())
}
```

Expected output:

```text
inverse = 1 -1 -1 0
log(12) = 2 L_2 + 1 L_3
ramp(4) = 1 L_2 + 1/3 L_3
```

### Verify the inverse and the canonical linear forms

For a nonempty finite rational function, require `f(1) ≠ 0`. At index
`n` each earlier inverse value has already propagated its contribution
to the supported multiples. Dividing the remaining coefficient of the
Dirichlet identity by `f(1)` gives the unique next value. The independent
checker enumerates all divisor pairs at each index, and commutativity
gives both multiplication orders. The empty case uses an empty horizon.
The constructor uses O(N log(N + 1)) checked operations and the caller's
output only. The checker uses O(N sqrt(N)) divisibility tests and
O(N log(N + 1)) exact scalar operations with constant extra space.
[Classical Dirichlet inversion](https://dlmf.nist.gov/27.5)

A `PrimeLog` form contains only nonzero rational coefficients with
increasing verified prime keys. Exact equality follows by clearing
rational denominators, exponentiating a difference of logarithms, and
using unique prime factorization. The operations on these forms are
exact addition, rational scaling, and equality. `symbolic_mangoldt`
returns one unit of the base prime for each positive prime power.
Summing this along divisors counts each prime exponent of the index.

### Stream the ramp and check the symbolic half-history

At a rational point `x` the uncentered ramp contributes
`x/p^k - 1` for prime powers `p^k <= x`. The inclusive event contributes
zero at equality. For nondecreasing queries, `PrimeRampStream` keeps
each prime's sum of reciprocal powers and its event count, then evaluates
that prime's coefficient as `x*A - B`. Pass caller state and one staging
slot per verified prime. A failed query preserves the last accepted
state. The output cap counts actual nonzero terms at each query. The
prime table build, event scans, and fill of the requested linear form
each have explicit resource limits.

The weighted half-history uses the caller's rational weights on
`1..=M`. For each prime, every multiple of every prime power contributes
once in the inner logarithmic sum. Thus each prime valuation is counted
with complete support. Since one has symbolic logarithm zero, the outer
support is `floor(M/2)`. The short and triple forms use the Möbius
hyperbola identity on that support, and the implementation checks
both its reconstruction and the direct prime-power form. Provide a
Möbius table workspace and integer triple-coefficient workspace of
that outer length, plus separate output buffers for the three forms.
[Pinned weighted half-history identity](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/MobiusHyperbola.lean)

The twist helper evaluates an eligible finite prime power using the
supplied character value. A supplied ramified character value of zero
contributes the logarithm even at even powers. The eligible unramified
even powers contribute zero. Unknown eligibility returns an explicit
unknown result. The progression, ramification, and any source-specific
centering must come from the matching external normalization.
[Paper XXXIV, Lemma 2.1](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-29/Paper_XXXIV_Fixed_Twist_Positive_Energy_Zero_Confinement_v1_0_1_PROOFREAD.pdf)

```sh
python3 -B verification/s04_reference.py
python3 -B -O verification/s04_reference.py
cargo +1.100.1 test --offline --locked --test s04_arithmetic
```
