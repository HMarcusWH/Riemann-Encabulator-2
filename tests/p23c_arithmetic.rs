//! Public finite arithmetic and polynomial kernel reference fixtures.

use riemann_encabulator::{
    dirichlet::{convolve_into, weighted_convolution},
    mobius::{hyperbola_terms, mobius_sieve_into, HyperbolaTerms},
    moment_kernel::{check_kernel_error, polynomial_kernel_energy},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn ratio(value: &str) -> Q {
    let (numerator, denominator) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn ratios(values: &str) -> Vec<Q> {
    if values == "-" {
        return Vec::new();
    }
    values.split(',').map(ratio).collect()
}

fn convolution_fixture(id: &str, args: &[&str], expected: &str) {
    let [left, right, weights] = args else {
        panic!("malformed convolution fixture {id}");
    };
    let (left, right, weights) = (ratios(left), ratios(right), ratios(weights));
    let mut out = vec![Q::ONE; weights.len()];
    let (convolution, total) = expected.split_once(';').unwrap();
    convolve_into(&left, &right, &mut out).unwrap();
    assert_eq!(out, ratios(convolution), "{id}");
    assert_eq!(
        weighted_convolution(&left, &right, &weights),
        Ok(ratio(total)),
        "{id}"
    );
}

fn hyperbola_fixture(id: &str, args: &[&str], expected: &str) {
    let limit: usize = args[0].parse().unwrap();
    let weights = if let Some(raw) = args.get(1) {
        ratios(raw)
    } else {
        (1..=limit)
            .map(|n| {
                Q::new(
                    if n % 2 == 0 { 1 } else { -1 },
                    i128::try_from(n + 1).unwrap(),
                )
                .unwrap()
            })
            .collect()
    };
    let mut mu = vec![100; limit];
    let terms = hyperbola_terms(&weights, &mut mu).unwrap();
    let parts: Vec<_> = expected.split(',').collect();
    assert_eq!(
        terms,
        HyperbolaTerms {
            cutoff: parts[0].parse().unwrap(),
            u: ratio(parts[1]),
            e: ratio(parts[2]),
            t: ratio(parts[3]),
        },
        "{id}"
    );
    assert_eq!(
        terms
            .e
            .checked_mul(Q::from_i128(2))
            .unwrap()
            .checked_sub(terms.t),
        Ok(terms.u),
        "{id}"
    );
}

fn kernel_fixture(id: &str, args: &[&str], expected: &str) {
    let [nodes, weights, coefficients, kernel, delta] = args else {
        panic!("malformed polynomial kernel fixture {id}");
    };
    let nodes = ratios(nodes);
    let weights = ratios(weights);
    let coefficients = ratios(coefficients);
    let kernel = ratios(kernel);
    let mut moments = vec![Q::ONE; coefficients.len()];
    let (energy, budget) = expected.split_once(';').unwrap();
    assert_eq!(
        polynomial_kernel_energy(&nodes, &weights, &coefficients, &mut moments),
        Ok(ratio(energy)),
        "{id}"
    );
    let expected = match budget {
        "InvalidDomain" => Err(WideError::InvalidDomain),
        "None" => Ok(None),
        _ => Ok(Some(ratio(budget))),
    };
    let kernel = Matrix::new(nodes.len(), nodes.len(), &kernel).unwrap();
    assert_eq!(
        check_kernel_error(&nodes, &weights, &coefficients, kernel, ratio(delta)),
        expected,
        "{id}"
    );
    assert_eq!(
        check_kernel_error(
            &nodes,
            &weights,
            &coefficients,
            kernel.transpose(),
            ratio(delta)
        ),
        expected,
        "{id}, transposed grid"
    );
}

#[test]
fn p23c_shared_exact_reference_fixtures() {
    let mut case_ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/p23c.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, operation, args, expected] = fields.as_slice() else {
            panic!("malformed P23c fixture");
        };
        assert!(case_ids.insert(*id), "repeated fixture {id}");
        let args: Vec<_> = args.split(';').collect();
        match *operation {
            "mobius" => {
                let mut out = vec![100; args[0].parse().unwrap()];
                mobius_sieve_into(&mut out);
                let expected: Vec<i8> = expected.split(',').map(|x| x.parse().unwrap()).collect();
                assert_eq!(out, expected, "{id}");
            }
            "convolution" => convolution_fixture(id, &args, expected),
            "hyperbola" => hyperbola_fixture(id, &args, expected),
            "kernel" => kernel_fixture(id, &args, expected),
            _ => panic!("unknown P23c reference operation {operation}"),
        }
        println!("RUST_REFERENCE_CASE REF-{id}: PASS");
    }
    assert_eq!(case_ids.len(), 70);
}

