//! Bounded, exact band calculus over Q. All matrices are lists of columns.
//! Positive levels vanish off the support. A cut belongs to its left band.
use super::joint::match_flags;
use crate::Meter;
use enc_arbitrary::linear as lin;
use num_rational::BigRational as Q;
use num_traits::{One, Zero};

pub type Columns = Vec<Vec<Q>>;

/// The dual flag W_j is spanned by columns whose level is at least j.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Frame {
    pub levels: Vec<i32>,
    pub basis: Columns,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Bands {
    pub n: usize,
    pub cuts: Vec<Q>,
    /// State k applies on `(cuts[k], cuts[k+1]]`.
    pub states: Vec<Frame>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Leg {
    pub cut: Q,
    pub pairs: Vec<(i32, i32)>,
    pub shifts: Vec<i32>,
    pub degree: i32,
    pub distance: i32,
    pub squared_distance: i32,
    pub pairing: i32,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Profile {
    /// Essential cuts only. Retain the original adapted frames.
    pub bands: Bands,
    /// Row-reduced bases of W_1 through W_16, by interior band.
    pub spaces: Vec<Vec<Columns>>,
    pub legs: Vec<Leg>,
    pub exp_rank: Q,
    pub weight: Q,
    pub epsilon: Q,
    pub simple: bool,
}

pub(super) fn q(x: i32) -> Q {
    Q::from_integer(x.into())
}

pub(super) fn eye(n: usize) -> Columns {
    (0..n)
        .map(|i| (0..n).map(|j| q(i32::from(i == j))).collect())
        .collect()
}

pub(super) fn scalar(x: &Q, limit: usize, b: &mut Meter) -> Result<(), String> {
    let width = x.numer().bits().max(x.denom().bits());
    if width > b.max_bits.min(4096) as u64 {
        return Err("budget".into());
    }
    b.charge(1 + width as usize / 64)?;
    if width > limit as u64
        || x.denom() <= &0.into()
        || Q::new(x.numer().clone(), x.denom().clone()).denom() != x.denom()
    {
        return Err("invalid: noncanonical or oversized rational".into());
    }
    Ok(())
}

fn checked(x: Q, b: &mut Meter) -> Result<Q, String> {
    scalar(&x, 4096, b)?;
    Ok(x)
}

pub(super) fn columns(
    n: usize,
    cols: &[Vec<Q>],
    limit: usize,
    b: &mut Meter,
) -> Result<(), String> {
    b.charge(n.saturating_add(1).saturating_mul(cols.len()))?;
    for col in cols {
        if col.len() != n {
            return Err("invalid: column length".into());
        }
        for x in col {
            scalar(x, limit, b)?;
        }
    }
    Ok(())
}

pub(super) fn linear<T>(
    b: &mut Meter,
    f: impl FnOnce(&mut lin::Budget) -> Result<T, lin::LinearError>,
) -> Result<T, String> {
    let mut budget = lin::Budget::new(b.remaining() as u64);
    let result = f(&mut budget);
    b.charge(budget.used() as usize)?;
    result.map_err(|e| match e {
        lin::LinearError::WorkLimit | lin::LinearError::Capacity => "budget".into(),
        _ => e.to_string(),
    })
}

/// Reduce the target columns modulo the relation columns and replay against both matrices.
pub(crate) fn reduce(
    n: usize,
    s: &[Vec<Q>],
    t: &[Vec<Q>],
    b: &mut Meter,
) -> Result<lin::ReductionCertificate, String> {
    columns(n, s, 4096, b)?;
    columns(n, t, 4096, b)?;
    let c = linear(b, |m| {
        let s = lin::SparseMatrix::from_columns(n, s)?;
        let t = lin::SparseMatrix::from_columns(n, t)?;
        // Includes exact replay on this pair. Reused certificates, e.g.
        // Rees cache hits, are checked separately at the point of use.
        lin::certify_reduction_shared(&s, &t, m)
    })?;
    for mat in [&c.coefficients, &c.coordinates, &c.duals] {
        if mat.max_bits() > b.max_bits.min(4096) as u64 {
            return Err("budget".into());
        }
        b.charge(1 + mat.nonzeros())?;
    }
    Ok(c)
}

pub(crate) fn annihilator(n: usize, cols: &[Vec<Q>], b: &mut Meter) -> Result<Columns, String> {
    columns(n, cols, 4096, b)?;
    b.charge(n.saturating_mul(n))?;
    if n == 0 || cols.is_empty() {
        return Ok(eye(n));
    }
    let kernel = linear(b, |m| {
        let a = lin::SparseMatrix::from_columns(n, cols)?.transpose();
        let c = lin::certify_kernel(&a, m)?;
        lin::check_rank(&a, &c, m)?;
        c.kernel
            .ok_or_else(|| lin::LinearError::Rejected("missing kernel".into()))
    })?;
    columns(n, &kernel.vectors, 4096, b)?;
    Ok(kernel.vectors)
}

pub(super) fn subspace(frame: &Frame, grade: i32) -> Columns {
    frame
        .basis
        .iter()
        .zip(&frame.levels)
        .filter(|(_, l)| **l >= grade)
        .map(|(col, _)| col.clone())
        .collect()
}

/// Inclusive consecutive runs with *the same ordered columns*. Only
/// crossing a level can remove columns. Equal dimensions in unrelated
/// frames never imply equality here.
pub(super) fn grade_runs(frame: &Frame, height: i32) -> impl Iterator<Item = (i32, i32)> + '_ {
    let mut lo = 1;
    (1..=height).filter_map(move |hi| {
        if hi == height || frame.levels.contains(&hi) {
            Some((std::mem::replace(&mut lo, hi + 1), hi))
        } else {
            None
        }
    })
}

pub(super) fn check_frame(n: usize, f: &Frame, b: &mut Meter) -> Result<(), String> {
    if !(1..=12).contains(&n)
        || f.levels.len() != n
        || f.basis.len() != n
        || f.levels.iter().any(|l| !(0..=16).contains(l))
    {
        return Err("invalid: frame shape or grade".into());
    }
    columns(n, &f.basis, 96, b)?;
    if !annihilator(n, &f.basis, b)?.is_empty() {
        return Err("invalid: singular frame".into());
    }
    Ok(())
}

// Row-reduce the transpose. Equal spans give identical rows, including
// when a grade is repeated or the displayed frame has been sheared.
fn canonical(n: usize, mut rows: Columns, b: &mut Meter) -> Result<Columns, String> {
    let mut pivot = 0;
    for j in 0..n {
        b.charge(rows.len())?;
        let Some(k) = (pivot..rows.len()).find(|&k| !rows[k][j].is_zero()) else {
            continue;
        };
        rows.swap(k, pivot);
        let d = rows[pivot][j].clone();
        for x in &mut rows[pivot] {
            *x /= &d;
            scalar(x, 4096, b)?;
        }
        let row = rows[pivot].clone();
        for (i, other) in rows.iter_mut().enumerate() {
            if i != pivot && !other[j].is_zero() {
                let v = other[j].clone();
                for (x, y) in other.iter_mut().zip(&row) {
                    let term = &v * y;
                    scalar(&term, 4096, b)?;
                    *x -= term;
                    scalar(x, 4096, b)?;
                }
            }
        }
        pivot += 1;
    }
    rows.truncate(pivot);
    Ok(rows)
}

pub(super) fn positive(x: &Q, b: &mut Meter) -> Result<(), String> {
    scalar(x, 32, b)?;
    if x <= &Q::zero() {
        return Err("invalid: nonpositive cut".into());
    }
    Ok(())
}

pub(super) fn check_cuts(cuts: &[Q], b: &mut Meter) -> Result<(), String> {
    for cut in cuts {
        positive(cut, b)?;
    }
    if cuts.windows(2).any(|p| p[0] >= p[1]) {
        return Err("invalid: unordered cuts".into());
    }
    Ok(())
}

fn exterior(n: usize) -> Frame {
    Frame {
        levels: vec![0; n],
        basis: eye(n),
    }
}

fn power(x: &Q, k: i32, b: &mut Meter) -> Result<Q, String> {
    let mut value = Q::one();
    for _ in 0..k.unsigned_abs() {
        if k < 0 {
            value /= x;
        } else {
            value *= x;
        }
        scalar(&value, 4096, b)?;
    }
    Ok(value)
}

fn leg(cut: &Q, a: &Frame, z: &Frame, b: &mut Meter) -> Result<Leg, String> {
    let pairs = match_flags(&a.basis, &a.levels, &z.basis, &z.levels, b)?;
    let mut shifts: Vec<_> = pairs.iter().map(|(i, j)| j - i).collect();
    shifts.sort_unstable();
    let degree: i32 = shifts.iter().sum();
    if shifts.iter().all(|&x| x == 0)
        || degree != z.levels.iter().sum::<i32>() - a.levels.iter().sum::<i32>()
    {
        return Err("rejected: inconsistent actual leg".into());
    }
    Ok(Leg {
        cut: cut.clone(),
        degree,
        distance: shifts.iter().map(|x| x.abs()).sum(),
        squared_distance: shifts.iter().map(|x| x * x).sum(),
        pairing: pairs.iter().map(|(i, j)| i * j).sum(),
        pairs,
        shifts,
    })
}

/// Normalize the true support and compute both the band integrals and
/// their independent finite sums or products over the actual legs.
pub fn profile(input: &Bands, b: &mut Meter) -> Result<Profile, String> {
    build(input, 13, b)
}

// Updating the two endpoints may temporarily create two redundant cuts.
fn build(input: &Bands, max_cuts: usize, b: &mut Meter) -> Result<Profile, String> {
    let n = input.n;
    if !(1..=12).contains(&n)
        || input.cuts.len() > max_cuts
        || input.states.len() != input.cuts.len().saturating_sub(1)
    {
        return Err("invalid: band dimensions".into());
    }
    check_cuts(&input.cuts, b)?;
    b.charge(n * n * (1 + 16 * input.states.len()))?;
    let outside = exterior(n);
    let mut bands = Bands {
        n,
        cuts: vec![],
        states: vec![],
    };
    let mut spaces = Vec::new();
    let mut before = &outside;
    let mut previous = vec![Columns::new(); 16];
    let mut legs = Vec::new();
    let (mut exp_rank, mut weight) = (Q::one(), Q::zero());
    let (mut product, mut moment) = (Q::one(), Q::zero());
    for (i, cut) in input.cuts.iter().enumerate() {
        let after = input.states.get(i).unwrap_or(&outside);
        check_frame(n, after, b)?;
        let mut current = Vec::with_capacity(16);
        for (lo, hi) in grade_runs(after, 16) {
            let space = canonical(n, subspace(after, lo), b)?;
            current.extend(std::iter::repeat_n(space, (hi - lo + 1) as usize));
        }
        if let Some(next) = input.cuts.get(i + 1) {
            let c = current.iter().map(Vec::len).sum::<usize>() as i32;
            let ratio = checked(next / cut, b)?;
            let length = checked(next - cut, b)?;
            exp_rank *= power(&ratio, c, b)?;
            weight += checked(length * q(c), b)?;
            scalar(&exp_rank, 4096, b)?;
            scalar(&weight, 4096, b)?;
        }
        if previous == current {
            continue;
        }
        let event = leg(cut, before, after, b)?;
        product *= power(cut, -event.degree, b)?;
        moment -= checked(cut * q(event.degree), b)?;
        scalar(&product, 4096, b)?;
        scalar(&moment, 4096, b)?;
        if !legs.is_empty() {
            bands.states.push(before.clone());
            spaces.push(previous);
        }
        legs.push(event);
        bands.cuts.push(cut.clone());
        before = after;
        previous = current;
    }
    if legs.iter().map(|e| e.degree).sum::<i32>() != 0 || exp_rank != product || weight != moment {
        return Err("rejected: profile identities".into());
    }
    let mut gaps = Vec::new();
    for pair in bands.cuts.windows(2) {
        let ratio = checked(&pair[1] / &pair[0], b)?;
        gaps.push(checked(ratio - Q::one(), b)?);
    }
    let epsilon = gaps.into_iter().min().unwrap_or_else(Q::one);
    scalar(&epsilon, 4096, b)?;
    // For all 1 < t < 1+epsilon, t*a is below the following cut.
    for pair in bands.cuts.windows(2) {
        let bound = checked(&epsilon + Q::one(), b)?;
        if checked(&pair[0] * bound, b)? > pair[1] {
            return Err("rejected: dilation bound".into());
        }
    }
    let simple = legs.len() == 2 && legs[0].shifts.last() == Some(&1) && legs[0].distance == 1;
    Ok(Profile {
        bands,
        spaces,
        legs,
        exp_rank,
        weight,
        epsilon,
        simple,
    })
}

fn at<'a>(bands: &'a Bands, x: &Q, right: bool) -> Option<&'a Frame> {
    let k = bands.cuts.partition_point(|a| a < x || (right && a == x));
    k.checked_sub(1).and_then(|i| bands.states.get(i))
}

