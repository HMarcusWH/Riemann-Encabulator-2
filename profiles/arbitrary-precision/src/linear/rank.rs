//! Certified rank, kernel and solutions over the rationals, and their checkers.

use super::echelon::{
    continue_rank, echelon, minor_determinant, rational_echelon, IntegerRows, ModMatrix,
    RationalEchelon,
};
use super::field::{is_prime, Field, Primes};
use super::matrix::{integer_vector, SparseMatrix};
use super::{Budget, LinearError};
use num_bigint::BigInt;
use num_rational::BigRational;
use num_traits::{One, Zero};

/// A basis of the right kernel with an identity block on `free_columns`:
/// vector k has 1 at `free_columns[k]` and 0 at every other free column.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct KernelBasis {
    pub free_columns: Vec<usize>,
    pub vectors: Vec<Vec<BigRational>>,
}

/// Rank r over ℚ. The minor proves rank ≥ r because its determinant is
/// nonzero modulo the prime. The kernel basis proves rank ≤ r; it is
/// required unless r equals the smaller dimension.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RankCertificate {
    pub rank: usize,
    pub prime: u64,
    pub minor_rows: Vec<usize>,
    pub minor_columns: Vec<usize>,
    pub kernel: Option<KernelBasis>,
}

impl RankCertificate {
    pub(super) fn kernel_vectors(&self) -> &[Vec<BigRational>] {
        self.kernel
            .as_ref()
            .map(|k| k.vectors.as_slice())
            .unwrap_or_default()
    }
}

/// An exact solution of Ax = b, or y with yᵀA = 0 and yᵀb = 1.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum SolveCertificate {
    Solution(Vec<BigRational>),
    Inconsistent(Vec<BigRational>),
}

// Limit the backing arrays themselves, independently of the arithmetic
// budget. Variable-length BigInt limbs are additional. In particular, a
// wide zero matrix uses no pivot work but its dense identity basis is large.
const MAX_ARRAY_BYTES: usize = 256 << 20;

fn kernel_cells<T>(columns: usize, nullity: usize) -> Result<u64, LinearError> {
    let cells = columns.checked_mul(nullity).ok_or(LinearError::WorkLimit)?;
    let metadata = nullity
        .checked_mul(size_of::<Vec<T>>() + size_of::<usize>())
        .ok_or(LinearError::WorkLimit)?;
    let bytes = cells
        .checked_mul(size_of::<T>())
        .and_then(|n| n.checked_add(metadata))
        .ok_or(LinearError::WorkLimit)?;
    if bytes > MAX_ARRAY_BYTES {
        return Err(LinearError::WorkLimit);
    }
    Ok(cells as u64)
}

fn reserve_rank(m: usize, n: usize, budget: &Budget) -> Result<(), LinearError> {
    let cells = m.checked_mul(n).ok_or(LinearError::WorkLimit)?;
    if cells > MAX_ARRAY_BYTES / size_of::<u64>()
        || m > MAX_ARRAY_BYTES / size_of::<Vec<(usize, BigInt)>>()
    {
        return Err(LinearError::WorkLimit);
    }
    budget.reserve(
        (cells as u64)
            .checked_mul(m.min(n) as u64)
            .ok_or(LinearError::WorkLimit)?,
    )
}

fn kernel_from(e: &RationalEchelon, columns: usize) -> KernelBasis {
    let vectors = e
        .free_columns
        .iter()
        .enumerate()
        .map(|(k, &f)| {
            let mut v = vec![BigRational::zero(); columns];
            v[f] = BigRational::one();
            for (i, &c) in e.pivot_columns.iter().enumerate() {
                v[c] = -e.values[i][k].clone();
            }
            v
        })
        .collect();
    KernelBasis {
        free_columns: e.free_columns.clone(),
        vectors,
    }
}

