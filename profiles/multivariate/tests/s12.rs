use riemann_encabulator::wide::Rational128 as Q;
use riemann_encabulator_multivariate::{residue, sparse, PolynomialError};
use sparse::{Limits, Polynomial, SubstitutionScratch, Term};

const LIMITS: Limits = Limits {
    degree: 12,
    terms: 64,
    work: 50_000,
};

fn q(value: i128) -> Q {
    Q::from_i128(value)
}

fn term(exponents: [u32; 2], value: i128) -> Term<2> {
    Term {
        exponents,
        coefficient: q(value),
    }
}

#[test]
fn s12_sparse_exact_cancellation_derivative_and_capacity() {
    // (x+y)(x-y)=x^2-y^2, so the intermediate xy term must disappear.
    let left = [term([0, 1], 1), term([1, 0], 1)];
    let right = [term([0, 1], -1), term([1, 0], 1)];
    let left = Polynomial::new(&left, LIMITS).unwrap();
    let right = Polynomial::new(&right, LIMITS).unwrap();
    let mut out = [Term::ZERO; 8];
    let len = sparse::add_into(left, right, &mut out, LIMITS).unwrap();
    assert_eq!(&out[..len], &[term([1, 0], 2)]);
    let len = sparse::multiply_into(left, right, &mut out, LIMITS).unwrap();
    assert_eq!(&out[..len], &[term([0, 2], -1), term([2, 0], 1)]);
    let product = Polynomial::new(&out[..len], LIMITS).unwrap();
    assert_eq!(product.coefficient([1, 1]), Q::ZERO);
    assert_eq!(
        sparse::evaluate_at(product, &[q(3), q(2)], LIMITS),
        Ok(q(5))
    );
    let mut derivative = [Term::ZERO; 2];
    let len = sparse::differentiate_into(product, 1, &mut derivative, LIMITS).unwrap();
    assert_eq!(&derivative[..len], &[term([0, 1], -2)]);
    assert_eq!(
        sparse::multiply_into(
            left,
            right,
            &mut out,
            Limits {
                degree: 1,
                ..LIMITS
            }
        ),
        Err(PolynomialError::Capacity),
    );
    assert_eq!(
        sparse::multiply_into(left, right, &mut out, Limits { work: 1, ..LIMITS }),
        Err(PolynomialError::Capacity),
    );
}

#[test]
fn s12_sparse_rejects_noncanonical_tables_and_accepts_constant_zero() {
    for invalid in [
        [term([0, 1], 1), term([0, 1], 2)],
        [term([1, 0], 1), term([0, 1], 2)],
        [term([0, 1], 0), term([1, 0], 2)],
    ] {
        assert!(matches!(
            Polynomial::new(&invalid, LIMITS),
            Err(PolynomialError::NonCanonicalTerms)
        ));
    }
    let empty = Polynomial::<0>::new(&[], LIMITS).unwrap();
    assert_eq!(empty.degree(), None);
    assert!(sparse::verify_linear_substitution(empty, &[], empty, LIMITS).unwrap());
    assert_eq!(sparse::evaluate_at(empty, &[], LIMITS), Ok(Q::ZERO));
}

#[test]
fn s12_substitution_orientation_and_independent_identity_check() {
    let original = [term([0, 1], -1), term([1, 1], 1), term([2, 0], 2)];
    let original = Polynomial::new(&original, LIMITS).unwrap();
    let matrix = [[q(1), q(2)], [q(3), q(4)]];
    let mut output = [Term::ZERO; 16];
    let mut first = [Term::ZERO; 16];
    let mut second = [Term::ZERO; 16];
    let len = sparse::linear_substitute_into(
        original,
        &matrix,
        &mut output,
        SubstitutionScratch {
            first: &mut first,
            second: &mut second,
        },
        LIMITS,
    )
    .unwrap();
    assert_eq!(
        &output[..len],
        &[
            term([0, 1], -4),
            term([0, 2], 16),
            term([1, 0], -3),
            term([1, 1], 18),
            term([2, 0], 5),
        ]
    );
    let image = Polynomial::new(&output[..len], LIMITS).unwrap();
    assert!(sparse::verify_linear_substitution(original, &matrix, image, LIMITS).unwrap());
    let transposed = [[q(1), q(3)], [q(2), q(4)]];
    assert!(!sparse::verify_linear_substitution(original, &transposed, image, LIMITS).unwrap());
    assert_eq!(
        sparse::verify_linear_substitution(original, &matrix, image, Limits { work: 8, ..LIMITS }),
        Err(PolynomialError::Capacity),
    );
    assert_eq!(
        sparse::normalized_monomial_weight([1, 1], LIMITS),
        Ok(Q::new(1, 2).unwrap())
    );
    assert!(sparse::verify_normalized_transpose_pairing(
        [2, 0],
        [1, 1],
        &matrix,
        &mut output,
        SubstitutionScratch {
            first: &mut first,
            second: &mut second
        },
        LIMITS,
    )
    .unwrap());
}

