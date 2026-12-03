use riemann_encabulator_validated_real::{
    certify_polynomial_contraction, check_polynomial_invariant, check_polynomial_trajectory,
    enclose_polynomial_map, DynamicsError, Interval, PolynomialMap, PolynomialTerm, Rational128,
    WideError,
};

const WORK: usize = 512;

fn q(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn interval(lower: Rational128, upper: Rational128) -> Interval {
    Interval::new(lower, upper).unwrap()
}

fn integer_interval(lower: i128, upper: i128) -> Interval {
    interval(q(lower, 1), q(upper, 1))
}

fn term(coefficient: Rational128, exponents: &[u32]) -> PolynomialTerm<'_> {
    PolynomialTerm {
        coefficient,
        exponents,
    }
}

#[test]
fn interval_power_enclosures_respect_parity_and_interior_zero() {
    for (power, (left, right), (expected_left, expected_right)) in [
        (10, (-2, 1), (0, 1024)),
        (11, (-2, 1), (-2048, 1)),
        (10, (-2, -1), (1, 1024)),
        (0, (-2, 1), (1, 1)),
    ] {
        let exponent = [power];
        let terms = [term(Rational128::ONE, &exponent)];
        let components = [terms.as_slice()];
        let map = PolynomialMap::new(1, &components).unwrap();

        let mut output = [Interval::point(Rational128::ZERO)];
        enclose_polynomial_map(map, &[integer_interval(left, right)], &mut output, WORK)
            .unwrap();
        assert_eq!(
            output,
            [integer_interval(expected_left, expected_right)],
            "power {power} on [{left}, {right}]"
        );
    }
}

#[test]
fn trajectory_checks_every_transition_and_accepts_equal_endpoints() {
    let terms = [term(q(-1, 2), &[1])];
    let components = [terms.as_slice()];
    let map = PolynomialMap::new(1, &components).unwrap();

    let start = [integer_interval(-2, 4)];
    let exact_next = [integer_interval(-2, 1)];
    let exact_last = [interval(q(-1, 2), Rational128::ONE)];
    let excludes_upper_endpoint = [interval(q(-1, 2), q(3, 4))];
    assert!(check_polynomial_trajectory(map, &[&start, &exact_next, &exact_last], WORK).unwrap());
    assert!(!check_polynomial_trajectory(
        map,
        &[&start, &exact_next, &excludes_upper_endpoint],
        WORK,
    )
    .unwrap());
}

#[test]
fn later_trajectory_box_must_have_the_declared_width() {
    let terms = [term(q(1, 2), &[1])];
    let components = [terms.as_slice()];
    let map = PolynomialMap::new(1, &components).unwrap();
    let domain = [integer_interval(-1, 1)];
    let earlier_inclusion_fails = [Interval::point(q(2, 1))];
    let extra_coordinate = [domain[0], domain[0]];

    for next in [&domain, &earlier_inclusion_fails] {
        let boxes: [&[Interval]; 3] = [&domain, next, &extra_coordinate];
        assert!(matches!(
            check_polynomial_trajectory(map, &boxes, WORK),
            Err(DynamicsError::Arithmetic(WideError::DimensionMismatch))
        ));
    }
}

#[test]
fn zero_budget_reports_work_limit() {
    let terms = [term(q(1, 2), &[1])];
    let components = [terms.as_slice()];
    let map = PolynomialMap::new(1, &components).unwrap();
    let domain = [integer_interval(-1, 1)];
    let mut output = [Interval::point(Rational128::ZERO)];

    assert!(matches!(
        enclose_polynomial_map(map, &domain, &mut output, 0),
        Err(DynamicsError::WorkLimit)
    ));
    assert!(matches!(
        check_polynomial_trajectory(map, &[&domain, &domain], 0),
        Err(DynamicsError::WorkLimit)
    ));
    assert!(matches!(
        check_polynomial_invariant(map, &domain, 0),
        Err(DynamicsError::WorkLimit)
    ));
    assert!(matches!(
        certify_polynomial_contraction(map, &domain, 0),
        Err(DynamicsError::WorkLimit)
    ));
}

#[test]
fn two_dimensional_contraction_uses_full_jacobian_row_sums() {
    let first = [term(q(1, 4), &[1, 0]), term(q(1, 2), &[0, 1])];
    let second = [term(q(-1, 8), &[1, 0]), term(q(1, 4), &[0, 1])];
    let components = [first.as_slice(), second.as_slice()];
    let map = PolynomialMap::new(2, &components).unwrap();
    let domain = [integer_interval(-1, 1); 2];

    let certified = certify_polynomial_contraction(map, &domain, WORK)
        .unwrap()
        .unwrap();
    assert_eq!(certified.domain(), domain.as_slice());
    assert_eq!(certified.lipschitz(), q(3, 4));
    let mut image = [Interval::point(Rational128::ZERO); 2];
    enclose_polynomial_map(certified.map(), certified.domain(), &mut image, WORK).unwrap();
    assert_eq!(
        image,
        [
            interval(q(-3, 4), q(3, 4)),
            interval(q(-3, 8), q(3, 8)),
        ]
    );
}

#[test]
fn small_individual_partials_do_not_suffice_for_a_contraction() {
    let first = [term(q(2, 5), &[2, 0]), term(q(2, 5), &[0, 2])];
    let second = [term(q(1, 4), &[0, 1])];
    let components = [first.as_slice(), second.as_slice()];
    let map = PolynomialMap::new(2, &components).unwrap();
    let domain = [integer_interval(-1, 1); 2];

    // The first component's image lies in [0, 4/5]. At (1, 1)
    // its two partial derivatives are 4/5, giving row sum 8/5.
    assert!(check_polynomial_invariant(map, &domain, WORK).unwrap());
    assert!(certify_polynomial_contraction(map, &domain, WORK)
        .unwrap()
        .is_none());
}

#[test]
fn contraction_claim_uses_the_declared_box_and_a_strict_bound() {
    let terms = [term(Rational128::ONE, &[2])];
    let components = [terms.as_slice()];
    let map = PolynomialMap::new(1, &components).unwrap();
    let wide = [integer_interval(-1, 1)];
    let small = [interval(q(-1, 4), q(1, 4))];

    assert!(check_polynomial_invariant(map, &wide, WORK).unwrap());
    assert!(certify_polynomial_contraction(map, &wide, WORK)
        .unwrap()
        .is_none());
    let local = certify_polynomial_contraction(map, &small, WORK)
        .unwrap()
        .unwrap();
    assert_eq!(local.lipschitz(), q(1, 2));

    let linear = [term(Rational128::ONE, &[1])];
    let identity_components = [linear.as_slice()];
    let identity = PolynomialMap::new(1, &identity_components).unwrap();
    assert!(check_polynomial_invariant(identity, &wide, WORK).unwrap());
    assert!(certify_polynomial_contraction(identity, &wide, WORK)
        .unwrap()
        .is_none());
}

#[test]
fn derivative_bound_alone_does_not_certify_an_invariant_contraction() {
    let terms = [term(q(1, 2), &[1]), term(q(2, 1), &[0])];
    let components = [terms.as_slice()];
    let map = PolynomialMap::new(1, &components).unwrap();
    let domain = [integer_interval(-1, 1)];

    assert!(!check_polynomial_invariant(map, &domain, WORK).unwrap());
    assert!(certify_polynomial_contraction(map, &domain, WORK)
        .unwrap()
        .is_none());
}
