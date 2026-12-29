//! Support over Q. R1 eliminates free columns before arranging the lines.
use super::{
    certify_kernel, certify_reduction_shared, check_rank, check_reduction, check_solve, solve,
    Budget, LinearError, RankCertificate, ReductionCertificate, SolveCertificate, SparseMatrix,
};
use num_rational::BigRational as Q;
use num_traits::{One, Zero};
use std::collections::{BTreeMap, VecDeque};

type Result<T> = std::result::Result<T, LinearError>;
type Point = [Q; 2];
type Histogram = BTreeMap<Point, BTreeMap<Q, usize>>;

/// The particular point and complete kernel refer to the charged system
/// C_A x = C_b whenever the free-column reduction is present.
#[derive(Clone, Debug)]
pub struct AffineMinimum {
    pub reduction: Option<ReductionCertificate>,
    pub particular: Vec<Q>,
    pub rank: RankCertificate,
    pub parameters: Vec<Q>,
    pub method: String,
}
/// Points and inconsistency witnesses are in original coordinates.
#[derive(Clone, Debug)]
pub enum AffineSupportCertificate {
    Inconsistent(Vec<Q>),
    Feasible(Vec<Q>),
    ZeroCost(Vec<Q>),
    Minimum(Vec<Q>, Box<AffineMinimum>),
}

fn reject(why: &str) -> LinearError {
    LinearError::Rejected(why.into())
}
fn free_columns(a: &SparseMatrix, b: &[Q], charged: &[usize]) -> Result<Vec<usize>> {
    if b.len() != a.rows()
        || charged.windows(2).any(|p| p[0] >= p[1])
        || charged.last().is_some_and(|&j| j >= a.columns())
    {
        return Err(LinearError::InvalidMatrix("invalid charges or rhs length"));
    }
    Ok((0..a.columns())
        .filter(|j| charged.binary_search(j).is_err())
        .collect())
}

fn reduced(r: &ReductionCertificate, n: usize) -> Result<(SparseMatrix, Vec<Q>)> {
    let a = r.coordinates.select_columns(&(0..n).collect::<Vec<_>>())?;
    let mut b = vec![Q::zero(); a.rows()];
    for (i, j, v) in r.coordinates.entries() {
        if *j == n {
            b[*i] = v.clone();
        }
    }
    Ok((a, b))
}

fn lift(
    x: &[Q],
    charged: &[usize],
    free: &[usize],
    r: Option<&ReductionCertificate>,
) -> Result<Vec<Q>> {
    let Some(r) = r else { return Ok(x.to_vec()) };
    let mut weights: Vec<_> = x.iter().map(|q| -q).collect();
    weights.push(Q::one());
    let y = r
        .combination(&weights)?
        .ok_or_else(|| reject("unliftable point"))?;
    let mut full = vec![Q::zero(); charged.len() + free.len()];
    for (&j, v) in charged.iter().zip(x).chain(free.iter().zip(&y)) {
        full[j] = v.clone();
    }
    Ok(full)
}

/// Connected bipartite panel graph proposal. On a conflict, odd cycle or
/// disconnected graph the caller falls back to general rational solving.
fn panels(a: &SparseMatrix, b: &[Q]) -> Option<Vec<Q>> {
    if a.columns() == 0 || a.nonzeros() != 2 * a.rows() {
        return None;
    }
    let mut edges = vec![Vec::new(); a.columns()];
    for (i, row) in a.entries().chunks_exact(2).enumerate() {
        let ((r, j, u), (s, k, v)) = (&row[0], &row[1]);
        if *r != i || s != r || u != v || !(u.is_one() || (-u).is_one()) {
            return None;
        }
        edges[*j].push((*k, u * &b[i]));
        edges[*k].push((*j, v * &b[i]));
    }
    let mut x = vec![Q::zero(); edges.len()];
    let mut colors = vec![0i8; edges.len()];
    let mut queue = VecDeque::from([0usize]);
    colors[0] = 1;
    while let Some(i) = queue.pop_front() {
        for (j, total) in &edges[i] {
            if colors[*j] == 0 {
                colors[*j] = -colors[i];
                x[*j] = total - &x[i];
                queue.push_back(*j);
            } else if colors[i] == colors[*j] || &x[i] + &x[*j] != *total {
                return None;
            }
        }
    }
    (!colors.contains(&0)).then_some(x)
}

