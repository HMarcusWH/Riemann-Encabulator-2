//! Modular row reduction and multimodular reconstruction of a rational row echelon form.

use super::field::{reconstruct, Field, Primes};
use super::{Budget, LinearError};
use num_bigint::BigInt;
use num_integer::Integer;
use num_rational::BigRational;
use num_traits::{One, Zero};

/// Integer rows as `(column, value)` pairs.
pub(crate) type IntegerRows = [Vec<(usize, BigInt)>];

/// A dense row-major matrix of residues.
pub(crate) struct ModMatrix {
    rows: usize,
    columns: usize,
    data: Vec<u64>,
}

impl ModMatrix {
    pub(crate) fn reduce(rows: &IntegerRows, columns: usize, field: Field) -> Self {
        let mut data = vec![0; rows.len() * columns];
        for (i, row) in rows.iter().enumerate() {
            for (j, v) in row {
                data[i * columns + j] = field.residue(v);
            }
        }
        Self {
            rows: rows.len(),
            columns,
            data,
        }
    }

    pub(crate) fn row(&self, i: usize) -> &[u64] {
        &self.data[i * self.columns..(i + 1) * self.columns]
    }
}

/// Row echelon data of one modular reduction.
pub(crate) struct Echelon {
    pub pivot_rows: Vec<usize>,
    pub pivot_columns: Vec<usize>,
    /// Normalized pivot rows, triangular or fully reduced as requested.
    pub reduced: ModMatrix,
}

impl Echelon {
    pub(crate) fn rank(&self) -> usize {
        self.pivot_columns.len()
    }
}

#[inline]
fn axpy(dst: &mut [u64], src: &[u64], factor: u64, field: Field) {
    // dst += factor * src. Residues are below p, so each product and sum fits.
    if field.small() {
        for (d, s) in dst.iter_mut().zip(src) {
            *d = field.reduce_small(*d + factor * *s);
        }
    } else {
        for (d, s) in dst.iter_mut().zip(src) {
            *d = field.add(*d, field.mul(factor, *s));
        }
    }
}

/// Gaussian elimination modulo a prime. The chosen pivot rows and columns
/// form a minor whose determinant is nonzero modulo p. With `full`, rows
/// above each pivot are cleared too, giving the reduced row echelon form.
pub(crate) fn echelon(
    m: ModMatrix,
    field: Field,
    full: bool,
    budget: &mut Budget,
) -> Result<Echelon, LinearError> {
    eliminate(m, field, full, None, budget)
}

// With selected columns only those entries of the reduced rows may be
// consumed. Keep all columns for pivot decisions. Profiled callers keep
// the original Gauss–Jordan update order to measure the same live fill.
fn eliminate(
    mut m: ModMatrix,
    field: Field,
    full: bool,
    selected: Option<&[usize]>,
    budget: &mut Budget,
) -> Result<Echelon, LinearError> {
    let (rows, columns) = (m.rows, m.columns);
    let nnz = |data: &[u64]| data.iter().filter(|&&v| v != 0).count();
    let mut live = 0;
    if let Some(stats) = budget.stats.as_mut() {
        stats.modular_passes += 1;
        live = nnz(&m.data);
        stats.peak_nonzeros = stats.peak_nonzeros.max(live);
        stats.peak_matrix_bytes = stats
            .peak_matrix_bytes
            .max(core::mem::size_of_val(m.data.as_slice()));
    }
    let mut active = Vec::new();
    let mut origin: Vec<usize> = (0..rows).collect();
    let mut pivot_columns = Vec::new();
    let mut k = 0;
    for c in 0..columns {
        if k == rows {
            break;
        }
        let Some(pivot) = (k..rows).find(|&i| m.data[i * columns + c] != 0) else {
            continue;
        };
        if pivot != k {
            for j in c..columns {
                m.data.swap(pivot * columns + j, k * columns + j);
            }
            origin.swap(pivot, k);
        }
        let width = columns - c;
        let start = if full { 0 } else { k + 1 };
        budget.charge((rows - start) as u64 * width as u64)?;
        let (above, rest) = m.data.split_at_mut(k * columns);
        let (pivot_row, below) = rest.split_at_mut(columns);
        let source = &mut pivot_row[c..];
        let inverse = field.inv(source[0]);
        // Cache the nonzero part of a sparse pivot, retaining the original
        // width for budget charges. Stop indexing once dense work is cheaper.
        active.clear();
        let limit = width / 4;
        for (j, x) in source.iter_mut().enumerate() {
            if *x != 0 {
                *x = field.mul(*x, inverse);
                if active.len() < limit {
                    active.push((j, *x));
                }
            }
        }
        let sparse = active.len() < limit;
        let first = if selected.is_some() { k + 1 } else { start };
        for i in first..rows {
            if i == k {
                continue;
            }
            let row = if i < k {
                &mut above[i * columns..(i + 1) * columns]
            } else {
                &mut below[(i - k - 1) * columns..(i - k) * columns]
            };
            let f = row[c];
            if f != 0 {
                let dst = &mut row[c..];
                let factor = field.neg(f);
                let before = if budget.stats.is_some() { nnz(dst) } else { 0 };
                if sparse && field.small() {
                    for &(j, s) in &active {
                        dst[j] = field.reduce_small(dst[j] + factor * s);
                    }
                } else if sparse {
                    for &(j, s) in &active {
                        dst[j] = field.add(dst[j], field.mul(factor, s));
                    }
                } else {
                    axpy(dst, source, factor, field);
                }
                if let Some(stats) = budget.stats.as_mut() {
                    live = live - before + nnz(dst);
                    stats.peak_nonzeros = stats.peak_nonzeros.max(live);
                }
            }
        }
        pivot_columns.push(c);
        k += 1;
    }
    if let Some(wanted) = selected {
        // The pivot block is unit upper triangular. Solve U X = B for
        // just the requested columns B. Later pivots have zero entries
        // left of their own pivot, so each stored multiplier is still valid.
        for (i, &c) in pivot_columns.iter().enumerate().rev() {
            let (above, rest) = m.data.split_at_mut(i * columns);
            let pivot = &rest[..columns];
            for row in above.chunks_exact_mut(columns) {
                let f = row[c];
                if f != 0 {
                    let factor = field.neg(f);
                    for &j in wanted {
                        row[j] = field.add(row[j], field.mul(factor, pivot[j]));
                    }
                }
            }
        }
    }
    // Keep the pivot prefix in its original allocation. A second dense
    // copy peaks at twice the workspace on a wide, full-row-rank problem.
    m.rows = k;
    m.data.truncate(m.rows * columns);
    m.data.shrink_to_fit();
    Ok(Echelon {
        pivot_rows: origin[..k].to_vec(),
        pivot_columns,
        reduced: m,
    })
}

