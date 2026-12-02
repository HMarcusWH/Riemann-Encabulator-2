use riemann_encabulator::{
    periodic::{bernoulli, frac, scaled_fejer, Bernoulli},
    piecewise::{
        bernstein_bounds_hold, check_gluing, check_lipschitz, endpoint_jet_into, eval,
        integrate_product, tent_interpolation_budget, tent_pairing, IntegralWorkspace,
        PolynomialCells, Side,
    },
    signed_atoms::{canonical_atoms_into, Atom},
    wide::{Rational128 as Q, WideError},
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(field: &str) -> Vec<Q> {
    field.split(',').map(q).collect()
}

fn data(field: &str) -> (Vec<Q>, Vec<Vec<Q>>) {
    let (knots, polynomials) = field.split_once(':').unwrap();
    (values(knots), polynomials.split(';').map(values).collect())
}

#[test]
fn s03_refined_weighted_product_matches_global_primitives() {
    for line in include_str!("data/s03.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [id, left, right, weight, expected] = fields.as_slice() else {
            panic!("bad S03 fixture");
        };
        let (lk, lp) = data(left);
        let (rk, rp) = data(right);
        let (wk, wp) = data(weight);
        let left: Vec<_> = lp.iter().map(Vec::as_slice).collect();
        let right: Vec<_> = rp.iter().map(Vec::as_slice).collect();
        let weight: Vec<_> = wp.iter().map(Vec::as_slice).collect();
        let left = PolynomialCells::new(&lk, &left).unwrap();
        let right = PolynomialCells::new(&rk, &right).unwrap();
        let weight = PolynomialCells::new(&wk, &weight).unwrap();
        let scratch = IntegralWorkspace {
            left: &mut [Q::ZERO; 4],
            right: &mut [Q::ZERO; 4],
            product: &mut [Q::ZERO; 7],
            weight: &mut [Q::ZERO; 4],
        };
        assert_eq!(
            integrate_product(&left, &right, Some(&weight), scratch),
            Ok(q(expected)),
            "{id}"
        );
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}

#[test]
fn s03_actual_join_jets_domain_and_lipschitz() {
    let knots = [q("0"), q("2"), q("3")];
    let left = [Q::ZERO, q("2")];
    let right = [q("2"), Q::ONE];
    let discontinuous = [q("4")];
    let joined = [left.as_slice(), right.as_slice()];
    let jumped = [left.as_slice(), discontinuous.as_slice()];
    let joined = PolynomialCells::new(&knots, &joined).unwrap();
    let jumped = PolynomialCells::new(&knots, &jumped).unwrap();
    assert_eq!(eval(&jumped, q("2")), Ok(Some(q("4"))));
    assert_eq!(eval(&jumped, q("3")), Ok(Some(q("4"))));
    assert_eq!(eval(&jumped, q("4")), Ok(None));
    let (mut l, mut r) = ([Q::ZERO; 3], [Q::ZERO; 3]);
    assert_eq!(endpoint_jet_into(&joined, 1, Side::Left, &mut l), Ok(()));
    assert_eq!(l, [q("2"), Q::ONE, Q::ZERO]);
    assert_eq!(
        endpoint_jet_into(&joined, 0, Side::Left, &mut l),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(check_gluing(&joined, &mut l, &mut r), Ok(true));
    assert_eq!(check_gluing(&jumped, &mut l, &mut r), Ok(false));
    assert_eq!(check_lipschitz(&joined, Q::ONE), Ok(true));
    assert_eq!(check_lipschitz(&joined, q("1/2")), Ok(false));
    assert_eq!(check_lipschitz(&jumped, q("100")), Ok(false));
    assert!(matches!(
        PolynomialCells::new(&[Q::ONE, Q::ONE], &[&[Q::ONE]]),
        Err(WideError::InvalidDomain)
    ));
}

#[test]
fn s03_negative_bernstein_is_inconclusive() {
    let knots = [Q::ZERO, Q::ONE];
    let square = [q("1/9"), q("-2/3"), Q::ONE];
    let square = [&square[..]];
    let polynomial = PolynomialCells::new(&knots, &square).unwrap();
    assert_eq!(
        bernstein_bounds_hold(&polynomial, Q::ZERO, Q::ONE),
        Ok(false)
    );
    assert_eq!(eval(&polynomial, q("1/3")), Ok(Some(Q::ZERO)));
    let malicious = [Q::ONE, q("-8"), q("8")];
    let malicious = [&malicious[..]];
    let polynomial = PolynomialCells::new(&knots, &malicious).unwrap();
    assert_eq!(eval(&polynomial, q("1/2")), Ok(Some(q("-1"))));
    assert_eq!(
        bernstein_bounds_hold(&polynomial, Q::ZERO, Q::ONE),
        Ok(false)
    );
}

#[test]
fn s03_periodic_and_signed_tent_values() {
    assert_eq!(frac(q("-3/2")), Ok(q("1/2")));
    assert_eq!(frac(Q::from_i128(i128::MIN)), Ok(Q::ZERO));
    assert_eq!(
        bernoulli(q("-2")),
        Ok(Bernoulli {
            b1: q("-1/2"),
            b2: q("1/6"),
            b3: Q::ZERO
        })
    );
    assert_eq!(
        bernoulli(q("-1/2")),
        Ok(Bernoulli {
            b1: Q::ZERO,
            b2: q("-1/12"),
            b3: Q::ZERO
        })
    );
    let scaled = scaled_fejer(q("7/2")).unwrap();
    assert_eq!(
        (
            scaled.integer,
            scaled.fraction,
            scaled.floor,
            scaled.completion
        ),
        (3, q("1/2"), q("1/4"), q("3/2"))
    );
    assert_eq!(scaled_fejer(q("3")).unwrap().completion, q("3"));
    assert_eq!(scaled_fejer(q("1/2")), Err(WideError::InvalidDomain));
    assert_eq!(
        tent_interpolation_budget([Q::ZERO, q("2")], [q("3"), q("7")], Q::ONE, q("2")),
        Ok((q("5"), q("2")))
    );
    let supplied = [
        Atom {
            coordinate: Q::ZERO,
            mass: q("2"),
        },
        Atom {
            coordinate: Q::ZERO,
            mass: q("-2"),
        },
        Atom {
            coordinate: q("1/2"),
            mass: q("-3"),
        },
        Atom {
            coordinate: Q::ONE,
            mass: q("9"),
        },
        Atom {
            coordinate: Q::from_i128(i128::MIN),
            mass: q("1"),
        },
    ];
    let mut buffer = supplied;
    let atoms = canonical_atoms_into(&supplied, &mut buffer).unwrap();
    let pairing = tent_pairing(&atoms, 0).unwrap();
    assert_eq!((pairing.signed, pairing.variation), (q("-3/2"), q("3/2")));
    assert_eq!(tent_pairing(&atoms, i128::MIN).unwrap().signed, Q::ONE);
}

#[test]
fn zero_product_fits_even_when_no_cell_width_is_representable() {
    let knots = [Q::from_i128(i128::MIN), Q::from_i128(i128::MAX)];
    let zero = [&[][..]];
    let one = [&[Q::ONE][..]];
    let left = PolynomialCells::new(&knots, &zero).unwrap();
    let right = PolynomialCells::new(&knots, &one).unwrap();
    let work = IntegralWorkspace {
        left: &mut [],
        right: &mut [],
        product: &mut [],
        weight: &mut [],
    };
    assert_eq!(integrate_product(&left, &right, None, work), Ok(Q::ZERO));
}

#[test]
fn actual_weighted_gram_uses_the_complete_verified_weight() {
    use riemann_encabulator::piecewise::weighted_gram_into;

    let bounds = [Q::ZERO, Q::ONE];
    let one = [&[Q::ONE][..]];
    let x = [&[Q::ZERO, Q::ONE][..]];
    let minus_x_values = [Q::ZERO, q("-1")];
    let minus_x = [&minus_x_values[..]];
    let fields = [
        PolynomialCells::new(&bounds, &one).unwrap(),
        PolynomialCells::new(&bounds, &x).unwrap(),
    ];
    let weight = PolynomialCells::new(&bounds, &x).unwrap();
    let rejected = PolynomialCells::new(&bounds, &minus_x).unwrap();
    let mut out = [q("9"); 4];
    let (mut l, mut r, mut w, mut p) = ([Q::ZERO; 2], [Q::ZERO; 2], [Q::ZERO; 2], [Q::ZERO; 3]);
    let scratch = IntegralWorkspace {
        left: &mut l,
        right: &mut r,
        weight: &mut w,
        product: &mut p,
    };
    assert_eq!(
        weighted_gram_into(&fields, Some(&rejected), &mut out, scratch),
        Ok(false)
    );
    assert_eq!(out, [q("9"); 4]);
    let scratch = IntegralWorkspace {
        left: &mut l,
        right: &mut r,
        weight: &mut w,
        product: &mut p,
    };
    assert_eq!(
        weighted_gram_into(&fields, Some(&weight), &mut out, scratch),
        Ok(true)
    );
    assert_eq!(out, [q("1/2"), q("1/3"), q("1/3"), q("1/4")]);
}