fn histogram(x: &[Q], k: &[Vec<Q>], work: &mut Budget) -> Result<(Histogram, usize)> {
    if k.len() > 2 || k.iter().any(|d| d.len() != x.len()) {
        return Err(reject("requires all directions in dimension at most two"));
    }
    work.charge(1 + 8 * x.len() as u64)?;
    let mut h = Histogram::new();
    let mut total = 0;
    for (i, value) in x.iter().enumerate() {
        let mut row = [Q::zero(), Q::zero()];
        for (a, v) in row.iter_mut().zip(k) {
            *a = v[i].clone();
        }
        if let Some(scale) = row.iter().find(|q| !q.is_zero()).cloned() {
            total += 1;
            let normal = row.map(|q| q / &scale);
            *h.entry(normal)
                .or_default()
                .entry(-value / scale)
                .or_default() += 1;
        } else if !value.is_zero() {
            total += 1;
        }
    }
    Ok((h, total))
}
fn lower(h: &Histogram, total: usize) -> usize {
    total
        - h.values()
            .map(|v| v.values().max().copied().unwrap_or(0))
            .sum::<usize>()
}
fn score(h: &Histogram, total: usize, p: &Point) -> usize {
    total
        - h.iter()
            .map(|(r, v)| {
                v.get(&(&r[0] * &p[0] + &r[1] * &p[1]))
                    .copied()
                    .unwrap_or(0)
            })
            .sum::<usize>()
}

