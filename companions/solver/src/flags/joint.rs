//! Joint grades of two decreasing filtrations on a rational image.
//!
//! Matrices are columns in their specified order. Each returned pair (i,j)
//! occurs with its multiplicity and has signed displacement j-i.
use crate::{homological::Reduction, Meter};
use num_rational::BigRational as Q;
use num_traits::Signed;
use std::cmp::Reverse;

fn validate(a: &[Vec<Q>], source: &[i32], target: &[i32], b: &mut Meter) -> Result<(), String> {
    if source.len() > 16
        || target.len() > 16
        || a.len() != source.len()
        || a.iter().any(|c| c.len() != target.len())
        || source.iter().chain(target).any(|p| !(-16..=16).contains(p))
    {
        return Err("invalid flag dimensions or levels".into());
    }
    b.charge(1 + source.len() * target.len())?;
    for q in a.iter().flatten() {
        if q.numer().bits().max(q.denom().bits()) > b.max_bits.min(4096) as u64 {
            return Err("budget".into());
        }
        if !q.denom().is_positive()
            || Q::new(q.numer().clone(), q.denom().clone()).denom() != q.denom()
        {
            return Err("noncanonical rational coefficient".into());
        }
    }
    Ok(())
}

/// Match f(F^i) with im(f) intersect G^j for a column matrix f, using
/// at most 16 generators on either side and integer grades in -16..=16.
/// The target slice gives the row count even when there are no columns.
/// Inputs can be intermediate matrices, subject to the 4096-bit ceiling.
pub fn match_image(
    columns: &[Vec<Q>],
    source: &[i32],
    target: &[i32],
    b: &mut Meter,
) -> Result<Vec<(i32, i32)>, String> {
    validate(columns, source, target, b)?;
    let mut cols: Vec<_> = (0..source.len()).collect();
    let mut rows: Vec<_> = (0..target.len()).collect();
    cols.sort_by_key(|&j| Reverse(source[j]));
    rows.sort_by_key(|&i| target[i]);

    // Each prefix ending at a source threshold spans its filtered image.
    // In the projection to target grades < j, exactly the pivots below j
    // survive. Their distinct leading rows make them independent.
    let ordered: Vec<_> = cols
        .iter()
        .map(|&j| rows.iter().map(|&i| columns[j][i].clone()).collect())
        .collect();
    let reduction = Reduction::new(&ordered, b)?;
    let mut pairs: Vec<_> = reduction
        .pivots()
        .map(|(j, i)| (source[cols[j]], target[rows[i]]))
        .collect();
    pairs.sort_unstable();
    Ok(pairs)
}

/// Match two ordered, adapted bases of the same ambient space. The
/// identity map between them has matrix right^(-1) left.
pub fn match_flags(
    left: &[Vec<Q>],
    left_levels: &[i32],
    right: &[Vec<Q>],
    right_levels: &[i32],
    b: &mut Meter,
) -> Result<Vec<(i32, i32)>, String> {
    let n = left_levels.len();
    if right_levels.len() != n {
        return Err("different flag dimensions".into());
    }
    validate(left, left_levels, left_levels, b)?;
    validate(right, right_levels, right_levels, b)?;
    let inverse = Reduction::new(right, b)?;
    if inverse.pivots().count() != n {
        return Err("singular right basis".into());
    }
    let change = left
        .iter()
        .map(|col| inverse.lift(col, b))
        .collect::<Result<Vec<_>, _>>()?;
    let pairs = match_image(&change, left_levels, right_levels, b)?;
    if pairs.len() != n {
        return Err("singular left basis".into());
    }
    Ok(pairs)
}
