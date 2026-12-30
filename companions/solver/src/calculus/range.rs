//! Small exact rational interval operations. Round only at the declared boundary.
use super::*;

pub(super) type I = (Q, Q);
pub(super) fn pt(x: Q) -> I {
    (x.clone(), x)
}
pub(super) fn sym(x: Q) -> I {
    (-&x, x)
}
pub(super) fn add(a: I, b: I) -> I {
    (a.0 + b.0, a.1 + b.1)
}
pub(super) fn sub(a: I, b: I) -> I {
    (a.0 - b.1, a.1 - b.0)
}
pub(super) fn scale(a: I, c: Q) -> I {
    if c.is_negative() {
        (a.1 * &c, a.0 * c)
    } else {
        (a.0 * &c, a.1 * c)
    }
}
pub(super) fn mul(a: I, b: I) -> I {
    let t = [&a.0 * &b.0, &a.0 * &b.1, &a.1 * &b.0, &a.1 * &b.1];
    (
        t.iter().min().unwrap().clone(),
        t.iter().max().unwrap().clone(),
    )
}
pub(super) fn ln(x: &Q) -> Res<I> {
    super::scale::log(x, 128)
}
pub(super) fn enc(a: &I) -> V {
    if a.0 == a.1 {
        json!(a.0.to_string())
    } else {
        dyadic(&a.0, &a.1, 96)
    }
}
pub(super) fn hi(x: &Q) -> Q {
    let h = int(Z::one() << 96usize);
    (x * &h).ceil() / h
}
pub(super) fn parse(v: &V) -> Res<I> {
    if v.is_array() {
        interval(v)
    } else {
        Ok(pt(q(v)?))
    }
}
