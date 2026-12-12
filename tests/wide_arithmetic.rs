use riemann_encabulator::{
    accumulate::Rational128Accumulator,
    certificate::Verdict,
    rational::Rational,
    scaled_certificate::{verify_scaled_wide_positive_factor, verify_wide_positive_factor},
    wide::{Rational128, Rational128Matrix, WideError},
};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn ratio(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn matrix(rows: usize, cols: usize, entries: &[Rational128]) -> Rational128Matrix<'_> {
    Rational128Matrix::new(rows, cols, entries).unwrap()
}

#[test]
fn wide_rational_preserves_signed_extrema_and_legacy_conversions() {
    let minimum = integer(i128::MIN);
    assert_eq!(minimum.checked_sub(minimum), Ok(Rational128::ZERO));
    assert_eq!(minimum.checked_div(minimum), Ok(Rational128::ONE));
    assert_eq!(minimum.checked_mul(ratio(1, 2)), Ok(integer(i128::MIN / 2)));
    assert_eq!(minimum.checked_neg(), Err(WideError::Overflow));
    assert_eq!(minimum.checked_div(integer(-1)), Err(WideError::Overflow));
    assert_eq!(
        Rational128::ONE.checked_div(minimum),
        Err(WideError::Overflow)
    );
    assert_eq!(
        minimum.checked_div(Rational128::ZERO),
        Err(WideError::DivisionByZero)
    );
    assert_eq!(
        Rational128::new(1, -2),
        Err(WideError::NonPositiveDenominator)
    );
    assert_eq!(ratio(0, i128::MAX), Rational128::ZERO);

    let legacy = Rational::new(i64::MIN, 3).unwrap();
    assert_eq!(Rational128::from(legacy).try_into_rational(), Ok(legacy));
    assert_eq!(
        ratio(1, i128::MAX).try_into_rational(),
        Err(WideError::Overflow)
    );
    assert_eq!(
        integer(i128::MIN).try_into_rational(),
        Err(WideError::Overflow)
    );
}

#[test]
fn exact_zero_shortcuts_preserve_reduction_and_signed_capacity() {
    let zero = ratio(0, i128::MAX);
    for value in [
        zero,
        integer(i128::MIN),
        integer(i128::MAX),
        ratio(i128::MIN, i128::MAX),
        ratio(1, i128::MAX),
    ] {
        assert_eq!(zero.checked_add(value), Ok(value));
        assert_eq!(value.checked_add(zero), Ok(value));
        assert_eq!(value.checked_sub(zero), Ok(value));
        assert_eq!(value.checked_sub(value), Ok(zero));
        assert_eq!(zero.checked_mul(value), Ok(zero));
        assert_eq!(value.checked_mul(zero), Ok(zero));
    }
    assert_eq!(
        zero.checked_sub(integer(i128::MIN)),
        Err(WideError::Overflow)
    );
    assert_eq!(zero.checked_div(zero), Err(WideError::DivisionByZero));
    assert_eq!(
        Rational128::new(0, 0),
        Err(WideError::NonPositiveDenominator)
    );
}

#[test]
fn wide_rational_cancels_factors_and_compares_large_fractions() {
    let max = i128::MAX;
    assert_eq!(
        ratio(max - 1, max).checked_add(ratio(1, max)),
        Ok(Rational128::ONE)
    );
    assert_eq!(
        ratio(max, max - 1).checked_mul(ratio(max - 1, max)),
        Ok(Rational128::ONE)
    );
    assert_eq!(ratio(-3, 5).checked_div(ratio(-9, 10)), Ok(ratio(2, 3)));
    assert!(ratio(max - 2, max - 1) < ratio(max - 1, max));
    assert!(ratio(2 - max, max - 1) > ratio(1 - max, max));
    assert!(ratio(i128::MIN, max) < integer(-1));
    assert!(integer(max) > ratio(1, max));
    assert_eq!(
        ratio(max, 2).checked_add(ratio(max, 2)),
        Err(WideError::Overflow)
    );
}

#[test]
fn wide_common_denominator_accumulation_is_exact_and_failure_is_atomic() {
    let mut adaptive = Rational128Accumulator::new();
    adaptive.add(ratio(1, 6)).unwrap();
    adaptive.sub(ratio(1, 10)).unwrap();
    adaptive.add(ratio(1, 15)).unwrap();
    assert_eq!(adaptive.denominator(), 30);
    assert_eq!(adaptive.finish(), Ok(ratio(2, 15)));

    let mut fixed = Rational128Accumulator::with_denominator(30).unwrap();
    fixed.add(ratio(1, 6)).unwrap();
    assert_eq!(fixed.add(ratio(1, 7)), Err(WideError::InvalidScaling));
    assert_eq!(fixed.finish(), Ok(ratio(1, 6)));
    assert_eq!(
        Rational128Accumulator::with_denominator(0),
        Err(WideError::NonPositiveDenominator)
    );

    let large = 1_i128 << 90;
    let mut lcm_overflow = Rational128Accumulator::new();
    lcm_overflow.add(ratio(1, large)).unwrap();
    assert_eq!(
        lcm_overflow.add(ratio(1, large - 1)),
        Err(WideError::Overflow)
    );
    assert_eq!(lcm_overflow.finish(), Ok(ratio(1, large)));

    let mut sum_overflow = Rational128Accumulator::new();
    sum_overflow.add(integer(i128::MIN)).unwrap();
    assert_eq!(sum_overflow.sub(integer(1)), Err(WideError::Overflow));
    assert_eq!(sum_overflow.finish(), Ok(integer(i128::MIN)));
}

