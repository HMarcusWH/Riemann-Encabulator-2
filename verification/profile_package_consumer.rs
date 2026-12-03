use riemann_encabulator_arbitrary_precision::Arithmetic;
use riemann_encabulator_exact_complex::{GaussianRational, Rational128 as Q};
use riemann_encabulator_finite_combinatorics::threshold_determinant;
use riemann_encabulator_integer_lattice::{verify_smith, IntegerMatrix, SmithCertificate};
use riemann_encabulator_multivariate::sparse::{evaluate_at, Limits, Polynomial, Term};
use riemann_encabulator_validated_real::Interval;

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
    println!("six staged profile consumers passed");
}
