//! Independent power-sum oracle for a synthetic polynomial secant.
use num_bigint::BigInt as Z;
use num_traits::{One, Signed, Zero};
use riemann_encabulator_arbitrary_precision::secant::action;
use std::time::Instant;

fn main() {
    let mut args = std::env::args().skip(1);
    let mut rows = false;
    let mut repeats = 1u32;
    let mut selected = None;
    const SIZES: [i64; 4] = [257, 1025, 4097, 34423];
    while let Some(flag) = args.next() {
        match flag.as_str() {
            "--rows" => rows = true,
            "--repeat" => repeats = args.next().expect("count").parse().expect("count"),
            "--size" => selected = Some(args.next().expect("size").parse::<i64>().expect("size")),
            _ => panic!("unknown option"),
        }
    }
    assert!((1..=31).contains(&repeats));
    assert!(selected.is_none_or(|n| SIZES.contains(&n)));
    for size in SIZES {
        if selected.is_some_and(|n| n != size) {
            continue;
        }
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
        let mut reference = None;
        for iteration in 0..repeats {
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
                if (&unit * &d[j] * &v[j] * 2i32 - &r.center[j] - &unit * &exact).abs()
                    > r.radius[j]
                {
                    bad += 1;
                }
                worst = worst.max(r.radius[j].clone());
                if rows && iteration == 0 {
                    println!("{i} {exact} {} {}", r.center[j], r.radius[j]);
                }
            }
            assert_eq!(bad, size);
            let checked = review.elapsed();
            if let Some(first) = &reference {
                assert_eq!(first, &r);
            }
            println!(
                "CHECKED {size} {} {} {} {} {bad} {worst}",
                setup.as_nanos(),
                elapsed.as_nanos(),
                checked.as_nanos(),
                r.work
            );
            if iteration == 0 {
                let max_bits = r.center.iter().chain(&r.radius).map(Z::bits).max().unwrap();
                let input_bits = d.iter().chain(&v).chain(&p).map(Z::bits).max().unwrap();
                let vector_bytes = (d.capacity()
                    + v.capacity()
                    + p.capacity()
                    + r.center.capacity()
                    + r.radius.capacity())
                    * std::mem::size_of::<Z>();
                if repeats > 1 {
                    println!("LAYOUT {size} {input_bits} {max_bits} {vector_bytes}");
                }
                reference = Some(r);
            }
        }
    }
}
