//! Smith normal form over ℤ with unimodular transforms and their inverses.

use super::matrix::SparseMatrix;
use super::{Budget, LinearError};
use num_bigint::BigInt;
use num_integer::Integer;
use num_traits::{One, Signed, Zero};

/// U·A·V = D with D diagonal, d₁ | d₂ | … | dᵣ positive and every other entry
/// zero. U and V are unimodular, which the replay proves by checking
/// U·U⁻¹ = I and V·V⁻¹ = I with the supplied inverses.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct SmithCertificate {
    pub invariants: Vec<BigInt>,
    pub u: Vec<Vec<BigInt>>,
    pub u_inverse: Vec<Vec<BigInt>>,
    pub v: Vec<Vec<BigInt>>,
    pub v_inverse: Vec<Vec<BigInt>>,
}

fn identity(n: usize) -> Vec<Vec<BigInt>> {
    (0..n)
        .map(|i| (0..n).map(|j| BigInt::from(u8::from(i == j))).collect())
        .collect()
}

fn integer_dense(a: &SparseMatrix) -> Result<Vec<Vec<BigInt>>, LinearError> {
    let mut out = vec![vec![BigInt::zero(); a.columns()]; a.rows()];
    for (i, j, v) in a.entries() {
        if !v.denom().is_one() {
            return Err(LinearError::InvalidMatrix(
                "the Smith form needs integer entries",
            ));
        }
        out[*i][*j] = v.numer().clone();
    }
    Ok(out)
}

/// Round-to-nearest quotient, so remainders are at most half the divisor.
fn nearest(a: &BigInt, b: &BigInt) -> BigInt {
    // Floor division leaves r between 0 and b. If r is past half way,
    // a = (q + 1)·b + (r − b) has the smaller remainder, for either sign of b.
    let (q, r) = a.div_mod_floor(b);
    if (&r << 1usize).abs() > b.abs() {
        q + 1
    } else {
        q
    }
}

struct State {
    a: Vec<Vec<BigInt>>,
    u: Vec<Vec<BigInt>>,
    u_inv: Vec<Vec<BigInt>>,
    v: Vec<Vec<BigInt>>,
    v_inv: Vec<Vec<BigInt>>,
}

fn words(rows: &[Vec<BigInt>]) -> u64 {
    rows.iter()
        .flatten()
        .map(|x| x.bits() / 64 + 1)
        .max()
        .unwrap_or(1)
}

impl State {
    /// Row i += c · row j, on A and U; column j of U⁻¹ −= c · column i.
    fn add_row(
        &mut self,
        i: usize,
        j: usize,
        c: &BigInt,
        budget: &mut Budget,
    ) -> Result<(), LinearError> {
        budget.charge((self.a[0].len() + 2 * self.u.len()) as u64 * words(&self.a[j..=j]))?;
        let (aj, uj) = (self.a[j].clone(), self.u[j].clone());
        for (x, y) in self.a[i].iter_mut().zip(&aj) {
            *x += c * y;
        }
        for (x, y) in self.u[i].iter_mut().zip(&uj) {
            *x += c * y;
        }
        for row in &mut self.u_inv {
            let t = c * &row[i];
            row[j] -= t;
        }
        Ok(())
    }

    /// Column i += c · column j, on A and V; row j of V⁻¹ −= c · row i.
    fn add_column(
        &mut self,
        i: usize,
        j: usize,
        c: &BigInt,
        matrix_words: u64,
        budget: &mut Budget,
    ) -> Result<(), LinearError> {
        budget.charge((self.a.len() + 2 * self.v.len()) as u64 * matrix_words)?;
        for row in self.a.iter_mut().chain(&mut self.v) {
            if !row[j].is_zero() {
                let t = c * &row[j];
                row[i] += t;
            }
        }
        // The pivot j always precedes the trailing column i.
        let (left, right) = self.v_inv.split_at_mut(i);
        for (x, y) in left[j].iter_mut().zip(&right[0]) {
            if !y.is_zero() {
                *x -= c * y;
            }
        }
        Ok(())
    }

