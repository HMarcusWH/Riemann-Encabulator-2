use core::cmp::Ordering;

use num_bigint::BigInt;
use num_rational::BigRational;
use riemann_encabulator_arbitrary_precision::{
    Arithmetic, ArithmeticError, MeteredArithmeticError,
};

fn show_error(error: ArithmeticError) -> &'static str {
    match error {
        ArithmeticError::InvalidBudget => "invalid-budget",
        ArithmeticError::Capacity => "capacity",
        ArithmeticError::InvalidInteger => "invalid-integer",
        ArithmeticError::DivisionByZero => "division-by-zero",
    }
}

fn show<T>(result: Result<T, ArithmeticError>, format: impl FnOnce(T) -> String) -> String {
    match result {
        Ok(value) => format(value),
        Err(error) => show_error(error).into(),
    }
}

fn show_integer(result: Result<BigInt, ArithmeticError>) -> String {
    show(result, |value| value.to_string())
}

fn show_rational(result: Result<BigRational, ArithmeticError>) -> String {
    show(result, |value| rational_value(&value))
}

fn rational_value(value: &BigRational) -> String {
    format!("{}/{}", value.numer(), value.denom())
}

fn show_order(result: Result<Ordering, ArithmeticError>) -> String {
    show(result, |value| match value {
        Ordering::Less => "less".into(),
        Ordering::Equal => "equal".into(),
        Ordering::Greater => "greater".into(),
    })
}

fn fraction(arithmetic: Arithmetic, text: &str) -> Result<BigRational, ArithmeticError> {
    let (numerator, denominator) = text.split_once('/').expect("fixture rational shape");
    arithmetic.rational(
        numerator.parse().expect("fixture numerator"),
        denominator.parse().expect("fixture denominator"),
    )
}

fn check_integers(arithmetic: Arithmetic, operation: &str, left: &str, right: &str) -> String {
    let left = left.parse().expect("fixture left integer");
    let right = right.parse().expect("fixture right integer");
    match operation {
        "iadd" => show_integer(arithmetic.add_integer(&left, &right)),
        "isub" => show_integer(arithmetic.subtract_integer(&left, &right)),
        "imul" => show_integer(arithmetic.multiply_integer(&left, &right)),
        "integers" => [
            show_integer(arithmetic.add_integer(&left, &right)),
            show_integer(arithmetic.subtract_integer(&left, &right)),
            show_integer(arithmetic.multiply_integer(&left, &right)),
            show(arithmetic.div_rem_integer(&left, &right), |(q, r)| {
                format!("{q},{r}")
            }),
            show_integer(arithmetic.gcd(&left, &right)),
        ]
        .join(";"),
        _ => panic!("unknown fixture integer operation: {operation}"),
    }
}

fn check_rationals(arithmetic: Arithmetic, operation: &str, left: &str, right: &str) -> String {
    let left = fraction(arithmetic, left).expect("valid fixture left rational");
    let right = fraction(arithmetic, right).expect("valid fixture right rational");
    match operation {
        "qadd" => show_rational(arithmetic.add_rational(&left, &right)),
        "qmul" => show_rational(arithmetic.multiply_rational(&left, &right)),
        "qdiv" => show_rational(arithmetic.divide_rational(&left, &right)),
        "qcmp" => show_order(arithmetic.compare_rational(&left, &right)),
        "rationals" => [
            rational_value(&left),
            rational_value(&right),
            show_rational(arithmetic.add_rational(&left, &right)),
            show_rational(arithmetic.subtract_rational(&left, &right)),
            show_rational(arithmetic.multiply_rational(&left, &right)),
            show_rational(arithmetic.divide_rational(&left, &right)),
            show_order(arithmetic.compare_rational(&left, &right)),
        ]
        .join(";"),
        _ => panic!("unknown fixture rational operation: {operation}"),
    }
}