#[test]
fn wide_matrix_views_validate_extents_and_use_logical_coordinates() {
    let entries = [integer(1), integer(2), integer(3), integer(4)];
    let a = matrix(2, 2, &entries);
    assert_eq!(a.transpose().get(0, 1), Some(integer(3)));
    assert!(!a.is_symmetric());
    assert_eq!(a.quadratic(&[integer(1), integer(2)]), Ok(integer(27)));
    assert_eq!(
        a.quadratic(&[integer(1)]),
        Err(WideError::DimensionMismatch)
    );
    assert!(matches!(
        Rational128Matrix::new(usize::MAX, 2, &[]),
        Err(WideError::Overflow)
    ));
    assert!(matches!(
        Rational128Matrix::new(2, 3, &entries),
        Err(WideError::DimensionMismatch)
    ));
    let empty = matrix(usize::MAX, 0, &[]).transpose();
    assert_eq!(empty.get(0, 0), None);
    assert_eq!(matrix(0, 0, &[]).quadratic(&[]), Ok(Rational128::ZERO));
}

#[test]
fn scaled_wide_certificate_preserves_quadratic_scaling_and_checks_every_claim() {
    let a = [ratio(5, 4), ratio(-1, 4), ratio(-1, 4), ratio(5, 4)];
    let r = [ratio(1, 2), ratio(-1, 2)];
    let scaled_a = [integer(5), integer(-1), integer(-1), integer(5)];
    let scaled_r = [integer(1), integer(-1)];
    let a = matrix(2, 2, &a);
    let r = matrix(1, 2, &r).transpose();
    let sa = matrix(2, 2, &scaled_a);
    let sr = matrix(1, 2, &scaled_r).transpose();
    let tau = Rational128::ONE;
    assert_eq!(
        verify_wide_positive_factor(a, r, tau),
        Ok(Verdict::Certified)
    );
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 2, sa, sr, 4),
        Ok(Verdict::Certified)
    );
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 2, sa, sr, 2),
        Err(WideError::InvalidScaling)
    );
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 2, sa, r, 4),
        Err(WideError::InvalidScaling)
    );
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 2, sa, sr.transpose(), 4),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 0, sa, sr, 4),
        Err(WideError::InvalidDomain)
    );

    let input = [ratio(5, 2)];
    let factor = [integer(1)];
    let a = matrix(1, 1, &input);
    let r = matrix(1, 1, &factor);
    let tau = ratio(1, 2);
    let correct = [integer(10)];
    let uniform = [integer(5)];
    let scaled_r = [integer(2)];
    let sr = matrix(1, 1, &scaled_r);
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 2, matrix(1, 1, &correct), sr, 2),
        Ok(Verdict::Inconclusive)
    );
    assert_eq!(
        verify_scaled_wide_positive_factor(a, r, tau, 2, matrix(1, 1, &uniform), sr, 1),
        Err(WideError::InvalidScaling)
    );
}

#[test]
fn wide_certificate_keeps_strict_boundary_and_reports_late_overflow() {
    let tau = Rational128::ONE;
    let no_factor = matrix(1, 0, &[]);
    let equal = [integer(2)];
    let zero = [Rational128::ZERO];
    assert_eq!(
        verify_wide_positive_factor(matrix(1, 1, &equal), no_factor, tau),
        Ok(Verdict::Inconclusive)
    );
    assert_eq!(
        verify_wide_positive_factor(matrix(1, 1, &zero), no_factor, tau),
        Ok(Verdict::Inconclusive)
    );
    assert_eq!(
        verify_wide_positive_factor(matrix(1, 1, &equal), no_factor, integer(-1)),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        verify_wide_positive_factor(matrix(0, 0, &[]), matrix(0, 0, &[]), tau),
        Err(WideError::InvalidDomain)
    );

    let asymmetric = [integer(3), integer(1), integer(0), integer(3)];
    let late_overflow = [integer(3), integer(0), integer(0), integer(i128::MAX)];
    let r = matrix(2, 0, &[]);
    assert_eq!(
        verify_wide_positive_factor(matrix(2, 2, &asymmetric), r, tau),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        verify_wide_positive_factor(matrix(2, 2, &late_overflow), r, tau),
        Err(WideError::Overflow)
    );
}

#[test]
fn wide_certificate_verifies_scaling_without_materializing_the_scale_square() {
    let small = [ratio(1, 4)];
    let scaled = [integer(1_i128 << 126)];
    let r = matrix(1, 0, &[]);
    assert_eq!(
        verify_scaled_wide_positive_factor(
            matrix(1, 1, &small),
            r,
            small[0],
            1_i128 << 64,
            matrix(1, 1, &scaled),
            r,
            1_i128 << 126
        ),
        Ok(Verdict::Certified)
    );
}

#[test]
fn wide_certificate_replays_the_hilbert_13_capacity_fixture() {
    let mut entries = [Rational128::ZERO; 13 * 13];
    for (index, entry) in entries.iter_mut().enumerate() {
        let denominator = i128::try_from(index / 13 + index % 13 + 1).unwrap();
        *entry = ratio(1, denominator);
    }
    let a = matrix(13, 13, &entries);
    let r = matrix(13, 0, &[]);
    for shift in [integer(1), ratio(1, 2), ratio(1, 13)] {
        assert_eq!(
            verify_wide_positive_factor(a, r, shift),
            Ok(Verdict::Inconclusive)
        );
    }
}
