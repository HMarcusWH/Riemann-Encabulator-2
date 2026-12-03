use riemann_encabulator::{
    hermite::{check_hermite_interpolation, hermite_interpolate_into, normalized_confluent_det},
    jets::{jet_product_into, normalized_jets_into, ordinary_derivative_to_jet},
    moments::{
        boundary_flat_project_into, centered_moment, check_boundary_flat, check_projection_result,
        moments_into,
    },
    wide::{Rational128 as Q, WideError},
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(field: &str) -> Vec<Q> {
    if field == "-" {
        return Vec::new();
    }
    field.split(',').map(q).collect()
}

fn counts(field: &str) -> Vec<usize> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().unwrap())
        .collect()
}

fn output(field: &str) -> Vec<Q> {
    vec![Q::ONE; field.parse().unwrap()]
}

#[test]
fn p19_exact_cases() {
    for line in include_str!("data/p19.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let key = fields[0];
        match &fields[1..] {
            ["moments", coefficients, count, expected] => {
                let coefficients = values(coefficients);
                let mut out = output(count);
                moments_into(&coefficients, &mut out).unwrap();
                assert_eq!(out, values(expected), "{key}");
                for (order, expected) in out.into_iter().enumerate() {
                    assert_eq!(centered_moment(&coefficients, order), Ok(expected), "{key}");
                }
            }
            ["projection", coefficients, expected] => {
                let coefficients = values(coefficients);
                let mut out = vec![Q::ONE; coefficients.len()];
                boundary_flat_project_into(&coefficients, &mut out).unwrap();
                assert_eq!(out, values(expected), "{key}");
                assert!(
                    check_projection_result(&coefficients, &out).unwrap(),
                    "{key}"
                );
                assert!(check_boundary_flat(&out).unwrap(), "{key}");
                let mut second = vec![Q::ONE; out.len()];
                boundary_flat_project_into(&out, &mut second).unwrap();
                assert_eq!(second, out, "{key}");
            }
            ["jets", coefficients, node, count, expected] => {
                let mut out = output(count);
                normalized_jets_into(&values(coefficients), q(node), &mut out).unwrap();
                assert_eq!(out, values(expected), "{key}");
            }
            ["product", left, right, count, expected] => {
                let mut out = output(count);
                jet_product_into(&values(left), &values(right), &mut out).unwrap();
                assert_eq!(out, values(expected), "{key}");
            }
            ["derivative", derivative, order, expected] => {
                assert_eq!(
                    ordinary_derivative_to_jet(q(derivative), order.parse().unwrap()),
                    Ok(q(expected)),
                    "{key}"
                );
            }
            ["hermite", nodes, multiplicities, supplied, expected, determinant] => {
                let nodes = values(nodes);
                let multiplicities = counts(multiplicities);
                let supplied = values(supplied);
                let mut out = vec![Q::ONE; supplied.len()];
                let mut scratch = vec![Q::ONE; 2 * supplied.len()];
                hermite_interpolate_into(
                    &nodes,
                    &multiplicities,
                    &supplied,
                    &mut out,
                    &mut scratch,
                )
                .unwrap();
                assert_eq!(out, values(expected), "{key}");
                assert!(
                    check_hermite_interpolation(
                        &nodes,
                        &multiplicities,
                        &supplied,
                        &out,
                        &mut scratch
                    )
                    .unwrap(),
                    "{key}"
                );
                assert_eq!(
                    normalized_confluent_det(&nodes, &multiplicities),
                    Ok(q(determinant)),
                    "{key}"
                );
            }
            _ => panic!("malformed P19 fixture {key}"),
        }
        println!("RUST_REFERENCE_CASE {key}: PASS");
    }
}

