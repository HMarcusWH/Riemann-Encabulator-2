//! The relative kernel gap dim ker J − rank S for JS = 0, with obstructions.

use super::echelon::{echelon, ModMatrix};
use super::field::Primes;
use super::matrix::{bit_length, SparseMatrix};
use super::rank::{certify_kernel, certify_rank, check_rank, KernelBasis, RankCertificate};
use super::{Budget, LinearError};
use num_rational::BigRational;
use num_traits::{One, Zero};

/// Independent directions with dual functionals. Each functional vanishes
/// on S (and, for new directions, on the old kernel), and the pairing of
/// functional i with representative j is 1 when i = j and 0 otherwise.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct GapPart {
    pub representatives: Vec<Vec<BigRational>>,
    pub functionals: Vec<Vec<BigRational>>,
}

/// Directions inherited from the kernel of J on `old_columns`, and new ones.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct GapSplit {
    pub old_columns: Vec<usize>,
    pub old_rank: RankCertificate,
    pub inherited: GapPart,
    pub new: GapPart,
}

/// Everything needed to replay gap = (columns of J − rank J) − rank S.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct GapCertificate {
    pub j_rank: RankCertificate,
    pub s_rank: RankCertificate,
    pub gap: usize,
    pub total: GapPart,
    pub split: Option<GapSplit>,
}

fn dot(u: &[BigRational], v: &[BigRational]) -> BigRational {
    u.iter()
        .zip(v)
        .filter(|(a, b)| !a.is_zero() && !b.is_zero())
        .map(|(a, b)| a * b)
        .sum()
}

/// Work actually done by [`product_work`], apart from the logical budget it charges.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct ProductWork {
    /// Entries read to build the column indexes of J and S.
    pub construction: u64,
    /// Products J_ik S_kc formed.
    pub touched: u64,
    /// Largest number of live entries in one column accumulator.
    pub live: u64,
    /// Largest bit length of an accumulated value.
    pub bits: u64,
}

/// Decide JS = 0 exactly, column by column of S.
///
/// The logical budget is unchanged from the earlier dense loop: `J.nonzeros() + 1`
/// per column of S, charged before that column, in column order, stopping at the
/// first nonzero column. So refusals and early exits are the same. Each column of
/// JS is now formed from the column index of J into a column-local map, so the
/// products formed never exceed that charge, and no dense column is allocated.
pub(crate) fn product_is_zero(
    j: &SparseMatrix,
    s: &SparseMatrix,
    budget: &mut Budget,
) -> Result<bool, LinearError> {
    product_work(j, s, budget).map(|(zero, _)| zero)
}

/// Decide whether JS = 0 exactly and report the work it took.
pub fn product_work(
    j: &SparseMatrix,
    s: &SparseMatrix,
    budget: &mut Budget,
) -> Result<(bool, ProductWork), LinearError> {
    use std::collections::BTreeMap;
    if j.columns() != s.rows() {
        return Err(LinearError::InvalidMatrix(
            "S must have one row per column of J",
        ));
    }
    let mut work = ProductWork {
        construction: (j.nonzeros() + s.nonzeros()) as u64,
        ..ProductWork::default()
    };
    let mut j_columns: Vec<Vec<(usize, &BigRational)>> = vec![Vec::new(); j.columns()];
    for (i, k, a) in j.entries() {
        j_columns[*k].push((*i, a));
    }
    let mut s_columns: Vec<Vec<(usize, &BigRational)>> = vec![Vec::new(); s.columns()];
    for (k, c, b) in s.entries() {
        s_columns[*c].push((*k, b));
    }
    for column in &s_columns {
        budget.charge(j.nonzeros() as u64 + 1)?;
        let mut acc: BTreeMap<usize, BigRational> = BTreeMap::new();
        for (k, b) in column {
            for (i, a) in &j_columns[*k] {
                work.touched += 1;
                let value = acc.entry(*i).or_insert_with(BigRational::zero);
                *value += *a * *b;
                work.bits = work.bits.max(bit_length(value));
            }
            work.live = work.live.max(acc.len() as u64);
        }
        if acc.values().any(|x| !x.is_zero()) {
            return Ok((false, work));
        }
    }
    Ok((true, work))
}

/// Columns of `candidates` that raise the rank over `base`, chosen greedily
/// by modular elimination. Retries primes until `expected` are found.
fn independent_candidates(
    base: &SparseMatrix,
    candidates: &[Vec<BigRational>],
    expected: usize,
    budget: &mut Budget,
) -> Result<Vec<usize>, LinearError> {
    let combined = base.append_columns(candidates)?;
    let (rows, _) = combined.integer_rows();
    for field in Primes::new().take(8) {
        let e = echelon(
            ModMatrix::reduce(&rows, combined.columns(), field),
            field,
            false,
            budget,
        )?;
        let chosen: Vec<usize> = e
            .pivot_columns
            .iter()
            .filter(|&&c| c >= base.columns())
            .map(|&c| c - base.columns())
            .collect();
        if chosen.len() == expected {
            return Ok(chosen);
        }
    }
    Err(LinearError::WorkLimit)
}

