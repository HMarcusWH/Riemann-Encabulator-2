//! Public divisor defect, energy, and squarefree omission exact fixtures.

use riemann_encabulator::{
    divisor_defect::{
        check_divisor_defects, conditional_raw_residual_lower_bound, divisor_defect_energy,
        divisor_defects_into, squarefree_omission_certificate, OmissionCertificate,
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

fn coefficients(prefix: &str, horizon: &str) -> Vec<Q> {
    let mut values = list(prefix, ratio);
    let horizon = horizon.parse().unwrap();
    assert!(values.len() <= horizon);
    values.resize(horizon, Q::ZERO);
    values
}

fn defects_fixture(id: &str, args: &[&str], expected: &str) {
    let [prefix, horizon, indices, scale] = args else {
        panic!("malformed defect fixture {id}");
    };
    let x = coefficients(prefix, horizon);
    let indices = list(indices, |x| x.parse().unwrap());
    let output: Vec<_> = expected.split(';').collect();
    let mut defects = vec![Q::ONE; x.len()];
    let mut mu = vec![10; x.len()];
    let mut scratch = vec![Q::ONE; x.len()];
    divisor_defects_into(&x, &mut defects).unwrap();
    assert_eq!(defects, list(output[0], ratio), "{id}");
    assert_eq!(
        check_divisor_defects(&x, &defects, &mut mu, &mut scratch),
        Ok(true),
        "{id}"
    );
    if let Some(last) = defects.last_mut() {
        *last = last.checked_add(Q::ONE).unwrap();
        assert_eq!(
            check_divisor_defects(&x, &defects, &mut mu, &mut scratch),
            Ok(false),
            "{id}, tampered defect"
        );
        *defects.last_mut().unwrap() = defects.last().unwrap().checked_sub(Q::ONE).unwrap();
    }
    let mut marks = vec![true; x.len()];
    let energy = divisor_defect_energy(&defects, &indices, &mut marks).unwrap();
    assert_eq!(energy, ratio(output[1]), "{id}");
    assert_eq!(
        conditional_raw_residual_lower_bound(energy, ratio(scale)),
        Ok(ratio(output[2])),
        "{id}"
    );
}

fn omission_fixture(id: &str, args: &[&str], expected: &str) {
    let [prefix, horizon, index, indices] = args else {
        panic!("malformed omission fixture {id}");
    };
    let x = coefficients(prefix, horizon);
    let index = index.parse().unwrap();
    let indices = list(indices, |x| x.parse().unwrap());
    let mut defects = vec![Q::ONE; x.len()];
    let mut mu = vec![10; x.len()];
    let mut marks = vec![true; x.len()];
    let outcome =
        squarefree_omission_certificate(&x, index, &indices, &mut defects, &mut mu, &mut marks);
    if expected == "InvalidDomain" {
        assert_eq!(outcome, Err(WideError::InvalidDomain), "{id}");
        return;
    }
    let parts: Vec<_> = expected.split(';').collect();
    let certificate = outcome.unwrap();
    assert_eq!(
        certificate,
        OmissionCertificate {
            index,
            divisor_sum: parts[0].parse().unwrap(),
            energy: ratio(parts[1]),
            lower_bound: ratio(parts[2]),
        },
        "{id}"
    );
    assert!(certificate.energy >= certificate.lower_bound, "{id}");
}

#[test]
fn x16_shared_exact_fixtures() {
    let mut cases = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/x16.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, op, args, expected] = fields.as_slice() else {
            panic!("malformed X16 reference fixture");
        };
        assert!(cases.insert(*id), "duplicate case {id}");
        let args: Vec<_> = args.split(';').collect();
        match *op {
            "defects" => defects_fixture(id, &args, expected),
            "omission" => omission_fixture(id, &args, expected),
            _ => panic!("unknown X16 operation {op}"),
        }
        println!("RUST_REFERENCE_CASE REF-{id}: PASS");
    }
    assert_eq!(cases.len(), 25);
}

#[test]
fn x16_checks_shape_before_mutation() {
    let mut output = [Q::ONE; 2];
    let mut mu = [99; 2];
    let mut marks = [true; 2];
    assert_eq!(
        divisor_defects_into(&[Q::ONE], &mut output),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        check_divisor_defects(&[Q::ONE], &[Q::ZERO], &mut mu, &mut output),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        divisor_defect_energy(&[Q::ZERO], &[1], &mut marks),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        squarefree_omission_certificate(&[Q::ZERO], 1, &[1], &mut output, &mut mu, &mut marks),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(output, [Q::ONE; 2]);
    assert_eq!(mu, [99; 2]);
    assert_eq!(marks, [true; 2]);
}

#[test]
fn x16_exposes_overflow_and_rejects_nonphysical_scale_signs() {
    let maximum = Q::from_i128(i128::MAX);
    let minimum = Q::from_i128(i128::MIN);
    assert_eq!(
        divisor_defects_into(&[minimum], &mut [Q::ZERO]),
        Err(WideError::Overflow)
    );
    assert_eq!(
        check_divisor_defects(
            &[Q::ZERO; 2],
            &[minimum, Q::ONE],
            &mut [0; 2],
            &mut [Q::ZERO; 2]
        ),
        Err(WideError::Overflow)
    );
    assert_eq!(
        divisor_defect_energy(&[maximum], &[1], &mut [false]),
        Err(WideError::Overflow)
    );
    assert_eq!(
        conditional_raw_residual_lower_bound(Q::ONE, Q::from_i128(-1)),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        conditional_raw_residual_lower_bound(Q::from_i128(-1), Q::ONE),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        conditional_raw_residual_lower_bound(maximum, Q::from_i128(2)),
        Err(WideError::Overflow)
    );
    assert_eq!(
        conditional_raw_residual_lower_bound(maximum, Q::ZERO),
        Ok(Q::ZERO)
    );
}
