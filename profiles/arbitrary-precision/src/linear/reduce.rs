//! Batch reduction over ℚ: which combinations of targets follow from relations.
//!
//! Relations are the columns of `S` (`m × s`) and targets the columns of `T`
//! (`m × t`), in one ordered row space. A [`ReductionCertificate`] selects
//! `g` target columns `U = T[:, I]` and supplies `X` (`s × t`), `C` (`g × t`)
//! and dual rows `Y` (`g × m`) with
//!
//! * `Y S = 0` and `Y U = I_g`, so at least `g` target directions survive
//!   modulo the relations, and
//! * `T = S X + U C` on every row, so at most `g` survive.
//!
//! Hence `g = rank [S T] − rank S` and `C = Y T`. A combination `a` of the
//! targets lies in the span of the relations exactly when `C a = 0`, with
//! witness `X a`. [`check_reduction`] replays these identities without any
//! search; [`certify_reduction`] is a reference proposer that solves once per
//! target and normalizes each inconsistency witness before appending it.

use super::echelon::{rational_echelon_selected, RationalEchelon};
use super::matrix::{add_product, dense_vector, SparseMatrix};
use super::rank::{check_solve, solve, SolveCertificate};
use super::{Budget, LinearError};
use num_rational::BigRational;
use num_traits::{One, Zero};
use std::collections::BTreeMap;

/// `I`, `X`, `C` and `Y` of a batch reduction, in the caller's orders.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ReductionCertificate {
    /// Distinct target indices whose columns `U = T[:, I]` represent the residual quotient.
    pub selected: Vec<usize>,
    /// `X`, one column of relation coefficients per target (`s × t`).
    pub coefficients: SparseMatrix,
    /// `C`, the coordinates of each target in the residual quotient (`g × t`).
    pub coordinates: SparseMatrix,
    /// `Y`, dual rows in the ambient order (`g × m`).
    pub duals: SparseMatrix,
}

/// What a checked reduction proves.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ReductionReplay {
    /// `g = rank [S T] − rank S`.
    pub residual_dimension: usize,
    /// Targets whose column of `C` is zero: each lies in the span of the relations.
    pub reducible_targets: Vec<usize>,
}

impl ReductionCertificate {
    /// The residual dimension `g`.
    pub fn residual_dimension(&self) -> usize {
        self.selected.len()
    }

    /// Whether the combination `a` of targets reduces, with its relation
    /// coefficients `X a` when it does. Valid for a checked certificate.
    pub fn combination(&self, a: &[BigRational]) -> Result<Option<Vec<BigRational>>, LinearError> {
        if a.len() != self.coordinates.columns() {
            return Err(LinearError::InvalidMatrix(
                "the combination needs one coefficient per target",
            ));
        }
        if self.coordinates.apply(a).iter().any(|v| !v.is_zero()) {
            return Ok(None);
        }
        Ok(Some(self.coefficients.apply(a)))
    }
}

/// Entries of a sparse matrix grouped by column, `(column, row, value)` sorted.
struct Columns<'a> {
    entries: Vec<(usize, usize, &'a BigRational)>,
}

impl<'a> Columns<'a> {
    fn new(a: &'a SparseMatrix) -> Self {
        let mut entries: Vec<_> = a.entries().iter().map(|(i, j, v)| (*j, *i, v)).collect();
        entries.sort_unstable_by_key(|e| (e.0, e.1));
        Self { entries }
    }

