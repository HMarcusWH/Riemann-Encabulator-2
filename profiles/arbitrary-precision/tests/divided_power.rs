use num_rational::BigRational as Q;
use num_traits::{One, Zero};
use riemann_encabulator_arbitrary_precision::{
    divided_power::{check_primitive, primitive},
    Arithmetic, ArithmeticError, MeteredArithmeticError,
};

fn q(n: i64, d: i64) -> Q {
    Q::new(n.into(), d.into())
}

#[test]
fn twelve_degree_fifteen_primitives_and_mutations() {
    let mut f = vec![Q::zero(); 16];
    f[15] = Q::one();
    for rate in 1..=12 {
        let k = q(rate, 1);
        let mut m = Arithmetic::new(256).unwrap().with_work_limit(82);
        let p = primitive(&k, &f, &mut m).unwrap().unwrap();
        for (i, value) in p.iter().enumerate() {
            assert_eq!(value, &-k.pow(i as i32 - 16));
        }
        assert!(check_primitive(&k, &f, &p, &mut m).unwrap());
        assert_eq!(m.remaining_work(), 0);
        let mut m = Arithmetic::new(256).unwrap().with_work_limit(20_000);
        for i in 0..16 {
            let mut bad = p.clone();
            bad[i] += Q::one();
            assert!(!check_primitive(&k, &f, &bad, &mut m).unwrap());
        }
        assert!(!check_primitive(&(k + Q::one()), &f, &p, &mut m).unwrap());
    }
}

#[test]
fn signed_dense_rhs_from_independent_polynomials() {
    let mut m = Arithmetic::new(1024).unwrap().with_work_limit(100_000);
    for n in [1, 3, 5, 9, 16, 24, 32, 257] {
        let p: Vec<_> = (0..n).map(|i| q(2 * i - n, i + 2)).collect();
        for k in [q(-3, 2), q(1, 3), q(5, 1), q(-1, 1)] {
            let f: Vec<_> = p
                .iter()
                .enumerate()
                .map(|(i, v)| p.get(i + 1).cloned().unwrap_or_default() - v * &k)
                .collect();
            assert_eq!(primitive(&k, &f, &mut m).unwrap().as_ref(), Some(&p));
            assert!(check_primitive(&k, &f, &p, &mut m).unwrap());
        }
    }
}

#[test]
fn degree_domain_width_and_work() {
    let mut m = Arithmetic::new(4).unwrap().with_work_limit(128);
    let f = [Q::zero(), Q::one()];
    assert_eq!(primitive(&Q::zero(), &f, &mut m), Ok(None));
    assert_eq!(primitive(&Q::one(), &[], &mut m), Ok(None));
    assert_eq!(check_primitive(&Q::one(), &f, &[], &mut m), Ok(false));
    assert_eq!(check_primitive(&Q::zero(), &f, &f, &mut m), Ok(false));
    assert_eq!(
        primitive(&q(5, 1), &f, &mut m),
        Err(MeteredArithmeticError::Arithmetic(
            ArithmeticError::Capacity
        ))
    );
    let invalid = Q::new_raw(1.into(), 0.into());
    assert_eq!(
        primitive(&invalid, &f, &mut m),
        Err(MeteredArithmeticError::Arithmetic(
            ArithmeticError::DivisionByZero
        ))
    );
    let mut m = Arithmetic::new(20).unwrap().with_work_limit(4);
    assert_eq!(
        primitive(&Q::one(), &f, &mut m),
        Err(MeteredArithmeticError::WorkLimitExceeded)
    );
    assert_eq!(
        check_primitive(&Q::one(), &f, &f, &mut m),
        Err(MeteredArithmeticError::WorkLimitExceeded)
    );
}
