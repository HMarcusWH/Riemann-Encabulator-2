//! Certified linear algebra: agreement with dense exact elimination, adverse
//! controls and the size target for modular rank certificates.

use num_bigint::BigInt;
use num_rational::BigRational;
use num_traits::{One, Zero};
use riemann_encabulator_arbitrary_precision::linear::{
    certify_gap, certify_rank, check_gap, check_rank, check_rank_mod_prime, check_smith,
    check_solve, rank_mod_prime, smith_form, solve, Budget, SolveCertificate, SparseMatrix,
};

/// Deterministic pseudo-random generator (SplitMix64).
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn below(&mut self, n: u64) -> u64 {
        self.next() % n
    }
}

fn sparse(rows: usize, columns: usize, per_row: usize, bound: i64, rng: &mut Rng) -> SparseMatrix {
    let mut entries = Vec::new();
    for i in 0..rows {
        let mut used: Vec<usize> = (0..per_row)
            .map(|_| rng.below(columns as u64) as usize)
            .collect();
        used.sort_unstable();
        used.dedup();
        for j in used {
            let mut v = rng.below(2 * bound as u64 + 1) as i64 - bound;
            if v == 0 {
                v = 1;
            }
            entries.push((i, j, BigRational::from_integer(BigInt::from(v))));
        }
    }
    SparseMatrix::new(rows, columns, entries).unwrap()
}

/// Dense fraction-based rank, as an independent reference for small cases.
fn reference_rank(a: &SparseMatrix) -> usize {
    let mut m = vec![vec![BigRational::zero(); a.columns()]; a.rows()];
    for (i, j, v) in a.entries() {
        m[*i][*j] = v.clone();
    }
    let mut rank = 0;
    for c in 0..a.columns() {
        let Some(p) = (rank..a.rows()).find(|&r| !m[r][c].is_zero()) else {
            continue;
        };
        m.swap(rank, p);
        for r in 0..a.rows() {
            if r != rank && !m[r][c].is_zero() {
                let f = &m[r][c] / &m[rank][c];
                let pivot = m[rank].clone();
                for (x, y) in m[r].iter_mut().zip(&pivot) {
                    *x -= &f * y;
                }
            }
        }
        rank += 1;
    }
    rank
}

#[test]
fn random_ranks_agree_with_dense_elimination() {
    let mut rng = Rng(48);
    for case in 0..40 {
        let (m, n) = (1 + rng.below(18) as usize, 1 + rng.below(18) as usize);
        // Low-rank products exercise kernels and rank-deficient minors.
        let a = if case % 2 == 0 {
            sparse(m, n, 3, 8, &mut rng)
        } else {
            let k = 1 + rng.below(4) as usize;
            let left = sparse(m, k, 2, 3, &mut rng);
            let right = sparse(k, n, 3, 3, &mut rng);
            let mut dense = vec![vec![BigRational::zero(); n]; m];
            for (i, l, x) in left.entries() {
                for (l2, j, y) in right.entries() {
                    if l == l2 {
                        dense[*i][*j] += x * y;
                    }
                }
            }
            SparseMatrix::from_dense(&dense).unwrap()
        };
        let mut budget = Budget::new(1 << 32);
        let c = certify_rank(&a, true, &mut budget).unwrap();
        assert_eq!(c.rank, reference_rank(&a), "case {case}");
        assert_eq!(check_rank(&a, &c, &mut budget), Ok(c.rank));
        if let Some(kernel) = &c.kernel {
            if let Some(first) = kernel.vectors.first() {
                let mut bad = c.clone();
                let column = (0..a.columns()).find(|j| !kernel.free_columns.contains(j));
                if let Some(j) = column {
                    let mut v = first.clone();
                    v[j] += BigRational::one();
                    bad.kernel.as_mut().unwrap().vectors[0] = v;
                    assert!(check_rank(&a, &bad, &mut budget).is_err(), "case {case}");
                }
            }
        }
    }
}

