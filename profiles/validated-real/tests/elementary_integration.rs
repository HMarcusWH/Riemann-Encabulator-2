use riemann_encabulator_validated_real::{
    bind_integral, certify_positive_definite, factorial_kernel_mass, factorial_kernel_tail,
    factorial_kernel_window, integrate_range, realify_rectangle_matrix, ComplexRectangle,
    IntegralEvidence, Interval, Rational128, SourceBinding, WideError,
};

const ZERO: Rational128 = Rational128::ZERO;
const ONE: Rational128 = Rational128::ONE;

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn interval(lower: Rational128, upper: Rational128) -> Interval {
    Interval::new(lower, upper).unwrap()
}

fn strictly_inside(result: Interval, lower: Rational128, upper: Rational128) {
    let (a, b) = result.endpoints();
    assert!(lower < a && b < upper, "got [{a}, {b}]");
}

#[test]
fn interval_arithmetic_preserves_direction_and_pole_uncertainty() {
    let both_signs = interval(rational(-2, 1), ONE);
    let negative = interval(rational(-4, 1), rational(-2, 1));
    assert_eq!(
        both_signs.checked_mul(negative).unwrap(),
        interval(rational(-4, 1), rational(8, 1))
    );
    assert_eq!(both_signs.checked_reciprocal().unwrap(), None);
    assert_eq!(
        both_signs.checked_square().unwrap(),
        interval(ZERO, rational(4, 1))
    );
    assert_eq!(
        negative.checked_reciprocal().unwrap(),
        Some(interval(rational(-1, 2), rational(-1, 4)))
    );
}

#[test]
fn complex_rectangles_use_the_same_real_enclosure_rules() {
    let zero = Interval::point(ZERO);
    let one = Interval::point(ONE);
    let minus_one = Interval::point(rational(-1, 1));
    let imaginary_unit = ComplexRectangle::new(zero, one);
    assert_eq!(
        imaginary_unit
            .checked_mul(imaginary_unit)
            .unwrap()
            .coordinates(),
        (minus_one, zero)
    );
    assert_eq!(
        imaginary_unit
            .checked_reciprocal()
            .unwrap()
            .unwrap()
            .coordinates(),
        (zero, minus_one)
    );
    let uncertain_zero = ComplexRectangle::new(interval(rational(-1, 2), ONE), zero);
    assert_eq!(uncertain_zero.checked_reciprocal().unwrap(), None);
    assert_eq!(
        ComplexRectangle::new(zero, zero)
            .exp_small_angle(0)
            .unwrap()
            .coordinates(),
        (one, zero)
    );
    let mut buffer = [zero; 4];
    realify_rectangle_matrix(1, 1, &[imaginary_unit], &mut buffer).unwrap();
    assert_eq!(buffer, [zero, minus_one, one, zero]);
}

