//! Independent power-sum oracle for a synthetic polynomial secant.
use num_bigint::BigInt as Z;
use num_traits::{One, Signed, Zero};
use riemann_encabulator_arbitrary_precision::secant::action;
use std::time::Instant;

fn main() {
    let rows = std::env::args().any(|a| a == "--rows");
    for size in [257, 1025, 4097, 34423] {
        let start = Instant::now();
        let k: i64 = size / 2;
        let xs = -k..=k;
        let v: Vec<_> = xs
            .clone()
            .map(|i| Z::from((37 * i * i + 17 * i + 1).rem_euclid(101) - 50))
            .collect();
        let d: Vec<_> = xs.clone().map(|i| Z::from(3 * i * i + 4)).collect();
        let p: Vec<_> = xs.clone().map(|i| Z::from(i.pow(3) + 3 * i)).collect();
        let power = |order| xs.clone().zip(&v).map(|(i, x)| i.pow(order) * x).sum::<Z>();
        let (s0, s1, s2) = (power(0), power(1), power(2));
        let setup = start.elapsed();
        let run = Instant::now();
        let r = action(&d, &p, &v, 128, 65536, 1_000_000_000).unwrap();
        let elapsed = run.elapsed();
        let review = Instant::now();
        let unit = Z::one() << 128usize;
        let mut bad = 0;
        let mut worst = Z::zero();
        for (j, i) in xs.clone().enumerate() {
            let exact = (i * i + 3) * &s0 + i * &s1 + &s2 + &v[j];
            if size == 257 {
                let dense = xs
                    .clone()
                    .zip(&v)
                    .map(|(l, x)| (i * i + i * l + l * l + 3 + i64::from(i == l)) * x)
                    .sum::<Z>();
                assert_eq!(dense, exact);
            }
            assert!(
                (&r.center[j] - &unit * &exact).abs() <= r.radius[j] && &r.radius[j] * 2 < unit
            );
            if (&unit * &d[j] * &v[j] * 2i32 - &r.center[j] - &unit * &exact).abs() > r.radius[j] {
                bad += 1;
            }
            worst = worst.max(r.radius[j].clone());
            if rows {
                println!("{i} {exact} {} {}", r.center[j], r.radius[j]);
            }
        }
        assert_eq!(bad, size);
        println!(
            "CHECKED {size} {} {} {} {} {bad} {worst}",
            setup.as_nanos(),
            elapsed.as_nanos(),
            review.elapsed().as_nanos(),
            r.work
        );
    }
}