/// Gauss–Jordan inverse of a small square rational matrix.
fn inverse(mut m: Vec<Vec<BigRational>>) -> Option<Vec<Vec<BigRational>>> {
    let n = m.len();
    let mut inv: Vec<Vec<BigRational>> = (0..n)
        .map(|i| {
            (0..n)
                .map(|j| {
                    if i == j {
                        BigRational::one()
                    } else {
                        BigRational::zero()
                    }
                })
                .collect()
        })
        .collect();
    for c in 0..n {
        let p = (c..n).find(|&r| !m[r][c].is_zero())?;
        m.swap(p, c);
        inv.swap(p, c);
        let pivot = m[c][c].clone();
        for x in m[c].iter_mut().chain(inv[c].iter_mut()) {
            *x /= &pivot;
        }
        for r in 0..n {
            if r != c && !m[r][c].is_zero() {
                let f = m[r][c].clone();
                let (pivot_m, pivot_inv) = (m[c].clone(), inv[c].clone());
                for (x, y) in m[r].iter_mut().zip(&pivot_m) {
                    *x -= &f * y;
                }
                for (x, y) in inv[r].iter_mut().zip(&pivot_inv) {
                    *x -= &f * y;
                }
            }
        }
    }
    Some(inv)
}

/// Turn a basis of functionals vanishing on S into duals of the representatives.
fn dual_functionals(
    basis: &[Vec<BigRational>],
    representatives: &[Vec<BigRational>],
    budget: &mut Budget,
) -> Result<Vec<Vec<BigRational>>, LinearError> {
    let g = representatives.len();
    if g == 0 {
        return Ok(Vec::new());
    }
    let width = basis.first().map_or(0, Vec::len) as u64;
    budget.charge(basis.len() as u64 * g as u64 * width)?;
    let pairing: Vec<Vec<BigRational>> = basis
        .iter()
        .map(|phi| representatives.iter().map(|z| dot(phi, z)).collect())
        .collect();
    // Choose g functionals with an invertible pairing block, greedily.
    let mut chosen: Vec<usize> = Vec::new();
    let mut echelon: Vec<Vec<BigRational>> = Vec::new();
    for (i, row) in pairing.iter().enumerate() {
        let mut r = row.clone();
        for e in &echelon {
            let lead = e
                .iter()
                .position(|x| !x.is_zero())
                .expect("nonzero echelon row");
            if !r[lead].is_zero() {
                let f = &r[lead] / &e[lead];
                for (x, y) in r.iter_mut().zip(e) {
                    *x -= &f * y;
                }
            }
        }
        if r.iter().any(|x| !x.is_zero()) {
            chosen.push(i);
            echelon.push(r);
            if chosen.len() == g {
                break;
            }
        }
    }
    if chosen.len() < g {
        return Err(LinearError::Rejected(
            "representatives are dependent modulo the span".into(),
        ));
    }
    let block = chosen.iter().map(|&i| pairing[i].clone()).collect();
    let inv = inverse(block).expect("block chosen to be invertible");
    // Row i of inv·B pairs with representative j as δᵢⱼ.
    Ok((0..g)
        .map(|i| {
            let mut phi = vec![BigRational::zero(); basis[0].len()];
            for (l, &row) in chosen.iter().enumerate() {
                if !inv[i][l].is_zero() {
                    for (x, y) in phi.iter_mut().zip(&basis[row]) {
                        if !y.is_zero() {
                            *x += &inv[i][l] * y;
                        }
                    }
                }
            }
            phi
        })
        .collect())
}

fn extend(kernel: &KernelBasis, old: &[usize], n: usize) -> Vec<Vec<BigRational>> {
    kernel
        .vectors
        .iter()
        .map(|v| {
            let mut out = vec![BigRational::zero(); n];
            for (k, &c) in old.iter().enumerate() {
                out[c] = v[k].clone();
            }
            out
        })
        .collect()
}

fn kernel_vectors(c: &RankCertificate) -> Vec<Vec<BigRational>> {
    c.kernel
        .as_ref()
        .map(|k| k.vectors.clone())
        .unwrap_or_default()
}

