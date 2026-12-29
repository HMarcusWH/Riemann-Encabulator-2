//! Incidence in the original dual space. Interval indices refer to the
//! essential bands of the checked profile and include both end indices.
use super::bands::{annihilator, columns, eye, positive, profile, reduce, Bands, Columns, Profile};
use crate::Meter;
use num_rational::BigRational as Q;
use num_traits::Zero;
use std::collections::BTreeMap;

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Intersection {
    pub grade: i32,
    pub basis: Columns,
    /// Coordinates of this basis in the preceding requested grade.
    /// The first grade has no preceding space.
    pub inclusion: Option<Columns>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Interval {
    pub first: usize,
    pub last: usize,
    pub left_open: Q,
    pub right_closed: Q,
    pub levels: Vec<Intersection>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Bar {
    pub left_open: Q,
    pub right_closed: Q,
    pub vector: Vec<Q>,
}

pub(super) fn intersect(
    n: usize,
    a: &[Vec<Q>],
    z: &[Vec<Q>],
    b: &mut Meter,
) -> Result<Columns, String> {
    let mut equations = annihilator(n, a, b)?;
    equations.extend(annihilator(n, z, b)?);
    annihilator(n, &equations, b)
}

fn table(p: &Profile, grades: &[i32], b: &mut Meter) -> Result<Vec<Interval>, String> {
    if grades.is_empty()
        || grades.len() > 16
        || grades.iter().any(|j| !(1..=16).contains(j))
        || grades.windows(2).any(|w| w[0] >= w[1])
    {
        return Err("invalid: expected strictly increasing positive grades <= 16".into());
    }
    let n = p.bands.n;
    let m = p.spaces.len();
    b.charge(1 + m * (m + 1) / 2 * grades.len() * (1 + 2 * n * n))?;
    let mut result = Vec::new();
    for first in 0..m {
        let mut active: Vec<Columns> = grades
            .iter()
            .map(|j| p.spaces[first][*j as usize - 1].clone())
            .collect();
        for last in first..m {
            let mut levels: Vec<Intersection> = Vec::new();
            // Coalesce only identical consecutive pairs of ordered input
            // spaces, then restore every requested inclusion in order.
            if first < last {
                let incoming = |k: usize| &p.spaces[last][grades[k] as usize - 1];
                let mut start = 0;
                while start < grades.len() {
                    let mut end = start + 1;
                    while end < grades.len()
                        && active[start] == active[end]
                        && incoming(start) == incoming(end)
                    {
                        end += 1;
                    }
                    let space = intersect(n, &active[start], incoming(start), b)?;
                    active[start..end].fill(space);
                    start = end;
                }
            }
            for (&grade, space) in grades.iter().zip(&active) {
                let inclusion = if let Some(lower) = levels.last() {
                    if &lower.basis == space {
                        Some(eye(space.len()))
                    } else {
                        let c = reduce(n, &lower.basis, space, b)?;
                        if !c.selected.is_empty() {
                            return Err("rejected: incompatible levels".into());
                        }
                        let mut map = vec![vec![Q::zero(); lower.basis.len()]; space.len()];
                        for (i, j, v) in c.coefficients.entries() {
                            map[*j][*i] = v.clone();
                        }
                        Some(map)
                    }
                } else {
                    None
                };
                levels.push(Intersection {
                    grade,
                    basis: space.clone(),
                    inclusion,
                });
            }
            result.push(Interval {
                first,
                last,
                left_open: p.bands.cuts[first].clone(),
                right_closed: p.bands.cuts[last + 1].clone(),
                levels,
            });
        }
    }
    Ok(result)
}

/// All contiguous intersections, keeping actual vectors at each requested grade.
pub fn interval_intersections(
    input: &Bands,
    grades: &[i32],
    b: &mut Meter,
) -> Result<Vec<Interval>, String> {
    table(&profile(input, b)?, grades, b)
}

fn order_one(input: &Bands, b: &mut Meter) -> Result<Profile, String> {
    let p = profile(input, b)?;
    if p.bands
        .states
        .iter()
        .flat_map(|f| &f.levels)
        .any(|&j| j > 1)
    {
        return Err("unsupported: higher order requires compatible bases".into());
    }
    Ok(p)
}

/// Lift representatives in X_lr modulo its two one-band extensions, longest
/// intervals first. Only the chosen target columns survive in the output.
pub fn order_one_bars(input: &Bands, b: &mut Meter) -> Result<Vec<Bar>, String> {
    let p = order_one(input, b)?;
    let mut intervals = table(&p, &[1], b)?;
    intervals.sort_by_key(|x| std::cmp::Reverse(x.last - x.first));
    let mut spaces: BTreeMap<(usize, usize), Columns> = BTreeMap::new();
    let mut bars = Vec::new();
    for x in intervals {
        let mut neighbors = Vec::new();
        if let Some(i) = x.first.checked_sub(1) {
            neighbors.extend_from_slice(&spaces[&(i, x.last)][..]);
        }
        if x.last + 1 < p.spaces.len() {
            neighbors.extend_from_slice(&spaces[&(x.first, x.last + 1)][..]);
        }
        let target = &x.levels[0].basis;
        let c = reduce(input.n, &neighbors, target, b)?;
        for j in c.selected {
            bars.push(Bar {
                left_open: x.left_open.clone(),
                right_closed: x.right_closed.clone(),
                vector: target[j].clone(),
            });
        }
        spaces.insert((x.first, x.last), target.clone());
    }
    check_bars(&p, &bars, b)?;
    Ok(bars)
}

/// Recompute the common nullspace from all defining equations. Verify
/// membership, independence and spanning even for one-band intervals.
fn check_bars(p: &Profile, bars: &[Bar], b: &mut Meter) -> Result<(), String> {
    let n = p.bands.n;
    let cuts = &p.bands.cuts;
    if bars.len() > n * p.spaces.len() {
        return Err("rejected: too many bars".into());
    }
    for bar in bars {
        positive(&bar.left_open, b)?;
        positive(&bar.right_closed, b)?;
        if bar.left_open >= bar.right_closed
            || cuts.binary_search(&bar.left_open).is_err()
            || cuts.binary_search(&bar.right_closed).is_err()
        {
            return Err("rejected: bar endpoints".into());
        }
        columns(n, std::slice::from_ref(&bar.vector), 4096, b)?;
    }
    let defining = p
        .spaces
        .iter()
        .map(|spaces| annihilator(n, &spaces[0], b))
        .collect::<Result<Vec<_>, _>>()?;
    for first in 0..p.spaces.len() {
        let mut equations = Vec::new();
        for (last, forms) in defining.iter().enumerate().skip(first) {
            b.charge(1 + n * forms.len())?;
            equations.extend_from_slice(forms);
            let space = annihilator(n, &equations, b)?;
            b.charge(1 + bars.len() * (1 + n))?;
            let active: Columns = bars
                .iter()
                .filter(|v| v.left_open <= cuts[first] && cuts[last + 1] <= v.right_closed)
                .map(|v| v.vector.clone())
                .collect();
            // The common nullspace basis is independent. A spanning list
            // of exactly the same cardinality is a basis in both directions.
            if active.len() != space.len() || !reduce(n, &active, &space, b)?.selected.is_empty() {
                return Err("rejected: bars do not give an interval basis".into());
            }
        }
    }
    Ok(())
}

pub fn verify_bars(input: &Bands, bars: &[Bar], b: &mut Meter) -> Result<(), String> {
    check_bars(&order_one(input, b)?, bars, b)
}

#[cfg(test)]
mod tests {
    use super::super::bands::{eye, q, Frame};
    use super::super::joint::match_flags;
    use super::*;

    #[test]
    fn through_and_relay() {
        let b = &mut Meter::new(8_000_000, 256);
        let mut g = Bands {
            n: 2,
            cuts: (1..=4).map(q).collect(),
            states: [[1, 0], [1, 1], [1, 0]]
                .into_iter()
                .map(|v| Frame {
                    levels: v.to_vec(),
                    basis: eye(2),
                })
                .collect(),
        };
        let mut through = order_one_bars(&g, b).unwrap();
        let endpoints = |bars: &[Bar]| {
            bars.iter()
                .map(|v| (v.left_open.clone(), v.right_closed.clone()))
                .collect::<Vec<_>>()
        };
        assert_eq!(endpoints(&through), [(q(1), q(4)), (q(2), q(3))]);
        let good = through.clone();
        through[1].vector = through[0].vector.clone();
        assert!(verify_bars(&g, &through, b).is_err());
        through[1].right_closed = q(9);
        assert!(verify_bars(&g, &through, b).is_err());
        g.states[2].levels = vec![0, 1];
        assert!(verify_bars(&g, &good, b).is_err());
        let relay = order_one_bars(&g, b).unwrap();
        assert_eq!(endpoints(&relay), [(q(1), q(3)), (q(2), q(4))]);
    }

    #[test]
    fn all_pairs_agree_but_triple_differs() {
        let b = &mut Meter::new(9_000_000, 256);
        let e = eye(3);
        let mut g = Bands {
            n: 3,
            cuts: (1..=4).map(q).collect(),
            states: vec![
                e.clone(),
                vec![e[0].clone(), e[2].clone(), e[1].clone()],
                vec![e[0].clone(), vec![q(0), q(1), q(1)], e[1].clone()],
            ]
            .into_iter()
            .map(|basis| Frame {
                levels: vec![2, 2, 0],
                basis,
            })
            .collect(),
        };
        for expected in [1, 0] {
            for (i, j) in [(0, 1), (1, 2), (0, 2)] {
                let (a, z) = (&g.states[i], &g.states[j]);
                assert_eq!(
                    match_flags(&a.basis, &a.levels, &z.basis, &z.levels, b).unwrap(),
                    [(0, 2), (2, 0), (2, 2)]
                );
            }
            let p = profile(&g, b).unwrap();
            assert_eq!((p.exp_rank, p.weight), (q(256), q(12)));
            let intervals = interval_intersections(&g, &[1, 2], b).unwrap();
            assert_eq!(intervals.len(), 6);
            let triple = &intervals[2];
            assert_eq!((triple.first, triple.last), (0, 2));
            assert_eq!(triple.levels[0].basis.len(), expected);
            assert_eq!(triple.levels[1].inclusion, Some(eye(expected)));
            assert!(order_one_bars(&g, b).is_err());
            g.states[2].basis = vec![e[1].clone(), e[2].clone(), e[0].clone()];
        }
    }
}