    fn swap_rows(&mut self, i: usize, j: usize) {
        self.a.swap(i, j);
        self.u.swap(i, j);
        for row in &mut self.u_inv {
            row.swap(i, j);
        }
    }

    fn swap_columns(&mut self, i: usize, j: usize) {
        for row in self.a.iter_mut().chain(self.v.iter_mut()) {
            row.swap(i, j);
        }
        self.v_inv.swap(i, j);
    }

    fn negate_row(&mut self, i: usize) {
        for x in self.a[i].iter_mut().chain(self.u[i].iter_mut()) {
            *x = -std::mem::take(x);
        }
        for row in &mut self.u_inv {
            row[i] = -std::mem::take(&mut row[i]);
        }
    }
}

/// Compute the Smith normal form with transforms. Entries must be integers.
pub fn smith_form(a: &SparseMatrix, budget: &mut Budget) -> Result<SmithCertificate, LinearError> {
    let (m, n) = (a.rows(), a.columns());
    budget.reserve(m as u64 * n as u64 * m.min(n) as u64)?;
    let mut s = State {
        a: integer_dense(a)?,
        u: identity(m),
        u_inv: identity(m),
        v: identity(n),
        v_inv: identity(n),
    };
    let mut invariants = Vec::new();
    for t in 0..m.min(n) {
        // Bring the smallest nonzero entry of the trailing block to (t, t).
        let Some((pi, pj)) = smallest(&s.a, t, t) else {
            break;
        };
        s.swap_rows(t, pi);
        s.swap_columns(t, pj);
        loop {
            let pivot = s.a[t][t].clone();
            let mut changed = false;
            for i in t + 1..m {
                if !s.a[i][t].is_zero() {
                    let q = nearest(&s.a[i][t], &pivot);
                    s.add_row(i, t, &-q, budget)?;
                    changed |= !s.a[i][t].is_zero();
                }
            }
            // With a cleared pivot column, each subtraction changes only
            // the pivot row. Its remainder is bounded by the pivot, so a
            // one-word matrix stays one-word throughout this pass. Larger
            // widths can shrink and uncleared columns can cause growth.
            let column_clear = !changed;
            let mut width = 0;
            for j in t + 1..n {
                if !s.a[t][j].is_zero() {
                    if !column_clear || width != 1 {
                        width = words(&s.a);
                    }
                    let q = nearest(&s.a[t][j], &pivot);
                    s.add_column(j, t, &-q, width, budget)?;
                    changed |= !s.a[t][j].is_zero();
                }
            }
            if changed {
                // A smaller remainder appeared in row or column t: pivot on it.
                let (pi, pj) = smallest_cross(&s.a, t);
                s.swap_rows(t, pi);
                s.swap_columns(t, pj);
                continue;
            }
            // Row and column t are clear. Enforce divisibility of the rest.
            if pivot.magnitude().is_one() {
                break;
            }
            let bad = (t + 1..m).find(|&i| (t + 1..n).any(|j| !s.a[i][j].is_multiple_of(&pivot)));
            match bad {
                Some(i) => s.add_row(t, i, &BigInt::one(), budget)?,
                None => break,
            }
        }
        if s.a[t][t].is_negative() {
            s.negate_row(t);
        }
        invariants.push(s.a[t][t].clone());
    }
    Ok(SmithCertificate {
        invariants,
        u: s.u,
        u_inverse: s.u_inv,
        v: s.v,
        v_inverse: s.v_inv,
    })
}

fn smallest(a: &[Vec<BigInt>], r0: usize, c0: usize) -> Option<(usize, usize)> {
    let mut best: Option<(usize, usize)> = None;
    for (i, row) in a.iter().enumerate().skip(r0) {
        for (j, x) in row.iter().enumerate().skip(c0) {
            if x.magnitude().is_one() {
                return Some((i, j));
            }
            if !x.is_zero() && best.is_none_or(|(bi, bj)| x.magnitude() < a[bi][bj].magnitude()) {
                best = Some((i, j));
            }
        }
    }
    best
}