/// Compute the gap of the pair (J, S) with a full certificate. With
/// `old_columns`, also split it into directions inherited from the kernel of
/// J restricted to those columns and new directions that need the others.
pub fn certify_gap(
    j: &SparseMatrix,
    s: &SparseMatrix,
    old_columns: Option<&[usize]>,
    budget: &mut Budget,
) -> Result<GapCertificate, LinearError> {
    let n = j.columns();
    if s.rows() != n {
        return Err(LinearError::InvalidMatrix(
            "S must have one row per column of J",
        ));
    }
    if !product_is_zero(j, s, budget)? {
        return Err(LinearError::InvalidMatrix(
            "JS is not zero, so span S is not in ker J",
        ));
    }
    let j_rank = certify_rank(j, true, budget)?;
    let s_rank = certify_rank(s, false, budget)?;
    let z = kernel_vectors(&j_rank);
    let gap = z
        .len()
        .checked_sub(s_rank.rank)
        .ok_or(LinearError::InvalidMatrix("rank S exceeds dim ker J"))?;
    let left = certify_kernel(&s.transpose(), budget)?;
    let phi = kernel_vectors(&left);
    let total_reps: Vec<_> = independent_candidates(s, &z, gap, budget)?
        .into_iter()
        .map(|k| z[k].clone())
        .collect();
    let total = GapPart {
        functionals: dual_functionals(&phi, &total_reps, budget)?,
        representatives: total_reps,
    };
    let split = match old_columns {
        None => None,
        Some(old) => {
            let mut sorted = old.to_vec();
            sorted.sort_unstable();
            sorted.dedup();
            if sorted.len() != old.len() || sorted.last().is_some_and(|&c| c >= n) {
                return Err(LinearError::InvalidMatrix(
                    "old columns must be distinct and in range",
                ));
            }
            let old_rank = certify_rank(&j.select_columns(&sorted)?, true, budget)?;
            let z_old = extend(
                old_rank.kernel.as_ref().expect("kernel requested"),
                &sorted,
                n,
            );
            let with_old = s.append_columns(&z_old)?;
            // Find inherited representatives among the old kernel, then new
            // ones among the full kernel modulo span S and the old kernel.
            let (inherited_reps, new_reps) =
                split_representatives(s, &with_old, &z_old, &z, gap, budget)?;
            let psi_basis = kernel_vectors(&certify_kernel(&with_old.transpose(), budget)?);
            let inherited = GapPart {
                functionals: dual_functionals(&phi, &inherited_reps, budget)?,
                representatives: inherited_reps,
            };
            let new = GapPart {
                functionals: dual_functionals(&psi_basis, &new_reps, budget)?,
                representatives: new_reps,
            };
            Some(GapSplit {
                old_columns: sorted,
                old_rank,
                inherited,
                new,
            })
        }
    };
    Ok(GapCertificate {
        j_rank,
        s_rank,
        gap,
        total,
        split,
    })
}

type Vectors = Vec<Vec<BigRational>>;

fn split_representatives(
    s: &SparseMatrix,
    with_old: &SparseMatrix,
    z_old: &[Vec<BigRational>],
    z: &[Vec<BigRational>],
    gap: usize,
    budget: &mut Budget,
) -> Result<(Vectors, Vectors), LinearError> {
    let combined = with_old.append_columns(z)?;
    let (rows, _) = combined.integer_rows();
    let (k, d) = (s.columns(), z_old.len());
    for field in Primes::new().take(8) {
        let e = echelon(
            ModMatrix::reduce(&rows, combined.columns(), field),
            field,
            false,
            budget,
        )?;
        let inherited: Vec<_> = e
            .pivot_columns
            .iter()
            .filter(|&&c| (k..k + d).contains(&c))
            .map(|&c| z_old[c - k].clone())
            .collect();
        let new: Vec<_> = e
            .pivot_columns
            .iter()
            .filter(|&&c| c >= k + d)
            .map(|&c| z[c - k - d].clone())
            .collect();
        if inherited.len() + new.len() == gap {
            return Ok((inherited, new));
        }
    }
    Err(LinearError::WorkLimit)
}

pub(crate) fn check_part(
    j: &SparseMatrix,
    s: &SparseMatrix,
    part: &GapPart,
    also_vanish_on: &[Vec<BigRational>],
    budget: &mut Budget,
) -> Result<(), LinearError> {
    let n = j.columns();
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    let g = part.representatives.len();
    if part.functionals.len() != g {
        return reject("each representative needs one functional");
    }
    for z in &part.representatives {
        budget.charge(j.nonzeros() as u64)?;
        if z.len() != n || j.apply(z).iter().any(|x| !x.is_zero()) {
            return reject("a representative is not in the kernel of J");
        }
    }
    for phi in &part.functionals {
        budget.charge(s.nonzeros() as u64 + (also_vanish_on.len() * n) as u64)?;
        if phi.len() != n || s.apply_left(phi).iter().any(|x| !x.is_zero()) {
            return reject("a functional does not vanish on S");
        }
        if also_vanish_on.iter().any(|v| !dot(phi, v).is_zero()) {
            return reject("a new-direction functional does not vanish on the old kernel");
        }
    }
    for (i, phi) in part.functionals.iter().enumerate() {
        for (k, z) in part.representatives.iter().enumerate() {
            let expected = if i == k {
                BigRational::one()
            } else {
                BigRational::zero()
            };
            if dot(phi, z) != expected {
                return reject("the functionals are not dual to the representatives");
            }
        }
    }
    Ok(())
}

