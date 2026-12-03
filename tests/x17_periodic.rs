//! Public periodic cell and Abel-tail reference fixtures.

use riemann_encabulator::{
    periodic::{
        certify_abel_tail, periodic_cell_period, periodic_cells_into, AbelTailCertificate,
        PeriodicCoefficient, PeriodicError,
    },
    wide::{Rational128 as Q, WideError},
};

fn ratio(value: &str) -> Q {
    let (numerator, denominator) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn list<T>(values: &str, parse: impl FnMut(&str) -> T) -> Vec<T> {
    if values == "-" {
        return Vec::new();
    }
    values.split(',').map(parse).collect()
}

fn term(modulus: usize, coefficient: Q) -> PeriodicCoefficient {
    PeriodicCoefficient {
        modulus,
        coefficient,
    }
}

fn periodic_fixture(id: &str, args: &[&str], expected: &str) {
    let [moduli, coefficients, start, limit] = args else {
        panic!("malformed period fixture {id}");
    };
    let moduli = list(moduli, |x| x.parse().unwrap());
    let coefficients: Vec<_> = moduli
        .into_iter()
        .zip(list(coefficients, ratio))
        .map(|(modulus, coefficient)| term(modulus, coefficient))
        .collect();
    let start: usize = start.parse().unwrap();
    let limit = limit.parse().unwrap();
    let period = periodic_cell_period(&coefficients, limit);
    match expected {
        "InvalidDomain" => {
            assert_eq!(
                period,
                Err(PeriodicError::Arithmetic(WideError::InvalidDomain)),
                "{id}"
            );
            return;
        }
        "PeriodLimit" => {
            assert_eq!(period, Err(PeriodicError::PeriodLimit), "{id}");
            return;
        }
        _ => {}
    }
    let mut cells = vec![Q::ZERO; period.unwrap()];
    let period = periodic_cells_into(&coefficients, limit, &mut cells).unwrap();
    let (expected_cells, ledger) = expected.split_once(';').unwrap();
    assert_eq!(period.cells(), list(expected_cells, ratio), "{id}");
    assert_eq!(period.cell(0), Q::ONE, "{id}");
    assert_eq!(period.cell(period.cells().len()), period.cell(0), "{id}");
    let fields: Vec<_> = ledger.split(',').collect();
    let certificate = certify_abel_tail(period, start, start - 1).unwrap();
    assert_eq!(
        certificate,
        AbelTailCertificate {
            period: fields[0].parse().unwrap(),
            tail_start: fields[1].parse().unwrap(),
            phase: fields[2].parse().unwrap(),
            mean_square: ratio(fields[3]),
            centered_prefix_upper: ratio(fields[4]),
            prefix_energy: ratio(fields[5]),
            tail_upper: ratio(fields[6]),
            total_upper: ratio(fields[7]),
        },
        "{id}"
    );
}

#[test]
fn x17_shared_exact_periodic_reference() {
    let mut cases = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/x17.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, "periodic", args, expected] = fields.as_slice() else {
            panic!("malformed X17 fixture");
        };
        assert!(cases.insert(*id), "duplicate case {id}");
        let args: Vec<_> = args.split(';').collect();
        periodic_fixture(id, &args, expected);
        println!("RUST_REFERENCE_CASE REF-{id}: PASS");
    }
    assert_eq!(cases.len(), 25);
}

#[test]
fn x17_period_and_prefix_caps_precede_writes_or_expensive_work() {
    let coefficients = [term(2, Q::from_i128(2)), term(3, Q::from_i128(-3))];
    let mut cells = [Q::from_i128(10); 6];
    assert_eq!(
        periodic_cells_into(&coefficients, 5, &mut cells).err(),
        Some(PeriodicError::PeriodLimit)
    );
    assert_eq!(
        periodic_cells_into(&coefficients, 6, &mut cells[..5]).err(),
        Some(PeriodicError::Arithmetic(WideError::DimensionMismatch))
    );
    assert_eq!(
        periodic_cells_into(&[term(1, Q::ONE)], 6, &mut cells).err(),
        Some(PeriodicError::Arithmetic(WideError::InvalidDomain))
    );
    assert_eq!(cells, [Q::from_i128(10); 6]);
    assert_eq!(
        periodic_cell_period(&[], 0),
        Err(PeriodicError::PeriodLimit)
    );
    assert_eq!(
        periodic_cell_period(&[term(usize::MAX, Q::ZERO), term(2, Q::ZERO)], usize::MAX),
        Err(PeriodicError::Arithmetic(WideError::Overflow))
    );
    let period = periodic_cells_into(&coefficients, 6, &mut cells).unwrap();
    assert_eq!(
        certify_abel_tail(period, 0, 5),
        Err(PeriodicError::Arithmetic(WideError::InvalidDomain))
    );
    assert_eq!(
        certify_abel_tail(period, usize::MAX, 5),
        Err(PeriodicError::PrefixLimit)
    );
    assert_eq!(
        certify_abel_tail(period, 6, 4),
        Err(PeriodicError::PrefixLimit)
    );
    assert!(certify_abel_tail(period, 6, 5).is_ok());
}

#[test]
fn x17_intermediate_signed_cells_and_squares_can_fail_independently() {
    let maximum = Q::from_i128(i128::MAX);
    let coefficients = [
        term(1, maximum.checked_div(Q::from_i128(3)).unwrap()),
        term(3, maximum.checked_neg().unwrap()),
    ];
    assert_eq!(
        periodic_cells_into(&coefficients, 3, &mut [Q::ZERO; 3]).err(),
        Some(PeriodicError::Arithmetic(WideError::Overflow))
    );
    let large = 1_i128 << 64;
    let coefficients = [
        term(1, Q::from_i128(large)),
        term(2, Q::from_i128(-2 * large)),
    ];
    let mut cells = [Q::ZERO; 2];
    let period = periodic_cells_into(&coefficients, 2, &mut cells).unwrap();
    assert_eq!(period.cell(1), Q::from_i128(1 - large));
    assert_eq!(
        certify_abel_tail(period, 1, 0),
        Err(PeriodicError::Arithmetic(WideError::Overflow))
    );
}