/// The determinant of a square integer minor modulo p, by a separate elimination.
pub(crate) fn minor_determinant(
    rows: &IntegerRows,
    minor_rows: &[usize],
    minor_columns: &[usize],
    field: Field,
    budget: &mut Budget,
) -> Result<u64, LinearError> {
    let n = minor_rows.len();
    let mut position = std::collections::HashMap::with_capacity(n);
    for (k, &c) in minor_columns.iter().enumerate() {
        position.insert(c, k);
    }
    let mut a = vec![vec![0u64; n]; n];
    for (r, &i) in minor_rows.iter().enumerate() {
        for (j, v) in &rows[i] {
            if let Some(&k) = position.get(j) {
                a[r][k] = field.residue(v);
            }
        }
    }
    let mut det = 1 % field.modulus();
    for c in 0..n {
        budget.charge(((n - c) * (n - c)) as u64)?;
        let Some(p) = (c..n).find(|&r| a[r][c] != 0) else {
            return Ok(0);
        };
        if p != c {
            a.swap(p, c);
            det = field.neg(det);
        }
        det = field.mul(det, a[c][c]);
        let inverse = field.inv(a[c][c]);
        let pivot: Vec<u64> = a[c][c..].iter().map(|&x| field.mul(x, inverse)).collect();
        for row in a.iter_mut().skip(c + 1) {
            let f = row[c];
            if f != 0 {
                axpy(&mut row[c..], &pivot, field.neg(f), field);
            }
        }
    }
    Ok(det)
}

/// A rational reduced row echelon form: pivot columns and, for each pivot
/// row, the entries in the non-pivot columns.
pub(crate) struct RationalEchelon {
    pub field: Field,
    pub pivot_rows: Vec<usize>,
    pub pivot_columns: Vec<usize>,
    pub free_columns: Vec<usize>,
    /// `values[i][k]` is the reduced entry in pivot row i and free column k.
    pub values: Vec<Vec<BigRational>>,
}

/// Reconstruct the rational reduced echelon form from residues modulo
/// successive primes. `accept` sees each candidate and returns true once it
/// has checked it exactly; unlucky primes and false reconstructions are
/// discarded. Only primes that reproduce the best pivot pattern are combined.
pub(crate) fn rational_echelon(
    rows: &IntegerRows,
    columns: usize,
    budget: &mut Budget,
    accept: &mut dyn FnMut(&RationalEchelon, &mut Budget) -> Result<bool, LinearError>,
) -> Result<RationalEchelon, LinearError> {
    rational_echelon_selected(rows, columns, &vec![true; columns], budget, accept)
}

