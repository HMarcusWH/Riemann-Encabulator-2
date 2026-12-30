use riemann_encabulator_validated_real::{
    replay_euler_maclaurin, EulerMaclaurinError as Error, Rational128 as Q, EULER_MACLAURIN_PREFIX,
};

fn q(n: i128, d: i128) -> Q {
    Q::new(n, d).unwrap()
}

fn record(exponent: u8, x: Q, sum: Q) -> Vec<u8> {
    let mut result = EULER_MACLAURIN_PREFIX.to_vec();
    result.push(exponent);
    for v in [
        x.numerator(),
        x.denominator(),
        sum.numerator(),
        sum.denominator(),
    ] {
        result.extend_from_slice(&v.to_be_bytes());
    }
    result
}

#[test]
fn right_integer_endpoint_keeps_its_atom_and_bernoulli_convention() {
    let x = q(4, 1);
    let pin = record(2, x, q(205, 144));
    let data = pin.clone();
    let result = replay_euler_maclaurin(2, x, &pin, &data).unwrap();
    assert_eq!(result.partial_sum, q(205, 144));
    assert_eq!(result.bernoulli, [q(-1, 2), q(1, 6), Q::ZERO]);
    assert_eq!(result.remainder.endpoints(), (q(-1, 2048), q(1, 2048)));
    let (lo, hi) = result.zeta.endpoints();
    let independent = q(1644934066848, 1000000000000);
    assert!(lo < independent && independent < hi);
    assert_eq!(hi.checked_sub(lo).unwrap(), q(1, 1024));

    let below = q(15, 4);
    let pin = record(2, below, q(49, 36));
    let result = replay_euler_maclaurin(2, below, &pin, &pin).unwrap();
    assert_eq!(result.bernoulli[0], q(1, 4));
    assert_eq!(result.bernoulli[2], q(-3, 64));
    let (lo, hi) = result.zeta.endpoints();
    assert!(lo < independent && independent < hi);
}

#[test]
fn cubic_bernoulli_endpoint_and_integral_tail_have_separate_roles() {
    let x = q(5, 4);
    let pin = record(3, x, Q::ONE);
    let result = replay_euler_maclaurin(3, x, &pin, &pin).unwrap();
    assert_eq!(result.bernoulli, [q(-1, 4), q(-1, 48), q(3, 64)]);
    let (lo, hi) = result.remainder.endpoints();
    let midpoint = lo.checked_add(hi).unwrap().checked_div(q(2, 1)).unwrap();
    assert_eq!(midpoint, q(-96, 3125));
    let (lo, hi) = result.zeta.endpoints();
    let independent = q(1202056903159, 1000000000000);
    assert!(lo < independent && independent < hi);
}

#[test]
fn target_pin_sum_and_budget_mismatches_fail() {
    let pin = record(2, q(4, 1), q(205, 144));
    let incomplete = record(2, q(4, 1), q(49, 36));
    let verify =
        |s, x, trusted: &[u8], data: &[u8]| replay_euler_maclaurin(s, x, trusted, data).map(|_| ());
    assert_eq!(
        verify(2, q(4, 1), &pin, &incomplete),
        Err(Error::PinMismatch)
    );
    assert_eq!(
        verify(2, q(4, 1), &incomplete, &incomplete),
        Err(Error::InvalidEvidence)
    );
    assert_eq!(verify(2, q(15, 4), &pin, &pin), Err(Error::InvalidEvidence));
    assert_eq!(verify(1, q(4, 1), &pin, &pin), Err(Error::InvalidDomain));
    assert_eq!(verify(2, q(1, 2), &pin, &pin), Err(Error::InvalidDomain));
    assert_eq!(verify(7, q(4, 1), &pin, &pin), Err(Error::ResourceLimit));
    assert_eq!(verify(2, q(17, 1), &pin, &pin), Err(Error::ResourceLimit));
}

#[test]
fn cancel_before_cross_products_and_classify_unrepresentable_endpoints() {
    let x = q(2835, 256);
    let sum = q(92311616995117182948130877, 90738031080962661580800000);
    let pin = record(6, x, sum);
    let answer = replay_euler_maclaurin(6, x, &pin, &pin).unwrap();
    assert_eq!(answer.partial_sum, sum);
    assert_eq!(
        answer.bernoulli,
        [q(-109, 256), q(19259, 196608), q(490827, 16777216)]
    );
    assert_eq!(
        answer.remainder.endpoints(),
        (
            q(-2845513002940104704, 596110080229535817446484375),
            q(10092417231355904, 3406343315597347528265625)
        )
    );
    assert_eq!(
        answer.zeta.endpoints(),
        (
            q(
                56327427915307839186789057650200854371,
                55367191486346910881090702192640000000
            ),
            q(
                40233877388317861408036766231807447513,
                39547993918819222057921930137600000000
            )
        )
    );

    let x = q(1793, 256);
    let outside = record(6, x, q(5584183099672241, 5489031744000000));
    assert_eq!(
        replay_euler_maclaurin(6, x, &outside, &outside),
        Err(Error::EndpointOutOfRange)
    );
    let wrong = record(6, x, Q::ZERO);
    assert_eq!(
        replay_euler_maclaurin(6, x, &wrong, &wrong),
        Err(Error::InvalidEvidence)
    );
}
