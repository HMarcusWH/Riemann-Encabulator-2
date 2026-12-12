//! Public periodic cell and Abel-tail reference fixtures.

use riemann_encabulator::{
    periodic::{
        bernoulli, certify_abel_tail, frac, periodic_cell_period, periodic_cells_into,
        scaled_fejer, AbelTailCertificate, PeriodicCoefficient, PeriodicError,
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

#[test]
fn empty_and_cancelled_events_preserve_the_rational_prefix() {
    let coefficients = [
        term(3, ratio("3/7")),
        term(3, ratio("-3/7")),
        term(13, ratio("13/11")),
        term(17, ratio("-17/11")),
    ];
    let mut out = [Q::from_i128(99); 3 * 13 * 17];
    let cells = periodic_cells_into(&coefficients, out.len(), &mut out).unwrap();
    for (n, &cell) in cells.cells().iter().enumerate() {
        let n = n as i128;
        let numerator = 11 + 17 * (n / 17) - 13 * (n / 13);
        assert_eq!(cell, Q::new(numerator, 11).unwrap());
    }
}

#[test]
fn rational_floor_events_match_ordered_cells_and_keep_the_wide_fallback() {
    let coefficients = [
        term(2, ratio("2/35")),
        term(3, ratio("-3/35")),
        term(175, Q::ZERO),
    ];
    let mut out = [Q::ZERO; 1050];
    let cells = periodic_cells_into(&coefficients, 1050, &mut out).unwrap();
    for (n, &cell) in cells.cells().iter().enumerate() {
        let direct = coefficients.iter().fold(Q::ONE, |value, term| {
            let floor = Q::from_i128((n / term.modulus) as i128);
            value
                .checked_sub(term.coefficient.checked_mul(floor).unwrap())
                .unwrap()
        });
        assert_eq!(cell, direct);
    }

    let a = Q::new(1, i128::MAX).unwrap();
    let b = Q::new(1, i128::MAX - 2).unwrap();
    let wide = [
        term(1, a),
        term(1, a.checked_neg().unwrap()),
        term(1, b),
        term(1, b.checked_neg().unwrap()),
        term(2, Q::ZERO),
    ];
    assert_eq!(
        periodic_cells_into(&wide, 2, &mut out[..2])
            .unwrap()
            .cells(),
        &[Q::ONE; 2]
    );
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
        let [id, operation, args, expected] = fields.as_slice() else {
            panic!("malformed X17 fixture");
        };
        assert!(cases.insert(*id), "duplicate case {id}");
        match *operation {
            "periodic" => {
                let args: Vec<_> = args.split(';').collect();
                periodic_fixture(id, &args, expected);
            }
            "bernoulli" => {
                let value = ratio(args);
                let actual = bernoulli(value).unwrap();
                let values = [frac(value).unwrap(), actual.b1, actual.b2, actual.b3];
                assert_eq!(values.as_slice(), list(expected, ratio).as_slice(), "{id}");
            }
            "fejer" => {
                let result = scaled_fejer(ratio(args));
                if *expected == "InvalidDomain" {
                    assert_eq!(result, Err(WideError::InvalidDomain), "{id}");
                } else {
                    let actual = result.unwrap();
                    let values = [
                        Q::from_i128(actual.integer),
                        actual.fraction,
                        actual.floor,
                        actual.completion,
                    ];
                    assert_eq!(values.as_slice(), list(expected, ratio).as_slice(), "{id}");
                }
            }
            _ => panic!("unknown X17 fixture operation {id}"),
        }
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(cases.len(), 35);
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

#[test]
fn x17_observables_follow_right_seams_and_reject_a_small_fejer_input() {
    assert_eq!(frac(Q::from_i128(i128::MIN)), Ok(Q::ZERO));
    let seam = bernoulli(Q::ONE).unwrap();
    let before = bernoulli(ratio("999/1000")).unwrap();
    assert_eq!(seam.b1, ratio("-1/2"));
    assert!(before.b1 > Q::ZERO);
    assert_eq!(scaled_fejer(ratio("1/2")), Err(WideError::InvalidDomain));
}
