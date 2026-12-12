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
fn sparse_row_merge_replays_ordered_insertion_at_live_and_work_boundaries() {
    let mut random = 7u32;
    for _ in 0..24 {
        let mut sample = || {
            (0..48)
                .filter_map(|index| {
                    random = random.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                    let coefficient = i128::from((random >> 24) % 7) - 3;
                    (coefficient != 0).then(|| term([index / 8, index % 8], coefficient))
                })
                .collect::<Vec<_>>()
        };
        let left = sample();
        let right = sample();
        let limits = Limits {
            degree: 24,
            terms: 192,
            work: 1_000_000,
        };
        let a = Polynomial::new(&left, limits).unwrap();
        let b = Polynomial::new(&right, limits).unwrap();
        for terms in [left.len().max(right.len()), 80, 192] {
            for work in [90, 2_500, limits.work] {
                let limits = Limits {
                    terms,
                    work,
                    ..limits
                };
                let mut expected = [Term::ZERO; 192];
                let expected_len = sparse::multiply_into(a, b, &mut expected, limits);
                for scratch_len in [0, 3, 48, 192] {
                    let mut out = [Term::ZERO; 192];
                    let mut scratch = [Term::ZERO; 192];
                    let len = sparse::multiply_with_scratch_into(
                        a,
                        b,
                        &mut out,
                        &mut scratch[..scratch_len],
                        limits,
                    );
                    assert_eq!(len, expected_len);
                    if let Ok(len) = len {
                        assert_eq!(&out[..len], &expected[..len]);
                    }
                }
            }
        }
    }
}

#[test]
fn sparse_merge_preserves_intermediate_cancellation_and_arithmetic_refusals() {
    let a = [term([0, 0], 1), term([1, 0], 1)];
    let b = core::iter::once(term([0, 0], 1))
        .chain((2..68).map(|key| term([key, 0], if key % 2 == 0 { 1 } else { -1 })))
        .collect::<Vec<_>>();
    let limits = Limits {
        degree: 512,
        terms: 128,
        work: 100_000,
    };
    let a = Polynomial::new(&a, limits).unwrap();
    let b = Polynomial::new(&b, limits).unwrap();
    let mut out = [Term::ZERO; 128];
    let mut scratch = [Term::ZERO; 128];
    assert_eq!(
        sparse::multiply_with_scratch_into(a, b, &mut out, &mut scratch, limits),
        Ok(4)
    );
    assert_ne!(scratch[0], Term::ZERO);
    // The row first inserts x before its x^3 through x^67 contributions cancel.
    assert_eq!(
        sparse::multiply_with_scratch_into(
            a,
            b,
            &mut out,
            &mut scratch,
            Limits {
                terms: 67,
                ..limits
            }
        ),
        Err(PolynomialError::Capacity)
    );
    assert_eq!(
        sparse::multiply_with_scratch_into(a, b, &mut out[..67], &mut scratch, limits),
        Err(PolynomialError::Capacity)
    );

    let a = [term([0, 0], i128::MAX), term([2, 0], 1), term([3, 0], -1)];
    let b = [term([0, 0], 1), term([1, 0], 1), term([3, 0], 1)]
        .into_iter()
        .chain((10..50).map(|key| term([key * 10, 0], 1)))
        .collect::<Vec<_>>();
    // The three contributions to x^3 would sum to MAX. The second overflows.
    let a = Polynomial::new(&a, limits).unwrap();
    let b = Polynomial::new(&b, limits).unwrap();
    scratch.fill(Term::ZERO);
    assert_eq!(
        sparse::multiply_with_scratch_into(a, b, &mut out, &mut scratch, limits),
        Err(PolynomialError::Arithmetic)
    );
    assert_ne!(scratch[0], Term::ZERO);

    let a = [term([u32::MAX - 2, 0], 2), term([u32::MAX - 1, 0], 3)];
    let b = [term([0, 0], 5), term([1, 0], 7)];
    let limits = Limits {
        degree: u32::MAX,
        ..LIMITS
    };
    let a = Polynomial::new(&a, limits).unwrap();
    let b = Polynomial::new(&b, limits).unwrap();
    assert_eq!(
        sparse::multiply_with_scratch_into(a, b, &mut out, &mut scratch, limits),
        Ok(3)
    );
    assert_eq!(
        &out[..3],
        &[
            term([u32::MAX - 2, 0], 10),
            term([u32::MAX - 1, 0], 29),
            term([u32::MAX, 0], 21)
        ]
    );
    let overflow = [term([2, 0], 1)];
    assert_eq!(
        sparse::multiply_with_scratch_into(
            a,
            Polynomial::new(&overflow, limits).unwrap(),
            &mut out,
            &mut scratch,
            limits
        ),
        Err(PolynomialError::Capacity)
    );
}

