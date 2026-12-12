//! Compare the fused kernels with independent public bilinear evaluations.
use riemann_encabulator::{
    gram::{
        rational_weighted_gram, rational_weighted_inner_product, weighted_gram,
        weighted_inner_product, Gram2, RationalGram2,
    },
    rational::Rational as Q,
    Error,
};

fn reference(w: &[i64], a: &[i64], b: &[i64]) -> Result<Gram2, Error> {
    Ok(Gram2 {
        aa: weighted_inner_product(w, a, a)?,
        ab: weighted_inner_product(w, a, b)?,
        bb: weighted_inner_product(w, b, b)?,
    })
}

fn rational_reference(w: &[Q], a: &[Q], b: &[Q]) -> Result<RationalGram2, Error> {
    Ok(RationalGram2 {
        aa: rational_weighted_inner_product(w, a, a)?,
        ab: rational_weighted_inner_product(w, a, b)?,
        bb: rational_weighted_inner_product(w, b, b)?,
    })
}

#[test]
fn signed_schedules_match_at_both_capacity_boundaries() {
    let edge = [i64::MIN, -9, -1, 0, 1, 9, i64::MAX];
    for &w in &edge {
        for &a in &edge {
            for &b in &edge {
                let (weights, x, y) = ([w, 0, -1, 1], [a, b, 7, 7], [b, a, 11, 11]);
                assert_eq!(weighted_gram(&weights, &x, &y), reference(&weights, &x, &y));
                for d in [1, 3, i64::MAX] {
                    let r = |v| Q::new(v, d).unwrap();
                    let (u, v, t) = (weights.map(r), x.map(r), y.map(r));
                    assert_eq!(
                        rational_weighted_gram(&u, &v, &t),
                        rational_reference(&u, &v, &t)
                    );
                }
            }
        }
    }
}

#[test]
fn zero_weight_does_not_hide_rational_overflow() {
    let invalid = weighted_gram(&[i64::MAX], &[i64::MAX], &[]);
    assert_eq!(invalid, Err(Error::Overflow));
    assert_eq!(invalid, reference(&[i64::MAX], &[i64::MAX], &[]));
    let max = Q::new(i64::MAX, 1).unwrap();
    assert_eq!(
        rational_weighted_gram(&[Q::ZERO], &[max], &[max]),
        Err(Error::Overflow)
    );
    assert_eq!(
        weighted_gram(&[0], &[i64::MAX], &[i64::MIN]),
        Ok(Gram2 {
            aa: 0,
            ab: 0,
            bb: 0
        })
    );
    // Cancellation after a failed addition cannot recover that operation.
    let a = [i64::MIN; 4];
    assert_eq!(weighted_gram(&[1, 1, -1, -1], &a, &a), Err(Error::Overflow));
    assert_eq!(
        weighted_gram(&[1, -1, 1, -1], &a, &a),
        reference(&[1, -1, 1, -1], &a, &a)
    );
    assert_eq!(
        weighted_gram(&[0], &[0], &[]),
        Err(Error::DimensionMismatch)
    );
    assert_eq!(
        rational_weighted_gram(&[max], &[max], &[]),
        Err(Error::DimensionMismatch)
    );
}