#[test]
fn solve_smith_and_prime_field_controls() {
    let mut rng = Rng(7);
    let a = sparse(12, 9, 3, 5, &mut rng);
    let x: Vec<BigRational> = (0..9)
        .map(|i| BigRational::new(BigInt::from(i as i64 - 4), BigInt::from(1 + i as i64 % 3)))
        .collect();
    let b = a.apply(&x);
    let mut budget = Budget::new(1 << 32);
    let s = solve(&a, &b, &mut budget).unwrap();
    assert!(check_solve(&a, &b, &s, &mut budget).is_ok());
    let mut shifted = b.clone();
    shifted[0] += BigRational::one();
    match solve(&a, &shifted, &mut budget).unwrap() {
        SolveCertificate::Inconsistent(y) => {
            let c = SolveCertificate::Inconsistent(y);
            assert!(check_solve(&a, &shifted, &c, &mut budget).is_ok());
            assert!(check_solve(&a, &b, &c, &mut budget).is_err());
        }
        SolveCertificate::Solution(_) => {
            // Possible only when column 0 of the transpose is redundant; check it anyway.
            assert!(certify_rank(&a, false, &mut budget).unwrap().rank < 12);
        }
    }
    let integer = sparse(7, 6, 3, 9, &mut rng);
    let smith = smith_form(&integer, &mut budget).unwrap();
    assert_eq!(
        check_smith(&integer, &smith, &mut budget),
        Ok(reference_rank(&integer))
    );
    let p = (1u64 << 61) - 1;
    let modular = rank_mod_prime(&integer, p, &mut budget).unwrap();
    assert_eq!(
        check_rank_mod_prime(&integer, &modular, &mut budget),
        Ok(modular.rank)
    );
}

#[test]
fn gap_of_a_kernel_pair() {
    // J has a 6-dimensional kernel; S spans 4 of it.
    let mut rng = Rng(11);
    let j = sparse(4, 10, 5, 4, &mut rng);
    let mut budget = Budget::new(1 << 32);
    let kernel = certify_rank(&j, true, &mut budget)
        .unwrap()
        .kernel
        .unwrap()
        .vectors;
    let combos: Vec<Vec<BigRational>> = (0..4)
        .map(|k| {
            let mut v = vec![BigRational::zero(); 10];
            for (l, z) in kernel.iter().enumerate() {
                let c = BigRational::from_integer(BigInt::from(((k * 7 + l * 3) % 5) as i64 - 2));
                for (x, y) in v.iter_mut().zip(z) {
                    *x += &c * y;
                }
            }
            v
        })
        .collect();
    let s = SparseMatrix::from_columns(10, &combos).unwrap();
    let c = certify_gap(&j, &s, None, &mut budget).unwrap();
    let rank_s = reference_rank(&s);
    assert_eq!(c.gap, kernel.len() - rank_s);
    assert_eq!(check_gap(&j, &s, None, &c, &mut budget).unwrap().0, c.gap);
}

/// The G3 size target: a certified rank of a random sparse 2,000 × 2,000
/// matrix with entries up to 8, checker included, in under 60 s. Run with
/// `cargo test --release -- --ignored`.
#[test]
#[ignore]
fn certified_rank_at_two_thousand() {
    let mut rng = Rng(2000);
    let a = sparse(2000, 2000, 8, 8, &mut rng);
    let start = std::time::Instant::now();
    let mut budget = Budget::new(1 << 40);
    let c = certify_rank(&a, false, &mut budget).unwrap();
    let built = start.elapsed();
    let mut check = Budget::new(1 << 40);
    assert_eq!(check_rank(&a, &c, &mut check), Ok(c.rank));
    let total = start.elapsed();
    println!(
        "rank {} certified in {built:?}; with the check {total:?}",
        c.rank
    );
    assert!(total.as_secs() < 60, "{total:?}");
}