/// Stream representatives of each line and each nonparallel intersection.
/// At any point the vanishing coordinates' normals have rank 0, 1 or 2.
fn minimum(h: &Histogram, total: usize, work: &mut Budget) -> Result<(usize, Point)> {
    let mut point = [Q::zero(), Q::zero()];
    let mut best = score(h, total, &point);
    let floor = lower(h, total);
    if best == floor {
        return Ok((best, point));
    }
    let (mut pairs, mut lines) = (0u64, 0u64);
    for offsets in h.values() {
        pairs = pairs.saturating_add(lines.saturating_mul(offsets.len() as u64));
        lines += offsets.len() as u64;
    }
    let visits = pairs.saturating_add(lines).saturating_mul(h.len() as u64);
    if visits > 5_000_000 {
        return Err(LinearError::WorkLimit);
    }
    work.charge(32 * visits)?;
    let mut visit = |p: Point| {
        let cost = score(h, total, &p);
        if cost < best {
            point = p;
            best = cost;
        }
        cost == floor
    };
    'done: for (i, (a, offsets)) in h.iter().enumerate() {
        for c in offsets.keys() {
            let p = if a[0].is_zero() {
                [Q::zero(), c.clone()]
            } else {
                [c.clone(), Q::zero()]
            };
            if visit(p) {
                break 'done;
            }
            for (b, others) in h.iter().take(i) {
                let det = &a[0] * &b[1] - &a[1] * &b[0];
                for d in others.keys() {
                    if visit([
                        (c * &b[1] - d * &a[1]) / &det,
                        (d * &a[0] - c * &b[0]) / &det,
                    ]) {
                        break 'done;
                    }
                }
            }
        }
    }
    Ok((best, point))
}
fn evaluate(x: &[Q], k: &[Vec<Q>], t: &[Q]) -> Vec<Q> {
    let mut z = x.to_vec();
    for (v, s) in k.iter().zip(t) {
        for (a, b) in z.iter_mut().zip(v) {
            *a += b * s;
        }
    }
    z
}
/// Return an original-coordinate incumbent if the charged dimension exceeds two.
pub fn certify_affine_support(
    matrix: &SparseMatrix,
    rhs: &[Q],
    charged: &[usize],
    work: &mut Budget,
) -> Result<AffineSupportCertificate> {
    use AffineSupportCertificate::*;
    let free = free_columns(matrix, rhs, charged)?;
    work.charge(1 + matrix.nonzeros() as u64 + matrix.columns() as u64)?;
    if rhs.iter().all(Zero::is_zero) {
        return Ok(ZeroCost(vec![Q::zero(); matrix.columns()]));
    }
    if charged.is_empty() {
        return Ok(match solve(matrix, rhs, work)? {
            SolveCertificate::Solution(x) => ZeroCost(x),
            SolveCertificate::Inconsistent(y) => Inconsistent(y),
        });
    }
    let reduction = if free.is_empty() {
        None
    } else {
        let s = matrix.select_columns(&free)?;
        let t = matrix
            .select_columns(charged)?
            .append_columns(&[rhs.to_vec()])?;
        // The constructor replays its own fresh reduction. Imported
        // certificates still pass through check_affine_support below.
        Some(certify_reduction_shared(&s, &t, work)?)
    };
    let (a, b) = if let Some(r) = &reduction {
        reduced(r, charged.len())?
    } else {
        (matrix.clone(), rhs.to_vec())
    };
    let x = if b.iter().all(Zero::is_zero) {
        vec![Q::zero(); a.columns()]
    } else if let Some(x) = panels(&a, &b) {
        x
    } else {
        match solve(&a, &b, work)? {
            SolveCertificate::Solution(x) => x,
            SolveCertificate::Inconsistent(y) => {
                return Ok(Inconsistent(match &reduction {
                    Some(r) => r.duals.apply_left(&y),
                    None => y,
                }))
            }
        }
    };
    let initial = lift(&x, charged, &free, reduction.as_ref())?;
    if x.iter().all(Zero::is_zero) {
        return Ok(ZeroCost(initial));
    }
    if a.columns() > a.rows() + 2 {
        return Ok(Feasible(initial));
    }
    let rank = match certify_kernel(&a, work) {
        Ok(c) => c,
        Err(LinearError::WorkLimit) => return Ok(Feasible(initial)),
        Err(e) => return Err(e),
    };
    let k = &rank
        .kernel
        .as_ref()
        .ok_or_else(|| reject("missing kernel"))?
        .vectors;
    if k.len() > 2 {
        return Ok(Feasible(initial));
    }
    let (h, total) = histogram(&x, k, work)?;
    let (cost, point) = match minimum(&h, total, work) {
        Ok(answer) => answer,
        Err(LinearError::WorkLimit) => return Ok(Feasible(initial)),
        Err(e) => return Err(e),
    };
    let parameters = point[..k.len()].to_vec();
    let y = lift(
        &evaluate(&x, k, &parameters),
        charged,
        &free,
        reduction.as_ref(),
    )?;
    if cost == 0 {
        return Ok(ZeroCost(y));
    }
    let method = if k.is_empty() {
        "unique"
    } else if cost == lower(&h, total) {
        "histogram"
    } else {
        "plane"
    };
    Ok(Minimum(
        y,
        Box::new(AffineMinimum {
            reduction,
            particular: x,
            rank,
            parameters,
            method: method.into(),
        }),
    ))
}