#[test]
fn overlapping_substitution_streams_match_an_independent_quadratic_expansion() {
    let mut x = [0; 12];
    x[0] = 2;
    let mut y = [0; 12];
    y[1] = 2;
    let terms = [
        Term {
            exponents: y,
            coefficient: q(-2),
        },
        Term {
            exponents: x,
            coefficient: q(1),
        },
    ];
    let polynomial = Polynomial::new(&terms, LIMITS).unwrap();
    let weights = [1, -2, 3, -1, 2, -3, 4, -4, 2, 3, -1, 2];
    let other = [2, 1, 1, -2, 3, 1, -2, 2, 2, -1, 4, 0];
    let mut matrix = [[Q::ZERO; 12]; 12];
    matrix[0] = weights.map(q);
    matrix[1] = other.map(q);
    let mut expected = Vec::new();
    for i in 0..12 {
        for j in i..12 {
            let mut exponents = [0; 12];
            exponents[i] += 1;
            exponents[j] += 1;
            let count = if i == j { 1 } else { 2 };
            let sum = count * (weights[i] * weights[j] - 2 * other[i] * other[j]);
            if sum != 0 {
                expected.push(Term {
                    exponents,
                    coefficient: q(sum),
                });
            }
        }
    }
    expected.sort_by_key(|term| term.exponents);
    let check = |out: &mut [Term<12>], first: &mut [Term<12>], second: &mut [Term<12>]| {
        sparse::linear_substitute_into(
            polynomial,
            &matrix,
            out,
            SubstitutionScratch { first, second },
            Limits {
                terms: 128,
                work: 1_000_000,
                ..LIMITS
            },
        )
    };
    let mut out = [Term::ZERO; 128];
    for narrow in [false, true] {
        let mut first = [Term::ZERO; 128];
        let mut second = [Term::ZERO; 128];
        let spaces = if narrow {
            (&mut first[..78], &mut second[..12])
        } else {
            (&mut first[..], &mut second[..])
        };
        let len = check(&mut out, spaces.0, spaces.1).unwrap();
        assert_eq!(&out[..len], &expected);
    }
    let target = [0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0];
    assert_eq!(
        sparse::linear_substitution_coefficient(
            polynomial,
            &matrix,
            target,
            &mut [Term::ZERO; 3],
            SubstitutionScratch {
                first: &mut [Term::ZERO; 3],
                second: &mut [Term::ZERO; 3]
            },
            LIMITS,
        ),
        Ok(q(12))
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
fn pairing_keeps_only_reachable_terms_and_checks_both_orientations() {
    // The full image has 455 terms, but each requested pure power has a
    // single live term at every depth. Unequal entries expose a wrong transpose.
    let mut matrix = [[Q::ONE; 4]; 4];
    matrix[0][1] = q(-2);
    matrix[1][0] = q(3);
    let alpha = [0, 12, 0, 0];
    let beta = [12, 0, 0, 0];
    let pair = |alpha, beta, matrix: &[[Q; 4]; 4], limits| {
        sparse::verify_normalized_transpose_pairing(
            alpha,
            beta,
            matrix,
            &mut [Term::ZERO],
            SubstitutionScratch {
                first: &mut [Term::ZERO],
                second: &mut [Term::ZERO],
            },
            limits,
        )
    };
    let one = Limits { terms: 1, ..LIMITS };
    assert_eq!(pair(alpha, beta, &matrix, one), Ok(true));
    assert_eq!(pair(beta, alpha, &matrix, one), Ok(true));
    assert_eq!(
        pair([6, 6, 0, 0], beta, &matrix, one),
        Err(PolynomialError::Capacity)
    );
    assert_eq!(
        pair(alpha, beta, &matrix, Limits { work: 8, ..one }),
        Err(PolynomialError::Capacity)
    );
    matrix[0][1] = q(i128::MAX);
    assert_eq!(
        pair(alpha, beta, &matrix, one),
        Err(PolynomialError::Arithmetic)
    );
    // The overflowing entry is unreachable with the opposite orientation.
    assert_eq!(pair(beta, alpha, &matrix, one), Ok(true));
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
fn residue_rows_use_canonical_inputs_and_charge_the_full_convolution() {
    for modulus in [2, 17, u64::MAX] {
        let left = [modulus - 1, 0, 0, modulus - 1, 0];
        let right = [1, modulus - 1];
        let mut out = [42; 5];
        let budget = left.len() + right.len() + 4 * 2 + out.len();
        assert_eq!(
            residue::multiply_into(&left, &right, modulus, &mut out, 4, budget - 1),
            Err(PolynomialError::Capacity)
        );
        assert_eq!(
            residue::multiply_into(&left, &right, modulus, &mut out[..4], 4, budget),
            Err(PolynomialError::Capacity)
        );
        assert_eq!(
            residue::multiply_into(&[0], &[modulus], modulus, &mut out, 4, budget),
            Err(PolynomialError::InvalidDomain)
        );
        assert_eq!(out, [42; 5]);
        assert_eq!(
            residue::multiply_into(&left, &right, modulus, &mut out, 4, budget),
            Ok(5)
        );
        assert_eq!(out, [modulus - 1, 1, 0, modulus - 1, 1]);
        residue::add_into(&left, &[modulus - 1, 1], modulus, &mut out, 4, budget).unwrap();
        assert_eq!(out[..4], [modulus - 2, 1, 0, modulus - 1]);
    }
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