/// The dense column loop that `product_work` replaced (issue #52, U5), kept as an
/// independent comparison. It returns the verdict and the logical charge it made.
fn dense_product_is_zero(
    j: &SparseMatrix,
    s: &SparseMatrix,
    limit: u64,
) -> Result<(bool, u64), ()> {
    let mut used = 0u64;
    for c in 0..s.columns() {
        used += j.nonzeros() as u64 + 1;
        if used > limit {
            return Err(());
        }
        let mut column = vec![BigRational::zero(); s.rows()];
        for (i, k, v) in s.entries() {
            if *k == c {
                column[*i] = v.clone();
            }
        }
        if j.apply(&column).iter().any(|x| !x.is_zero()) {
            return Ok((false, used));
        }
    }
    Ok((true, used))
}

fn rational_matrix(
    rows: usize,
    columns: usize,
    entries: Vec<(usize, usize, BigRational)>,
) -> SparseMatrix {
    let mut entries: Vec<_> = entries.into_iter().filter(|e| !e.2.is_zero()).collect();
    entries.sort_by_key(|e| (e.0, e.1));
    SparseMatrix::new(rows, columns, entries).unwrap()
}

fn r(n: i64, d: i64) -> BigRational {
    BigRational::new(BigInt::from(n), BigInt::from(d))
}

#[test]
fn zero_product_keeps_the_logical_budget_and_agrees_with_the_dense_loop() {
    use riemann_encabulator_arbitrary_precision::linear::product_work;
    let mut rng = Rng(52);
    let mut zero = 0;
    for round in 0..400 {
        let (m, k, n) = (
            1 + rng.below(5) as usize,
            1 + rng.below(5) as usize,
            1 + rng.below(5) as usize,
        );
        let value = |rng: &mut Rng| r(rng.below(7) as i64 - 3, 1 + rng.below(3) as i64);
        let (mut je, mut se) = (Vec::new(), Vec::new());
        if round % 3 == 0 && k >= 2 {
            // J has dependent columns 0 and 1, and S sends every column to e0 + e1.
            for i in 0..m {
                je.push((i, 0, r(1, 1)));
                je.push((i, 1, r(-1, 1)));
            }
            for c in 0..n {
                se.push((0, c, r(1, 1)));
                se.push((1, c, r(1, 1)));
            }
        } else {
            for i in 0..m {
                for c in 0..k {
                    if rng.below(2) == 0 {
                        je.push((i, c, value(&mut rng)));
                    }
                }
            }
            for i in 0..k {
                for c in 0..n {
                    if rng.below(2) == 0 {
                        se.push((i, c, value(&mut rng)));
                    }
                }
            }
        }
        let (j, s) = (rational_matrix(m, k, je), rational_matrix(k, n, se));
        let limit = rng.below(40);
        let mut budget = Budget::new(limit);
        let new = product_work(&j, &s, &mut budget);
        match dense_product_is_zero(&j, &s, limit) {
            Ok((verdict, used)) => {
                let (got, work) = new.unwrap();
                assert_eq!((got, budget.used()), (verdict, used), "round {round}");
                assert!(work.touched <= used, "round {round}");
                zero += verdict as usize;
            }
            Err(()) => assert!(new.is_err(), "round {round}: the dense loop refused"),
        }
    }
    assert!(zero > 60, "{zero} zero products");
}