/// Check Av = 0 for one vector, using the integer row scaling.
fn annihilates(
    rows: &IntegerRows,
    v: &[BigRational],
    budget: &mut Budget,
) -> Result<bool, LinearError> {
    let (ints, _) = integer_vector(v);
    for row in rows {
        budget.charge(row.len() as u64)?;
        let mut sum = BigInt::zero();
        for (j, a) in row {
            if !ints[*j].is_zero() {
                sum += a * &ints[*j];
            }
        }
        if !sum.is_zero() {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Compute the rank with a certificate. With `with_kernel`, always include
/// the kernel basis, even when the rank is maximal.
/// The modular matrix and dense kernel backing arrays each have a 256 MiB
/// limit. Each kernel entry consumes one work unit before construction.
pub fn certify_rank(
    a: &SparseMatrix,
    with_kernel: bool,
    budget: &mut Budget,
) -> Result<RankCertificate, LinearError> {
    let (m, n) = (a.rows(), a.columns());
    reserve_rank(m, n, budget)?;
    if with_kernel {
        budget.reserve(kernel_cells::<BigRational>(n, n.saturating_sub(m))?)?;
    }
    let (rows, _) = a.integer_rows();
    let field = Primes::new().next().expect("primes below 2^31");
    let first = echelon(ModMatrix::reduce(&rows, n, field), field, false, budget)?;
    if first.rank() == m.min(n) && !(with_kernel && first.rank() < n) {
        return Ok(RankCertificate {
            rank: first.rank(),
            prime: field.modulus(),
            minor_rows: first.pivot_rows,
            minor_columns: first.pivot_columns,
            kernel: with_kernel.then(|| KernelBasis {
                free_columns: Vec::new(),
                vectors: Vec::new(),
            }),
        });
    }
    budget.reserve(kernel_cells::<BigRational>(n, n - first.rank())?)?;
    let mut checked_kernel = None;
    let mut accept = |e: &RationalEchelon, budget: &mut Budget| -> Result<bool, LinearError> {
        budget.charge(kernel_cells::<BigRational>(n, e.free_columns.len())?)?;
        let kernel = kernel_from(e, n);
        for v in &kernel.vectors {
            if !annihilates(&rows, v, budget)? {
                return Ok(false);
            }
        }
        checked_kernel = Some(kernel);
        Ok(true)
    };
    let e = continue_rank(&rows, n, first, budget, &mut accept)?;
    Ok(RankCertificate {
        rank: e.pivot_columns.len(),
        prime: e.field.modulus(),
        minor_rows: e.pivot_rows,
        minor_columns: e.pivot_columns,
        kernel: checked_kernel,
    })
}

/// A certified basis of the right kernel.
pub fn certify_kernel(
    a: &SparseMatrix,
    budget: &mut Budget,
) -> Result<RankCertificate, LinearError> {
    certify_rank(a, true, budget)
}

fn distinct_in_range(indices: &[usize], bound: usize) -> bool {
    if indices.is_empty() {
        return true;
    }
    let mut seen = vec![false; bound];
    indices
        .iter()
        .all(|&i| i < bound && !std::mem::replace(&mut seen[i], true))
}

/// Replay a rank certificate against the matrix. Returns the certified rank.
pub fn check_rank(
    a: &SparseMatrix,
    certificate: &RankCertificate,
    budget: &mut Budget,
) -> Result<usize, LinearError> {
    let (m, n) = (a.rows(), a.columns());
    let r = certificate.rank;
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    if certificate.minor_rows.len() != r || certificate.minor_columns.len() != r {
        return reject("the minor must be rank by rank");
    }
    if !distinct_in_range(&certificate.minor_rows, m)
        || !distinct_in_range(&certificate.minor_columns, n)
    {
        return reject("minor indices must be distinct and inside the matrix");
    }
    if !is_prime(certificate.prime) {
        return reject("the modulus is not prime");
    }
    let field = Field::new(certificate.prime)
        .ok_or_else(|| LinearError::Rejected("unsupported modulus".into()))?;
    let (rows, _) = a.integer_rows();
    if minor_determinant(
        &rows,
        &certificate.minor_rows,
        &certificate.minor_columns,
        field,
        budget,
    )? == 0
    {
        return reject("the minor is singular modulo the prime");
    }
    let needs_kernel = r < m.min(n);
    match &certificate.kernel {
        None if needs_kernel => reject("a kernel basis is required below full rank"),
        None => Ok(r),
        Some(kernel) => {
            check_kernel_shape(kernel, n, n - r)?;
            for v in &kernel.vectors {
                if !annihilates(&rows, v, budget)? {
                    return reject("a kernel vector is not annihilated");
                }
            }
            Ok(r)
        }
    }
}

/// The identity block makes the vectors independent, so they span a
/// subspace of the kernel of the stated dimension.
pub(crate) fn check_kernel_shape(
    kernel: &KernelBasis,
    columns: usize,
    dimension: usize,
) -> Result<(), LinearError> {
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    if kernel.free_columns.len() != dimension || kernel.vectors.len() != dimension {
        return reject("the kernel basis has the wrong dimension");
    }
    if !distinct_in_range(&kernel.free_columns, columns) {
        return reject("free columns must be distinct and inside the matrix");
    }
    for (k, v) in kernel.vectors.iter().enumerate() {
        if v.len() != columns {
            return reject("a kernel vector has the wrong length");
        }
        for (l, &f) in kernel.free_columns.iter().enumerate() {
            let expected = if k == l {
                BigRational::one()
            } else {
                BigRational::zero()
            };
            if v[f] != expected {
                return reject("kernel vectors lack the identity block on the free columns");
            }
        }
    }
    Ok(())
}

/// Solve Ax = b over ℚ, or return a certified inconsistency witness.
pub fn solve(
    a: &SparseMatrix,
    b: &[BigRational],
    budget: &mut Budget,
) -> Result<SolveCertificate, LinearError> {
    if b.len() != a.rows() {
        return Err(LinearError::InvalidMatrix(
            "right-hand side has the wrong length",
        ));
    }
    budget.reserve(
        a.rows() as u64 * (a.columns() as u64 + 1) * a.rows().min(a.columns() + 1) as u64,
    )?;
    let augmented = a.append_columns(&[b.to_vec()])?;
    let n = a.columns();
    let (rows, _) = augmented.integer_rows();
    let mut found: Option<SolveCertificate> = None;
    let mut accept = |e: &RationalEchelon, budget: &mut Budget| -> Result<bool, LinearError> {
        if e.pivot_columns.last() == Some(&n) {
            // b looks independent of the columns. Certify with a left witness.
            let Ok(y) = left_witness(&augmented, budget) else {
                return Ok(false);
            };
            if check_solve(a, b, &SolveCertificate::Inconsistent(y.clone()), budget).is_ok() {
                found = Some(SolveCertificate::Inconsistent(y));
                return Ok(true);
            }
            return Ok(false);
        }
        let k = e
            .free_columns
            .iter()
            .position(|&f| f == n)
            .expect("rhs column is free");
        let mut x = vec![BigRational::zero(); n];
        for (i, &c) in e.pivot_columns.iter().enumerate() {
            x[c] = e.values[i][k].clone();
        }
        if check_solve(a, b, &SolveCertificate::Solution(x.clone()), budget).is_ok() {
            found = Some(SolveCertificate::Solution(x));
            return Ok(true);
        }
        Ok(false)
    };
    rational_echelon(&rows, n + 1, budget, &mut accept)?;
    found.ok_or(LinearError::WorkLimit)
}

/// y with yᵀ[A | b] = (0, …, 0, 1), from the transposed consistent system.
fn left_witness(
    augmented: &SparseMatrix,
    budget: &mut Budget,
) -> Result<Vec<BigRational>, LinearError> {
    let t = augmented.transpose();
    let mut e = vec![BigRational::zero(); t.rows()];
    *e.last_mut().expect("augmented column") = BigRational::one();
    let system = t.append_columns(&[e.clone()])?;
    let m = t.columns();
    let (rows, _) = system.integer_rows();
    let mut found = None;
    let mut accept = |c: &RationalEchelon, _: &mut Budget| -> Result<bool, LinearError> {
        if c.pivot_columns.last() == Some(&m) {
            return Ok(false);
        }
        let k = c
            .free_columns
            .iter()
            .position(|&f| f == m)
            .expect("rhs column is free");
        let mut y = vec![BigRational::zero(); m];
        for (i, &col) in c.pivot_columns.iter().enumerate() {
            y[col] = c.values[i][k].clone();
        }
        if t.apply(&y) == e {
            found = Some(y);
            return Ok(true);
        }
        Ok(false)
    };
    rational_echelon(&rows, m + 1, budget, &mut accept)?;
    found.ok_or(LinearError::WorkLimit)
}

/// Replay a solution or an inconsistency witness exactly.
pub fn check_solve(
    a: &SparseMatrix,
    b: &[BigRational],
    certificate: &SolveCertificate,
    budget: &mut Budget,
) -> Result<(), LinearError> {
    budget.charge(a.nonzeros() as u64 + a.rows() as u64)?;
    match certificate {
        SolveCertificate::Solution(x) => {
            if x.len() != a.columns() || b.len() != a.rows() || a.apply(x) != b {
                return Err(LinearError::Rejected("Ax differs from b".into()));
            }
        }
        SolveCertificate::Inconsistent(y) => {
            if y.len() != a.rows() || b.len() != a.rows() {
                return Err(LinearError::Rejected(
                    "the witness has the wrong length".into(),
                ));
            }
            if a.apply_left(y).iter().any(|v| !v.is_zero()) {
                return Err(LinearError::Rejected("yᵀA is not zero".into()));
            }
            let pairing: BigRational = y.iter().zip(b).map(|(u, v)| u * v).sum();
            if pairing.is_zero() {
                return Err(LinearError::Rejected("yᵀb is zero".into()));
            }
        }
    }
    Ok(())
}

/// Rank and kernel over the prime field 𝔽ₚ, for a prime p below 2⁶³.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ModularRank {
    pub prime: u64,
    pub rank: usize,
    pub minor_rows: Vec<usize>,
    pub minor_columns: Vec<usize>,
    pub free_columns: Vec<usize>,
    /// Kernel vectors over 𝔽ₚ as residues in [0, p), with the identity block.
    pub kernel: Vec<Vec<u64>>,
}

/// Rational entries reduced modulo p; fails when p divides a denominator.
fn modular_rows(a: &SparseMatrix, field: Field) -> Result<Vec<Vec<(usize, BigInt)>>, LinearError> {
    let mut rows = vec![Vec::new(); a.rows()];
    for (i, j, v) in a.entries() {
        let r = field
            .ratio(v.numer(), v.denom())
            .ok_or(LinearError::InvalidMatrix(
                "the prime divides an entry's denominator",
            ))?;
        if r != 0 {
            rows[*i].push((*j, BigInt::from(r)));
        }
    }
    Ok(rows)
}

/// Rank, minor and kernel basis over 𝔽ₚ.
pub fn rank_mod_prime(
    a: &SparseMatrix,
    prime: u64,
    budget: &mut Budget,
) -> Result<ModularRank, LinearError> {
    let field = Field::new(prime).ok_or(LinearError::NotPrime)?;
    let n = a.columns();
    reserve_rank(a.rows(), n, budget)?;
    budget.reserve(kernel_cells::<u64>(n, n.saturating_sub(a.rows()))?)?;
    let rows = modular_rows(a, field)?;
    let e = echelon(ModMatrix::reduce(&rows, n, field), field, true, budget)?;
    budget.charge(kernel_cells::<u64>(n, n - e.rank())?)?;
    let mut is_pivot = vec![false; n];
    for &c in &e.pivot_columns {
        is_pivot[c] = true;
    }
    let free_columns: Vec<usize> = (0..n).filter(|&c| !is_pivot[c]).collect();
    let kernel = free_columns
        .iter()
        .map(|&f| {
            let mut v = vec![0; n];
            v[f] = 1;
            for (i, &c) in e.pivot_columns.iter().enumerate() {
                v[c] = field.neg(e.reduced.row(i)[f]);
            }
            v
        })
        .collect();
    Ok(ModularRank {
        prime,
        rank: e.rank(),
        minor_rows: e.pivot_rows,
        minor_columns: e.pivot_columns,
        free_columns,
        kernel,
    })
}

/// Replay a rank certificate over 𝔽ₚ.
pub fn check_rank_mod_prime(
    a: &SparseMatrix,
    certificate: &ModularRank,
    budget: &mut Budget,
) -> Result<usize, LinearError> {
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    let field = Field::new(certificate.prime).ok_or(LinearError::NotPrime)?;
    let (m, n) = (a.rows(), a.columns());
    let r = certificate.rank;
    if certificate.minor_rows.len() != r
        || certificate.minor_columns.len() != r
        || !distinct_in_range(&certificate.minor_rows, m)
        || !distinct_in_range(&certificate.minor_columns, n)
    {
        return reject("the minor must be rank by rank with distinct indices");
    }
    let rows = modular_rows(a, field)?;
    if minor_determinant(
        &rows,
        &certificate.minor_rows,
        &certificate.minor_columns,
        field,
        budget,
    )? == 0
    {
        return reject("the minor is singular modulo the prime");
    }
    if certificate.free_columns.len() != n - r
        || certificate.kernel.len() != n - r
        || !distinct_in_range(&certificate.free_columns, n)
    {
        return reject("the kernel basis has the wrong dimension");
    }
    for (k, v) in certificate.kernel.iter().enumerate() {
        if v.len() != n || v.iter().any(|&x| x >= certificate.prime) {
            return reject("kernel vectors must hold residues of the right length");
        }
        for (l, &f) in certificate.free_columns.iter().enumerate() {
            if v[f] != u64::from(k == l) {
                return reject("kernel vectors lack the identity block");
            }
        }
        for row in &rows {
            budget.charge(row.len() as u64)?;
            let mut sum = 0;
            for (j, x) in row {
                sum = field.add(sum, field.mul(field.residue(x), v[*j]));
            }
            if sum != 0 {
                return reject("a kernel vector is not annihilated modulo the prime");
            }
        }
    }
    Ok(r)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn matrix(dense: &[&[i64]]) -> SparseMatrix {
        let rows: Vec<Vec<BigRational>> = dense
            .iter()
            .map(|r| {
                r.iter()
                    .map(|&v| BigRational::from_integer(v.into()))
                    .collect()
            })
            .collect();
        SparseMatrix::from_dense(&rows).unwrap()
    }

    fn q(n: i64, d: i64) -> BigRational {
        BigRational::new(n.into(), d.into())
    }

    #[test]
    fn empty_kernels_are_explicit_and_wide_allocations_bounded() {
        for (m, n) in [(0, 0), (2, 0), (0, 3), (2, 5)] {
            let a = SparseMatrix::new(m, n, vec![]).unwrap();
            let w = &mut Budget::new(1_000);
            let c = certify_kernel(&a, w).unwrap();
            assert_eq!(c.kernel.as_ref().unwrap().vectors.len(), n);
            assert_eq!(check_rank(&a, &c, w), Ok(0));
            let c = rank_mod_prime(&a, 5, w).unwrap();
            assert_eq!(check_rank_mod_prime(&a, &c, w), Ok(0));
        }
        let a = SparseMatrix::new(0, 65, vec![]).unwrap();
        assert_eq!(
            certify_kernel(&a, &mut Budget::new(65 * 65 - 1)),
            Err(LinearError::WorkLimit)
        );
        assert!(certify_kernel(&a, &mut Budget::new(65 * 65)).is_ok());
        for n in [50000, usize::MAX] {
            let a = SparseMatrix::new(0, n, vec![]).unwrap();
            let mut work = Budget::new(u64::MAX);
            assert_eq!(certify_kernel(&a, &mut work), Err(LinearError::WorkLimit));
            assert_eq!(
                rank_mod_prime(&a, 5, &mut work),
                Err(LinearError::WorkLimit)
            );
            let c = certify_rank(&a, false, &mut work).unwrap();
            assert_eq!(check_rank(&a, &c, &mut work), Ok(0));
        }
        let a = SparseMatrix::new(2, 512, vec![(0, 0, q(1, 1))]).unwrap();
        assert_eq!(
            certify_rank(&a, false, &mut Budget::new(8192)),
            Err(LinearError::WorkLimit)
        );
    }

    #[test]
    fn rank_probe_is_reused_and_unlucky_primes_are_counted() {
        for (a, rank, passes, unlucky) in [
            (matrix(&[&[1, 0], &[0, 1]]), 2, 1, 0),
            (matrix(&[&[1, 2, 3], &[2, 4, 6]]), 1, 1, 0),
            (matrix(&[&[2_147_483_647, 0], &[0, 1]]), 2, 2, 1),
        ] {
            let mut work = Budget::profiled(1_000_000);
            let c = certify_kernel(&a, &mut work).unwrap();
            let stats = work.elimination_stats().unwrap();
            assert_eq!(stats.modular_passes, passes);
            assert_eq!(stats.unlucky_primes, unlucky);
            assert_eq!(check_rank(&a, &c, &mut Budget::new(1_000_000)), Ok(rank));
        }
    }

    #[test]
    fn rank_kernel_and_adverse_controls() {
        let a = matrix(&[&[1, 2, 3, 4], &[2, 4, 6, 8], &[0, 1, 1, 1]]);
        let mut budget = Budget::new(10_000_000);
        let c = certify_rank(&a, false, &mut budget).unwrap();
        assert_eq!(c.rank, 2);
        assert_eq!(check_rank(&a, &c, &mut budget), Ok(2));
        let mut wrong = c.clone();
        wrong.rank = 1;
        wrong.minor_rows.pop();
        wrong.minor_columns.pop();
        assert!(check_rank(&a, &wrong, &mut budget).is_err());
        let mut bad = c.clone();
        bad.kernel.as_mut().unwrap().vectors[0][0] += q(1, 1);
        assert!(check_rank(&a, &bad, &mut budget).is_err());
        let mut no_kernel = c.clone();
        no_kernel.kernel = None;
        assert!(check_rank(&a, &no_kernel, &mut budget).is_err());
        let mut composite = c;
        composite.prime = 91;
        assert!(check_rank(&a, &composite, &mut budget).is_err());
    }

    #[test]
    fn rational_entries_and_full_rank() {
        let rows = vec![vec![q(1, 2), q(1, 3)], vec![q(1, 4), q(-1, 5)]];
        let a = SparseMatrix::from_dense(&rows).unwrap();
        let mut budget = Budget::new(1_000_000);
        let c = certify_rank(&a, false, &mut budget).unwrap();
        assert_eq!((c.rank, c.kernel.is_none()), (2, true));
        assert_eq!(check_rank(&a, &c, &mut budget), Ok(2));
    }

    #[test]
    fn solve_and_witness() {
        let a = matrix(&[&[1, 1], &[1, -1], &[2, 0]]);
        let mut budget = Budget::new(10_000_000);
        let b = vec![q(3, 1), q(1, 1), q(4, 1)];
        let s = solve(&a, &b, &mut budget).unwrap();
        assert_eq!(s, SolveCertificate::Solution(vec![q(2, 1), q(1, 1)]));
        let b = vec![q(3, 1), q(1, 1), q(5, 1)];
        let s = solve(&a, &b, &mut budget).unwrap();
        assert!(matches!(s, SolveCertificate::Inconsistent(_)));
        assert!(check_solve(&a, &b, &s, &mut budget).is_ok());
        assert!(check_solve(&a, &[q(3, 1), q(1, 1), q(4, 1)], &s, &mut budget).is_err());
    }

    #[test]
    fn prime_field_rank_differs_from_rational_rank() {
        let a = matrix(&[&[1, 1], &[1, 3]]);
        let mut budget = Budget::new(1_000_000);
        let two = rank_mod_prime(&a, 2, &mut budget).unwrap();
        assert_eq!(two.rank, 1);
        assert_eq!(check_rank_mod_prime(&a, &two, &mut budget), Ok(1));
        let mut bad = two.clone();
        bad.kernel[0][0] = 0;
        assert!(check_rank_mod_prime(&a, &bad, &mut budget).is_err());
        assert_eq!(rank_mod_prime(&a, 3, &mut budget).unwrap().rank, 2);
        assert_eq!(
            rank_mod_prime(&a, 4, &mut budget),
            Err(LinearError::NotPrime)
        );
    }
}
