//! Offline Rust library timers. Inputs come from run_native_api_benchmarks.py.
#![forbid(unsafe_code)]

use encabulator_proof_verifier::{canonical_bytes, default_policy, optimum_policy, verify, Status};
use riemann_encabulator_arbitrary_precision::{ratio::discover_ratio, Arithmetic};
use riemann_encabulator_finite_combinatorics::mobius::SignedPrefixPlan;
use riemann_encabulator_theorems::{conjecture, screened_conjecture, Route};
use std::fs;
use std::hint::black_box;
use std::path::Path;
use std::time::Instant;

include!(env!("RATIO_SOURCE"));

fn timed<T>(f: impl FnOnce() -> T) -> (u128, T) {
    let start = Instant::now();
    let value = black_box(f());
    (start.elapsed().as_nanos(), value)
}

fn filters(path: &Path) {
    let source: Vec<i64> = fs::read_to_string(path.join("cells.txt"))
        .unwrap()
        .split_ascii_whitespace()
        .map(|s| s.parse().unwrap())
        .collect();
    assert_eq!(source.len(), 4096);
    let policy = canonical_bytes(&optimum_policy()).unwrap();
    let default = canonical_bytes(&default_policy()).unwrap();
    // Populate the verifier's lazy registry before timing any size.
    verify(
        &fs::read(path.join("16.proof.json")).unwrap(),
        &fs::read(path.join("16.goal.json")).unwrap(),
        &policy,
    )
    .unwrap();
    for power in 4..=12 {
        let n = 1 << power;
        let plan = SignedPrefixPlan::new(n, 9, 8).unwrap();
        let mut sieve = vec![0; plan.sieve_len()];
        let mut cells = vec![0; n];
        let (ns, ()) = timed(|| plan.fill(&mut sieve, &mut cells).unwrap());
        assert_eq!(cells, source[..n]);
        println!("mobius-{n}\t1\t{ns}");

        // Use the independent packet, never the just-computed signed cells.
        let read = |key| fs::read(path.join(format!("{n}.{key}.json"))).unwrap();
        let proof = read("proof");
        let goal = read("goal");
        let (ns, receipt) = timed(|| verify(&proof, &goal, &policy).unwrap());
        assert_eq!(receipt["status"], "established");
        assert_eq!(canonical_bytes(&receipt["statement"]).unwrap(), goal);
        println!("filter-policy-{n}\t1\t{ns}");
        // All four negative controls must fail for the intended reason.
        for (p, g, rules) in [
            (&proof, &goal, &default),
            (&proof, &read("changed"), &policy),
            (&read("bad0"), &goal, &policy),
            (&read("bad1"), &goal, &policy),
        ] {
            assert_eq!(verify(p, g, rules).unwrap_err().status, Status::Rejected);
        }
    }
}

fn ratios() {
    let mut fit = 0;
    let mut forecast = 0;
    assert_eq!(RATIO_INPUTS.lines().count(), 107);
    for line in RATIO_INPUTS.lines() {
        let mut terms = line.split_ascii_whitespace();
        let mut work = Arithmetic::new(16384).unwrap().with_work_limit(1_000_000);
        let train: Vec<_> = terms
            .by_ref()
            .take(32)
            .map(|s| work.parse_integer(s).unwrap())
            .collect();
        let (dt, law) = timed(|| discover_ratio(&train, &mut work).unwrap().unwrap());
        fit += dt;
        // Form every forecast before reading any held-out terms.
        let mut values = Vec::with_capacity(49);
        values.push(train[31].clone());
        let (dt, ()) = timed(|| {
            for n in 31..79 {
                let next = law.next(n, values.last().unwrap(), &mut work).unwrap();
                assert!(next.is_integer());
                values.push(next.to_integer());
            }
        });
        forecast += dt;
        for value in &values[1..] {
            assert_eq!(value.to_string(), terms.next().unwrap());
        }
        assert!(terms.next().is_none());
    }
    println!("ratio-fit\t107\t{fit}");
    println!("ratio-next\t5136\t{forecast}");
}

fn screening(reverse: bool) {
    // Same mixed cache and exhaustive ternary inputs as the screen integration test.
    let saved: &[&[i128]] = &[
        &[1],
        &[0, 1],
        &[-1, 1],
        &[1, 0, 1],
        &[0, -1, 1],
        &[-1, 0, 0, 1],
    ];
    let prefixes: Vec<_> = (0..729)
        .map(|mut id| {
            let mut x = [0i128; 6];
            for v in &mut x {
                *v = id % 3 - 1;
                id /= 3;
            }
            x
        })
        .collect();
    let direct = || {
        timed(|| {
            prefixes
                .iter()
                .map(|x| conjecture(x, 3).unwrap())
                .collect::<Vec<_>>()
        })
    };
    let screened = || {
        timed(|| {
            prefixes
                .iter()
                .map(|x| screened_conjecture(x, saved.iter().copied(), 1, 3).unwrap())
                .collect::<Vec<_>>()
        })
    };
    let ((a, expected), (b, actual)) = if reverse {
        let y = screened();
        (direct(), y)
    } else {
        (direct(), screened())
    };
    let mut routes = [0; 4];
    for (got, want) in actual.into_iter().zip(expected) {
        routes[match got.as_ref().map(|v| v.route) {
            Some(Route::Stored(_)) => 0,
            Some(Route::Bounded) => 1,
            Some(Route::Fallback) => 2,
            None => 3,
        }] += 1;
        assert_eq!(got.map(|v| v.taps), want);
    }
    assert_eq!(routes, [35, 2, 406, 286]);
    println!("direct\t729\t{a}");
    println!("screened\t729\t{b}");
}

fn main() {
    let mut args = std::env::args_os().skip(1);
    filters(Path::new(&args.next().unwrap()));
    ratios();
    screening(args.next().unwrap() == "reverse");
}
