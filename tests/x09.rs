use riemann_encabulator::{
    laplace_gram::{
        check_laplace_gram, check_laplace_innovation, confluent_laplace_determinant,
        laplace_gram_into, Convention, LaplaceInnovation, LaplaceNodes,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(field: &str) -> Vec<Q> {
    if field == "-" {
        vec![]
    } else {
        field.split(',').map(q).collect()
    }
}

#[test]
fn x09_grouped_laplace_grams_and_determinants() {
    for line in include_str!("data/x09.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [id, nodes, counts, expected, signed, determinant] = fields.as_slice() else {
            panic!("bad X09 fixture");
        };
        let nodes = values(nodes);
        let counts: Vec<usize> = if *counts == "-" {
            vec![]
        } else {
            counts
                .split(',')
                .map(|value| value.parse().unwrap())
                .collect()
        };
        let family = LaplaceNodes::new(&nodes, &counts).unwrap();
        let n = family.order();
        let mut out = vec![Q::ZERO; n * n];
        for (kind, expected) in [
            (Convention::PowerBasis, expected),
            (Convention::OrdinaryDerivatives, signed),
        ] {
            laplace_gram_into(&family, kind, &mut out).unwrap();
            assert_eq!(out, values(expected), "{id}");
            assert!(
                check_laplace_gram(&family, kind, Matrix::new(n, n, &out).unwrap()).unwrap(),
                "{id}"
            );
        }
        assert_eq!(
            confluent_laplace_determinant(&family),
            Ok(q(determinant)),
            "{id}"
        );
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}

#[test]
fn x09_rejects_bad_target_and_unscaled_jets() {
    let nodes = [Q::ONE];
    let family = LaplaceNodes::new(&nodes, &[2]).unwrap();
    let data = values("1/2,1/4,1/4,1/4");
    let gram = Matrix::new(2, 2, &data).unwrap();
    assert_eq!(
        check_laplace_gram(&family, Convention::OrdinaryDerivatives, gram),
        Ok(false)
    );
    let b = [q("1/2"), q("1/4")];
    let x = [Q::ONE, Q::ZERO];
    let mut target = values("1/2,1/4,1/2,1/4,1/4,1/4,1/2,1/4,3/4");
    let check = |data: &[Q], x: &[Q]| {
        check_laplace_innovation(
            &family,
            Convention::PowerBasis,
            gram,
            Matrix::new(3, 3, data).unwrap(),
            &b,
            x,
        )
    };
    assert_eq!(
        check(&target, &x),
        Ok(Some(LaplaceInnovation {
            projected_energy: q("1/2"),
            residual_energy: q("1/4")
        }))
    );
    assert_eq!(check(&target, &[Q::ZERO; 2]), Ok(None));
    target[8] = q("1/4");
    assert_eq!(check(&target, &x), Ok(None));
    target[8] = q("1/2");
    assert_eq!(
        check(&target, &x),
        Ok(Some(LaplaceInnovation {
            projected_energy: q("1/2"),
            residual_energy: Q::ZERO
        }))
    );
    target[6] = q("1/3");
    assert_eq!(check(&target, &x), Ok(None));
}

#[test]
fn x09_positive_distinct_domains_and_capacity() {
    assert!(matches!(
        LaplaceNodes::new(&[Q::ZERO], &[1]),
        Err(WideError::InvalidDomain)
    ));
    assert!(matches!(
        LaplaceNodes::new(&[Q::ONE, Q::ONE], &[1, 1]),
        Err(WideError::InvalidDomain)
    ));
    assert!(matches!(
        LaplaceNodes::new(&[Q::ONE], &[0]),
        Err(WideError::InvalidDomain)
    ));
    let nodes = [Q::from_i128(i128::MAX)];
    let family = LaplaceNodes::new(&nodes, &[1]).unwrap();
    assert_eq!(
        confluent_laplace_determinant(&family),
        Err(WideError::Overflow)
    );
    let mut out = [Q::ONE; 2];
    assert_eq!(
        laplace_gram_into(&family, Convention::PowerBasis, &mut out),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(out, [Q::ONE; 2]);
}

#[test]
fn x09_checker_does_not_store_an_unscaled_large_factorial() {
    let nodes = [Q::ONE];
    let family = LaplaceNodes::new(&nodes, &[18]).unwrap();
    let mut gram = [Q::ZERO; 18 * 18];
    laplace_gram_into(&family, Convention::PowerBasis, &mut gram).unwrap();
    let gram = Matrix::new(18, 18, &gram).unwrap();
    assert_eq!(
        check_laplace_gram(&family, Convention::PowerBasis, gram),
        Ok(true)
    );
}

#[test]
fn x09_grouped_laplace_innovation_fixtures() {
    for line in include_str!("data/x09_innovation.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [id, nodes, counts, convention, gram, border, coupling, response, expected] =
            fields.as_slice()
        else {
            panic!("bad X09 innovation fixture");
        };
        let nodes = values(nodes);
        let counts: Vec<usize> = if *counts == "-" {
            vec![]
        } else {
            counts
                .split(',')
                .map(|value| value.parse().unwrap())
                .collect()
        };
        let family = LaplaceNodes::new(&nodes, &counts).unwrap();
        let n = family.order();
        let convention = match *convention {
            "power" => Convention::PowerBasis,
            "derivative" => Convention::OrdinaryDerivatives,
            _ => panic!("bad X09 convention {id}"),
        };
        let (gram, border) = (values(gram), values(border));
        let actual = check_laplace_innovation(
            &family,
            convention,
            Matrix::new(n, n, &gram).unwrap(),
            Matrix::new(n + 1, n + 1, &border).unwrap(),
            &values(coupling),
            &values(response),
        )
        .unwrap();
        let expected = if *expected == "none" {
            None
        } else {
            let (projected, residual) = expected.split_once(',').unwrap();
            Some(LaplaceInnovation {
                projected_energy: q(projected),
                residual_energy: q(residual),
            })
        };
        assert_eq!(actual, expected, "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}