/// Check the original rows, the complete charged kernel and the support bound.
pub fn check_affine_support(
    matrix: &SparseMatrix,
    rhs: &[Q],
    charged: &[usize],
    proof: &AffineSupportCertificate,
    work: &mut Budget,
) -> Result<()> {
    use AffineSupportCertificate::*;
    let free = free_columns(matrix, rhs, charged)?;
    let x = match proof {
        Inconsistent(y) => {
            return check_solve(
                matrix,
                rhs,
                &SolveCertificate::Inconsistent(y.clone()),
                work,
            )
        }
        ZeroCost(x) | Feasible(x) | Minimum(x, _) => x,
    };
    check_solve(matrix, rhs, &SolveCertificate::Solution(x.clone()), work)?;
    let cost = charged.iter().filter(|&&i| !x[i].is_zero()).count();
    let p = match proof {
        Minimum(_, p) => p,
        ZeroCost(_) if cost != 0 => return Err(reject("nonzero cost")),
        _ => return Ok(()),
    };
    let (a, b) = match (&p.reduction, free.is_empty()) {
        (Some(r), false) => {
            let s = matrix.select_columns(&free)?;
            let t = matrix
                .select_columns(charged)?
                .append_columns(&[rhs.to_vec()])?;
            check_reduction(&s, &t, r, work)?;
            reduced(r, charged.len())?
        }
        (None, true) => (matrix.clone(), rhs.to_vec()),
        _ => return Err(reject("wrong free-column reduction")),
    };
    check_solve(
        &a,
        &b,
        &SolveCertificate::Solution(p.particular.clone()),
        work,
    )?;
    check_rank(&a, &p.rank, work)?;
    let k = &p
        .rank
        .kernel
        .as_ref()
        .ok_or_else(|| reject("missing kernel"))?
        .vectors;
    if p.parameters.len() != k.len() || k.len() > 2 {
        return Err(reject("invalid parameter count"));
    }
    let z = evaluate(&p.particular, k, &p.parameters);
    if lift(&z, charged, &free, p.reduction.as_ref())? != *x {
        return Err(reject("point differs from the lifted solution"));
    }
    let (h, total) = histogram(&p.particular, k, work)?;
    let bound = match p.method.as_str() {
        "unique" if k.is_empty() => total,
        "histogram" if !k.is_empty() => lower(&h, total),
        "plane" if k.len() == 2 => minimum(&h, total, work)?.0,
        _ => return Err(reject("inapplicable affine method")),
    };
    if bound != cost {
        return Err(reject("optimality is not proved"));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use AffineSupportCertificate::*;
    fn q(i: i64) -> Q {
        Q::from_integer(i.into())
    }
    fn matrix(rows: &[&[i64]]) -> SparseMatrix {
        SparseMatrix::from_dense(
            &rows
                .iter()
                .map(|r| r.iter().copied().map(q).collect())
                .collect::<Vec<_>>(),
        )
        .unwrap()
    }
    #[test]
    fn affine_plane_and_coverage() {
        let a = matrix(&[&[1, 1, 1]]);
        let b = [q(1)];
        let costs = [0, 1, 2];
        let mut budget = Budget::new(1_000_000);
        let mut proof = certify_affine_support(&a, &b, &costs, &mut budget).unwrap();
        let verify = |c: &AffineSupportCertificate, work: &mut Budget| {
            check_affine_support(&a, &b, &costs, c, work)
        };
        let mut replay = Budget::new(1_000_000);
        verify(&proof, &mut replay).unwrap();
        assert_eq!(
            verify(&proof, &mut Budget::new(replay.used() - 1)),
            Err(LinearError::WorkLimit)
        );
        let Minimum(_, ref mut p) = proof else {
            panic!()
        };
        assert_eq!(p.method, "plane");
        p.method = "histogram".into();
        assert!(verify(&proof, &mut budget).is_err());
        let Minimum(_, ref mut p) = proof else {
            panic!()
        };
        p.method = "plane".into();
        p.rank.kernel.as_mut().unwrap().vectors.pop();
        assert!(verify(&proof, &mut budget).is_err());
    }
    #[test]
    fn affine_relative_and_odd_cycle() {
        let mut budget = Budget::new(1_000_000);
        let a = matrix(&[&[1, 1, 0, 1], &[1, 0, 1, 0], &[1, 0, 0, 0], &[0, 0, 0, 0]]);
        for b in [[q(0), q(0), q(1), q(0)], [q(0), q(0), q(1), q(1)]] {
            let proof = certify_affine_support(&a, &b, &[0], &mut budget).unwrap();
            check_affine_support(&a, &b, &[0], &proof, &mut budget).unwrap();
            assert_eq!(matches!(proof, Inconsistent(_)), b[3].is_one());
        }
        let a = matrix(&[&[1, 1, 0], &[1, 0, 1], &[0, 1, 1]]);
        let b = [q(1), q(1), q(1)];
        let proof = certify_affine_support(&a, &b, &[0, 1, 2], &mut budget).unwrap();
        check_affine_support(&a, &b, &[0, 1, 2], &proof, &mut budget).unwrap();
        let Minimum(_, p) = proof else { panic!() };
        assert_eq!(p.method, "unique");
    }
}
