use num_bigint::BigInt;
use riemann_encabulator_arbitrary_precision::{
    ratio::discover_ratio, Arithmetic, ArithmeticError, MeteredArithmeticError,
};

#[test]
fn exact_fraction_sign_and_zero_tail() {
    let mut m = Arithmetic::new(256).unwrap().with_work_limit(10_000);
    let halves = [8, -4, 2, -1].map(BigInt::from);
    let law = discover_ratio(&halves, &mut m).unwrap().unwrap();
    assert_eq!(law.numerator()[0].to_string(), "-1/2");
    assert_eq!(law.denominator()[0].to_string(), "1");
    assert_eq!(law.next(3, &halves[3], &mut m).unwrap().to_string(), "1/2");

    let tail = [1, 2, 2, 0, 0, 0].map(BigInt::from);
    let law = discover_ratio(&tail, &mut m).unwrap().unwrap();
    assert_eq!(law.numerator().len(), 2);
    assert_eq!(law.next(8, &0.into(), &mut m).unwrap().to_string(), "0");
    for invalid in [
        &[][..],
        &[1],
        &[0, 0],
        &[0, 1],
        &[1, 0, 1],
        &[1, 2, 2, 0, 1],
    ] {
        let terms: Vec<_> = invalid.iter().copied().map(BigInt::from).collect();
        assert_eq!(discover_ratio(&terms, &mut m), Ok(None));
    }
}

#[test]
fn rejects_poles_and_mismatches_after_interpolation() {
    let mut m = Arithmetic::new(4096).unwrap().with_work_limit(100_000);
    // 1/(4-n) fits every observed transition but has a pole at 4.
    let pole = [24, 6, 2, 1, 1].map(BigInt::from);
    assert_eq!(discover_ratio(&pole, &mut m), Ok(None));
    let mut terms = vec![BigInt::from(1)];
    for n in 1..=64 {
        terms.push(terms.last().unwrap() * n);
    }
    assert!(terms[64].bits() > 128);
    let law = discover_ratio(&terms, &mut m).unwrap().unwrap();
    assert_eq!(
        law.next(64, &terms[64], &mut m).unwrap().to_integer(),
        &terms[64] * 65
    );
    terms[64] += 1;
    assert_eq!(discover_ratio(&terms, &mut m), Ok(None));
}

#[test]
fn both_limits_fail_closed_during_fit_and_forecast() {
    use MeteredArithmeticError::{Arithmetic as Rejected, WorkLimitExceeded};
    let small = Arithmetic::new(8).unwrap();
    let mut m = small.with_work_limit(100);
    let too_large = [256, 256].map(BigInt::from);
    assert_eq!(
        discover_ratio(&too_large, &mut m),
        Err(Rejected(ArithmeticError::Capacity))
    );
    let x = [1, 2, 4].map(BigInt::from);
    let law = discover_ratio(&x, &mut m).unwrap().unwrap();
    assert_eq!(
        law.next(1, &128.into(), &mut m),
        Err(Rejected(ArithmeticError::Capacity))
    );
    let mut empty = small.with_work_limit(0);
    assert_eq!(discover_ratio(&x, &mut empty), Err(WorkLimitExceeded));
    assert_eq!(law.next(1, &x[1], &mut empty), Err(WorkLimitExceeded));
}