#[test]
fn square_root_endpoint_squares_verify_the_range() {
    let two = rational(2, 1);
    let three = rational(3, 1);
    let (lower, upper) = interval(two, three).sqrt(16).unwrap().endpoints();
    assert!(lower.checked_mul(lower).unwrap() <= two);
    assert!(upper.checked_mul(upper).unwrap() >= three);
    assert!(lower > rational(7, 5) && upper < rational(7, 4));
    assert_eq!(
        Interval::point(rational(4, 9)).sqrt(0).unwrap(),
        Interval::point(rational(2, 3))
    );
    assert_eq!(
        interval(rational(-1, 10), ZERO).sqrt(8),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn analytic_functions_retain_directed_error_and_domain() {
    strictly_inside(
        Interval::point(ONE).exp(10).unwrap(),
        rational(2_718_281, 1_000_000),
        rational(2_718_282, 1_000_000),
    );
    strictly_inside(
        Interval::point(rational(-1, 1)).exp(10).unwrap(),
        rational(367_879, 1_000_000),
        rational(367_880, 1_000_000),
    );
    assert_eq!(
        Interval::point(rational(i128::MIN, 1)).exp(0).unwrap(),
        interval(ZERO, rational(1, 1_i128 << 126))
    );
    assert_eq!(
        Interval::point(rational(2, 1)).exp(0),
        Err(WideError::InvalidDomain)
    );

    let log_two = Interval::point(rational(2, 1)).ln(8).unwrap();
    strictly_inside(
        log_two,
        rational(693_147, 1_000_000),
        rational(693_148, 1_000_000),
    );
    let log_half = Interval::point(rational(1, 2)).ln(8).unwrap();
    assert_eq!(log_half, log_two.checked_scale(rational(-1, 1)).unwrap());
    assert_eq!(Interval::point(ONE).ln(0).unwrap(), Interval::point(ZERO));
    assert_eq!(interval(ZERO, ONE).ln(6), Err(WideError::InvalidDomain));
}

#[test]
fn small_angle_enclosures_use_endpoint_and_interior_extrema() {
    strictly_inside(
        Interval::point(ONE).sin_small(4).unwrap(),
        rational(841_470, 1_000_000),
        rational(841_472, 1_000_000),
    );
    let cosine = interval(rational(-1, 1), rational(1, 2))
        .cos_small(4)
        .unwrap();
    let (lower, upper) = cosine.endpoints();
    assert!(lower < rational(540_303, 1_000_000));
    assert!(lower > rational(540_301, 1_000_000));
    assert_eq!(upper, ONE);
    assert_eq!(
        Interval::point(rational(2, 1)).sin_small(4),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn factorial_kernel_checks_exact_mass_and_tail_window() {
    let two = rational(2, 1);
    let half = rational(1, 2);
    assert_eq!(factorial_kernel_mass(two, 2).unwrap(), rational(1, 8));
    assert_eq!(
        factorial_kernel_tail(two, 2, ZERO, 0).unwrap(),
        Interval::point(rational(1, 8))
    );
    // At aT=1 and degree two the exact polynomial factor is (1+1+1/2)/8.
    let tail = factorial_kernel_tail(two, 2, half, 10).unwrap();
    strictly_inside(
        tail,
        rational(114_962, 1_000_000),
        rational(114_963, 1_000_000),
    );
    let window = factorial_kernel_window(two, 2, interval(ZERO, half), 10).unwrap();
    assert_eq!(
        window,
        Interval::point(rational(1, 8)).checked_sub(tail).unwrap()
    );
    assert_eq!(
        factorial_kernel_window(two, 2, Interval::point(ONE), 1).unwrap(),
        Interval::point(ZERO)
    );
    assert_eq!(
        factorial_kernel_mass(ZERO, 0),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        factorial_kernel_tail(two, 0, rational(-1, 1), 8),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn range_quadrature_checks_complete_cells_and_exact_source_binding() {
    let half = rational(1, 2);
    let knots = [ZERO, half, ONE];
    let integral = integrate_range(&knots, |x| x.checked_mul(x)).unwrap();
    assert_eq!(integral, interval(rational(1, 8), rational(5, 8)));
    assert_eq!(
        integrate_range(&[ZERO, ONE, half], Ok),
        Err(WideError::InvalidDomain)
    );

    let binding = SourceBinding {
        source_digest: [1; 32],
        convention_digest: [2; 32],
        evidence_digest: [3; 32],
    };
    let ranges = [
        interval(ZERO, rational(1, 4)),
        interval(rational(1, 4), ONE),
    ];
    let evidence = IntegralEvidence {
        binding,
        window: interval(ZERO, ONE),
        knots: &knots,
        ranges: &ranges,
        corrections: Interval::point(rational(1, 10)),
        left_tail: interval(rational(-1, 20), ZERO),
        right_tail: interval(ZERO, rational(1, 20)),
    };
    let bound = bind_integral(binding, evidence).unwrap().unwrap();
    assert_eq!(bound.binding(), binding);
    assert_eq!(bound.window(), interval(ZERO, ONE));
    assert_eq!(bound.range(), interval(rational(7, 40), rational(31, 40)));
    assert_eq!(
        bind_integral(
            SourceBinding {
                evidence_digest: [4; 32],
                ..binding
            },
            evidence
        ),
        Ok(None)
    );
    assert_eq!(
        bind_integral(
            binding,
            IntegralEvidence {
                ranges: &ranges[..1],
                ..evidence
            }
        ),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        bind_integral(
            binding,
            IntegralEvidence {
                window: interval(half, ONE),
                ..evidence
            },
        ),
        Err(WideError::InvalidDomain)
    );
}

#[test]
fn shifted_factor_checks_all_symmetric_entries_with_strict_margin() {
    let factor = [ONE, ZERO, ZERO, ZERO];
    let family = [
        interval(rational(7, 4), rational(9, 4)),
        interval(rational(-1, 4), rational(1, 4)),
        interval(rational(3, 4), rational(5, 4)),
    ];
    assert_eq!(
        certify_positive_definite(2, &family, &factor, ONE),
        Ok(Some(rational(1, 4)))
    );
    assert_eq!(
        certify_positive_definite(1, &[Interval::point(ZERO)], &[ZERO], ONE),
        Ok(None)
    );
    assert_eq!(
        certify_positive_definite(1, &[Interval::point(rational(-1, 1))], &[ZERO], ZERO),
        Err(WideError::InvalidDomain)
    );
}