/// Evaluate at the point, or at its right limit when right is true.
pub fn evaluate(input: &Bands, x: &Q, right: bool, b: &mut Meter) -> Result<Frame, String> {
    positive(x, b)?;
    let p = profile(input, b)?;
    Ok(at(&p.bands, x, right)
        .cloned()
        .unwrap_or_else(|| exterior(input.n)))
}

/// Identify the unique leg crossed from mu/t to mu under a small dilation.
/// Check the sweep prediction against the actual pair of dual flags.
pub fn dilation_crossing(
    input: &Bands,
    t: &Q,
    mu: &Q,
    b: &mut Meter,
) -> Result<Option<Leg>, String> {
    scalar(t, 96, b)?;
    scalar(mu, 96, b)?;
    let p = profile(input, b)?;
    if mu <= &Q::zero() || t <= &Q::one() || t >= &checked(&p.epsilon + Q::one(), b)? {
        return Err("invalid: expected mu > 0 and 1 < t < 1 + epsilon".into());
    }
    let start = checked(mu / t, b)?;
    let mut crossed = None;
    for event in &p.legs {
        let end = checked(t * &event.cut, b)?;
        let in_sweep = event.cut < *mu && *mu <= end;
        if in_sweep != (start <= event.cut && event.cut < *mu) {
            return Err("rejected: incorrect sweep endpoints".into());
        }
        if in_sweep && crossed.replace(event).is_some() {
            return Err("rejected: multiple legs crossed".into());
        }
    }
    let outside = exterior(input.n);
    let left = at(&p.bands, &start, false).unwrap_or(&outside);
    let right = at(&p.bands, mu, false).unwrap_or(&outside);
    let pairs = match_flags(&left.basis, &left.levels, &right.basis, &right.levels, b)?;
    let valid = match crossed {
        Some(leg) => pairs == leg.pairs,
        None => pairs.iter().all(|(i, j)| i == j),
    };
    if !valid {
        return Err("rejected: sweep disagrees with flags".into());
    }
    Ok(crossed.cloned())
}

