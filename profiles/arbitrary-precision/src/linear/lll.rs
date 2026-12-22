//! Exact LLL reduction of an integer lattice basis with a unimodular transform.

use super::{Budget, LinearError};
use num_bigint::BigInt;
use num_integer::Integer;
use num_rational::BigRational;
use num_traits::{One, Signed, Zero};

/// B' = U·B, where the rows of B and B' are basis vectors and |det U| = 1.
/// B' is size reduced (|μᵢⱼ| ≤ 1/2) and satisfies the Lovász condition
/// ‖b*ₖ‖² ≥ (δ − μ²ₖ,ₖ₋₁)‖b*ₖ₋₁‖² for the stated δ.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct LllCertificate {
    pub delta: BigRational,
    pub reduced: Vec<Vec<BigInt>>,
    pub transform: Vec<Vec<BigInt>>,
}

/// Exact Gram–Schmidt data: μ and the squared norms of b*ᵢ.
fn gram_schmidt(
    b: &[Vec<BigInt>],
    budget: &mut Budget,
) -> Result<(Vec<Vec<BigRational>>, Vec<BigRational>), LinearError> {
    let k = b.len();
    let n = b.first().map_or(0, Vec::len);
    budget.charge((k * k * n) as u64 + 1)?;
    let mut star: Vec<Vec<BigRational>> = Vec::with_capacity(k);
    let mut norms: Vec<BigRational> = Vec::with_capacity(k);
    let mut mu = vec![vec![BigRational::zero(); k]; k];
    for i in 0..k {
        let mut v: Vec<BigRational> = b[i]
            .iter()
            .cloned()
            .map(BigRational::from_integer)
            .collect();
        for j in 0..i {
            let num: BigRational = b[i]
                .iter()
                .zip(&star[j])
                .map(|(x, y)| BigRational::from_integer(x.clone()) * y)
                .sum();
            mu[i][j] = num / &norms[j];
            for (x, y) in v.iter_mut().zip(&star[j]) {
                *x -= &mu[i][j] * y;
            }
        }
        mu[i][i] = BigRational::one();
        let norm: BigRational = v.iter().map(|x| x * x).sum();
        if norm.is_zero() {
            return Err(LinearError::InvalidMatrix(
                "basis vectors must be linearly independent",
            ));
        }
        norms.push(norm);
        star.push(v);
    }
    Ok((mu, norms))
}

fn round(q: &BigRational) -> BigInt {
    // Nearest integer, floor(q + 1/2), so halves round up.
    let twice = q * BigRational::from_integer(BigInt::from(2));
    let (fl, _) = (twice.numer() + twice.denom()).div_mod_floor(&(twice.denom() * 2));
    fl
}

fn valid_delta(delta: &BigRational) -> bool {
    let quarter = BigRational::new(BigInt::one(), BigInt::from(4));
    delta > &quarter && delta < &BigRational::one()
}

/// LLL-reduce the rows of `basis` with parameter δ in (1/4, 1).
pub fn lll_reduce(
    basis: &[Vec<BigInt>],
    delta: &BigRational,
    budget: &mut Budget,
) -> Result<LllCertificate, LinearError> {
    if !valid_delta(delta) {
        return Err(LinearError::InvalidMatrix(
            "delta must lie strictly between 1/4 and 1",
        ));
    }
    let k = basis.len();
    let n = basis.first().map_or(0, Vec::len);
    if basis.iter().any(|v| v.len() != n) || (k > 0 && n == 0) {
        return Err(LinearError::InvalidMatrix("basis vectors differ in length"));
    }
    let mut b = basis.to_vec();
    let mut u: Vec<Vec<BigInt>> = (0..k)
        .map(|i| (0..k).map(|j| BigInt::from(u8::from(i == j))).collect())
        .collect();
    let (mut mu, mut norms) = gram_schmidt(&b, budget)?;
    let half = BigRational::new(BigInt::one(), BigInt::from(2));
    let mut i = 1;
    while i < k {
        for j in (0..i).rev() {
            if mu[i][j].abs() > half {
                let q = round(&mu[i][j]);
                budget.charge((n + k + j) as u64)?;
                let (bj, uj) = (b[j].clone(), u[j].clone());
                for (x, y) in b[i].iter_mut().zip(&bj) {
                    *x -= &q * y;
                }
                for (x, y) in u[i].iter_mut().zip(&uj) {
                    *x -= &q * y;
                }
                let qr = BigRational::from_integer(q);
                let row_j = mu[j].clone();
                for (l, m) in row_j.iter().enumerate().take(j + 1) {
                    mu[i][l] -= &qr * m;
                }
            }
        }
        let bound = (delta - &mu[i][i - 1] * &mu[i][i - 1]) * &norms[i - 1];
        if norms[i] >= bound {
            i += 1;
        } else {
            b.swap(i, i - 1);
            u.swap(i, i - 1);
            (mu, norms) = gram_schmidt(&b, budget)?;
            i = (i - 1).max(1);
        }
    }
    Ok(LllCertificate {
        delta: delta.clone(),
        reduced: b,
        transform: u,
    })
}