#[test]
fn p19_moment_domain_and_capacity() {
    assert_eq!(centered_moment(&[], 0), Err(WideError::DimensionMismatch));
    assert_eq!(
        centered_moment(&[Q::ONE, Q::ZERO], 1),
        Err(WideError::DimensionMismatch)
    );
    let mut out = [Q::ONE];
    assert_eq!(
        boundary_flat_project_into(&[Q::ONE], &mut out),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(out, [Q::ONE]);
    let huge = Q::from_i128(i128::MAX);
    let mut out = [Q::ONE; 5];
    assert_eq!(
        boundary_flat_project_into(&[huge, Q::ZERO, Q::ZERO, Q::ZERO, Q::ZERO], &mut out),
        Err(WideError::Overflow)
    );
    assert_eq!(out, [Q::ONE; 5]);
}

#[test]
fn p19_check_actual_projection() {
    let input = [Q::ONE, Q::ZERO, Q::ZERO, Q::ZERO, Q::ZERO];
    let actual = [Q::ONE, q("-3"), q("3"), q("-1"), Q::ZERO];
    assert_eq!(check_projection_result(&input, &actual), Ok(true));
    assert_eq!(check_projection_result(&input, &[Q::ZERO; 5]), Ok(false));
    assert_eq!(check_projection_result(&input, &input), Ok(false));
}

#[test]
fn p19_ordinary_derivative_is_distinct() {
    let polynomial = [Q::ONE, q("2"), q("3")];
    let mut jets = [Q::ZERO; 3];
    normalized_jets_into(&polynomial, Q::ONE, &mut jets).unwrap();
    assert_eq!(jets, [q("6"), q("8"), q("3")]);
    let mut scratch = [Q::ZERO; 3];
    assert_eq!(
        check_hermite_interpolation(
            &[Q::ONE],
            &[3],
            &[q("6"), q("8"), q("6")],
            &polynomial,
            &mut scratch
        ),
        Ok(false)
    );
}

#[test]
fn p19_jet_product_truncation_and_capacity() {
    let mut out = [Q::ZERO; 2];
    jet_product_into(&[Q::ONE, Q::ONE], &[Q::ONE, Q::ONE], &mut out).unwrap();
    assert_eq!(out, [Q::ONE, q("2")]);
    assert_eq!(
        jet_product_into(&[Q::from_i128(i128::MAX)], &[q("2")], &mut out),
        Err(WideError::Overflow)
    );
}

#[test]
fn p19_derivative_factorial_and_capacity() {
    assert_eq!(ordinary_derivative_to_jet(q("-9"), 3), Ok(q("-3/2")));
    assert_eq!(
        ordinary_derivative_to_jet(Q::ONE, 34),
        Err(WideError::Overflow)
    );
    assert_eq!(ordinary_derivative_to_jet(Q::ZERO, usize::MAX), Ok(Q::ZERO));
}

#[test]
fn p19_hermite_domain_and_wrong_degree() {
    let mut out = [Q::ONE; 2];
    let mut scratch = [Q::ONE; 4];
    assert_eq!(
        hermite_interpolate_into(
            &[Q::ZERO, Q::ZERO],
            &[1, 1],
            &[Q::ZERO; 2],
            &mut out,
            &mut scratch
        ),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        hermite_interpolate_into(&[Q::ZERO], &[0], &[], &mut out, &mut scratch),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        hermite_interpolate_into(&[Q::ZERO], &[2], &[Q::ZERO; 2], &mut out, &mut scratch[..3]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(out, [Q::ONE; 2]);
    assert_eq!(scratch, [Q::ONE; 4]);
    assert_eq!(
        check_hermite_interpolation(
            &[Q::ZERO],
            &[2],
            &[Q::ZERO; 2],
            &[Q::ZERO, Q::ZERO, Q::ONE],
            &mut scratch
        ),
        Ok(false)
    );
}

#[test]
fn p19_det_tracks_node_order() {
    assert_eq!(
        normalized_confluent_det(&[Q::ONE, Q::ZERO], &[1, 1]),
        Ok(q("-1"))
    );
    assert_eq!(
        normalized_confluent_det(&[Q::ZERO, Q::ONE], &[1, 1]),
        Ok(Q::ONE)
    );
    assert_eq!(normalized_confluent_det(&[], &[]), Ok(Q::ONE));
}