#[test]
fn zero_product_edge_cases() {
    use riemann_encabulator_arbitrary_precision::linear::product_work;
    let run = |j: &SparseMatrix, s: &SparseMatrix| {
        product_work(j, s, &mut Budget::new(u64::MAX)).map(|x| x.0)
    };
    // Partial sums grow to 1,999 and cancel only at the last of 2,000 terms.
    let n = 2000;
    let j = rational_matrix(1, n, (0..n).map(|k| (0, k, r(1, 1))).collect());
    let chain = |last: BigRational| {
        let mut e: Vec<_> = (0..n - 1).map(|k| (k, 0, r(1, 1))).collect();
        e.push((n - 1, 0, last));
        rational_matrix(n, 1, e)
    };
    assert_eq!(run(&j, &chain(r(-(n as i64 - 1), 1))), Ok(true));
    assert_eq!(run(&j, &chain(r(-(2 * n as i64 - 3), 2))), Ok(false));
    let (_, work) = product_work(
        &j,
        &chain(r(-(n as i64 - 1), 1)),
        &mut Budget::new(u64::MAX),
    )
    .unwrap();
    assert_eq!(
        (work.construction, work.touched, work.live),
        (4000, 2000, 1)
    );
    // Empty rows, empty columns and zero dimensions.
    assert_eq!(
        run(
            &rational_matrix(0, 3, vec![]),
            &rational_matrix(3, 2, vec![(0, 0, r(1, 1))])
        ),
        Ok(true)
    );
    assert_eq!(
        run(
            &rational_matrix(2, 0, vec![]),
            &rational_matrix(0, 4, vec![])
        ),
        Ok(true)
    );
    assert_eq!(
        run(
            &rational_matrix(3, 2, vec![(2, 1, r(5, 1))]),
            &rational_matrix(2, 0, vec![])
        ),
        Ok(true)
    );
    // Mismatched shapes are refused as input, not decided.
    assert!(run(
        &rational_matrix(2, 3, vec![]),
        &rational_matrix(2, 2, vec![])
    )
    .is_err());
}

/// Product check only, J = [I I] and S = [I; -I]; medians of three.
/// `cargo test --release --all-features --test linear -- --ignored --nocapture zero_product_timing`
#[test]
#[ignore]
fn zero_product_timing() {
    use riemann_encabulator_arbitrary_precision::linear::product_work;
    use std::time::Instant;
    println!("| n | dense loop (ms) | indexed (ms) | products formed | logical charge |");
    println!("| ---: | ---: | ---: | ---: | ---: |");
    for n in [120usize, 240, 480] {
        let j = rational_matrix(
            n,
            2 * n,
            (0..n)
                .flat_map(|i| [(i, i, r(1, 1)), (i, n + i, r(1, 1))])
                .collect(),
        );
        let s = rational_matrix(
            2 * n,
            n,
            (0..n)
                .flat_map(|i| [(i, i, r(1, 1)), (n + i, i, r(-1, 1))])
                .collect(),
        );
        let median = |f: &dyn Fn() -> bool| {
            let mut t: Vec<f64> = (0..3)
                .map(|_| {
                    let start = Instant::now();
                    assert!(f());
                    start.elapsed().as_secs_f64() * 1e3
                })
                .collect();
            t.sort_by(f64::total_cmp);
            t[1]
        };
        let dense = median(&|| dense_product_is_zero(&j, &s, u64::MAX).unwrap().0);
        let indexed = median(&|| product_work(&j, &s, &mut Budget::new(u64::MAX)).unwrap().0);
        let mut budget = Budget::new(u64::MAX);
        let (_, work) = product_work(&j, &s, &mut budget).unwrap();
        println!(
            "| {n} | {dense:.3} | {indexed:.3} | {} | {} |",
            work.touched,
            budget.used()
        );
    }
}