#[test]
fn md01_independent_integer_and_fraction_cases() {
    let mut rows = include_str!("fixtures/md01.tsv").lines();
    assert_eq!(
        rows.next(),
        Some("id\toperation\tbits\tleft\tright\texpected")
    );
    let mut ids = std::collections::BTreeSet::new();
    for row in rows {
        let fields: Vec<_> = row.split('\t').collect();
        let [id, operation, bits, left, right, expected] = fields.as_slice() else {
            panic!("bad fixture row: {row}");
        };
        assert!(ids.insert(*id), "duplicate fixture ID: {id}");
        let arithmetic = Arithmetic::new(bits.parse().expect("fixture bit budget")).unwrap();
        let observed = match *operation {
            "parse" => show_integer(arithmetic.parse_integer(left)),
            "construct" => show_rational(fraction(arithmetic, left)),
            "integers" | "iadd" | "isub" | "imul" => {
                check_integers(arithmetic, operation, left, right)
            }
            "rationals" | "qadd" | "qmul" | "qdiv" | "qcmp" => {
                check_rationals(arithmetic, operation, left, right)
            }
            _ => panic!("unknown fixture operation: {operation}"),
        };
        assert_eq!(observed, *expected, "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(ids.len(), 96);
}

#[test]
fn md01_work_exhaustion_and_bit_capacity_are_independent() {
    use MeteredArithmeticError::{Arithmetic as Rejected, WorkLimitExceeded};

    assert_eq!(Arithmetic::new(0), Err(ArithmeticError::InvalidBudget));
    let arithmetic = Arithmetic::new(7).unwrap();
    let mut session = arithmetic.with_work_limit(5);
    assert_eq!(session.parse_integer("000000"), Err(WorkLimitExceeded));
    assert_eq!(session.remaining_work(), 5);
    assert_eq!(session.parse_integer("127"), Ok(127.into()));
    assert_eq!(session.remaining_work(), 2);
    assert_eq!(
        session.add_integer(&127.into(), &1.into()),
        Err(Rejected(ArithmeticError::Capacity)),
    );
    assert_eq!(session.remaining_work(), 1);
    assert_eq!(
        session.parse_integer(""),
        Err(Rejected(ArithmeticError::InvalidInteger)),
    );
    assert_eq!(session.remaining_work(), 0);
    assert_eq!(session.parse_integer("0"), Err(WorkLimitExceeded));
    assert_eq!(
        session.add_integer(&127.into(), &1.into()),
        Err(WorkLimitExceeded),
    );
    assert_eq!(session.remaining_work(), 0);
    assert_eq!(arithmetic.parse_integer("000000"), Ok(0.into()));
}

#[test]
fn md01_metered_calls_delegate_and_charge_exactly_once() {
    use MeteredArithmeticError::{Arithmetic as Rejected, WorkLimitExceeded};

    let arithmetic = Arithmetic::new(32).unwrap();
    let mut session = arithmetic.with_work_limit(12);
    let left = 9.into();
    let right = (-4).into();
    assert_eq!(session.add_integer(&left, &right), Ok(5.into()));
    assert_eq!(session.subtract_integer(&left, &right), Ok(13.into()));
    assert_eq!(session.multiply_integer(&left, &right), Ok((-36).into()));
    assert_eq!(
        session.div_rem_integer(&left, &right),
        Ok(((-2).into(), 1.into())),
    );
    assert_eq!(session.gcd(&left, &right), Ok(1.into()));

    let left = session.rational(2.into(), (-3).into()).unwrap();
    let right = session.rational(5.into(), 6.into()).unwrap();
    assert_eq!(
        session.add_rational(&left, &right),
        Ok(BigRational::new(1.into(), 6.into())),
    );
    assert_eq!(
        session.subtract_rational(&left, &right),
        Ok(BigRational::new((-3).into(), 2.into())),
    );
    assert_eq!(
        session.multiply_rational(&left, &right),
        Ok(BigRational::new((-5).into(), 9.into())),
    );
    assert_eq!(
        session.divide_rational(&left, &right),
        Ok(BigRational::new((-4).into(), 5.into())),
    );
    assert_eq!(session.compare_rational(&left, &right), Ok(Ordering::Less));
    assert_eq!(session.remaining_work(), 0);
    assert_eq!(
        session.compare_rational(&left, &right),
        Err(WorkLimitExceeded),
    );

    let mut one_call = arithmetic.with_work_limit(1);
    assert_eq!(
        one_call.div_rem_integer(&1.into(), &0.into()),
        Err(Rejected(ArithmeticError::DivisionByZero)),
    );
    assert_eq!(one_call.remaining_work(), 0);
}
