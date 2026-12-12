use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{symmetric_congruence_into, CongruenceOutput, Inertia, PivotBlock},
};
use riemann_encabulator_exact_complex::{
    matrix::ComplexMatrix, GaussianRational as G, HermitianMatrix, Rational128 as Q,
    Rational128Matrix, WideError,
};

fn q(n: i128, d: i128) -> Q {
    Q::new(n, d).unwrap()
}

fn z(real: i128, imaginary: i128) -> G {
    G::new(Q::from_i128(real), Q::from_i128(imaginary))
}

#[test]
fn exact_products_and_quotients_match_independent_integer_formulas() {
    for a in -3..=3 {
        for b in -3..=3 {
            let lhs = G::new(q(a, 2), q(b, 2));
            for c in -3..=3 {
                for d in -3..=3 {
                    let rhs = G::new(q(c, 3), q(d, 3));
                    assert_eq!(
                        lhs.checked_add(rhs),
                        Ok(G::new(q(3 * a + 2 * c, 6), q(3 * b + 2 * d, 6)))
                    );
                    assert_eq!(
                        lhs.checked_sub(rhs),
                        Ok(G::new(q(3 * a - 2 * c, 6), q(3 * b - 2 * d, 6)))
                    );
                    assert_eq!(
                        lhs.checked_mul(rhs),
                        Ok(G::new(q(a * c - b * d, 6), q(a * d + b * c, 6)))
                    );
                    let denominator = 2 * (c * c + d * d);
                    if denominator == 0 {
                        assert_eq!(lhs.checked_div(rhs), Err(WideError::DivisionByZero));
                    } else {
                        assert_eq!(
                            lhs.checked_div(rhs),
                            Ok(G::new(
                                q(3 * (a * c + b * d), denominator),
                                q(3 * (b * c - a * d), denominator),
                            )),
                        );
                    }
                }
            }
            assert_eq!(lhs.checked_norm_squared(), Ok(q(a * a + b * b, 4)));
            assert_eq!(lhs.checked_conj(), Ok(G::new(q(a, 2), q(-b, 2))));
            assert_eq!(lhs.checked_neg(), Ok(G::new(q(-a, 2), q(-b, 2))));
        }
    }
    assert_eq!(G::I.checked_mul(G::I), Ok(z(-1, 0)));
    assert_eq!(z(3, 4).checked_recip(), Ok(G::new(q(3, 25), q(-4, 25))));
}

#[test]
fn every_operator_coordinate_matches_the_cartesian_product_rule() {
    const N: usize = 32;
    for mode in 0..3 {
        let entries: Vec<_> = (0..N * N)
            .map(|k| {
                if mode == 0 && k % (N + 1) != 0 {
                    return G::ZERO;
                }
                let imag = if mode == 2 {
                    q((k % 9) as i128 - 4, 7)
                } else {
                    Q::ZERO
                };
                G::new(q((k % 7) as i128 - 3, 3), imag)
            })
            .collect();
        let vector: Vec<_> = (0..N)
            .map(|k| match k % 5 {
                0 => G::ZERO,
                1 => z(-2, 0),
                _ => G::new(q(k as i128, 3), q(-1, 5)),
            })
            .collect();
        let matrix = ComplexMatrix::new(N, N, &entries).unwrap();
        let mut output = [G::I; N];
        matrix.apply_into(&vector, &mut output).unwrap();
        for (row, &actual) in entries.chunks_exact(N).zip(&output) {
            let mut expected = G::ZERO;
            for (&w, &v) in row.iter().zip(&vector) {
                let ac = w.real().checked_mul(v.real()).unwrap();
                let bd = w.imaginary().checked_mul(v.imaginary()).unwrap();
                let ad = w.real().checked_mul(v.imaginary()).unwrap();
                let bc = w.imaginary().checked_mul(v.real()).unwrap();
                let term = G::new(ac.checked_sub(bd).unwrap(), ad.checked_add(bc).unwrap());
                expected = expected.checked_add(term).unwrap();
            }
            assert_eq!(actual, expected);
        }
    }
    let min = z(0, i128::MIN);
    for (a, b) in [(min, z(-1, 0)), (z(-1, 0), min)] {
        assert_eq!(a.checked_mul(b), Err(WideError::Overflow));
    }
    let entries = [min, z(i128::MAX, 0), G::ONE, z(-1, 0)];
    let matrix = ComplexMatrix::new(1, 4, &entries).unwrap();
    assert_eq!(
        matrix.apply_into(&[G::ZERO, G::ONE, G::ONE, G::ONE], &mut [G::ZERO]),
        Err(WideError::Overflow)
    );
}