fn smallest_cross(a: &[Vec<BigInt>], t: usize) -> (usize, usize) {
    let mut best = (t, t);
    for i in t..a.len() {
        if !a[i][t].is_zero() && a[i][t].abs() < a[best.0][best.1].abs() {
            best = (i, t);
        }
    }
    for j in t..a[t].len() {
        if !a[t][j].is_zero() && a[t][j].abs() < a[best.0][best.1].abs() {
            best = (t, j);
        }
    }
    best
}

fn multiply(
    x: &[Vec<BigInt>],
    y: &[Vec<BigInt>],
    inner: usize,
    budget: &mut Budget,
) -> Result<Vec<Vec<BigInt>>, LinearError> {
    let columns = y.first().map_or(0, Vec::len);
    budget.charge(x.len() as u64 * inner as u64 * columns as u64)?;
    let mut out = vec![vec![BigInt::zero(); columns]; x.len()];
    for (i, row) in x.iter().enumerate() {
        for (k, a) in row.iter().enumerate() {
            if a.is_zero() {
                continue;
            }
            for (j, b) in y[k].iter().enumerate() {
                if !b.is_zero() {
                    out[i][j] += a * b;
                }
            }
        }
    }
    Ok(out)
}

fn square(x: &[Vec<BigInt>], n: usize) -> bool {
    x.len() == n && x.iter().all(|row| row.len() == n)
}

/// Replay a Smith certificate against the matrix. Returns the rank.
pub fn check_smith(
    a: &SparseMatrix,
    c: &SmithCertificate,
    budget: &mut Budget,
) -> Result<usize, LinearError> {
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    let (m, n) = (a.rows(), a.columns());
    if !square(&c.u, m) || !square(&c.u_inverse, m) || !square(&c.v, n) || !square(&c.v_inverse, n)
    {
        return reject("transforms have the wrong shape");
    }
    let r = c.invariants.len();
    if r > m.min(n) {
        return reject("too many invariant factors");
    }
    for (k, d) in c.invariants.iter().enumerate() {
        if !d.is_positive() {
            return reject("invariant factors must be positive");
        }
        if k > 0 && !d.is_multiple_of(&c.invariants[k - 1]) {
            return reject("each invariant factor must divide the next");
        }
    }
    if multiply(&c.u, &c.u_inverse, m, budget)? != identity(m)
        || multiply(&c.v, &c.v_inverse, n, budget)? != identity(n)
    {
        return reject("a transform is not unimodular with the supplied inverse");
    }
    let dense = integer_dense(a)?;
    let product = multiply(&multiply(&c.u, &dense, m, budget)?, &c.v, n, budget)?;
    for (i, row) in product.iter().enumerate() {
        for (j, x) in row.iter().enumerate() {
            let expected = if i == j && i < r {
                c.invariants[i].clone()
            } else {
                BigInt::zero()
            };
            if *x != expected {
                return reject("UAV differs from the diagonal form");
            }
        }
    }
    Ok(r)
}

#[cfg(test)]
mod tests {
    use super::*;
    use num_rational::BigRational;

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

    #[test]
    fn classic_example_and_mutations() {
        let a = matrix(&[&[2, 4, 4], &[-6, 6, 12], &[10, -4, -16]]);
        let mut budget = Budget::new(10_000_000);
        let c = smith_form(&a, &mut budget).unwrap();
        let want: Vec<BigInt> = [2, 6, 12].iter().map(|&x| BigInt::from(x)).collect();
        assert_eq!(c.invariants, want);
        assert_eq!(check_smith(&a, &c, &mut budget), Ok(3));
        let mut bad = c.clone();
        bad.invariants[2] = BigInt::from(24);
        assert!(check_smith(&a, &bad, &mut budget).is_err());
        let mut bad = c.clone();
        bad.u_inverse[0][0] += 1;
        assert!(check_smith(&a, &bad, &mut budget).is_err());
    }