/// Bareiss fraction-free determinant of a square integer matrix.
fn determinant(m: &[Vec<BigInt>], budget: &mut Budget) -> Result<BigInt, LinearError> {
    let n = m.len();
    let mut a = m.to_vec();
    let mut sign = BigInt::one();
    let mut previous = BigInt::one();
    for c in 0..n {
        budget.charge(((n - c) * (n - c)) as u64)?;
        let Some(p) = (c..n).find(|&r| !a[r][c].is_zero()) else {
            return Ok(BigInt::zero());
        };
        if p != c {
            a.swap(p, c);
            sign = -sign;
        }
        for r in c + 1..n {
            for j in c + 1..n {
                let value = (&a[r][j] * &a[c][c] - &a[r][c] * &a[c][j]) / &previous;
                a[r][j] = value;
            }
        }
        previous = a[c][c].clone();
    }
    Ok(sign * previous)
}

/// Replay an LLL certificate against the original basis.
pub fn check_lll(
    basis: &[Vec<BigInt>],
    c: &LllCertificate,
    budget: &mut Budget,
) -> Result<(), LinearError> {
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    let k = basis.len();
    if !valid_delta(&c.delta) {
        return reject("delta must lie strictly between 1/4 and 1");
    }
    if c.transform.len() != k || c.transform.iter().any(|r| r.len() != k) || c.reduced.len() != k {
        return reject("the transform or the reduced basis has the wrong shape");
    }
    if determinant(&c.transform, budget)?.abs() != BigInt::one() {
        return reject("the transform is not unimodular");
    }
    for (row, out) in c.transform.iter().zip(&c.reduced) {
        let n = basis.first().map_or(0, Vec::len);
        budget.charge((k * n) as u64)?;
        let mut v = vec![BigInt::zero(); n];
        for (coefficient, b) in row.iter().zip(basis) {
            for (x, y) in v.iter_mut().zip(b) {
                *x += coefficient * y;
            }
        }
        if v != *out {
            return reject("the reduced basis is not U times the basis");
        }
    }
    let (mu, norms) = gram_schmidt(&c.reduced, budget)?;
    let half = BigRational::new(BigInt::one(), BigInt::from(2));
    for i in 1..k {
        if (0..i).any(|j| mu[i][j].abs() > half) {
            return reject("the basis is not size reduced");
        }
        if norms[i] < (&c.delta - &mu[i][i - 1] * &mu[i][i - 1]) * &norms[i - 1] {
            return reject("the Lovász condition fails");
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn basis(rows: &[&[i64]]) -> Vec<Vec<BigInt>> {
        rows.iter()
            .map(|r| r.iter().map(|&x| BigInt::from(x)).collect())
            .collect()
    }

    #[test]
    fn reduces_a_classic_basis() {
        let b = basis(&[&[1, 1, 1], &[-1, 0, 2], &[3, 5, 6]]);
        let delta = BigRational::new(3.into(), 4.into());
        let mut budget = Budget::new(10_000_000);
        let c = lll_reduce(&b, &delta, &mut budget).unwrap();
        assert_eq!(c.reduced, basis(&[&[0, 1, 0], &[1, 0, 1], &[-1, 0, 2]]));
        assert!(check_lll(&b, &c, &mut budget).is_ok());
        let mut bad = c.clone();
        bad.reduced.swap(0, 2);
        bad.transform.swap(0, 2);
        assert!(check_lll(&b, &bad, &mut budget).is_err());
        let mut bad = c;
        bad.transform[0][0] += 1;
        assert!(check_lll(&b, &bad, &mut budget).is_err());
    }

    #[test]
    fn dependent_basis_is_refused() {
        let b = basis(&[&[1, 2], &[2, 4]]);
        let delta = BigRational::new(3.into(), 4.into());
        let mut budget = Budget::new(1_000_000);
        assert!(lll_reduce(&b, &delta, &mut budget).is_err());
    }
}
