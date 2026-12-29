//! Equal-characteristic Rees model over `Q[[u]]`, sigma(u) = 2u.
//! A finite presentation denotes a full preimage. All coordinates in the
//! quotient are degree-major, in blocks of n primal coordinates.
use super::bands::{
    annihilator, check_frame, columns, eye, grade_runs, linear, q, reduce, scalar, subspace,
    Columns, Frame,
};
use super::intervals::intersect;
use super::joint::match_flags;
use crate::Meter;
use enc_arbitrary::linear as lin;
use num_rational::BigRational as Q;
use num_traits::{One, Zero};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Tail {
    /// All coefficients from degree H onward are unconstrained.
    FullPreimage,
    Unknown,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Truncation {
    pub n: usize,
    pub height: usize,
    pub tail: Tail,
    /// At most n*height columns. Linear dependence is allowed.
    pub generators: Columns,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Lattice {
    pub truncation: Truncation,
    /// U_r = annihilator(W_{r+1}), for 0 <= r < height.
    pub layers: Vec<Columns>,
    pub colength: usize,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Operator {
    MultiplyByU,
    SubstituteTwiceU,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Obstruction {
    pub operator: Operator,
    pub generator: usize,
    pub image: Vec<Q>,
    /// A row killing all input columns and taking value 1 on the image.
    pub separator: Vec<Q>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Recognition {
    Stable { frame: Frame, lattice: Lattice },
    Unstable(Obstruction),
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Comparison {
    pub pairs: Vec<(i32, i32)>,
    pub shifts: Vec<i32>,
    pub lengths: BTreeMap<i32, i32>,
    /// Columns correspond to the matched pairs in order.
    pub simultaneous_dual: Columns,
    pub simultaneous_primal: Columns,
}

fn size(n: usize, h: usize, b: &mut Meter) -> Result<usize, String> {
    if !(1..=12).contains(&n) || h > 16 {
        return Err("invalid: Rees dimensions".into());
    }
    let d = n * h;
    b.charge(1 + d * d)?;
    Ok(d)
}

fn flag_layers(frame: &Frame, h: usize, b: &mut Meter) -> Result<Vec<Columns>, String> {
    let n = frame.levels.len();
    size(n, h, b)?;
    check_frame(n, frame, b)?;
    if frame.levels.iter().any(|&j| j > h as i32) {
        return Err("invalid: flag exceeds height bound".into());
    }
    expanded_layers(frame, h, b)
}

fn expanded_layers(frame: &Frame, h: usize, b: &mut Meter) -> Result<Vec<Columns>, String> {
    let n = frame.levels.len();
    let mut layers = Vec::with_capacity(h);
    for (lo, hi) in grade_runs(frame, h as i32) {
        let space = annihilator(n, &subspace(frame, lo), b)?;
        b.charge((hi - lo) as usize * (1 + n * space.len()))?;
        layers.extend(std::iter::repeat_n(space, (hi - lo + 1) as usize));
    }
    Ok(layers)
}

fn embed(n: usize, layers: Vec<Columns>, b: &mut Meter) -> Result<Lattice, String> {
    let h = layers.len();
    let d = size(n, h, b)?;
    let mut generators = Vec::new();
    for (r, layer) in layers.iter().enumerate() {
        for v in layer {
            let mut column = vec![Q::zero(); d];
            column[r * n..(r + 1) * n].clone_from_slice(v);
            generators.push(column);
        }
    }
    let colength = d
        .checked_sub(generators.len())
        .ok_or("rejected: layer dimension")?;
    let truncation = Truncation {
        n,
        height: h,
        tail: Tail::FullPreimage,
        generators,
    };
    Ok(Lattice {
        truncation,
        layers,
        colength,
    })
}

/// Construct the full preimage by homogeneous coefficient constraints.
pub fn rees_lattice(frame: &Frame, h: usize, b: &mut Meter) -> Result<Lattice, String> {
    let lattice = embed(frame.levels.len(), flag_layers(frame, h, b)?, b)?;
    if lattice.colength as i32 != frame.levels.iter().sum::<i32>() {
        return Err("rejected: colength identity".into());
    }
    Ok(lattice)
}

fn validate(t: &Truncation, b: &mut Meter) -> Result<usize, String> {
    let d = size(t.n, t.height, b)?;
    if t.tail != Tail::FullPreimage {
        return Err("unsupported: unknown tail".into());
    }
    if t.generators.len() > d {
        return Err("invalid: too many quotient generators".into());
    }
    columns(d, &t.generators, 96, b)?;
    Ok(d)
}

fn image(n: usize, v: &[Q], op: Operator, b: &mut Meter) -> Result<Vec<Q>, String> {
    b.charge(1 + v.len())?;
    let mut out = vec![Q::zero(); v.len()];
    match op {
        Operator::MultiplyByU => {
            if v.len() > n {
                out[n..].clone_from_slice(&v[..v.len() - n]);
            }
        }
        Operator::SubstituteTwiceU => {
            for (j, x) in v.iter().enumerate() {
                let v = x * q(1 << (j / n));
                scalar(&v, 4096, b)?;
                out[j] = v;
            }
        }
    }
    Ok(out)
}

fn dot(x: &[Q], y: &[Q], b: &mut Meter) -> Result<Q, String> {
    let mut sum = Q::zero();
    for (u, v) in x.iter().zip(y) {
        let term = u * v;
        scalar(&term, 4096, b)?;
        sum += term;
        scalar(&sum, 4096, b)?;
    }
    Ok(sum)
}

/// Check a negative witness directly on the original presentation.
pub fn verify_obstruction(t: &Truncation, w: &Obstruction, b: &mut Meter) -> Result<(), String> {
    let d = validate(t, b)?;
    let v = t
        .generators
        .get(w.generator)
        .ok_or("rejected: generator index")?;
    columns(d, std::slice::from_ref(&w.image), 4096, b)?;
    columns(d, std::slice::from_ref(&w.separator), 4096, b)?;
    if image(t.n, v, w.operator, b)? != w.image || dot(&w.separator, &w.image, b)? != Q::one() {
        return Err("rejected: invalid image witness".into());
    }
    for col in &t.generators {
        if !dot(&w.separator, col, b)?.is_zero() {
            return Err("rejected: invalid separator".into());
        }
    }
    Ok(())
}

fn contained(n: usize, small: &[Vec<Q>], large: &[Vec<Q>], b: &mut Meter) -> Result<(), String> {
    if !reduce(n, large, small, b)?.selected.is_empty() {
        return Err("rejected: subspace containment".into());
    }
    Ok(())
}

/// Recover the flag by homogeneous projections, then verify the entire
/// finite quotient in both directions. The tail premise is checked first.
pub fn rees_recognize(t: &Truncation, b: &mut Meter) -> Result<Recognition, String> {
    let d = validate(t, b)?;
    let n = t.n;
    for op in [Operator::MultiplyByU, Operator::SubstituteTwiceU] {
        let targets = t
            .generators
            .iter()
            .map(|v| image(n, v, op, b))
            .collect::<Result<Columns, _>>()?;
        let c = reduce(d, &t.generators, &targets, b)?;
        if let Some(&j) = c.selected.first() {
            let mut separator = vec![Q::zero(); d];
            for (i, k, v) in c.duals.entries() {
                if *i == 0 {
                    separator[*k] = v.clone();
                }
            }
            let w = Obstruction {
                operator: op,
                generator: j,
                image: targets[j].clone(),
                separator,
            };
            verify_obstruction(t, &w, b)?;
            return Ok(Recognition::Unstable(w));
        }
    }
    // Sigma has distinct eigenvalues 2^r. Its homogeneous projections are
    // literal coefficient blocks. Recover their annihilators in reverse.
    let mut frame = Frame {
        basis: vec![],
        levels: vec![],
    };
    let mut deeper = eye(n);
    for grade in (0..=t.height).rev() {
        let space = if grade == 0 {
            eye(n)
        } else {
            let r = grade - 1;
            let block: Columns = t
                .generators
                .iter()
                .map(|v| v[r * n..grade * n].to_vec())
                .collect();
            contained(n, &block, &deeper, b)?;
            let forms = annihilator(n, &block, b)?;
            deeper = annihilator(n, &forms, b)?;
            forms
        };
        let complement = reduce(n, &frame.basis, &space, b)?;
        for k in complement.selected {
            frame.basis.push(space[k].clone());
            frame.levels.push(grade as i32);
        }
    }
    if frame.basis.len() != n {
        return Err("rejected: reconstruction dimension".into());
    }
    // Internal recovered coefficients can exceed the raw-input bit limit.
    let layers = expanded_layers(&frame, t.height, b)?;
    let lattice = embed(n, layers, b)?;
    let rebuilt = &lattice.truncation.generators;
    contained(d, rebuilt, &t.generators, b)?;
    contained(d, &t.generators, rebuilt, b)?;
    if lattice.colength as i32 != frame.levels.iter().sum::<i32>() {
        return Err("rejected: reconstructed colength".into());
    }
    Ok(Recognition::Stable { frame, lattice })
}

// Index by the two actual ordered matrices. Rank and field are constant
// for this comparison. Every occurrence replays against its own matrices.
type Cache<'a> = BTreeMap<(&'a [Vec<Q>], &'a [Vec<Q>]), lin::ReductionCertificate>;

fn residual<'a>(
    n: usize,
    s: &'a [Vec<Q>],
    t: &'a [Vec<Q>],
    cache: &mut Cache<'a>,
    b: &mut Meter,
) -> Result<i32, String> {
    b.charge(1 + n * (s.len() + t.len()))?;
    if let Some(c) = cache.get(&(s, t)) {
        return linear(b, |m| {
            let a = lin::SparseMatrix::from_columns(n, s)?;
            let z = lin::SparseMatrix::from_columns(n, t)?;
            Ok(lin::check_reduction(&a, &z, c, m)?.residual_dimension as i32)
        });
    }
    let c = reduce(n, s, t, b)?;
    let value = c.selected.len() as i32;
    cache.insert((s, t), c);
    Ok(value)
}

fn layer<'a>(layers: &'a [Columns], r: i32, full: &'a Columns) -> &'a [Vec<Q>] {
    if r < 0 {
        &[]
    } else {
        layers.get(r as usize).unwrap_or(full)
    }
}

// Lift the quotients I_ij/(I_(i+1,j) + I_(i,j+1)) in the shared dual
// ambient space. Check both induced flags and the primal duality matrix.
fn simultaneous(
    a: &Frame,
    z: &Frame,
    pairs: &[(i32, i32)],
    b: &mut Meter,
) -> Result<(Columns, Columns), String> {
    let n = a.levels.len();
    let mut dual = Vec::new();
    let mut start = 0;
    while start < pairs.len() {
        let (i, j) = pairs[start];
        let count = pairs[start..].iter().take_while(|&&p| p == (i, j)).count();
        let x = subspace(a, i);
        let y = subspace(z, j);
        let target = intersect(n, &x, &y, b)?;
        let mut relations = intersect(n, &subspace(a, i + 1), &y, b)?;
        relations.extend(intersect(n, &x, &subspace(z, j + 1), b)?);
        let c = reduce(n, &relations, &target, b)?;
        if c.selected.len() != count {
            return Err("rejected: joint multiplicity".into());
        }
        dual.extend(c.selected.iter().map(|&k| target[k].clone()));
        start += count;
    }
    let (left, right): (Vec<i32>, Vec<i32>) = pairs.iter().copied().unzip();
    for (frame, levels) in [(a, left), (z, right)] {
        if match_flags(&frame.basis, &frame.levels, &dual, &levels, b)?
            .iter()
            .any(|(i, j)| i != j)
        {
            return Err("rejected: simultaneous adapted basis".into());
        }
    }
    let transposed: Columns = (0..n)
        .map(|i| dual.iter().map(|v| v[i].clone()).collect())
        .collect();
    let c = reduce(n, &transposed, &eye(n), b)?;
    if !c.selected.is_empty() {
        return Err("rejected: singular simultaneous basis".into());
    }
    let mut primal = vec![vec![Q::zero(); n]; n];
    for (i, j, v) in c.coefficients.entries() {
        primal[*j][*i] = v.clone();
    }
    for (i, f) in dual.iter().enumerate() {
        for (j, v) in primal.iter().enumerate() {
            if dot(f, v, b)? != q(i32::from(i == j)) {
                return Err("rejected: primal duality".into());
            }
        }
    }
    Ok((dual, primal))
}

/// Compare A to B with signed exponents j-i. Recover the histogram a
/// second time from lengths of L_B / (L_B intersect u^s L_A).
pub fn rees_compare(
    a: &Frame,
    z: &Frame,
    height: usize,
    b: &mut Meter,
) -> Result<Comparison, String> {
    let n = a.levels.len();
    if z.levels.len() != n {
        return Err("invalid: different ranks".into());
    }
    let left = flag_layers(a, height, b)?;
    let right = flag_layers(z, height, b)?;
    let pairs = match_flags(&a.basis, &a.levels, &z.basis, &z.levels, b)?;
    let (simultaneous_dual, simultaneous_primal) = simultaneous(a, z, &pairs, b)?;
    let h = height as i32;
    let full = eye(n);
    let mut cache = Cache::new();
    let mut lengths = BTreeMap::new();
    for s in -h - 1..=h + 1 {
        let mut value = 0;
        for r in 0..(h + s).max(0) {
            value += residual(
                n,
                layer(&left, r - s, &full),
                layer(&right, r, &full),
                &mut cache,
                b,
            )?;
        }
        if value != pairs.iter().map(|(i, j)| (s + i - j).max(0)).sum::<i32>() {
            return Err("rejected: length does not match shear loss".into());
        }
        lengths.insert(s, value);
    }
    let mut shifts = Vec::new();
    for s in -h..=h {
        let count = lengths[&(s - 1)] + lengths[&(s + 1)] - 2 * lengths[&s];
        if !(0..=n as i32).contains(&count) {
            return Err("rejected: exponent multiplicity".into());
        }
        shifts.extend(std::iter::repeat_n(s, count as usize));
    }
    let mut expected: Vec<_> = pairs.iter().map(|(i, j)| j - i).collect();
    expected.sort_unstable();
    if shifts != expected {
        return Err("rejected: signed shifts".into());
    }
    Ok(Comparison {
        pairs,
        shifts,
        lengths,
        simultaneous_dual,
        simultaneous_primal,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn menu() -> Vec<Frame> {
        let e = eye(2);
        let bases = [
            e.clone(),
            vec![e[1].clone(), e[0].clone()],
            vec![vec![q(1), q(1)], e[1].clone()],
        ];
        let mut flags = Vec::new();
        for high in 0..=3 {
            for low in 0..=high {
                for basis in bases.iter().take(if high == low { 1 } else { 3 }) {
                    flags.push(Frame {
                        levels: vec![high, low],
                        basis: basis.clone(),
                    });
                }
            }
        }
        flags
    }

    #[test]
    fn recognize_mixed_generators_and_all_shifted_lengths() {
        let flags = menu();
        assert_eq!(flags.len(), 22);
        let b = &mut Meter::new(200_000_000, 256);
        let mut histograms = BTreeMap::new();
        let mut count = 0;
        for (i, a) in flags.iter().enumerate() {
            let lattice = rees_lattice(a, 3, b).unwrap();
            let mut t = lattice.truncation.clone();
            for (dst, pair) in t
                .generators
                .iter_mut()
                .zip(lattice.truncation.generators.windows(2))
            {
                for (u, v) in dst.iter_mut().zip(&pair[1]) {
                    *u += v;
                }
            }
            let Recognition::Stable {
                frame,
                lattice: recovered,
            } = rees_recognize(&t, b).unwrap()
            else {
                panic!("stable presentation rejected")
            };
            assert_eq!(recovered.colength, lattice.colength);
            assert!(
                match_flags(&a.basis, &a.levels, &frame.basis, &frame.levels, b)
                    .unwrap()
                    .iter()
                    .all(|(i, j)| i == j)
            );
            for (j, z) in flags.iter().enumerate() {
                let c = rees_compare(a, z, 3, b).unwrap();
                assert_eq!(c.lengths.len(), 9);
                assert_eq!(c.simultaneous_primal.len(), 2);
                count += c.lengths.len();
                histograms.insert((i, j), c.shifts);
            }
        }
        assert_eq!(count, 4356);
        for (&(i, j), v) in &histograms {
            assert_eq!(
                histograms[&(j, i)],
                v.iter().rev().map(|x| -x).collect::<Vec<_>>()
            );
        }
    }

    #[test]
    fn closure_and_tail_are_independent_requirements() {
        let b = &mut Meter::new(3_000_000, 256);
        let e = eye(6);
        let mut t = Truncation {
            n: 2,
            height: 3,
            tail: Tail::FullPreimage,
            generators: vec![e[0].clone()],
        };
        let Recognition::Unstable(w) = rees_recognize(&t, b).unwrap() else {
            panic!("missing u obstruction")
        };
        assert_eq!(w.operator, Operator::MultiplyByU);
        assert_eq!(w.image, e[2]);
        t.generators[0][5] = q(1);
        t.generators.extend([e[2].clone(), e[4].clone()]);
        let Recognition::Unstable(mut w) = rees_recognize(&t, b).unwrap() else {
            panic!("missing substitution obstruction")
        };
        assert_eq!(w.operator, Operator::SubstituteTwiceU);
        assert_eq!(w.image[5], q(4));
        w.separator.fill(Q::zero());
        assert!(verify_obstruction(&t, &w, b).is_err());
        t.tail = Tail::Unknown;
        assert!(rees_recognize(&t, b)
            .unwrap_err()
            .starts_with("unsupported"));
        t.tail = Tail::FullPreimage;
        assert_eq!(
            rees_recognize(&t, &mut Meter::new(5, 128)).unwrap_err(),
            "budget"
        );
    }

    #[test]
    fn height_zero_and_enlargement_preserve_the_full_tail() {
        let b = &mut Meter::new(10_000_000, 256);
        let zero = Frame {
            basis: eye(2),
            levels: vec![0, 0],
        };
        let full = rees_lattice(&zero, 0, b).unwrap();
        assert_eq!(full.colength, 0);
        let Recognition::Stable { frame, lattice } = rees_recognize(&full.truncation, b).unwrap()
        else {
            panic!("zero height")
        };
        assert_eq!(frame, zero);
        assert_eq!(lattice, full);
        let c = rees_compare(&zero, &zero, 0, b).unwrap();
        assert_eq!(c.shifts, [0, 0]);
        assert_eq!(c.lengths, BTreeMap::from([(-1, 0), (0, 0), (1, 2)]));
        let a = Frame {
            basis: eye(2),
            levels: vec![2, 1],
        };
        assert!(rees_lattice(&a, 1, b).is_err());
        for h in [2, 3, 5] {
            let t = rees_lattice(&a, h, b).unwrap();
            let Recognition::Stable { frame, lattice } = rees_recognize(&t.truncation, b).unwrap()
            else {
                panic!("height enlarged")
            };
            assert_eq!(lattice.colength, 3);
            assert_eq!(rees_compare(&a, &frame, h, b).unwrap().shifts, [0, 0]);
            assert_eq!(rees_compare(&a, &zero, h, b).unwrap().shifts, [-2, -1]);
        }
    }
}