/// Replay a gap certificate. Returns (gap, inherited, new) when split.
pub fn check_gap(
    j: &SparseMatrix,
    s: &SparseMatrix,
    old_columns: Option<&[usize]>,
    c: &GapCertificate,
    budget: &mut Budget,
) -> Result<(usize, Option<(usize, usize)>), LinearError> {
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    let n = j.columns();
    if s.rows() != n {
        return reject("S must have one row per column of J");
    }
    if !product_is_zero(j, s, budget)? {
        return reject("JS is not zero");
    }
    let rank_j = check_rank(j, &c.j_rank, budget)?;
    let rank_s = check_rank(s, &c.s_rank, budget)?;
    if (n - rank_j).checked_sub(rank_s) != Some(c.gap) {
        return reject("the gap differs from (columns − rank J) − rank S");
    }
    if c.total.representatives.len() != c.gap {
        return reject("the total part must have one representative per gap direction");
    }
    check_part(j, s, &c.total, &[], budget)?;
    match (old_columns, &c.split) {
        (None, None) => Ok((c.gap, None)),
        (Some(old), Some(split)) => {
            if split.old_columns != old {
                return reject("the split uses different old columns");
            }
            let mut sorted = old.to_vec();
            sorted.sort_unstable();
            sorted.dedup();
            if sorted != old || old.last().is_some_and(|&x| x >= n) {
                return reject("old columns must be sorted, distinct and in range");
            }
            let old_matrix = j.select_columns(old)?;
            let rank_old = check_rank(&old_matrix, &split.old_rank, budget)?;
            let Some(kernel) = &split.old_rank.kernel else {
                return reject("the split needs the complete old kernel");
            };
            if kernel.vectors.len() != old.len() - rank_old {
                return reject("the old kernel basis is incomplete");
            }
            let z_old = extend(kernel, old, n);
            let mut is_old = vec![false; n];
            for &x in old {
                is_old[x] = true;
            }
            for z in &split.inherited.representatives {
                if z.iter()
                    .enumerate()
                    .any(|(i, x)| !is_old[i] && !x.is_zero())
                {
                    return reject("an inherited representative uses a new column");
                }
            }
            check_part(j, s, &split.inherited, &[], budget)?;
            check_part(j, s, &split.new, &z_old, budget)?;
            let (inherited, new) = (
                split.inherited.representatives.len(),
                split.new.representatives.len(),
            );
            if inherited + new != c.gap {
                return reject("inherited and new parts do not add up to the gap");
            }
            Ok((c.gap, Some((inherited, new))))
        }
        _ => reject("the split does not match the request"),
    }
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

    #[test]
    fn gap_with_split_and_mutations() {
        // ker J = span(e0 − e1, e2, e3). S spans e0 − e1.
        let j = matrix(&[&[1, 1, 0, 0]]);
        let s = matrix(&[&[1], &[-1], &[0], &[0]]);
        let mut budget = Budget::new(100_000_000);
        let c = certify_gap(&j, &s, Some(&[0, 1, 2]), &mut budget).unwrap();
        assert_eq!(c.gap, 2);
        assert_eq!(
            check_gap(&j, &s, Some(&[0, 1, 2]), &c, &mut budget),
            Ok((2, Some((1, 1))))
        );
        let mut bad = c.clone();
        bad.total.functionals[0][0] += BigRational::one();
        assert!(check_gap(&j, &s, Some(&[0, 1, 2]), &bad, &mut budget).is_err());
        let mut lie = c.clone();
        let split = lie.split.as_mut().unwrap();
        let moved = split.new.representatives.pop().unwrap();
        split.inherited.representatives.push(moved);
        assert!(check_gap(&j, &s, Some(&[0, 1, 2]), &lie, &mut budget).is_err());
        assert!(check_gap(&j, &s, None, &c, &mut budget).is_err());
        let plain = certify_gap(&j, &s, None, &mut budget).unwrap();
        assert_eq!(check_gap(&j, &s, None, &plain, &mut budget), Ok((2, None)));
    }

    #[test]
    fn nonzero_product_is_refused() {
        let j = matrix(&[&[1, 1]]);
        let s = matrix(&[&[1], &[0]]);
        let mut budget = Budget::new(1_000_000);
        assert!(certify_gap(&j, &s, None, &mut budget).is_err());
    }
}
