use riemann_encabulator::{
    orthogonal_poly::{
        check_monic_laguerre, factorial_inner_product, factorial_moment, monic_laguerre_into,
        scaled_monic_norm_squared,
    },
    wide::{Rational128 as Q, WideError},
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

#[test]
fn x04_exact_monic_fixtures() {
    for line in include_str!("data/x04.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [id, order, delta, scale, coefficients, norm] = fields.as_slice() else {
            panic!("bad X04 fixture");
        };
        let order: usize = order.parse().unwrap();
        let expected: Vec<_> = coefficients.split(',').map(q).collect();
        let mut polynomial = vec![Q::ZERO; order + 1];
        let mut scratch = vec![Q::ONE; order + 1];
        monic_laguerre_into(&mut polynomial, &mut scratch).unwrap();
        assert_eq!(polynomial, expected, "{id}");
        assert_eq!(check_monic_laguerre(&polynomial), Ok(true), "{id}");
        let mut monomial = vec![Q::ZERO; order + 1];
        for degree in 0..=order {
            monomial[degree] = Q::ONE;
            let expected = if degree == order { q(norm) } else { Q::ZERO };
            assert_eq!(
                factorial_inner_product(&polynomial, &monomial),
                Ok(expected),
                "{id}"
            );
            monomial[degree] = Q::ZERO;
        }
        assert_eq!(
            factorial_inner_product(&polynomial, &polynomial),
            Ok(q(norm)),
            "{id}"
        );
        assert_eq!(
            scaled_monic_norm_squared(order, q(delta)),
            Ok(q(scale)),
            "{id}"
        );
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}

#[test]
fn x04_rational_scale_domain_and_overflow() {
    assert_eq!(scaled_monic_norm_squared(0, q("1/4")), Ok(q("2")));
    assert_eq!(
        scaled_monic_norm_squared(3, q("0")),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        scaled_monic_norm_squared(3, q("-1")),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(factorial_moment(0), Ok(Q::ONE));
    assert_eq!(factorial_moment(35), Err(WideError::Overflow));
    assert_eq!(factorial_inner_product(&[Q::ONE], &[]), Ok(Q::ZERO));
}

#[test]
fn x04_wrong_normalization_and_workspace() {
    assert_eq!(check_monic_laguerre(&[q("2"), q("-4"), Q::ONE]), Ok(true));
    assert_eq!(
        check_monic_laguerre(&[q("1"), q("-2"), q("1/2")]),
        Ok(false)
    );
    assert_eq!(check_monic_laguerre(&[q("1"), q("-4"), Q::ONE]), Ok(false));
    let mut out = [Q::ONE; 3];
    assert_eq!(
        monic_laguerre_into(&mut out, &mut [Q::ZERO; 2]),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(out, [Q::ONE; 3]);
}
