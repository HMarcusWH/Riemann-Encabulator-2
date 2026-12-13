//! Shared two-column workload for the version comparison in compare_core.py.
use riemann_encabulator::{
    gram::{rational_weighted_gram, weighted_gram, Gram2, RationalGram2},
    rational::Rational as Q,
};
use std::{fmt::Debug, hint::black_box, time::Instant};

fn measure<T: PartialEq + Debug>(case: &str, count: u32, expected: T, f: impl Fn() -> T) {
    assert_eq!(f(), expected);
    let start = Instant::now();
    for _ in 0..count {
        assert_eq!(black_box(f()), expected);
    }
    println!("{case}\t{count}\t{}", start.elapsed().as_nanos());
}

fn main() {
    // All products and sums fit easily in i64. Each pair uses a common denominator.
    let values = |n, offset| (0i64..1024).map(|k| k % n - offset).collect::<Vec<_>>();
    let w = values(7, 2);
    let a = values(13, 6);
    let other = values(11, 5);
    for (name, b) in [("distinct", &other), ("equal", &a)] {
        let dot = |x: &[i64], y: &[i64]| -> i64 { (0..w.len()).map(|i| w[i] * x[i] * y[i]).sum() };
        let (aa, ab, bb) = (dot(&a, &a), dot(&a, b), dot(b, b));
        let expected = Gram2 {
            aa: aa.into(),
            ab: ab.into(),
            bb: bb.into(),
        };
        measure(&format!("integer-{name}"), 256, expected, || {
            weighted_gram(black_box(&w), black_box(&a), black_box(b)).unwrap()
        });
        let q = |v, d| Q::new(v, d).unwrap();
        let rational = |v: &[i64], d| v.iter().map(|&x| q(x, d)).collect::<Vec<_>>();
        let (w, a, b) = (rational(&w, 3), rational(&a, 5), rational(b, 5));
        let expected = RationalGram2 {
            aa: q(aa, 75),
            ab: q(ab, 75),
            bb: q(bb, 75),
        };
        measure(&format!("rational-{name}"), 8, expected, || {
            rational_weighted_gram(black_box(&w), black_box(&a), black_box(&b)).unwrap()
        });
    }
}