#[test]
fn narrow_batch_matches_full_elimination_and_refusals() {
    use riemann_encabulator_arbitrary_precision::linear::{
        certify_reduction_shared, check_reduction, LinearError,
    };
    let mut rng = Rng(159);
    for case in 0..24 {
        // Leave the bottom two rows outside S. Some targets are pivots,
        // others need the selected-column back substitution. The profiled
        // route keeps full Gauss–Jordan elimination for live-fill counts.
        let mut entries = Vec::new();
        for i in 0..12 {
            for j in i..45 {
                if j == i || rng.below(12) <= case % 6 {
                    let v = if case == 0 && i == 0 && j == 0 {
                        // This pivot disappears at the first prime.
                        r(2_147_483_647, 1)
                    } else {
                        r(rng.below(4) as i64 + 1, rng.below(3) as i64 + 1)
                    };
                    entries.push((i, j, v));
                }
            }
        }
        let s = rational_matrix(14, 45, entries);
        let mut targets = sparse(12, 4, 3, 5, &mut rng).entries().to_vec();
        targets.extend([(12, 0, r(1, 1)), (12, 2, r(2, 1)), (13, 1, r(1, 1))]);
        let t = rational_matrix(14, 4, targets);
        let mut fast = Budget::new(1 << 40);
        let mut reference = Budget::profiled(1 << 40);
        let c = certify_reduction_shared(&s, &t, &mut fast).unwrap();
        let other = certify_reduction_shared(&s, &t, &mut reference).unwrap();
        assert_eq!(c, other, "case {case}");
        assert_eq!(c.selected, [0, 1]);
        assert_eq!(fast.used(), reference.used());
        let limit = fast.used() - 1;
        for mut tight in [Budget::new(limit), Budget::profiled(limit)] {
            assert_eq!(
                certify_reduction_shared(&s, &t, &mut tight),
                Err(LinearError::WorkLimit)
            );
        }
        // The extra row is essential even though the span of S ignores it.
        let mut changed = t.entries().to_vec();
        changed.push((13, 3, r(1, 3)));
        let wrong = rational_matrix(14, 4, changed);
        assert!(matches!(
            check_reduction(&s, &wrong, &c, &mut fast),
            Err(LinearError::Rejected(_))
        ));
    }
}

#[test]
fn sparse_pivots_preserve_kernel_and_catch_changes() {
    let a = rational_matrix(
        4,
        40,
        vec![
            (0, 1, r(1, 1)),
            (0, 39, r(-1, 1)),
            (1, 0, r(1, 1)),
            (1, 1, r(1, 1)),
            (2, 0, r(-3, 1)),
            (2, 38, r(1, 1)),
            (3, 2, r(1, 1)),
            (3, 39, r(-2, 1)),
        ],
    );
    for p in [2, (1 << 31) - 1, (1 << 61) - 1] {
        let mut budget = Budget::profiled(1 << 25);
        let mut k = rank_mod_prime(&a, p, &mut budget).unwrap();
        assert_eq!(check_rank_mod_prime(&a, &k, &mut budget), Ok(4));
        assert_eq!(
            budget.elimination_stats().unwrap().peak_matrix_bytes,
            4 * 40 * 8
        );
        let slot = &mut k.kernel[0][k.minor_columns[0]];
        *slot = (*slot + 1) % p;
        assert!(check_rank_mod_prime(&a, &k, &mut budget).is_err());
    }
}

#[test]
fn sparse_products_mix_integers_and_fractions_without_narrowing() {
    use riemann_encabulator_arbitrary_precision::linear::matrix::integer_vector;
    let huge = BigRational::from_integer((BigInt::one() << 257usize) + 1);
    let data = vec![
        vec![huge.clone(), -huge.clone(), r(1, 3)],
        vec![r(-5, 6), r(3, 1), r(4, 1)],
    ];
    let a = SparseMatrix::from_dense(&data).unwrap();
    let x = [huge.clone(), huge.clone(), r(-7, 1)];
    let y = [r(5, 1), r(-7, 1)];
    assert_eq!(a.apply(&x), [r(-7, 3), r(13, 6) * &huge - r(28, 1)]);
    let expected: Vec<_> = (0..3)
        .map(|i| &data[0][i] * &y[0] + &data[1][i] * &y[1])
        .collect();
    assert_eq!(a.apply_left(&y), expected);
    let (rows, scales) = a.integer_rows();
    assert_eq!(scales, [3.into(), 6.into()]);
    for (i, row) in data.iter().enumerate() {
        let (ints, d) = integer_vector(row);
        assert_eq!(d, scales[i]);
        for (j, v) in &rows[i] {
            assert_eq!(*v, ints[*j]);
            assert_eq!(BigRational::new(v.clone(), d.clone()), row[*j]);
        }
    }
}