/// Replace exactly (lo,hi]. The endpoint tests use the common refinement.
pub fn update(
    input: &Bands,
    lo: &Q,
    hi: &Q,
    replacement: &Frame,
    b: &mut Meter,
) -> Result<Profile, String> {
    positive(lo, b)?;
    positive(hi, b)?;
    if lo > hi {
        return Err("invalid: reversed interval".into());
    }
    let old = profile(input, b)?;
    check_frame(input.n, replacement, b)?;
    if lo == hi {
        return Ok(old);
    }
    let mut cuts: Vec<_> = old
        .bands
        .cuts
        .iter()
        .filter(|x| *x < lo || *x > hi)
        .cloned()
        .collect();
    cuts.extend([lo.clone(), hi.clone()]);
    cuts.sort();
    let outside = exterior(input.n);
    let expected = |x: &Q, right: bool| {
        if (lo < x && x <= hi && !right) || (lo <= x && x < hi && right) {
            replacement
        } else {
            at(&old.bands, x, right).unwrap_or(&outside)
        }
    };
    let states = cuts
        .iter()
        .skip(1)
        .map(|x| expected(x, false).clone())
        .collect();
    let result = build(
        &Bands {
            n: input.n,
            cuts,
            states,
        },
        15,
        b,
    )?;
    if result.bands.cuts.len() > 13 {
        return Err("unsupported: more than 13 actual cuts".into());
    }
    for x in old.bands.cuts.iter().chain([lo, hi]) {
        for right in [false, true] {
            let a = expected(x, right);
            let z = at(&result.bands, x, right).unwrap_or(&outside);
            if a != z
                && match_flags(&a.basis, &a.levels, &z.basis, &z.levels, b)?
                    .iter()
                    .any(|(i, j)| i != j)
            {
                return Err("rejected: wrong boundary".into());
            }
        }
    }
    Ok(result)
}

