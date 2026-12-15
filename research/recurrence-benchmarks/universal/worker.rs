//! Exact all-state vs one-orbit comparison. Run on a pinned CPU.
use riemann_encabulator_discovery::{discover, replay, samples, Reduction};
use riemann_encabulator_theorems::{conjecture, verify_minimal};
use std::hint::black_box;
use std::io::{self, BufRead};
use std::time::Instant;

fn main() {
    for (idx, line) in io::stdin().lock().lines().enumerate() {
        let line = line.unwrap();
        let mut nums = line.split_whitespace().map(|x| x.parse::<i128>().unwrap());
        let n = usize::try_from(nums.next().unwrap()).unwrap();
        let a: Vec<Vec<_>> = (0..n).map(|_| nums.by_ref().take(n).collect()).collect();
        let c: Vec<_> = nums.by_ref().take(n).collect();
        let x: Vec<_> = nums.by_ref().take(n).collect();
        assert!(nums.next().is_none());
        let y = samples(&a, &c, &x, 2 * n).unwrap();
        // Same universal objective and independent Rust replay for both full-input routes.
        let direct = || -> Reduction {
            let q = discover(black_box(&a), &c).unwrap();
            replay(&a, &c, q.taps()).unwrap()
        };
        let probe = || -> Reduction {
            let informative = samples(black_box(&a), &c, &c, 2 * n).unwrap();
            let q = conjecture(&informative, n).unwrap().unwrap();
            replay(&a, &c, &q).unwrap()
        };
        let supplied = || conjecture(black_box(&y), n).unwrap().unwrap();
        let m = direct();
        assert_eq!(m, probe());
        let q = supplied();
        assert!(verify_minimal(&a, &c, &x, &q).unwrap());
        let fits_all = replay(&a, &c, &q).is_ok();
        let mut times = [Vec::new(), Vec::new(), Vec::new()];
        for round in 0..12 {
            for k in 0..3 {
                let mode = (idx + round + k) % 3;
                let start = Instant::now();
                let ok = match mode {
                    0 => {
                        let v = direct();
                        let dt = start.elapsed().as_nanos();
                        times[mode].push(dt);
                        v == m
                    }
                    1 => {
                        let v = probe();
                        let dt = start.elapsed().as_nanos();
                        times[mode].push(dt);
                        v == m
                    }
                    _ => {
                        let v = supplied();
                        let dt = start.elapsed().as_nanos();
                        times[mode].push(dt);
                        v == q
                    }
                };
                assert!(ok);
            }
        }
        println!(
            r#"{{"universal":{:?},"scalar":{:?},"fits_all":{},"y":{:?},"times_ns":{:?}}}"#,
            m.taps(),
            q,
            fits_all,
            y,
            times
        );
    }
}