    #[test]
    fn wide_sparse_torsion_and_exact_charges() {
        // [D | D X] has the same invariant factors as D. The initial
        // diagonal is already in pivot order, so only column adds are needed.
        let (m, n) = (40, 241);
        let mut entries = Vec::new();
        for i in 0..m {
            let d = if i + 1 == m { 41 } else { 1 };
            entries.push((i, i, BigRational::from_integer(d.into())));
            for j in m..n {
                if (i + j) % 8 == 0 {
                    entries.push((i, j, BigRational::from_integer((-d).into())));
                }
            }
        }
        let a = SparseMatrix::new(m, n, entries).unwrap();
        let cost = ((a.nonzeros() - m) * (m + 2 * n)) as u64;
        let mut budget = Budget::new(cost);
        let mut c = smith_form(&a, &mut budget).unwrap();
        assert_eq!(budget.used(), cost);
        assert_eq!(
            smith_form(&a, &mut Budget::new(cost - 1)),
            Err(LinearError::WorkLimit)
        );
        assert_eq!(c.invariants[..m - 1], vec![BigInt::one(); m - 1]);
        assert_eq!(c.invariants[m - 1], BigInt::from(41));
        let mut replay = Budget::new(1 << 30);
        assert_eq!(check_smith(&a, &c, &mut replay), Ok(m));
        c.v_inverse[n - 1][0] += 1;
        assert!(check_smith(&a, &c, &mut replay).is_err());
    }

    #[test]
    fn column_charges_follow_changes_in_word_count() {
        // Clearing the second column removes the only two-word entry.
        let a = matrix(&[&[1, i64::MIN, 1]]);
        let mut b = Budget::new(1_000);
        smith_form(&a, &mut b).unwrap();
        assert_eq!(b.used(), 7 * (2 + 1));

        // The opposite change: a remainder below the first pivot means
        // clearing its row grows the (1, 1) entry to -10^19.
        let k = 1_000_000_000_000_000_000;
        let a = matrix(&[&[3, 6 * k, 3], &[4, -2 * k, 6]]);
        let mut b = Budget::new(1_000);
        let c = smith_form(&a, &mut b).unwrap();
        assert_eq!(b.used(), 7 * (1 + 2) + 8 * (1 + 2 + 2 + 2 + 2));
        assert_eq!(check_smith(&a, &c, &mut b), Ok(2));
    }

    #[test]
    fn nearest_quotient_shrinks_the_remainder() {
        for a in -20i64..=20 {
            for b in [-7i64, -4, -2, -1, 1, 2, 4, 7] {
                let q = nearest(&BigInt::from(a), &BigInt::from(b));
                let r: BigInt = BigInt::from(a) - q * BigInt::from(b);
                assert!(
                    (&r * BigInt::from(2)).abs() <= BigInt::from(b).abs(),
                    "{a} {b}"
                );
            }
        }
    }

    #[test]
    fn rectangular_rank_deficient_and_rational_refusal() {
        let a = matrix(&[&[1, 1], &[1, -1], &[2, 0]]);
        let mut budget = Budget::new(10_000_000);
        let c = smith_form(&a, &mut budget).unwrap();
        assert_eq!(c.invariants, vec![BigInt::from(1), BigInt::from(2)]);
        assert_eq!(check_smith(&a, &c, &mut budget), Ok(2));
        let zero = SparseMatrix::new(2, 3, Vec::new()).unwrap();
        let z = smith_form(&zero, &mut budget).unwrap();
        assert_eq!(check_smith(&zero, &z, &mut budget), Ok(0));
        let half =
            SparseMatrix::new(1, 1, vec![(0, 0, BigRational::new(1.into(), 2.into()))]).unwrap();
        assert!(smith_form(&half, &mut budget).is_err());
    }
}