#[test]
fn p23c_preflight_errors_leave_caller_slices_untouched() {
    let mut convolution = [Q::ONE; 2];
    assert_eq!(
        convolve_into(&[Q::ONE], &[Q::ONE; 2], &mut convolution),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(convolution, [Q::ONE; 2]);
    assert_eq!(
        weighted_convolution(&[Q::ONE], &[Q::ONE; 2], &[Q::ONE; 2]),
        Err(WideError::DimensionMismatch)
    );

    let mut mu = [42; 2];
    assert_eq!(
        hyperbola_terms(&[Q::ONE], &mut mu),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(mu, [42; 2]);

    let mut moments = [Q::ONE; 2];
    assert_eq!(
        polynomial_kernel_energy(&[Q::ONE], &[], &[Q::ZERO; 2], &mut moments),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        polynomial_kernel_energy(&[Q::ONE], &[Q::ONE], &[Q::ZERO], &mut moments),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(moments, [Q::ONE; 2]);
    let wrong_shape = Matrix::new(1, 0, &[]).unwrap();
    assert_eq!(
        check_kernel_error(&[Q::ONE], &[Q::ONE], &[], wrong_shape, Q::ZERO),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        Matrix::new(usize::MAX, 2, &[]).err(),
        Some(WideError::Overflow)
    );
}

#[test]
fn p23c_support_fences_and_arithmetic_failures() {
    let mut out = [Q::ONE; 2];
    let maximum = Q::from_i128(i128::MAX);
    let minimum = Q::from_i128(i128::MIN);
    let supported = [Q::ZERO, maximum];
    convolve_into(&supported, &supported, &mut out).unwrap();
    assert_eq!(out, [Q::ZERO; 2]);
    assert_eq!(
        weighted_convolution(&supported, &supported, &[Q::ONE; 2]),
        Ok(Q::ZERO)
    );
    let mut out = [Q::ZERO; 4];
    let supported = [Q::ZERO, maximum, Q::ZERO, Q::ZERO];
    assert_eq!(
        convolve_into(&supported, &supported, &mut out),
        Err(WideError::Overflow)
    );
    assert_eq!(
        weighted_convolution(&supported, &supported, &[Q::ONE; 4]),
        Err(WideError::Overflow)
    );
    let mut mu = [0; 2];
    assert_eq!(
        hyperbola_terms(&[Q::ZERO, minimum], &mut mu),
        Err(WideError::Overflow)
    );
    assert_eq!(mu, [1, -1]);
    assert_eq!(
        polynomial_kernel_energy(&[maximum], &[Q::ONE], &[Q::ZERO, Q::ONE], &mut [Q::ZERO; 2]),
        Err(WideError::Overflow)
    );
    let entries = [Q::ONE];
    let kernel = Matrix::new(1, 1, &entries).unwrap();
    assert_eq!(
        check_kernel_error(&[maximum], &[minimum], &[Q::ONE, Q::ZERO], kernel, Q::ZERO),
        Ok(Some(Q::ZERO))
    );
    assert_eq!(
        check_kernel_error(&[maximum], &[minimum], &[Q::ONE], kernel, Q::ONE),
        Err(WideError::Overflow)
    );
}