#[test]
fn arithmetic_capacity_and_pure_axis_divisors_have_distinct_outcomes() {
    let largest = z(i128::MAX, 0);
    assert_eq!(largest.checked_add(G::ONE), Err(WideError::Overflow));
    assert_eq!(largest.checked_norm_squared(), Err(WideError::Overflow));
    assert_eq!(
        largest.checked_recip(),
        Ok(G::new(q(1, i128::MAX), Q::ZERO))
    );
    assert_eq!(
        z(0, i128::MAX).checked_recip(),
        Ok(G::new(Q::ZERO, q(-1, i128::MAX)))
    );
    let smallest_imaginary = z(0, i128::MIN);
    assert_eq!(smallest_imaginary.checked_conj(), Err(WideError::Overflow));
    assert_eq!(
        smallest_imaginary.checked_div(smallest_imaginary),
        Ok(G::ONE)
    );
    assert_eq!(G::ZERO.checked_recip(), Err(WideError::DivisionByZero));
}

#[test]
fn complete_realification_uses_the_declared_block_orientation() {
    let input = [z(1, 0), z(2, 3), z(2, -3), z(4, 0)];
    let hermitian = HermitianMatrix::new(2, &input).unwrap();
    let expected = [1, 2, 0, -3, 2, 4, 3, 0, 0, 3, 1, 2, -3, 0, 2, 4].map(Q::from_i128);
    let mut output = [Q::ZERO; 16];
    assert_eq!(hermitian.order(), 2);
    assert_eq!(hermitian.realification_size(), Ok((4, 16)));
    let constructed = hermitian.realification_into(&mut output).unwrap();
    assert!(constructed.is_symmetric());
    assert!(hermitian.is_realification(constructed).unwrap());
    assert_eq!(output, expected);

    // Mutate every coordinate, including both copies of the real block.
    for index in 0..expected.len() {
        let mut modified = expected;
        modified[index] = modified[index].checked_add(Q::ONE).unwrap();
        assert_eq!(
            hermitian.is_realification(Rational128Matrix::new(4, 4, &modified).unwrap()),
            Ok(false)
        );
    }
    assert_eq!(
        hermitian.is_realification(Rational128Matrix::new(2, 8, &expected).unwrap()),
        Ok(false)
    );
}

#[test]
fn exact_hermitian_domain_and_output_shape_are_checked() {
    assert!(matches!(
        HermitianMatrix::new(usize::MAX, &[]),
        Err(WideError::Overflow)
    ));
    assert!(matches!(
        HermitianMatrix::new(2, &[G::ZERO; 3]),
        Err(WideError::DimensionMismatch)
    ));
    assert!(matches!(
        HermitianMatrix::new(1, &[G::I]),
        Err(WideError::InvalidDomain)
    ));
    for input in [
        [G::ZERO, G::I, G::I, G::ZERO],
        [G::ZERO, z(1, 2), z(3, -2), G::ZERO],
        [G::ZERO, z(0, i128::MIN), z(0, i128::MAX), G::ZERO],
    ] {
        assert!(matches!(
            HermitianMatrix::new(2, &input),
            Err(WideError::InvalidDomain)
        ));
    }

    let source = [G::ONE];
    let matrix = HermitianMatrix::new(1, &source).unwrap();
    let sentinel = q(7, 11);
    let mut short = [sentinel; 3];
    assert!(matches!(
        matrix.realification_into(&mut short),
        Err(WideError::DimensionMismatch)
    ));
    assert_eq!(short, [sentinel; 3]);

    let empty = HermitianMatrix::new(0, &[]).unwrap();
    assert_eq!(empty.realification_size(), Ok((0, 0)));
    let real = empty.realification_into(&mut []).unwrap();
    assert!(empty.is_realification(real).unwrap());
}

#[test]
fn realification_composes_with_the_core_inertia_certificate() {
    // The complex eigenvalues are -1, 1 and 0, by the two-by-two
    // determinant lambda^2 - 1 and the untouched zero coordinate.
    let input = [
        G::ZERO,
        G::I,
        G::ZERO,
        z(0, -1),
        G::ZERO,
        G::ZERO,
        G::ZERO,
        G::ZERO,
        G::ZERO,
    ];
    let hermitian = HermitianMatrix::new(3, &input).unwrap();
    let mut values = [Q::ZERO; 36];
    let real = hermitian.realification_into(&mut values).unwrap();
    assert!(hermitian.is_realification(real).unwrap());
    let certificate = symmetric_congruence_into(
        real,
        CongruenceOutput {
            permutation: &mut [0; 6],
            lower: &mut [Q::ZERO; 36],
            pivots: &mut [PivotBlock::Zero; 6],
        },
        RankWorkspace {
            integers: &mut [0; 36],
            indices: &mut [0; 12],
            rationals: &mut [Q::ZERO; 36],
        },
    )
    .unwrap()
    .inertia();
    assert_eq!(
        certificate,
        Inertia {
            positive: 2,
            negative: 2,
            zero: 2
        }
    );
}
