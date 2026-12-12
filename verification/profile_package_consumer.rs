use analytic_core::{psd_budget, trace_rank, Rational};
use riemann_encabulator_arbitrary_precision::Arithmetic;
use riemann_encabulator_exact_complex::{GaussianRational, Rational128 as Q};
use riemann_encabulator_finite_combinatorics::threshold_determinant;
use riemann_encabulator_integer_lattice::{
    construct_smith_log, verify_smith, verify_smith_log, IntegerMatrix, SmithCertificate,
    TransformStep,
};
use riemann_encabulator_multivariate::sparse::{evaluate_at, Limits, Polynomial, Term};
use riemann_encabulator_validated_real::{
    replay_euler_maclaurin, replay_literal_ramp, Interval, EULER_MACLAURIN_PREFIX, LITERAL_RAMP_PREFIX,
};

fn main() {
    let arithmetic = Arithmetic::new(192).unwrap();
    let wide = arithmetic
        .parse_integer("340282366920938463463374607431768211456")
        .unwrap();
    let one = arithmetic.parse_integer("1").unwrap();
    assert_eq!(
        arithmetic.add_integer(&wide, &one).unwrap().to_string(),
        "340282366920938463463374607431768211457"
    );

    let i = GaussianRational::new(Q::ZERO, Q::ONE);
    assert_eq!(
        i.checked_mul(i).unwrap(),
        GaussianRational::new(Q::from_i128(-1), Q::ZERO)
    );

    let x = [Q::from_i128(3), Q::ONE];
    assert_eq!(threshold_determinant(&x, &[Q::ONE, Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&x, &x), Ok(0));

    let matrix = IntegerMatrix::new(1, 1, &[-6]).unwrap();
    let minus = IntegerMatrix::new(1, 1, &[-1]).unwrap();
    let plus = IntegerMatrix::new(1, 1, &[1]).unwrap();
    let cert = SmithCertificate {
        left: minus,
        left_inverse: minus,
        right: plus,
        right_inverse: plus,
        diagonal: &[6],
    };
    let smith = verify_smith(matrix, cert, &mut [0]).unwrap().unwrap();
    assert_eq!(smith.integral_rhs_compatible(&[18]), Ok(true));
    assert_eq!(smith.integral_rhs_compatible(&[2]), Ok(false));
    let extreme = IntegerMatrix::new(1, 2, &[1, i128::MIN]).unwrap();
    let mut diagonal = [0];
    let mut scratch = [0; 2];
    let mut log = [TransformStep::PADDING; 1];
    let compact = construct_smith_log(extreme, &mut diagonal, &mut scratch, &mut log, 1).unwrap();
    assert_eq!((compact.rank, compact.steps, diagonal), (1, 1, [1]));
    assert_eq!(
        verify_smith_log(extreme, &diagonal, &log[..compact.steps], &mut scratch, 1).unwrap(),
        Some(1)
    );

    let limits = Limits {
        degree: 4,
        terms: 8,
        work: 128,
    };
    let terms = [Term {
        exponents: [2, 1],
        coefficient: Q::from_i128(3),
    }];
    let polynomial = Polynomial::new(&terms, limits).unwrap();
    assert_eq!(
        evaluate_at(polynomial, &[Q::from_i128(-2), Q::from_i128(5)], limits),
        Ok(Q::from_i128(60))
    );

    let crossing = Interval::new(Q::from_i128(-2), Q::ONE).unwrap();
    let negative = Interval::new(Q::from_i128(-4), Q::from_i128(-2)).unwrap();
    assert_eq!(
        crossing.checked_mul(negative).unwrap().endpoints(),
        (Q::from_i128(-4), Q::from_i128(8))
    );
    assert_eq!(crossing.checked_reciprocal().unwrap(), None);
    let mut pin = LITERAL_RAMP_PREFIX.to_vec();
    pin.extend_from_slice(&[4, 2, 2, 3, 3, 4, 2]);
    let candidate = pin.clone();
    let ramp = replay_literal_ramp(4, Q::from_i128(4), Q::ZERO, &pin, &candidate).unwrap();
    assert_eq!(ramp.half_autocorrelation, Interval::point(Q::ZERO));
    assert_eq!(ramp.zero_frequency, Interval::point(Q::new(1, 2).unwrap()));
    assert!(ramp.prime_sum.endpoints().0 > Q::new(1, 4).unwrap());
    let mut power_sum = EULER_MACLAURIN_PREFIX.to_vec();
    power_sum.push(2);
    for value in [4i128, 1, 205, 144] {
        power_sum.extend_from_slice(&value.to_be_bytes());
    }
    let em = replay_euler_maclaurin(2, Q::from_i128(4), &power_sum, &power_sum).unwrap();
    assert_eq!(em.partial_sum, Q::new(205, 144).unwrap());
    assert_eq!(em.bernoulli[0], Q::new(-1, 2).unwrap());
    let exact = |n: &str| n.parse::<Rational>().unwrap();
    assert_eq!(
        trace_rank(exact("3"), exact("9"), exact("84"), 1, exact("9")),
        Ok(3)
    );
    assert_eq!(psd_budget(exact("5"), exact("3"), exact("2")), Ok(true));
    assert!(psd_budget(exact("5"), exact("5"), exact("2")).is_err());
    println!("staged profile and analytic consumers passed");
}