pub fn move_leg(input: &Bands, a: &Q, target: &Q, b: &mut Meter) -> Result<Profile, String> {
    positive(a, b)?;
    positive(target, b)?;
    let old = profile(input, b)?;
    let i = old
        .bands
        .cuts
        .binary_search(a)
        .map_err(|_| "invalid: not a leg")?;
    if old.bands.cuts[..i].iter().any(|x| x >= target)
        || old.bands.cuts[i + 1..].iter().any(|x| x <= target)
    {
        return Err("invalid: crossed another leg".into());
    }
    if a == target {
        return Ok(old);
    }
    let outside = exterior(input.n);
    let state = at(&old.bands, a, target < a).unwrap_or(&outside);
    let result = update(&old.bands, a.min(target), a.max(target), state, b)?;
    let degree = old.legs[i].degree;
    let ratio = checked(target / a, b)?;
    let displacement = checked(target - a, b)?;
    if result.exp_rank != checked(&old.exp_rank * power(&ratio, -degree, b)?, b)?
        || result.weight != checked(&old.weight - checked(displacement * q(degree), b)?, b)?
        || !old
            .legs
            .iter()
            .map(|e| &e.pairs)
            .eq(result.legs.iter().map(|e| &e.pairs))
    {
        return Err("rejected: move laws".into());
    }
    Ok(result)
}

