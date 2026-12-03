//! Public checked-wide operations against independent exact fixtures.

use riemann_encabulator::{
    accumulate::Rational128Accumulator,
    certificate::Verdict,
    scaled_certificate::{verify_scaled_wide_positive_factor, verify_wide_positive_factor},
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn rational(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}

fn values(raw: &str) -> Vec<Q> {
    if raw == "-" {
        Vec::new()
    } else {
        raw.split(',').map(rational).collect()
    }
}

fn replay(operation: &str, args: &[&str], expected: &str) {
    match (operation, args) {
        ("scalar", [mode, a, b]) => {
            let (a, b) = (rational(a), rational(b));
            let actual = match *mode {
                "add" => a.checked_add(b),
                "sub" => a.checked_sub(b),
                "mul" => a.checked_mul(b),
                "div" => a.checked_div(b),
                "cmp" => {
                    let value = match a.cmp(&b) {
                        core::cmp::Ordering::Less => -1,
                        core::cmp::Ordering::Equal => 0,
                        core::cmp::Ordering::Greater => 1,
                    };
                    Ok(Q::from_i128(value))
                }
                _ => panic!("unknown wide scalar fixture"),
            };
            assert_eq!(actual, Ok(rational(expected)));
        }
        ("accumulator", [fixed, inputs]) => {
            let mut accumulator = if *fixed == "-" {
                Rational128Accumulator::new()
            } else {
                Rational128Accumulator::with_denominator(fixed.parse().unwrap()).unwrap()
            };
            for value in values(inputs) {
                if value < Q::ZERO {
                    accumulator.sub(value.checked_neg().unwrap()).unwrap();
                } else {
                    accumulator.add(value).unwrap();
                }
            }
            let (denominator, sum) = expected.split_once(';').unwrap();
            assert_eq!(accumulator.denominator(), denominator.parse().unwrap());
            assert_eq!(accumulator.finish(), Ok(rational(sum)));
        }
        ("matrix", [order, entries, vector]) => {
            let order = order.parse().unwrap();
            let entries = values(entries);
            let vector = values(vector);
            let matrix = Matrix::new(order, order, &entries).unwrap();
            assert!(matrix.is_symmetric());
            assert_eq!(matrix.quadratic(&vector), Ok(rational(expected)));
            assert_eq!(
                matrix.transpose().quadratic(&vector),
                Ok(rational(expected))
            );
        }
        ("certificate", [order, cols, a, r, tau, scale, sa, sr, st]) => {
            let (order, cols) = (order.parse().unwrap(), cols.parse().unwrap());
            let (a, r, sa, sr) = (values(a), values(r), values(sa), values(sr));
            let a = Matrix::new(order, order, &a).unwrap();
            let r = Matrix::new(order, cols, &r).unwrap();
            let sa = Matrix::new(order, order, &sa).unwrap();
            let sr = Matrix::new(order, cols, &sr).unwrap();
            let expected = match expected {
                "Certified" => Verdict::Certified,
                "Inconclusive" => Verdict::Inconclusive,
                _ => panic!("invalid wide certificate fixture verdict"),
            };
            assert_eq!(
                verify_wide_positive_factor(a, r, rational(tau)),
                Ok(expected)
            );
            assert_eq!(
                verify_scaled_wide_positive_factor(
                    a,
                    r,
                    rational(tau),
                    scale.parse().unwrap(),
                    sa,
                    sr,
                    st.parse().unwrap()
                ),
                Ok(expected)
            );
        }
        _ => panic!("invalid wide production fixture"),
    }
}

#[test]
fn p16b2_shared_exact_public_reference() {
    let mut ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/p16b2-production.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, operation, args, expected] = fields.as_slice() else {
            panic!("invalid wide fixture");
        };
        assert!(ids.insert(*id), "duplicate {id}");
        replay(operation, &args.split(';').collect::<Vec<_>>(), expected);
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
    assert_eq!(ids.len(), 15);
}
