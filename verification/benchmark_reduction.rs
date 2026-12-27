//! Matched reduction replay for run_native_api_benchmarks.py.
#![forbid(unsafe_code)]

use riemann_encabulator_arbitrary_precision::linear::{
    check_reduction, parse_rational, Budget, ReductionCertificate, SparseMatrix,
};
use std::hint::black_box;
use std::time::Instant;

fn timed<T>(f: impl FnOnce() -> T) -> (u128, T) {
    let start = Instant::now();
    let value = black_box(f());
    (start.elapsed().as_nanos(), value)
}

fn reduction(n: usize, dense: bool) {
    // All targets survive. The dense control uses a symmetric Hadamard matrix,
    // so off-diagonal terms cancel. The sparse case leaves them absent.
    let one = parse_rational("1", 64).unwrap();
    let scale = if dense {
        parse_rational(&format!("1/{n}"), 64).unwrap()
    } else {
        one.clone()
    };
    let mut targets = Vec::new();
    let mut duals = Vec::new();
    let mut coordinates = Vec::new();
    for i in 0..n {
        coordinates.push((i, i, one.clone()));
        if dense {
            for j in 0..n {
                let negative = (i & j).count_ones() % 2 == 1;
                targets.push((i, j, if negative { -&one } else { one.clone() }));
                duals.push((i, j, if negative { -&scale } else { scale.clone() }));
            }
        } else {
            targets.push((i, i, one.clone()));
            duals.push((i, i, one.clone()));
        }
    }
    let s = SparseMatrix::new(n, 0, vec![]).unwrap();
    let t = SparseMatrix::new(n, n, targets).unwrap();
    let c = ReductionCertificate {
        selected: (0..n).collect(),
        coefficients: SparseMatrix::new(0, n, vec![]).unwrap(),
        coordinates: SparseMatrix::new(n, n, coordinates).unwrap(),
        duals: SparseMatrix::new(n, n, duals).unwrap(),
    };
    let work = if dense {
        3 * n + n * n * (n + 2)
    } else {
        6 * n
    } as u64;
    let count = if dense { 1 } else { (512 / n).max(1) as u64 };
    let mut budget = Budget::new(work * count);
    let (elapsed, ()) = timed(|| {
        for _ in 0..count {
            let replay = check_reduction(black_box(&s), &t, &c, &mut budget).unwrap();
            assert_eq!(replay.residual_dimension, n);
            assert!(replay.reducible_targets.is_empty());
        }
    });
    assert_eq!(budget.used(), work * count);
    let shape = if dense { "dense" } else { "sparse" };
    println!("reduction-{shape}-{n}\t{count}\t{elapsed}");
}

fn main() {
    for n in [1, 16, 128, 512] {
        reduction(n, false);
    }
    reduction(16, true);
}