pub fn dilate(input: &Bands, t: &Q, b: &mut Meter) -> Result<Profile, String> {
    positive(t, b)?;
    let old = profile(input, b)?;
    let mut scaled = old.bands;
    for cut in &mut scaled.cuts {
        *cut *= t;
    }
    let result = profile(&scaled, b)?;
    if result.exp_rank != old.exp_rank || result.weight != old.weight * t {
        return Err("rejected: dilation laws".into());
    }
    Ok(result)
}

/// Pull back dual columns by the transpose of the given primal automorphism.
pub fn pullback(input: &Bands, gamma: &Columns, b: &mut Meter) -> Result<Profile, String> {
    let old = profile(input, b)?;
    let n = input.n;
    if gamma.len() != n {
        return Err("invalid: automorphism dimension".into());
    }
    columns(n, gamma, 96, b)?;
    if !annihilator(n, gamma, b)?.is_empty() {
        return Err("invalid: singular action".into());
    }
    let mut out = old.bands;
    for f in &mut out.states {
        for col in &mut f.basis {
            let mut pulled = Vec::with_capacity(n);
            for g in gamma {
                let mut sum = Q::zero();
                for (u, v) in g.iter().zip(col.iter()) {
                    let term = u * v;
                    scalar(&term, 4096, b)?;
                    sum += term;
                    scalar(&sum, 4096, b)?;
                }
                pulled.push(sum);
            }
            *col = pulled;
        }
    }
    let p = profile(&out, b)?;
    if p.legs != old.legs {
        return Err("rejected: pullback changed leg".into());
    }
    Ok(p)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn example() -> Bands {
        Bands {
            n: 2,
            cuts: vec![q(1), q(2), q(4)],
            states: vec![
                Frame {
                    levels: vec![2, 0],
                    basis: eye(2),
                },
                Frame {
                    levels: vec![0, 1],
                    basis: eye(2),
                },
            ],
        }
    }

    #[test]
    fn exact_endpoints_moves_and_dilation() {
        let b = &mut Meter::new(5_000_000, 256);
        let g = example();
        let base = profile(&g, b).unwrap();
        assert_eq!(
            (&base.exp_rank, &base.weight, &base.epsilon),
            (&q(8), &q(4), &q(1))
        );
        assert_eq!(
            base.legs
                .iter()
                .map(|l| l.shifts.clone())
                .collect::<Vec<_>>(),
            [vec![0, 2], vec![-2, 1], vec![-1, 0]]
        );
        assert_eq!(evaluate(&g, &q(2), false, b).unwrap(), g.states[0]);
        assert_eq!(evaluate(&g, &q(2), true, b).unwrap(), g.states[1]);
        let moved = move_leg(&g, &q(2), &q(3), b).unwrap();
        assert_eq!(
            (&moved.exp_rank, &moved.weight, &moved.epsilon),
            (&q(12), &q(5), &(q(1) / q(3)))
        );
        assert_eq!(move_leg(&moved.bands, &q(3), &q(2), b).unwrap(), base);
        assert_eq!(move_leg(&g, &q(2), &q(2), b).unwrap(), base);
        assert_eq!(
            dilate(&moved.bands, &(q(3) / q(2)), b).unwrap().weight,
            q(15) / q(2)
        );
        for (i, j) in [(2, 0), (2, 1), (2, 4), (2, 5), (3, 3)] {
            assert!(move_leg(&g, &q(i), &q(j), b).is_err());
        }
        let edited = update(&g, &q(2), &q(3), &exterior(2), b).unwrap();
        assert_eq!(
            evaluate(&edited.bands, &q(2), false, b).unwrap(),
            g.states[0]
        );
        assert_eq!(
            evaluate(&edited.bands, &q(3), false, b).unwrap(),
            exterior(2)
        );
        assert_eq!(
            evaluate(&edited.bands, &q(3), true, b).unwrap(),
            g.states[1]
        );
    }

    #[test]
    fn small_dilation_crosses_one_leg_with_closed_right_endpoint() {
        let b = &mut Meter::new(8_000_000, 256);
        let g = example();
        let t = q(3) / q(2);
        for (mu, cut) in [
            (q(1), None),
            (t.clone(), Some(q(1))),
            (q(2), None),
            (q(3), Some(q(2))),
            (q(6), Some(q(4))),
            (q(7), None),
        ] {
            assert_eq!(
                dilation_crossing(&g, &t, &mu, b).unwrap().map(|l| l.cut),
                cut
            );
        }
        assert!(dilation_crossing(&g, &q(2), &q(3), b).is_err());
        let empty = Bands {
            n: 2,
            cuts: vec![q(1)],
            states: vec![],
        };
        let p = profile(&empty, b).unwrap();
        assert_eq!((p.exp_rank, p.weight, p.epsilon), (q(1), q(0), q(1)));
        assert!(p.legs.is_empty());
        assert_eq!(dilation_crossing(&empty, &t, &q(1), b).unwrap(), None);
        assert!(pullback(&empty, &vec![vec![q(1), q(0)]; 2], b).is_err());
    }

    #[test]
    fn changed_lines_changed_presentations_and_pullback() {
        let b = &mut Meter::new(5_000_000, 256);
        let mut g = example();
        g.states[0].levels[0] = 1;
        let p = profile(&g, b).unwrap();
        assert_eq!(p.legs[1].degree, 0);
        assert_eq!(p.legs[1].shifts, [-1, 1]);
        let shear = vec![vec![q(1), q(0)], vec![q(2), q(1)]];
        let inverse = vec![vec![q(1), q(0)], vec![q(-2), q(1)]];
        let pulled = pullback(&g, &shear, b).unwrap();
        assert_eq!(pulled.bands.states[0].basis[0], vec![q(1), q(2)]);
        assert_eq!(pullback(&pulled.bands, &inverse, b).unwrap(), p);
        g.states[1].levels = vec![1, 0];
        g.states[1].basis = shear;
        let simple = profile(&g, b).unwrap();
        assert!(simple.simple);
        assert_eq!(simple.bands.cuts, [q(1), q(4)]);
        assert!(move_leg(&g, &q(2), &q(3), b).is_err());
        assert_eq!(profile(&g, &mut Meter::new(0, 256)).unwrap_err(), "budget");
        g.cuts[0] = Q::new_raw(2.into(), 2.into());
        assert!(profile(&g, b).is_err());
        g.cuts[0] = q(1);
        g.states[1].basis[1] = vec![q(0), q(0)];
        assert!(profile(&g, b).is_err());
    }
}