/// As [`rational_echelon`], but reconstruct only the free columns marked in
/// `wanted`. Pivots are still chosen over every column, so the pivot pattern
/// is that of the whole matrix; `free_columns` lists only the wanted ones.
pub(crate) fn rational_echelon_selected(
    rows: &IntegerRows,
    columns: usize,
    wanted: &[bool],
    budget: &mut Budget,
    accept: &mut dyn FnMut(&RationalEchelon, &mut Budget) -> Result<bool, LinearError>,
) -> Result<RationalEchelon, LinearError> {
    reconstruct_rows(rows, columns, wanted, None, budget, accept)
}

/// Reuse the normalized triangular first-prime rows from a rank probe.
/// Only back substitution remains. A full-rank probe that needs no kernel
/// never pays for this step.
pub(crate) fn continue_rank(
    rows: &IntegerRows,
    columns: usize,
    mut first: Echelon,
    budget: &mut Budget,
    accept: &mut dyn FnMut(&RationalEchelon, &mut Budget) -> Result<bool, LinearError>,
) -> Result<RationalEchelon, LinearError> {
    let field = Primes::new().next().expect("first rank prime");
    let data = &mut first.reduced.data;
    for (i, &c) in first.pivot_columns.iter().enumerate().rev() {
        let (above, tail) = data.split_at_mut(i * columns);
        let pivot = &tail[c..columns];
        budget.charge((i + 1) as u64 * pivot.len() as u64)?;
        for row in above.chunks_exact_mut(columns) {
            if row[c] != 0 {
                let f = field.neg(row[c]);
                axpy(&mut row[c..], pivot, f, field);
            }
        }
        if let Some(stats) = budget.stats.as_mut() {
            stats.peak_nonzeros = stats
                .peak_nonzeros
                .max(data.iter().filter(|&&v| v != 0).count());
        }
    }
    reconstruct_rows(
        rows,
        columns,
        &vec![true; columns],
        Some(first),
        budget,
        accept,
    )
}

fn reconstruct_rows(
    rows: &IntegerRows,
    columns: usize,
    wanted: &[bool],
    mut first: Option<Echelon>,
    budget: &mut Budget,
    accept: &mut dyn FnMut(&RationalEchelon, &mut Budget) -> Result<bool, LinearError>,
) -> Result<RationalEchelon, LinearError> {
    let mut best: Option<(Vec<usize>, Vec<usize>, Field)> = None;
    let mut contributing = 0;
    let mut residues: Vec<Vec<BigInt>> = Vec::new();
    let mut modulus = BigInt::one();
    let mut free: Vec<usize> = Vec::new();
    let selected = (budget.stats.is_none() && wanted.iter().filter(|&&v| v).count() < columns / 4)
        .then(|| (0..columns).filter(|&j| wanted[j]).collect::<Vec<_>>());
    for field in Primes::new() {
        let e = if let Some(seed) = first.take() {
            seed
        } else {
            eliminate(
                ModMatrix::reduce(rows, columns, field),
                field,
                true,
                selected.as_deref(),
                budget,
            )?
        };
        let better = match &best {
            None => true,
            Some((pivots, _, _)) => {
                e.rank() > pivots.len() || (e.rank() == pivots.len() && e.pivot_columns < *pivots)
            }
        };
        let same = best
            .as_ref()
            .is_some_and(|(pivots, _, _)| *pivots == e.pivot_columns);
        if better {
            if let Some(stats) = budget.stats.as_mut() {
                stats.unlucky_primes += contributing;
            }
            contributing = 1;
            let mut is_pivot = vec![false; columns];
            for &c in &e.pivot_columns {
                is_pivot[c] = true;
            }
            free = (0..columns)
                .filter(|&c| !is_pivot[c] && wanted[c])
                .collect();
            residues = (0..e.rank())
                .map(|i| {
                    free.iter()
                        .map(|&f| BigInt::from(e.reduced.row(i)[f]))
                        .collect()
                })
                .collect();
            modulus = BigInt::from(field.modulus());
            best = Some((e.pivot_columns.clone(), e.pivot_rows.clone(), field));
        } else if same {
            contributing += 1;
            // Chinese remaindering: x ≡ old (mod M), x ≡ r (mod p).
            let p = BigInt::from(field.modulus());
            let m_inv = field.inv(field.residue(&modulus));
            budget.charge((residues.len() * free.len()) as u64 * (modulus.bits() / 64 + 1))?;
            for (i, row) in residues.iter_mut().enumerate() {
                let reduced = e.reduced.row(i);
                for (x, &f) in row.iter_mut().zip(&free) {
                    let r = reduced[f];
                    let delta = field.mul(field.add(r, field.neg(field.residue(x))), m_inv);
                    *x += &modulus * BigInt::from(delta);
                }
            }
            modulus *= p;
        } else {
            if let Some(stats) = budget.stats.as_mut() {
                stats.unlucky_primes += 1;
            }
            continue;
        }
        let (pivots, pivot_rows, first_field) = best.as_ref().expect("set above");
        let Some(values) = reconstruct_all(&residues, &modulus, budget)? else {
            continue;
        };
        if let Some(stats) = budget.stats.as_mut() {
            for q in values.iter().flatten() {
                stats.peak_reconstructed_bits = stats
                    .peak_reconstructed_bits
                    .max(q.numer().bits().max(q.denom().bits()));
            }
        }
        let candidate = RationalEchelon {
            field: *first_field,
            pivot_rows: pivot_rows.clone(),
            pivot_columns: pivots.clone(),
            free_columns: free.clone(),
            values,
        };
        if accept(&candidate, budget)? {
            return Ok(candidate);
        }
    }
    Err(LinearError::WorkLimit)
}

