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

/// A nonzero defect certifies the failure of the requested filtration shift.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Defect {
    /// None means every shift works, because the map is zero.
    pub greatest_shift: Option<i32>,
    pub leaks: Vec<(i32, usize)>,
    pub shear_distance: usize,
}

/// Compute the shift bound from the pairs and check each leakage separately
/// as the projected rank of f(F^p) modulo G^(p+shift).
pub fn filtered_defect(
    columns: &[Vec<Q>],
    source: &[i32],
    target: &[i32],
    shift: i32,
    b: &mut Meter,
) -> Result<Defect, String> {
    if !(-33..=33).contains(&shift) {
        return Err("requested shift outside -33..33".into());
    }
    let pairs = match_image(columns, source, target, b)?;
    let greatest_shift = pairs.iter().map(|(i, j)| j - i).min();
    let mut leaks = Vec::new();
    let mut distance = 0;
    let first = target.iter().min().copied().unwrap_or(0) - shift + 1;
    let last = source.iter().max().copied().unwrap_or(0);
    let mut previous = None;
    for p in first..=last {
        b.charge(1 + source.len() * target.len() + pairs.len())?;
        let low: Vec<_> = target
            .iter()
            .enumerate()
            .filter(|(_, j)| **j < p + shift)
            .map(|(i, _)| i)
            .collect();
        // The source set only shrinks and the projection set only grows.
        // Equal sizes at adjacent cuts preserve each ordered index set.
        let shape = (source.iter().filter(|&&i| i >= p).count(), low.len());
        let rank = match previous {
            Some((saved, rank)) if saved == shape => rank,
            _ => {
                let image: Vec<Vec<_>> = columns
                    .iter()
                    .zip(source)
                    .filter(|(_, i)| **i >= p)
                    .map(|(c, _)| low.iter().map(|&j| c[j].clone()).collect())
                    .collect();
                let rank = super::bands::reduce(low.len(), &[], &image, b)?
                    .selected
                    .len();
                previous = Some((shape, rank));
                rank
            }
        };
        if rank
            != pairs
                .iter()
                .filter(|&&(i, j)| i >= p && j < p + shift)
                .count()
        {
            return Err("projected rank disagrees with flag matching".into());
        }
        if rank > 0 {
            leaks.push((p, rank));
        }
        distance += 2 * rank;
    }
    if greatest_shift.is_none_or(|s| s >= shift) != leaks.is_empty() {
        return Err("inconsistent shift bound".into());
    }
    Ok(Defect {
        greatest_shift,
        leaks,
        shear_distance: distance,
    })
}

#[cfg(test)]
mod defect_tests {
    use super::super::bands::q;
    use super::*;
    use enc_core::{
        filtered_map::preserves,
        wide::{Rational128 as W, Rational128Matrix as M},
    };
    #[test]
    fn empty_rectangular_maps_preserve_every_shift() {
        let mut b = Meter::new(1_000_000, 256);
        let expected = Defect {
            greatest_shift: None,
            leaks: vec![],
            shear_distance: 0,
        };
        for shift in [-33, 0, 33] {
            assert_eq!(
                filtered_defect(&[], &[], &[-16, 16], shift, &mut b).unwrap(),
                expected
            );
            assert_eq!(
                filtered_defect(&[vec![], vec![]], &[-16, 16], &[], shift, &mut b).unwrap(),
                expected
            );
            assert_eq!(
                filtered_defect(&[], &[], &[], shift, &mut b).unwrap(),
                expected
            );
        }
    }

    #[test]
    fn leaks_match_the_core_shift_predicate() {
        let src = [2, 2, 0];
        let dst = [0, 2];
        let a = [vec![q(1), q(2)], vec![q(2), q(1)], vec![q(1), q(0)]];
        let data = [1, 2, 1, 2, 1, 0].map(W::from_i128);
        let mut b = Meter::new(1_000_000, 256);
        for shift in [-33, -2, -1, 0, 1, 33] {
            let d = filtered_defect(&a, &src, &dst, shift, &mut b).unwrap();
            assert_eq!(d.greatest_shift, Some(-2));
            assert_eq!(
                d.leaks.is_empty(),
                preserves(&src, &dst, M::new(2, 3, &data).unwrap(), shift).unwrap()
            );
            if shift == 0 {
                assert_eq!(d.leaks, vec![(1, 1), (2, 1)]);
                assert_eq!(d.shear_distance, 4);
            }
        }
        let empty = filtered_defect(&[vec![q(0)]], &[2], &[0], 33, &mut b).unwrap();
        assert_eq!(empty.greatest_shift, None);
        assert!(empty.leaks.is_empty());
    }
}
