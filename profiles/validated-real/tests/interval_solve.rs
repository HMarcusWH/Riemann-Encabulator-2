use riemann_encabulator_validated_real::{
    enclose_preconditioned, Interval, Rational128, WideError,
};

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn interval(lower: Rational128, upper: Rational128) -> Interval {
    Interval::new(lower, upper).unwrap()
}

fn point(value: i128) -> Interval {
    Interval::point(rational(value, 1))
}

fn in_interval(value: Rational128, bound: Interval) -> bool {
    let (lo, hi) = bound.endpoints();
    lo <= value && value <= hi
}

#[test]
fn uncertain_square_box_encloses_independent_cramer_solutions() {
    let zero = Rational128::ZERO;
    let one = rational(1, 1);
    let matrix = [
        point(1),
        interval(rational(-1, 4), rational(1, 4)),
        interval(rational(0, 1), rational(1, 4)),
        point(1),
    ];
    let right = [
        interval(rational(3, 4), rational(5, 4)),
        interval(rational(-1, 4), rational(1, 4)),
    ];
    let identity = [one, zero, zero, one];
    let trial = [one, zero];
    let result =
        enclose_preconditioned(&matrix, &right, &identity, &trial, None, &mut [point(0); 2])
            .unwrap()
            .unwrap();
    assert_eq!(result.contraction(), rational(1, 4));
    assert_eq!(result.residual(), rational(1, 2));
    assert_eq!(result.radius(), rational(2, 3));
    let x_range = result.coordinate(0).unwrap();
    let y_range = result.coordinate(1).unwrap();
    // Enumerate the vertices and internal points. Compute the exact answers
    // by Cramer's rule with a common denominator of eight for all inputs.
    for a in -2..=2 {
        for b in 0..=2 {
            for c in 6..=10 {
                for d in -2..=2 {
                    let det = 64 - a * b;
                    assert!(in_interval(rational(8 * c - a * d, det), x_range));
                    assert!(in_interval(rational(8 * d - b * c, det), y_range));
                }
            }
        }
    }
}

#[test]
fn weighted_norm_can_certify_when_plain_norm_cannot() {
    let zero = Rational128::ZERO;
    let one = rational(1, 1);
    let matrix = [
        point(1),
        point(-2),
        Interval::point(rational(-1, 8)),
        point(1),
    ];
    let right = [point(1), point(0)];
    let identity = [one, zero, zero, one];
    let trial = [zero, zero];
    let weights = [rational(4, 1), one];
    assert!(
        enclose_preconditioned(&matrix, &right, &identity, &trial, None, &mut [point(0); 2])
            .unwrap()
            .is_none()
    );
    let result = enclose_preconditioned(
        &matrix,
        &right,
        &identity,
        &trial,
        Some(&weights),
        &mut [point(0); 2],
    )
    .unwrap()
    .unwrap();
    assert_eq!(result.contraction(), rational(1, 2));
    assert_eq!(result.radius(), rational(1, 2));
    assert_eq!(
        result.coordinate(0).unwrap(),
        interval(rational(-2, 1), rational(2, 1))
    );
    assert!(in_interval(rational(-1, 6), result.coordinate(1).unwrap()));
    assert!(matches!(
        result.coordinate(2),
        Err(WideError::InvalidDomain | WideError::DimensionMismatch)
    ));
}

#[test]
fn boundary_and_invalid_inputs_are_distinct() {
    let zero = Rational128::ZERO;
    let one = rational(1, 1);
    let matrix = [interval(zero, rational(2, 1))];
    let right = [point(1)];
    assert!(
        enclose_preconditioned(&matrix, &right, &[one], &[one], None, &mut [point(0)])
            .unwrap()
            .is_none()
    );
    assert!(matches!(
        enclose_preconditioned(
            &matrix,
            &right,
            &[one],
            &[one],
            Some(&[zero]),
            &mut [point(0)]
        ),
        Err(WideError::InvalidDomain | WideError::DimensionMismatch)
    ));
    assert!(matches!(
        enclose_preconditioned(&matrix, &right, &[one], &[one], None, &mut []),
        Err(WideError::InvalidDomain | WideError::DimensionMismatch)
    ));
    assert!(matches!(
        enclose_preconditioned(&[], &right, &[one], &[one], None, &mut [point(0)]),
        Err(WideError::InvalidDomain | WideError::DimensionMismatch)
    ));
    assert!(matches!(
        Interval::new(one, zero),
        Err(WideError::InvalidDomain | WideError::DimensionMismatch)
    ));
    let huge = rational(i128::MAX, 1);
    assert!(matches!(
        enclose_preconditioned(
            &[Interval::point(huge)],
            &right,
            &[huge],
            &[one],
            None,
            &mut [point(0)]
        ),
        Err(WideError::Overflow)
    ));
    let empty = enclose_preconditioned(&[], &[], &[], &[], None, &mut [])
        .unwrap()
        .unwrap();
    assert_eq!(empty.radius(), zero);
}