#[test]
fn s12_prime_power_normalization_agrees_with_stripped_integer_oracle() {
    fn factorial(n: u32) -> u128 {
        (1..=u128::from(n)).product()
    }
    let modulus = 3u128.pow(6);
    let ring = residue::PrimePower::new(3, 6, 8).unwrap();
    assert_eq!(ring.modulus(), modulus as u64);
    assert_eq!(ring.factorial_valuation(100), 48);
    for a in 0..9 {
        for b in 0..(9 - a) {
            let mut numerator = 81u128;
            let mut denominator = factorial(a + b) / (factorial(a) * factorial(b));
            while denominator % 3 == 0 {
                numerator /= 3;
                denominator /= 3;
            }
            // Independent, exhaustive modular quotient oracle.
            let expected = (0..modulus)
                .find(|x| (x * denominator) % modulus == numerator % modulus)
                .unwrap();
            assert_eq!(
                residue::normalized_monomial_weight(&[a, b], 2, ring, 1000),
                Ok(expected as u64)
            );
        }
    }
    assert_eq!(
        residue::normalized_monomial_weight(&[9, 0], 2, ring, 1000),
        Err(PolynomialError::InvalidDomain)
    );
    assert_eq!(
        residue::PrimePower::new(15, 2, 10),
        Err(PolynomialError::InvalidDomain)
    );
    assert_eq!(
        residue::PrimePower::new(17, 1, 0),
        Err(PolynomialError::Capacity)
    );
    assert_eq!(
        residue::PrimePower::new(2, 64, 10),
        Err(PolynomialError::Capacity)
    );
}

#[test]
fn s12_monic_product_degree_over_a_ring_with_zero_divisors() {
    // In Z/8, x^2 and (x-1)^2 are comaximal. A nonunit leading
    // coefficient in the quotient does not invalidate monic degree additivity.
    let polynomial = [0, 0, 2, 4, 2, 0];
    let mut scratch = [99; 8];
    let proof = residue::verify_root_multiplicities(&polynomial, &[0, 1], 2, 8, &mut scratch, 200)
        .unwrap()
        .unwrap();
    assert_eq!(proof.polynomial_degree, 4);
    assert_eq!(proof.total_multiplicity, 4);
    assert_eq!(&scratch[..proof.quotient_len], &[2]);
    assert!(
        residue::verify_root_quotient(&polynomial, &[0, 1], 2, &[2], 8, &mut scratch, 200).unwrap()
    );
    assert!(
        !residue::verify_root_quotient(&polynomial, &[0, 1], 2, &[4], 8, &mut scratch, 200)
            .unwrap()
    );
    assert_eq!(
        residue::verify_root_multiplicities(&[0, 0, 0, 0, 1], &[0, 4], 2, 8, &mut scratch, 200),
        Ok(None)
    );
    assert_eq!(
        residue::verify_root_multiplicities(&[0, 2, 1], &[0], 2, 8, &mut scratch, 200),
        Ok(None)
    );
    assert_eq!(
        residue::verify_root_multiplicities(&[0, 0], &[0], 1, 8, &mut scratch, 200),
        Err(PolynomialError::InvalidDomain)
    );
    assert_eq!(
        residue::verify_root_multiplicities(&[1, 8], &[0], 1, 8, &mut scratch, 200),
        Err(PolynomialError::InvalidDomain)
    );
    assert_eq!(
        residue::verify_root_multiplicities(&polynomial, &[0, 1], 2, 8, &mut scratch, 2),
        Err(PolynomialError::Capacity)
    );
    assert_eq!(
        residue::multiply_into(&[0, 2], &[0, 4], 8, &mut scratch, 4, 40),
        Ok(0)
    );
    assert_eq!(
        residue::add_into(&[2, 4], &[6, 4], 8, &mut scratch, 4, 40),
        Ok(0)
    );
}

#[test]
fn prepared_factorials_and_pruned_coefficients_match_complete_work() {
    for (prime, exponent) in [(2, 9), (3, 6), (5, 5)] {
        let ring = residue::PrimePower::new(prime, exponent, 100).unwrap();
        let size = ring.modulus() as usize + 1;
        let mut prefix = vec![0; size];
        assert!(matches!(
            residue::FactorialUnits::prepare(ring, &mut prefix, size - 1),
            Err(PolynomialError::Capacity)
        ));
        let prepared = residue::FactorialUnits::prepare(ring, &mut prefix, size).unwrap();
        for f in 1..=3 {
            for a in 0..15 {
                for b in 0..15 {
                    assert_eq!(
                        prepared.normalized_monomial_weight(&[a, b], f, 100_000),
                        residue::normalized_monomial_weight(&[a, b], f, ring, 100_000),
                    );
                }
            }
        }
    }

    let terms = [term([0, 0], 5), term([0, 2], -1), term([2, 0], 1)];
    let original = Polynomial::new(&terms, LIMITS).unwrap();
    let matrix = [[q(1), q(2)], [q(2), q(1)]];
    let mut full = [Term::ZERO; 16];
    let mut first = [Term::ZERO; 16];
    let mut second = [Term::ZERO; 16];
    let len = sparse::linear_substitute_into(
        original,
        &matrix,
        &mut full,
        SubstitutionScratch {
            first: &mut first,
            second: &mut second,
        },
        LIMITS,
    )
    .unwrap();
    let expanded = Polynomial::new(&full[..len], LIMITS).unwrap();
    for target in [[0, 0], [1, 1], [2, 0], [0, 2], [3, 0]] {
        assert_eq!(
            sparse::linear_substitution_coefficient(
                original,
                &matrix,
                target,
                &mut [Term::ZERO; 16],
                SubstitutionScratch {
                    first: &mut first,
                    second: &mut second
                },
                LIMITS
            ),
            Ok(expanded.coefficient(target))
        );
    }
}
