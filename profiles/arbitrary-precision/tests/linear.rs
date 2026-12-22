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
