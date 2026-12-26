//! Compact exactness certificates over Q, without constructing ker S.
use super::{field::Field, gap::product_is_zero, Budget, LinearError, SparseMatrix};
use std::collections::BTreeMap;

/// A square submatrix of the original input, nonsingular at a good prime.
#[derive(Clone, Debug)]
pub struct Minor {
    pub rows: Vec<usize>,
    pub columns: Vec<usize>,
    pub prime: u64,
}

/// Lower bounds meeting at the middle dimension.
#[derive(Clone, Debug)]
pub struct Exactness {
    pub m: Minor,
    pub s: Minor,
}

const LIMIT: usize = 4_000_000;
fn guard(a: &SparseMatrix, b: &mut Budget) -> Result<(), LinearError> {
    if a.columns().max(a.rows()).max(a.nonzeros()) > LIMIT || a.max_bits() > 16384 {
        return Err(LinearError::Capacity);
    }
    b.charge((a.rows() + a.columns() + a.nonzeros()) as u64)
}

// A selected minor is replayed only on its rows and columns. Pivot order
// is irrelevant. Track original column IDs through short-column ordering.
fn select(
    a: &SparseMatrix,
    p: u64,
    selected: Option<&Minor>,
    bound: usize,
    budget: &mut Budget,
) -> Result<Option<Minor>, LinearError> {
    let f = Field::new(p).ok_or(LinearError::NotPrime)?;
    let mut keep = vec![selected.is_none(); a.rows()];
    let mut active = vec![selected.is_none(); a.columns()];
    if let Some(m) = selected {
        for (ids, mask) in [(&m.rows, &mut keep), (&m.columns, &mut active)] {
            for &i in ids {
                if i >= mask.len() || mask[i] {
                    return Err(LinearError::Rejected("invalid minor indices".into()));
                }
                mask[i] = true;
            }
        }
    }
    let mut cols = vec![Vec::new(); a.columns()];
    for (i, j, q) in a.entries() {
        if keep[*i] && active[*j] {
            let Some(v) = f.ratio(q.numer(), q.denom()) else {
                return Ok(None);
            };
            if v != 0 {
                cols[*j].push((*i, v));
            }
        }
    }
    let mut order: Vec<_> = (0..cols.len()).filter(|&j| !cols[j].is_empty()).collect();
    order.sort_unstable_by_key(|&j| (cols[j].len(), j));
    let mut basis = BTreeMap::<usize, Vec<(usize, u64)>>::new();
    let mut result = Minor {
        rows: vec![],
        columns: vec![],
        prime: p,
    };
    let mut fill = 0;
    for j in order {
        if result.rows.len() == bound {
            break;
        }
        let mut v: BTreeMap<_, _> = std::mem::take(&mut cols[j]).into_iter().collect();
        while let Some((i, t)) = v.pop_last() {
            if let Some(row) = basis.get(&i) {
                budget.charge(row.len() as u64 + 1)?;
                for &(k, c) in row {
                    let z = f.add(v.get(&k).copied().unwrap_or(0), f.neg(f.mul(t, c)));
                    if z == 0 {
                        v.remove(&k);
                    } else {
                        v.insert(k, z);
                    }
                }
            } else {
                budget.charge(v.len() as u64 + 1)?;
                fill += v.len() + 1;
                if fill > LIMIT {
                    return Err(LinearError::Capacity);
                }
                let inv = f.inv(t);
                basis.insert(i, v.into_iter().map(|(k, c)| (k, f.mul(c, inv))).collect());
                result.rows.push(i);
                result.columns.push(j);
                break;
            }
        }
    }
    Ok(Some(result))
}

/// A zero composite and complementary rank lower bounds suffice.
pub fn check_exactness(
    m: &SparseMatrix,
    s: &SparseMatrix,
    c: &Exactness,
    b: &mut Budget,
) -> Result<(), LinearError> {
    guard(m, b)?;
    guard(s, b)?;
    if c.m.rows.len().checked_add(c.s.rows.len()) != Some(m.columns()) || !product_is_zero(m, s, b)?
    {
        return Err(LinearError::Rejected(
            "dimensions or nonzero composite".into(),
        ));
    }
    for (a, w) in [(m, &c.m), (s, &c.s)] {
        if w.rows.len() != w.columns.len()
            || select(a, w.prime, Some(w), w.rows.len(), b)?
                .is_none_or(|x| x.rows.len() != w.rows.len())
        {
            return Err(LinearError::Rejected("singular or undefined minor".into()));
        }
    }
    Ok(())
}

/// None is inconclusive, never evidence of a gap.
pub fn certify_exactness(
    m: &SparseMatrix,
    s: &SparseMatrix,
    b: &mut Budget,
) -> Result<Option<Exactness>, LinearError> {
    guard(m, b)?;
    guard(s, b)?;
    if !product_is_zero(m, s, b)? {
        return Err(LinearError::InvalidMatrix("nonzero composite"));
    }
    let mut best: [Option<Minor>; 2] = [None, None];
    for prime in [2147483629, 2147483647, 1000000007] {
        for (i, a) in [m, s].into_iter().enumerate() {
            // The product has already been checked on all columns, even
            // when only a short prefix is needed to find this minor.
            let bound = m.columns() - best[1 - i].as_ref().map_or(0, |w| w.rows.len());
            let w = &mut best[i];
            if let Some(v) = select(a, prime, None, bound, b)? {
                if w.as_ref().is_none_or(|old| v.rows.len() > old.rows.len()) {
                    *w = Some(v);
                }
            }
        }
        if let [Some(x), Some(y)] = &best {
            if x.rows.len() + y.rows.len() == m.columns() {
                return Ok(Some(Exactness {
                    m: x.clone(),
                    s: y.clone(),
                }));
            }
        }
    }
    Ok(None)
}

#[cfg(test)]
mod tests {
    use super::*;
    use num_rational::BigRational as Q;
    use num_traits::One;

    #[test]
    fn replay_includes_unselected_tail() {
        let m = SparseMatrix::new(1, 2, vec![(0, 0, Q::one())]).unwrap();
        let s = SparseMatrix::new(2, 2, vec![(1, 0, Q::one())]).unwrap();
        let mut work = Budget::new(1_000_000);
        let mut c = certify_exactness(&m, &s, &mut work).unwrap().unwrap();
        check_exactness(&m, &s, &c, &mut work).unwrap();
        let t = SparseMatrix::new(2, 2, vec![(0, 1, Q::one()), (1, 0, Q::one())]).unwrap();
        assert!(check_exactness(&m, &t, &c, &mut work).is_err());
        c.s.prime = 9;
        assert!(check_exactness(&m, &s, &c, &mut work).is_err());
        c.s.prime = 5;
        c.s.columns[0] = 1;
        assert!(check_exactness(&m, &s, &c, &mut work).is_err());
    }

    #[test]
    fn empty_minor_and_unmet_bounds() {
        let m = SparseMatrix::new(0, 1, vec![]).unwrap();
        let mut work = Budget::new(1_000_000);
        let s = SparseMatrix::new(1, 0, vec![]).unwrap();
        assert!(certify_exactness(&m, &s, &mut work).unwrap().is_none());
        let s = SparseMatrix::new(1, 1, vec![(0, 0, Q::one())]).unwrap();
        let c = certify_exactness(&m, &s, &mut work).unwrap().unwrap();
        assert!(c.m.rows.is_empty());
        check_exactness(&m, &s, &c, &mut work).unwrap();
    }
}