fn reconstruct_all(
    residues: &[Vec<BigInt>],
    modulus: &BigInt,
    budget: &mut Budget,
) -> Result<Option<Vec<Vec<BigRational>>>, LinearError> {
    let rows = residues.len();
    let free = residues.first().map_or(0, Vec::len);
    let mut values = vec![vec![BigRational::zero(); free]; rows];
    // Entries of one free column share denominators. Carry the running
    // denominator so most entries reconstruct as integers.
    for k in 0..free {
        let mut denominator = BigInt::one();
        for i in 0..rows {
            budget.charge(modulus.bits() / 16 + 1)?;
            // Zero reconstructs to 0/1 regardless of the running denominator.
            // Keep the initialized zero and the same logical work charge.
            if residues[i][k].is_zero() {
                continue;
            }
            let scaled = (&residues[i][k] * &denominator).mod_floor(modulus);
            let Some((a, b)) = reconstruct(&scaled, modulus) else {
                return Ok(None);
            };
            values[i][k] = BigRational::new(a, &b * &denominator);
            denominator *= b;
            if denominator.bits() * 2 > modulus.bits() {
                return Ok(None);
            }
        }
    }
    Ok(Some(values))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rows(dense: &[&[i64]]) -> Vec<Vec<(usize, BigInt)>> {
        dense
            .iter()
            .map(|r| {
                r.iter()
                    .enumerate()
                    .filter(|(_, v)| **v != 0)
                    .map(|(j, v)| (j, BigInt::from(*v)))
                    .collect()
            })
            .collect()
    }

    #[test]
    fn modular_rank_and_minor() {
        let a = rows(&[&[1, 2, 3], &[2, 4, 6], &[1, 0, 1]]);
        let field = Field::new((1 << 31) - 1).unwrap();
        let mut budget = Budget::new(1_000_000);
        let e = echelon(ModMatrix::reduce(&a, 3, field), field, true, &mut budget).unwrap();
        assert_eq!(e.rank(), 2);
        let det = minor_determinant(&a, &e.pivot_rows, &e.pivot_columns, field, &mut budget);
        assert_ne!(det.unwrap(), 0);
        // Singular minor: the first two rows are dependent.
        assert_eq!(
            minor_determinant(&a, &[0, 1], &[0, 1], field, &mut budget).unwrap(),
            0
        );
    }

    #[test]
    fn unlucky_prime_is_replaced() {
        // Over Q the pivots are columns 0 and 1. Modulo 2³¹−1 the first
        // column vanishes, which changes the pivot pattern.
        let p = (1i64 << 31) - 1;
        let a = rows(&[&[p, 1], &[0, 1]]);
        let mut budget = Budget::new(10_000_000);
        // Accept a candidate only when every implied kernel vector is exact.
        let mut exact = |c: &RationalEchelon, _: &mut Budget| {
            Ok(c.free_columns.iter().enumerate().all(|(k, &f)| {
                let mut v = vec![BigRational::zero(); 2];
                v[f] = BigRational::one();
                for (i, &pc) in c.pivot_columns.iter().enumerate() {
                    v[pc] = -c.values[i][k].clone();
                }
                a.iter().all(|row| {
                    row.iter()
                        .map(|(j, x)| BigRational::from_integer(x.clone()) * &v[*j])
                        .sum::<BigRational>()
                        .is_zero()
                })
            }))
        };
        let r = rational_echelon(&a, 2, &mut budget, &mut exact).unwrap();
        assert_eq!(r.pivot_columns, vec![0, 1]);
    }
}