    fn column(&self, j: usize) -> &[(usize, usize, &'a BigRational)] {
        let start = self.entries.partition_point(|e| e.0 < j);
        let end = self.entries.partition_point(|e| e.0 <= j);
        &self.entries[start..end]
    }

    fn count(&self, j: usize) -> u64 {
        self.column(j).len() as u64
    }
}

/// Entries of one row of a row-major sparse matrix.
fn row(a: &SparseMatrix, i: usize) -> &[(usize, usize, BigRational)] {
    let e = a.entries();
    let start = e.partition_point(|x| x.0 < i);
    let end = e.partition_point(|x| x.0 <= i);
    &e[start..end]
}

/// Words of work for one rational multiply-add, at least one.
fn cost(a: &BigRational, b: &BigRational) -> u64 {
    let bits = a.numer().bits() + a.denom().bits() + b.numer().bits() + b.denom().bits();
    1 + bits / 64
}

fn reject<T>(why: String) -> Result<T, LinearError> {
    Err(LinearError::Rejected(why))
}

/// Replay a reduction of the targets `t` by the relations `s` over ℚ.
///
/// Checks shapes, the distinct in-range selection, `Y S = 0`, `Y U = I_g` and
/// `T = S X + U C` with an empty remainder on every row. Refuses with
/// [`LinearError::WorkLimit`] before any product when the counted work cannot fit.
/// Returns the first failing identity with its indices.
pub fn check_reduction(
    s: &SparseMatrix,
    t: &SparseMatrix,
    c: &ReductionCertificate,
    budget: &mut Budget,
) -> Result<ReductionReplay, LinearError> {
    let (m, rel, tar) = (s.rows(), s.columns(), t.columns());
    let g = c.selected.len();
    if t.rows() != m {
        return Err(LinearError::InvalidMatrix(
            "S and T must have the same number of rows",
        ));
    }
    let (x, cc, y) = (&c.coefficients, &c.coordinates, &c.duals);
    if (x.rows(), x.columns()) != (rel, tar) {
        return reject(format!("X must be {rel} × {tar}"));
    }
    if (cc.rows(), cc.columns()) != (g, tar) {
        return reject(format!("C must be {g} × {tar}"));
    }
    if (y.rows(), y.columns()) != (g, m) {
        return reject(format!("Y must be {g} × {m}"));
    }
    let mut seen = BTreeMap::new();
    for (k, &j) in c.selected.iter().enumerate() {
        if j >= tar {
            return reject(format!("selected target {j} is out of range"));
        }
        if seen.insert(j, k).is_some() {
            return reject(format!("selected target {j} is repeated"));
        }
    }
    // Count the multiply-adds before forming any product.
    let s_columns = Columns::new(s);
    let t_columns = Columns::new(t);
    let mut estimate = (m + rel + tar + g) as u64 + t.nonzeros() as u64;
    for (_, i, _) in y.entries() {
        estimate = estimate.saturating_add(row(s, *i).len() as u64 + row(t, *i).len() as u64);
    }
    for (k, _, _) in x.entries() {
        estimate = estimate.saturating_add(s_columns.count(*k));
    }
    for (l, _, _) in cc.entries() {
        estimate = estimate.saturating_add(t_columns.count(c.selected[*l]));
    }
    budget.reserve(estimate)?;
    budget.charge((m + rel + tar + g) as u64)?;

    // Y S = 0 on every relation and Y U = I_g, one dual row at a time.
    for r in 0..g {
        let mut ys: BTreeMap<usize, BigRational> = BTreeMap::new();
        let mut yu: BTreeMap<usize, BigRational> = BTreeMap::new();
        for (_, i, w) in row(y, r) {
            for (_, k, v) in row(s, *i) {
                budget.charge(cost(w, v))?;
                add_product(ys.entry(*k).or_insert_with(BigRational::zero), w, v);
            }
            for (_, j, v) in row(t, *i) {
                if let Some(&l) = seen.get(j) {
                    budget.charge(cost(w, v))?;
                    add_product(yu.entry(l).or_insert_with(BigRational::zero), w, v);
                }
            }
        }
        if let Some((k, _)) = ys.iter().find(|(_, v)| !v.is_zero()) {
            return reject(format!("Y S is nonzero at dual row {r}, relation {k}"));
        }
        // A missing off-diagonal entry is already zero. Include the diagonal
        // even if untouched, so the ordered scan still reports the first error.
        yu.entry(r).or_insert_with(BigRational::zero);
        for (l, value) in yu {
            let valid = if l == r {
                value.is_one()
            } else {
                value.is_zero()
            };
            if !valid {
                let selected = c.selected[l];
                return reject(format!(
                    "Y U differs from the identity at dual row {r}, selected target {selected}"
                ));
            }
        }
    }

    // T = S X + U C, column by column, on the whole row universe.
    let x_columns = Columns::new(x);
    let c_columns = Columns::new(cc);
    let mut reducible = Vec::new();
    for j in 0..tar {
        let mut rest: BTreeMap<usize, BigRational> = BTreeMap::new();
        for (_, k, a) in x_columns.column(j) {
            for (_, i, v) in s_columns.column(*k) {
                budget.charge(cost(a, v))?;
                add_product(rest.entry(*i).or_insert_with(BigRational::zero), a, v);
            }
        }
        let coordinates = c_columns.column(j);
        for (_, l, a) in coordinates {
            for (_, i, v) in t_columns.column(c.selected[*l]) {
                budget.charge(cost(a, v))?;
                add_product(rest.entry(*i).or_insert_with(BigRational::zero), a, v);
            }
        }
        for (_, i, v) in t_columns.column(j) {
            budget.charge(1)?;
            *rest.entry(*i).or_insert_with(BigRational::zero) -= *v;
        }
        if let Some((i, _)) = rest.iter().find(|(_, v)| !v.is_zero()) {
            return reject(format!("target {j}: S X + U C differs from T at row {i}"));
        }
        if coordinates.is_empty() {
            reducible.push(j);
        }
    }
    Ok(ReductionReplay {
        residual_dimension: g,
        reducible_targets: reducible,
    })
}

/// Propose a batch reduction by solving once per target, then replay it.
///
/// Targets are taken in input order. A target in the span of the relations
/// and earlier representatives gets its coefficients; otherwise the checked
/// inconsistency witness `w` is normalized to `y = w / (w·b)`, every earlier
/// dual row is cleared on the new target, and the target becomes the next
/// representative. One budget covers the whole batch; a refusal is returned
/// unchanged and leaves the question open.
pub fn certify_reduction(
    s: &SparseMatrix,
    t: &SparseMatrix,
    budget: &mut Budget,
) -> Result<ReductionCertificate, LinearError> {
    let (m, rel, tar) = (s.rows(), s.columns(), t.columns());
    if t.rows() != m {
        return Err(LinearError::InvalidMatrix(
            "S and T must have the same number of rows",
        ));
    }
    budget.reserve((m as u64 + 1).saturating_mul(rel as u64 + tar as u64 + 1))?;
    let t_columns = Columns::new(t);
    let target = |j: usize| -> Result<Vec<BigRational>, LinearError> {
        let pairs: Vec<_> = t_columns
            .column(j)
            .iter()
            .map(|(_, i, v)| (*i, (*v).clone()))
            .collect();
        dense_vector(m, &pairs)
    };
    let mut selected: Vec<usize> = Vec::new();
    let mut a = s.clone();
    let mut x_entries: Vec<(usize, usize, BigRational)> = Vec::new();
    // Coordinates of each target: (target, representative, value).
    let mut c_entries: Vec<(usize, usize, BigRational)> = Vec::new();
    let mut duals: Vec<Vec<BigRational>> = Vec::new();
    for j in 0..tar {
        let b = target(j)?;
        let result = solve(&a, &b, budget)?;
        check_solve(&a, &b, &result, budget)?;
        match result {
            SolveCertificate::Solution(z) => {
                for (k, v) in z.iter().enumerate().filter(|(_, v)| !v.is_zero()) {
                    if k < rel {
                        x_entries.push((k, j, v.clone()));
                    } else {
                        c_entries.push((j, k - rel, v.clone()));
                    }
                }
            }
            SolveCertificate::Inconsistent(w) => {
                let pairing: BigRational = w.iter().zip(&b).map(|(u, v)| u * v).sum();
                if pairing.is_zero() {
                    return Err(LinearError::Rejected(
                        "the inconsistency witness pairs to zero".into(),
                    ));
                }
                let y: Vec<BigRational> = w.iter().map(|u| u / &pairing).collect();
                for old in &mut duals {
                    let along: BigRational = old.iter().zip(&b).map(|(u, v)| u * v).sum();
                    if !along.is_zero() {
                        budget.charge(m as u64)?;
                        for (u, v) in old.iter_mut().zip(&y) {
                            *u -= &along * v;
                        }
                    }
                }
                c_entries.push((j, selected.len(), BigRational::one()));
                duals.push(y);
                selected.push(j);
                a = a.append_columns(&[b])?;
            }
        }
    }
    let g = selected.len();
    x_entries.sort_unstable_by_key(|e| (e.0, e.1));
    let mut c_sorted: Vec<_> = c_entries.into_iter().map(|(j, l, v)| (l, j, v)).collect();
    c_sorted.sort_unstable_by_key(|e| (e.0, e.1));
    let y_entries = duals
        .iter()
        .enumerate()
        .flat_map(|(r, v)| {
            v.iter()
                .enumerate()
                .filter(|(_, x)| !x.is_zero())
                .map(move |(i, x)| (r, i, x.clone()))
        })
        .collect();
    let certificate = ReductionCertificate {
        selected,
        coefficients: SparseMatrix::new(rel, tar, x_entries)?,
        coordinates: SparseMatrix::new(g, tar, c_sorted)?,
        duals: SparseMatrix::new(g, m, y_entries)?,
    };
    check_reduction(s, t, &certificate, budget)?;
    Ok(certificate)
}

/// `T = S X + U C` on every row, without the dual rows. Used to accept candidates.
fn spans_targets(
    s: &SparseMatrix,
    t: &SparseMatrix,
    selected: &[usize],
    x: &SparseMatrix,
    c: &SparseMatrix,
    budget: &mut Budget,
) -> Result<bool, LinearError> {
    let (s_columns, t_columns) = (Columns::new(s), Columns::new(t));
    let (x_columns, c_columns) = (Columns::new(x), Columns::new(c));
    for j in 0..t.columns() {
        let mut rest: BTreeMap<usize, BigRational> = BTreeMap::new();
        for (_, k, a) in x_columns.column(j) {
            for (_, i, v) in s_columns.column(*k) {
                budget.charge(cost(a, v))?;
                add_product(rest.entry(*i).or_insert_with(BigRational::zero), a, v);
            }
        }
        for (_, l, a) in c_columns.column(j) {
            for (_, i, v) in t_columns.column(selected[*l]) {
                budget.charge(cost(a, v))?;
                add_product(rest.entry(*i).or_insert_with(BigRational::zero), a, v);
            }
        }
        for (_, i, v) in t_columns.column(j) {
            *rest.entry(*i).or_insert_with(BigRational::zero) -= *v;
        }
        if rest.values().any(|v| !v.is_zero()) {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Propose a batch reduction from one elimination of `[S T]`, then replay it.
///
/// The rational reduced echelon form of `[S T]`, chosen over every column but
/// reconstructed only on the target columns, gives the representatives (target
/// columns that are pivots, in input order) and, for every other target, its
/// coefficients on the pivot relations and representatives. A second
/// elimination solves `[S U]ᵀ Y = [0 I]` for all dual rows at once. Each
/// candidate is checked exactly before it is accepted, so an unlucky prime or a
/// false reconstruction only costs another prime. The answer has the same
/// format and meaning as [`certify_reduction`]; the witnesses may differ.
/// The returned certificate has already passed [`check_reduction`] against
/// this pair. Replay after mutation, deserialization or reuse on other inputs.
pub fn certify_reduction_shared(
    s: &SparseMatrix,
    t: &SparseMatrix,
    budget: &mut Budget,
) -> Result<ReductionCertificate, LinearError> {
    let (m, rel, tar) = (s.rows(), s.columns(), t.columns());
    if t.rows() != m {
        return Err(LinearError::InvalidMatrix(
            "S and T must have the same number of rows",
        ));
    }
    let n = rel + tar;
    budget.reserve((m as u64 + 1).saturating_mul(n as u64 + 1))?;
    let (joined, _) = join_lower_terms(s, t)?;
    let (rows, _) = joined.integer_rows();
    let mut wanted = vec![false; n];
    wanted[rel..].iter_mut().for_each(|w| *w = true);
    let mut found: Option<(Vec<usize>, SparseMatrix, SparseMatrix)> = None;
    let mut accept = |e: &RationalEchelon, budget: &mut Budget| -> Result<bool, LinearError> {
        let mut selected = Vec::new();
        let mut representative = BTreeMap::new();
        for &c in &e.pivot_columns {
            if c >= rel {
                representative.insert(c, selected.len());
                selected.push(c - rel);
            }
        }
        let g = selected.len();
        let (mut xe, mut ce) = (Vec::new(), Vec::new());
        for (k, &f) in e.free_columns.iter().enumerate() {
            let j = f - rel;
            for (i, &pc) in e.pivot_columns.iter().enumerate() {
                let v = &e.values[i][k];
                if v.is_zero() {
                    continue;
                }
                match representative.get(&pc) {
                    Some(&l) => ce.push((l, j, v.clone())),
                    None => xe.push((pc, j, v.clone())),
                }
            }
        }
        for (&c, &l) in &representative {
            ce.push((l, c - rel, BigRational::one()));
        }
        xe.sort_unstable_by_key(|e| (e.0, e.1));
        ce.sort_unstable_by_key(|e| (e.0, e.1));
        let x = SparseMatrix::new(rel, tar, xe)?;
        let c = SparseMatrix::new(g, tar, ce)?;
        if spans_targets(s, t, &selected, &x, &c, budget)? {
            found = Some((selected, x, c));
            return Ok(true);
        }
        Ok(false)
    };
    rational_echelon_selected(&rows, n, &wanted, budget, &mut accept)?;
    let (selected, coefficients, coordinates) = found.ok_or(LinearError::WorkLimit)?;
    let duals = dual_rows(s, t, &selected, budget)?;
    let certificate = ReductionCertificate {
        selected,
        coefficients,
        coordinates,
        duals,
    };
    check_reduction(s, t, &certificate, budget)?;
    Ok(certificate)
}

/// All `g` dual rows from one elimination of `[S U]ᵀ` with the unit right-hand sides.
fn dual_rows(
    s: &SparseMatrix,
    t: &SparseMatrix,
    selected: &[usize],
    budget: &mut Budget,
) -> Result<SparseMatrix, LinearError> {
    let (m, rel, g) = (s.rows(), s.columns(), selected.len());
    if g == 0 {
        return SparseMatrix::new(0, m, vec![]);
    }
    let u = t.select_columns(selected)?;
    // Rows of [S U]ᵀ, then the identity on the representatives as right-hand sides.
    let mut entries: Vec<(usize, usize, BigRational)> = s
        .entries()
        .iter()
        .map(|(i, k, v)| (*k, *i, v.clone()))
        .chain(u.entries().iter().map(|(i, l, v)| (rel + l, *i, v.clone())))
        .chain((0..g).map(|l| (rel + l, m + l, BigRational::one())))
        .collect();
    entries.sort_unstable_by_key(|e| (e.0, e.1));
    let system = SparseMatrix::new(rel + g, m + g, entries)?;
    let (rows, _) = system.integer_rows();
    let mut wanted = vec![false; m + g];
    wanted[m..].iter_mut().for_each(|w| *w = true);
    let mut found = None;
    let mut accept = |e: &RationalEchelon, budget: &mut Budget| -> Result<bool, LinearError> {
        if e.pivot_columns.iter().any(|&c| c >= m) || e.free_columns.len() != g {
            return Ok(false);
        }
        let mut ye = Vec::new();
        for (k, &f) in e.free_columns.iter().enumerate() {
            let r = f - m;
            for (i, &pc) in e.pivot_columns.iter().enumerate() {
                if !e.values[i][k].is_zero() {
                    ye.push((r, pc, e.values[i][k].clone()));
                }
            }
        }
        ye.sort_unstable_by_key(|e| (e.0, e.1));
        let y = SparseMatrix::new(g, m, ye)?;
        // Y S = 0 and Y U = I: the reduction of U by S with C = I and X = 0.
        let trial = ReductionCertificate {
            selected: (0..g).collect(),
            coefficients: SparseMatrix::new(rel, g, vec![])?,
            coordinates: SparseMatrix::new(
                g,
                g,
                (0..g).map(|l| (l, l, BigRational::one())).collect(),
            )?,
            duals: y.clone(),
        };
        if check_reduction(s, &u, &trial, budget).is_ok() {
            found = Some(y);
            return Ok(true);
        }
        Ok(false)
    };
    rational_echelon_selected(&rows, m + g, &wanted, budget, &mut accept)?;
    found.ok_or(LinearError::WorkLimit)
}

/// Join declared relations and allowed lower terms as `S = [S_rel L]`.
/// Returns the concatenation and the split index `k = columns(S_rel)`.
pub fn join_lower_terms(
    relations: &SparseMatrix,
    lower: &SparseMatrix,
) -> Result<(SparseMatrix, usize), LinearError> {
    if relations.rows() != lower.rows() {
        return Err(LinearError::InvalidMatrix(
            "relations and lower terms must have the same number of rows",
        ));
    }
    let k = relations.columns();
    let mut entries: Vec<_> = relations
        .entries()
        .iter()
        .cloned()
        .chain(
            lower
                .entries()
                .iter()
                .map(|(i, j, v)| (*i, k + j, v.clone())),
        )
        .collect();
    entries.sort_unstable_by_key(|e| (e.0, e.1));
    Ok((
        SparseMatrix::new(relations.rows(), k + lower.columns(), entries)?,
        k,
    ))
}

/// Split `X` at row `k` into the relation block and the lower-term block.
pub fn split_coefficients(
    x: &SparseMatrix,
    k: usize,
) -> Result<(SparseMatrix, SparseMatrix), LinearError> {
    if k > x.rows() {
        return Err(LinearError::InvalidMatrix(
            "the split index exceeds the coefficient rows",
        ));
    }
    let (top, bottom): (Vec<_>, Vec<_>) = x.entries().iter().cloned().partition(|e| e.0 < k);
    let bottom = bottom.into_iter().map(|(i, j, v)| (i - k, j, v)).collect();
    Ok((
        SparseMatrix::new(k, x.columns(), top)?,
        SparseMatrix::new(x.rows() - k, x.columns(), bottom)?,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn q(n: i64) -> BigRational {
        BigRational::from_integer(n.into())
    }

    fn columns(rows: usize, cols: &[&[i64]]) -> SparseMatrix {
        let dense: Vec<Vec<BigRational>> = cols
            .iter()
            .map(|c| c.iter().map(|&v| q(v)).collect())
            .collect();
        SparseMatrix::from_columns(rows, &dense).unwrap()
    }

    fn reduce(s: &SparseMatrix, t: &SparseMatrix) -> (ReductionCertificate, ReductionReplay) {
        let mut budget = Budget::new(1 << 32);
        let c = certify_reduction(s, t, &mut budget).unwrap();
        let replay = check_reduction(s, t, &c, &mut budget).unwrap();
        // The shared elimination answers the same question with the same invariants.
        let shared = certify_reduction_shared(s, t, &mut budget).unwrap();
        let again = check_reduction(s, t, &shared, &mut budget).unwrap();
        assert_eq!(again, replay);
        assert_eq!(
            shared.selected, c.selected,
            "both take representatives in input order"
        );
        (c, replay)
    }

    #[test]
    fn exterior_row_is_kept() {
        // One relation (1,1), target (1,0): g = 1, dual (1,-1) up to scale.
        let s = columns(2, &[&[1, 1]]);
        let t = columns(2, &[&[1, 0]]);
        let (c, replay) = reduce(&s, &t);
        assert_eq!(replay.residual_dimension, 1);
        assert_eq!(c.selected, vec![0]);
        assert_eq!(c.duals.entries(), &[(0, 0, q(1)), (0, 1, q(-1))]);
        // A hand-written certificate passes; dropping the exterior row of Y fails.
        let hand = ReductionCertificate {
            selected: vec![0],
            coefficients: SparseMatrix::new(1, 1, vec![]).unwrap(),
            coordinates: SparseMatrix::new(1, 1, vec![(0, 0, q(1))]).unwrap(),
            duals: SparseMatrix::new(1, 2, vec![(0, 0, q(1)), (0, 1, q(-1))]).unwrap(),
        };
        let mut budget = Budget::new(1 << 20);
        assert!(check_reduction(&s, &t, &hand, &mut budget).is_ok());
        let mut cropped = hand.clone();
        cropped.duals = SparseMatrix::new(1, 2, vec![(0, 0, q(1))]).unwrap();
        let e = check_reduction(&s, &t, &cropped, &mut budget).unwrap_err();
        assert!(
            matches!(e, LinearError::Rejected(ref w) if w.contains("Y S")),
            "{e:?}"
        );
        // Appending (0,1) as a relation makes the target reducible; the old separator fails.
        let s2 = columns(2, &[&[1, 1], &[0, 1]]);
        let (c2, replay2) = reduce(&s2, &t);
        assert_eq!(replay2.residual_dimension, 0);
        assert_eq!(c2.coefficients.entries(), &[(0, 0, q(1)), (1, 0, q(-1))]);
        let mut stale = hand.clone();
        stale.coefficients = SparseMatrix::new(2, 1, vec![]).unwrap();
        assert!(check_reduction(&s2, &t, &stale, &mut budget).is_err());
    }

    #[test]
    fn earlier_dual_rows_are_updated() {
        // No relations; targets (1,0), (1,1), (3,1): g = 2, third column (2,1).
        let s = SparseMatrix::new(2, 0, vec![]).unwrap();
        let t = columns(2, &[&[1, 0], &[1, 1], &[3, 1]]);
        let (c, replay) = reduce(&s, &t);
        assert_eq!(replay.residual_dimension, 2);
        assert_eq!(c.selected, vec![0, 1]);
        let third: Vec<_> = c
            .coordinates
            .entries()
            .iter()
            .filter(|e| e.1 == 2)
            .map(|e| e.2.clone())
            .collect();
        assert_eq!(third, vec![q(2), q(1)]);
        assert_eq!(replay.reducible_targets, Vec::<usize>::new());
    }

    #[test]
    fn square_with_diagonal() {
        // Edges 12, 23, 34, 41, 13. Triangles (1,1,0,0,-1) and (0,0,1,1,1).
        let s = columns(5, &[&[1, 1, 0, 0, -1], &[0, 0, 1, 1, 1]]);
        let perimeter = columns(5, &[&[1, 1, 1, 1, 0]]);
        let (c, replay) = reduce(&s, &perimeter);
        assert_eq!(replay.residual_dimension, 0);
        assert_eq!(c.coefficients.entries(), &[(0, 0, q(1)), (1, 0, q(1))]);
        let one = columns(5, &[&[1, 1, 0, 0, -1]]);
        let (_, replay) = reduce(&one, &perimeter);
        assert_eq!(replay.residual_dimension, 1);
    }

    #[test]
    fn empty_shapes_and_combinations() {
        let none = SparseMatrix::new(0, 0, vec![]).unwrap();
        let (c, replay) = reduce(&none, &none);
        assert_eq!((replay.residual_dimension, c.duals.columns()), (0, 0));
        let s = columns(2, &[&[1, 0]]);
        let t = SparseMatrix::new(2, 0, vec![]).unwrap();
        assert_eq!(reduce(&s, &t).1.residual_dimension, 0);
        // Two individually unreachable targets whose difference reduces.
        let t = columns(2, &[&[0, 1], &[1, 1]]);
        let (c, replay) = reduce(&s, &t);
        assert_eq!(replay.residual_dimension, 1);
        assert_eq!(replay.reducible_targets, Vec::<usize>::new());
        let w = c.combination(&[q(-1), q(1)]).unwrap().unwrap();
        assert_eq!(w, vec![q(1)]);
        assert_eq!(c.combination(&[q(1), q(0)]).unwrap(), None);
    }

    #[test]
    fn sparse_dual_identity_preserves_work_and_first_bad_selected_target() {
        let s = columns(3, &[]);
        let t = columns(3, &[&[0, 1, 0], &[0, 0, 1], &[1, 0, 0]]);
        let mut c = ReductionCertificate {
            selected: vec![2, 0, 1],
            coefficients: SparseMatrix::new(0, 3, vec![]).unwrap(),
            coordinates: t.clone(),
            duals: columns(3, &[&[1, 0, 0], &[0, 1, 0], &[0, 0, 1]]),
        };
        let mut budget = Budget::new(18);
        assert_eq!(
            check_reduction(&s, &t, &c, &mut budget)
                .unwrap()
                .residual_dimension,
            3
        );
        assert_eq!(budget.used(), 18);
        let mut tight = Budget::new(17);
        assert_eq!(
            check_reduction(&s, &t, &c, &mut tight),
            Err(LinearError::WorkLimit)
        );
        assert_eq!(tight.used(), 0);

        for ([a, b, d], target) in [
            ([0, 0, 0], 0), // missing diagonal
            ([0, 2, 0], 0), // nonunit diagonal
            ([1, 0, 1], 2), // earlier off-diagonal takes precedence
            ([0, 0, 1], 0), // missing diagonal precedes later entry
            ([0, 1, 1], 1),
        ] {
            c.duals = columns(3, &[&[1, a, 0], &[0, b, 0], &[0, d, 1]]);
            assert_eq!(
                check_reduction(&s, &t, &c, &mut Budget::new(100)),
                Err(LinearError::Rejected(format!(
                    "Y U differs from the identity at dual row 1, selected target {target}"
                )))
            );
        }
    }

    #[test]
    fn mutations_and_budget() {
        let s = columns(3, &[&[1, 1, 0]]);
        let t = columns(3, &[&[1, 0, 0], &[0, 0, 1], &[2, 2, 0]]);
        let (c, replay) = reduce(&s, &t);
        assert_eq!(replay.residual_dimension, 2);
        assert_eq!(replay.reducible_targets, vec![2]);
        let mut budget = Budget::new(1 << 20);
        let mut repeated = c.clone();
        repeated.selected = vec![0, 0];
        assert!(check_reduction(&s, &t, &repeated, &mut budget).is_err());
        let mut out_of_range = c.clone();
        out_of_range.selected = vec![0, 3];
        assert!(check_reduction(&s, &t, &out_of_range, &mut budget).is_err());
        let mut shape = c.clone();
        shape.duals = SparseMatrix::new(2, 2, vec![]).unwrap();
        assert!(check_reduction(&s, &t, &shape, &mut budget).is_err());
        let mut coordinate = c.clone();
        coordinate.coordinates = SparseMatrix::new(2, 3, vec![(0, 0, q(1))]).unwrap();
        assert!(check_reduction(&s, &t, &coordinate, &mut budget).is_err());
        let mut tight = Budget::new(3);
        assert_eq!(
            check_reduction(&s, &t, &c, &mut tight),
            Err(LinearError::WorkLimit)
        );
        assert_eq!(tight.used(), 0, "refused before any product");
        let mut tight = Budget::new(3);
        assert_eq!(
            certify_reduction(&s, &t, &mut tight),
            Err(LinearError::WorkLimit)
        );
    }

    #[test]
    fn prime_multiple_keeps_the_rational_answer() {
        // (1, p) reduces (1, 0) modulo p but not over Q.
        let p = 2_147_483_647;
        let s = columns(2, &[&[1, p]]);
        let t = columns(2, &[&[1, 0]]);
        let (_, replay) = reduce(&s, &t);
        assert_eq!(replay.residual_dimension, 1);
        let false_zero = ReductionCertificate {
            selected: vec![],
            coefficients: SparseMatrix::new(1, 1, vec![(0, 0, q(1))]).unwrap(),
            coordinates: SparseMatrix::new(0, 1, vec![]).unwrap(),
            duals: SparseMatrix::new(0, 2, vec![]).unwrap(),
        };
        let mut budget = Budget::new(1 << 20);
        let e = check_reduction(&s, &t, &false_zero, &mut budget).unwrap_err();
        assert!(
            matches!(e, LinearError::Rejected(ref w) if w.contains("row 1")),
            "{e:?}"
        );
    }

    #[test]
    fn seeded_differential_against_rank() {
        use super::super::rank::certify_rank;
        let mut state: u64 = 52;
        let mut next = |bound: u64| {
            state = state
                .wrapping_mul(6_364_136_223_846_793_005)
                .wrapping_add(1_442_695_040_888_963_407);
            (state >> 33) % bound
        };
        for case in 0..120 {
            let m = 1 + next(5) as usize;
            let (rel, tar) = (next(4) as usize, 1 + next(4) as usize);
            let mut entry = || {
                let v = next(7) as i64 - 3;
                if next(3) == 0 {
                    BigRational::new(v.into(), 2.into())
                } else {
                    q(v)
                }
            };
            let dense = |cols: usize, entry: &mut dyn FnMut() -> BigRational| {
                (0..cols)
                    .map(|_| (0..m).map(|_| entry()).collect::<Vec<_>>())
                    .collect::<Vec<_>>()
            };
            let s_cols = dense(rel, &mut entry);
            let mut t_cols = dense(tar, &mut entry);
            if tar > 1 && case % 3 == 0 {
                // A repeated target and a dependent one.
                t_cols[1] = t_cols[0].clone();
            }
            let s = SparseMatrix::from_columns(m, &s_cols).unwrap();
            let t = SparseMatrix::from_columns(m, &t_cols).unwrap();
            let both = s.append_columns(&t_cols).unwrap();
            let mut budget = Budget::new(1 << 32);
            let expected = certify_rank(&both, false, &mut budget).unwrap().rank
                - certify_rank(&s, false, &mut budget).unwrap().rank;
            let (c, replay) = reduce(&s, &t);
            assert_eq!(replay.residual_dimension, expected, "case {case}");
            for j in 0..tar {
                let mut a = vec![q(0); tar];
                a[j] = q(1);
                let reduces = c.combination(&a).unwrap().is_some();
                assert_eq!(reduces, replay.reducible_targets.contains(&j));
            }
        }
    }

    #[test]
    fn lower_terms_split() {
        let relations = columns(3, &[&[1, 1, 0]]);
        let lower = columns(3, &[&[0, 1, 1]]);
        let (s, k) = join_lower_terms(&relations, &lower).unwrap();
        assert_eq!((s.columns(), k), (2, 1));
        let t = columns(3, &[&[1, 0, -1]]);
        let (c, replay) = reduce(&s, &t);
        assert_eq!(replay.residual_dimension, 0);
        let (x_rel, x_lower) = split_coefficients(&c.coefficients, k).unwrap();
        assert_eq!(x_rel.entries(), &[(0, 0, q(1))]);
        assert_eq!(x_lower.entries(), &[(0, 0, q(-1))]);
        assert!(split_coefficients(&c.coefficients, 3).is_err());
    }
}
