//! Finite rational relations, operator tests and two-way trace transport.
//! Matrices are columns. No arithmetic or global field action is inferred.
use super::bands::{
    annihilator, check_frame, columns, eye, grade_runs, reduce, scalar, subspace, Columns, Frame,
};
use crate::Meter;
use enc_arbitrary::linear::SparseMatrix;
use num_rational::BigRational as Q;
use num_traits::{Signed, Zero};

type R<T> = Result<T, String>;

fn require(ok: bool, msg: &str) -> R<()> {
    if ok {
        Ok(())
    } else {
        Err(msg.into())
    }
}

fn transpose(a: &[Vec<Q>], n: usize) -> Columns {
    (0..n)
        .map(|i| a.iter().map(|col| col[i].clone()).collect())
        .collect()
}

fn dense(a: &SparseMatrix) -> Columns {
    let mut m = vec![vec![Q::zero(); a.rows()]; a.columns()];
    for (i, j, x) in a.entries() {
        m[*j][*i] = x.clone();
    }
    m
}

// All internal products have declared shape, including zero dimensions.
fn product(n: usize, a: &[Vec<Q>], x: &[Vec<Q>], b: &mut Meter) -> R<Columns> {
    b.charge((n + 1) * (a.len() + 1) * (x.len() + 1))?;
    let mut result = Vec::with_capacity(x.len());
    for col in x {
        require(col.len() == a.len(), "product shape")?;
        let mut y = vec![Q::zero(); n];
        for (u, s) in a.iter().zip(col) {
            if s.is_zero() {
                continue;
            }
            for (dst, t) in y.iter_mut().zip(u) {
                let v = t * s;
                scalar(&v, 4096, b)?;
                *dst += v;
                scalar(dst, 4096, b)?;
            }
        }
        result.push(y);
    }
    Ok(result)
}

fn basis(n: usize, a: &[Vec<Q>], b: &mut Meter) -> R<Columns> {
    if a.is_empty() || n == 0 {
        return Ok(vec![]);
    }
    let indices = reduce(n, &[], a, b)?.selected;
    Ok(indices.into_iter().map(|i| a[i].clone()).collect())
}

// Match the shared coordinate slot by taking the kernel of [A,-B].
// The two coefficient lists use the same column order.
fn fiber(n: usize, a: &[Vec<Q>], c: &[Vec<Q>], b: &mut Meter) -> R<(Columns, Columns)> {
    if a.is_empty() && c.is_empty() {
        return Ok((vec![], vec![]));
    }
    let mut joined = a.to_vec();
    joined.extend(c.iter().map(|col| col.iter().map(|v| -v).collect()));
    let mut left = annihilator(joined.len(), &transpose(&joined, n), b)?;
    let right = left.iter_mut().map(|col| col.split_off(a.len())).collect();
    Ok((left, right))
}

fn split(a: &[Vec<Q>], at: usize) -> (Columns, Columns) {
    a.iter()
        .map(|c| (c[..at].to_vec(), c[at..].to_vec()))
        .unzip()
}

fn join(mut a: Columns, c: Columns) -> Columns {
    for (u, v) in a.iter_mut().zip(c) {
        u.extend(v);
    }
    a
}

/// A subspace of Q^source plus Q^target, with the source coordinates first.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Relation {
    source: usize,
    target: usize,
    generators: Columns,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RelationImage {
    pub image: Columns,
    pub domain_intersection: Columns,
    pub kernel_intersection: Columns,
    pub vertical: Columns,
}

impl Relation {
    /// Allow redundant presentations, up to 32 generators and 16 coordinates per side.
    pub fn new(source: usize, target: usize, generators: Columns, b: &mut Meter) -> R<Self> {
        require(
            source <= 16 && target <= 16 && generators.len() <= 32,
            "relation size",
        )?;
        columns(source + target, &generators, 96, b)?;
        Ok(Self {
            source,
            target,
            generators,
        })
    }

    pub fn generators(&self) -> &[Vec<Q>] {
        &self.generators
    }

    pub fn dimensions(&self) -> (usize, usize) {
        (self.source, self.target)
    }

    pub fn converse(&self) -> Self {
        let (x, y) = split(&self.generators, self.source);
        Self {
            source: self.target,
            target: self.source,
            generators: join(y, x),
        }
    }

    pub fn inverse_image(&self, v: &[Vec<Q>], b: &mut Meter) -> R<RelationImage> {
        self.converse().image(v, b)
    }

    pub fn image(&self, u: &[Vec<Q>], b: &mut Meter) -> R<RelationImage> {
        require(u.len() <= 32, "subspace size")?;
        columns(self.source, u, 96, b)?;
        columns(self.source + self.target, &self.generators, 4096, b)?;
        let (x, y) = split(&self.generators, self.source);
        let (restrict, _) = fiber(self.source, &x, u, b)?;
        let rx = product(self.source, &x, &restrict, b)?;
        let ry = product(self.target, &y, &restrict, b)?;
        let domain_intersection = basis(self.source, &rx, b)?;
        let image = basis(self.target, &ry, b)?;
        let (zero_y, _) = fiber(self.target, &ry, &[], b)?;
        let (zero_x, _) = fiber(self.source, &x, &[], b)?;
        let kernel_intersection = basis(self.source, &product(self.source, &rx, &zero_y, b)?, b)?;
        let vertical = basis(self.target, &product(self.target, &y, &zero_x, b)?, b)?;
        require(
            image.len() + kernel_intersection.len() == domain_intersection.len() + vertical.len(),
            "relation dimension identity",
        )?;
        Ok(RelationImage {
            image,
            domain_intersection,
            kernel_intersection,
            vertical,
        })
    }

    /// Compose by identifying the target of self with the source of next.
    pub fn then(&self, next: &Self, b: &mut Meter) -> R<Self> {
        require(self.target == next.source, "different middle spaces")?;
        columns(self.source + self.target, &self.generators, 4096, b)?;
        columns(next.source + next.target, &next.generators, 4096, b)?;
        let (x, y) = split(&self.generators, self.source);
        let (z, w) = split(&next.generators, next.source);
        let (a, c) = fiber(self.target, &y, &z, b)?;
        let both = join(
            product(self.source, &x, &a, b)?,
            product(next.target, &w, &c, b)?,
        );
        Ok(Self {
            source: self.source,
            target: next.target,
            generators: basis(self.source + next.target, &both, b)?,
        })
    }
}

fn matrix(n: usize, a: &Columns, b: &mut Meter) -> R<()> {
    require(a.len() == n, "square matrix required")?;
    columns(n, a, 96, b)
}

fn inverse(a: &Columns, b: &mut Meter) -> R<Columns> {
    let n = a.len();
    matrix(n, a, b)?;
    let cert = reduce(n, a, &eye(n), b)?;
    require(cert.selected.is_empty(), "singular frame")?;
    Ok(dense(&cert.coefficients))
}

/// For each failed containment the moved vector is a dual form outside
/// W_grade. The separating vector kills W_grade and pairs to one with it.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Instability {
    pub operator: usize,
    pub flag: usize,
    pub grade: i32,
    pub moved: Vec<Q>,
    pub separator: Vec<Q>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActionReport {
    pub noncommuting: Vec<usize>,
    pub unstable: Vec<Instability>,
}

/// Decide commutation with the supplied frame and stability under transpose
/// separately, for these rational operators only.
pub fn inspect_action(
    frame: &Columns,
    operators: &[Columns],
    flags: &[Frame],
    b: &mut Meter,
) -> R<ActionReport> {
    let n = frame.len();
    require(
        (1..=12).contains(&n) && operators.len() <= 16 && flags.len() <= 12,
        "action size",
    )?;
    inverse(frame, b)?;
    for f in flags {
        check_frame(n, f, b)?;
    }
    let mut noncommuting = vec![];
    let mut unstable = vec![];
    for (operator, a) in operators.iter().enumerate() {
        matrix(n, a, b)?;
        if product(n, a, frame, b)? != product(n, frame, a, b)? {
            noncommuting.push(operator);
        }
        let dual = transpose(a, n);
        for (flag, f) in flags.iter().enumerate() {
            for (lo, hi) in grade_runs(f, 16) {
                let w = subspace(f, lo);
                if w.is_empty() {
                    break;
                }
                let moved = product(n, &dual, &w, b)?;
                let cert = reduce(n, &w, &moved, b)?;
                if let Some(&j) = cert.selected.first() {
                    let separator = dense(&cert.duals.transpose()).remove(0);
                    b.charge((hi - lo + 1) as usize * (1 + 2 * n))?;
                    unstable.extend((lo..=hi).map(|grade| Instability {
                        operator,
                        flag,
                        grade,
                        moved: moved[j].clone(),
                        separator: separator.clone(),
                    }));
                }
            }
        }
    }
    Ok(ActionReport {
        noncommuting,
        unstable,
    })
}

/// Flatten coordinates of the unknown X by rows. For tr(XZ) the row
/// of measurement coefficients is the concatenation of the columns of Z.
fn probes(n: usize, zs: &[Columns], b: &mut Meter) -> R<Columns> {
    require((1..=4).contains(&n) && zs.len() <= 32, "trace panel size")?;
    zs.iter()
        .map(|z| {
            matrix(n, z, b)?;
            Ok(z.concat())
        })
        .collect()
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TraceForm {
    /// Gram columns and radical basis, in the supplied algebra basis.
    pub gram: Columns,
    pub radical: Columns,
}

/// Check a unital subalgebra of M_n(Q) from an independent basis.
pub fn trace_form(algebra: &[Columns], b: &mut Meter) -> R<TraceForm> {
    let n = algebra.first().ok_or("empty algebra")?.len();
    let space = probes(n, algebra, b)?;
    require(
        basis(n * n, &space, b)?.len() == space.len(),
        "dependent algebra basis",
    )?;
    let mut products = vec![eye(n).concat()];
    let mut gram = vec![];
    for x in algebra {
        let mut col = vec![];
        for z in algebra {
            let xz = product(n, x, z, b)?;
            let mut trace = Q::zero();
            for (i, c) in xz.iter().enumerate() {
                trace += &c[i];
                scalar(&trace, 4096, b)?;
            }
            col.push(trace);
            products.push(xz.concat());
        }
        gram.push(col);
    }
    require(
        reduce(n * n, &space, &products, b)?.selected.is_empty(),
        "algebra lacks unit or closure",
    )?;
    require(gram == transpose(&gram, space.len()), "trace cyclicity")?;
    let radical = annihilator(space.len(), &gram, b)?;
    Ok(TraceForm { gram, radical })
}

/// Verify an integer decoder D for row-ordered matrix entries, DA = scale I.
/// This checks the specified positive integer scale without a minimality claim.
pub fn check_scaled_decoder(
    panel: &[Columns],
    scale: &Q,
    decoder: &Columns,
    b: &mut Meter,
) -> R<()> {
    let n = panel.first().ok_or("empty panel")?.len();
    let rows = probes(n, panel, b)?;
    scalar(scale, 96, b)?;
    require(scale.is_integer() && scale.is_positive(), "decoder scale")?;
    require(decoder.len() == panel.len(), "decoder shape")?;
    columns(n * n, decoder, 96, b)?;
    require(
        decoder.iter().flatten().all(Q::is_integer),
        "nonintegral decoder",
    )?;
    let mut target = eye(n * n);
    for (i, c) in target.iter_mut().enumerate() {
        c[i] = scale.clone();
    }
    require(
        product(n * n, decoder, &transpose(&rows, n * n), b)? == target,
        "wrong scaled decoder",
    )
}

/// A linear decoder of destination readings from source readings, or a
/// perturbation invisible to the source that changes a named destination probe.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Transfer {
    Map(Columns),
    Obstruction { probe: usize, delta: Columns },
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Transport {
    pub forward: Transfer,
    pub reverse: Transfer,
}

impl Transport {
    pub fn equivalent(&self) -> bool {
        matches!(self.forward, Transfer::Map(_)) && matches!(self.reverse, Transfer::Map(_))
    }
}

fn transfer(
    n: usize,
    src: &Columns,
    dst: &[Columns],
    p: &Columns,
    inv: &Columns,
    b: &mut Meter,
) -> R<Transfer> {
    // tr((P X P^-1) Z) = tr(X (P^-1 Z P)).
    let rows = dst
        .iter()
        .map(|z| {
            let left = product(n, inv, z, b)?;
            Ok(product(n, &left, p, b)?.concat())
        })
        .collect::<R<Columns>>()?;
    let cert = reduce(n * n, src, &rows, b)?;
    if let Some(&probe) = cert.selected.first() {
        let witness = dense(&cert.duals.transpose()).remove(0);
        let by_rows: Columns = witness.chunks_exact(n).map(|row| row.to_vec()).collect();
        return Ok(Transfer::Obstruction {
            probe,
            delta: transpose(&by_rows, n),
        });
    }
    let map = dense(&cert.coefficients.transpose());
    let readings = transpose(src, n * n);
    require(
        product(dst.len(), &map, &readings, b)? == transpose(&rows, n * n),
        "invalid observation decoder",
    )?;
    Ok(Transfer::Map(map))
}

/// Test both directions for conjugation by P. When both succeed, check the
/// two round trips on attainable observations, allowing redundant probes.
pub fn trace_transport(
    p: &Columns,
    source: &[Columns],
    target: &[Columns],
    b: &mut Meter,
) -> R<Transport> {
    let n = p.len();
    let a = probes(n, source, b)?;
    let c = probes(n, target, b)?;
    let inv = inverse(p, b)?;
    let forward = transfer(n, &a, target, p, &inv, b)?;
    let reverse = transfer(n, &c, source, &inv, p, b)?;
    if let (Transfer::Map(u), Transfer::Map(v)) = (&forward, &reverse) {
        let a = transpose(&a, n * n);
        let c = transpose(&c, n * n);
        let ua = product(target.len(), u, &a, b)?;
        let vc = product(source.len(), v, &c, b)?;
        require(
            product(source.len(), v, &ua, b)? == a && product(target.len(), u, &vc, b)? == c,
            "failed attainable round trip",
        )?;
    }
    Ok(Transport { forward, reverse })
}

#[cfg(test)]
mod tests {
    use super::super::bands::q;
    use super::*;

    fn meter() -> Meter {
        Meter::new(1_000_000, 256)
    }
    fn col(a: &[i32]) -> Vec<Q> {
        a.iter().copied().map(q).collect()
    }
    fn m(a: i32, b: i32, c: i32, d: i32) -> Columns {
        vec![col(&[a, c]), col(&[b, d])]
    }

    #[test]
    fn vertical_images_and_composition() {
        let b = &mut meter();
        // x R (x,t). Forgetting t composes to the identity.
        let r = Relation::new(1, 2, vec![col(&[1, 1, 0]), col(&[0, 0, 1])], b).unwrap();
        let zero = r.image(&[], b).unwrap();
        assert_eq!(zero.vertical, vec![col(&[0, 1])]);
        assert_eq!(zero.image, zero.vertical);
        assert!(zero.domain_intersection.is_empty());
        assert_eq!(r.image(&eye(1), b).unwrap().image.len(), 2);
        assert!(r
            .inverse_image(&[col(&[0, 1])], b)
            .unwrap()
            .image
            .is_empty());
        let id = r.then(&r.converse(), b).unwrap();
        assert_eq!(id.dimensions(), (1, 1));
        assert_eq!(id.generators(), &[col(&[1, 1])]);
        assert!(id.image(&[], b).unwrap().image.is_empty());
        assert!(r.then(&r, b).is_err());
        let partial = Relation::new(2, 1, vec![col(&[1, 0, 0]), col(&[0, 0, 1])], b).unwrap();
        let d = partial.image(&eye(2), b).unwrap();
        assert_eq!(d.domain_intersection.len(), 1);
        assert_eq!(d.kernel_intersection.len(), 1);
        assert_eq!(d.image.len(), 1);
    }

    #[test]
    fn plateau_stress_and_ordered_obstructions() {
        let id = eye(12);
        let ops = vec![id.clone(); 16];
        let mut used = vec![];
        for grade in [1, 16] {
            let mut f = Frame {
                basis: id.clone(),
                levels: vec![grade; 12],
            };
            f.levels[11] = 0;
            let mut work = Meter::new(10_000_000, 4096);
            let report = inspect_action(&id, &ops, &vec![f; 12], &mut work).unwrap();
            assert!(report.unstable.is_empty() && report.noncommuting.is_empty());
            used.push(10_000_000 - work.remaining());
        }
        assert_eq!(used[0], used[1]);
        eprintln!("action_inspect 12D 16 operators 12 flags levels 1,16 work={used:?}");
        let mut f = Frame {
            basis: eye(3),
            levels: vec![16, 16, 0],
        };
        let mut a = eye(3);
        a.rotate_left(1);
        for _ in 0..3 {
            let report = inspect_action(&eye(3), &[a.clone()], &[f.clone()], &mut meter()).unwrap();
            let mut expected = vec![];
            for grade in 1..=16 {
                let one = Frame {
                    basis: f.basis.clone(),
                    levels: f.levels.iter().map(|&x| i32::from(x >= grade)).collect(),
                };
                let single = inspect_action(&eye(3), &[a.clone()], &[one], &mut meter()).unwrap();
                expected.extend(single.unstable.into_iter().map(|mut w| {
                    w.grade = grade;
                    w
                }));
            }
            assert_eq!(report.unstable, expected);
            f.basis.rotate_left(1);
            f.levels[1] = 7;
        }
    }

    #[test]
    fn commuting_does_not_imply_stability() {
        let f = Frame {
            levels: vec![2, 0],
            basis: eye(2),
        };
        let a = m(0, -1, 1, 0);
        let result = inspect_action(&eye(2), &[a], &[f], &mut meter()).unwrap();
        assert!(result.noncommuting.is_empty());
        assert_eq!(result.unstable.len(), 2);
        let w = &result.unstable[0];
        assert_eq!(w.moved, col(&[0, -1]));
        assert_eq!(w.separator, col(&[0, -1]));
        let result = inspect_action(&m(0, 1, 1, 0), &[m(1, 0, 0, 0)], &[], &mut meter()).unwrap();
        assert_eq!(result.noncommuting, vec![0]);
    }

    #[test]
    fn algebra_radical_and_integer_scale() {
        let b = &mut meter();
        let e11 = m(1, 0, 0, 0);
        let e12 = m(0, 1, 0, 0);
        let e22 = m(0, 0, 0, 1);
        let u = trace_form(&[e11.clone(), e12.clone(), e22], b).unwrap();
        assert_eq!(u.radical, vec![col(&[0, 1, 0])]);
        assert!(trace_form(&[e11, e12], b).is_err());
        let frame = [eye(2), m(1, 0, 0, -1), m(0, 1, 1, 0), m(0, 1, -1, 0)];
        assert!(trace_form(&frame, b).unwrap().radical.is_empty());
        let d = vec![
            col(&[1, 0, 0, 1]),
            col(&[1, 0, 0, -1]),
            col(&[0, 1, 1, 0]),
            col(&[0, -1, 1, 0]),
        ];
        check_scaled_decoder(&frame, &q(2), &d, b).unwrap();
        assert!(check_scaled_decoder(&frame, &q(1), &d, b).is_err());
    }

    #[test]
    fn nonsymmetric_conjugation_checks_both_orientations() {
        let b = &mut meter();
        let p = m(1, 1, 0, 2);
        // tr(X E_ji) reads X_ij. The probes return coordinates by rows.
        let panel = [m(1, 0, 0, 0), m(0, 0, 1, 0), m(0, 1, 0, 0), m(0, 0, 0, 1)];
        let t = trace_transport(&p, &panel, &panel, b).unwrap();
        let (Transfer::Map(u), Transfer::Map(v)) = (t.forward, t.reverse) else {
            panic!("full entry panels must transport in both directions");
        };
        // For P = [[1,1],[0,2]] the inverse has first row (1,-1/2).
        // Conjugating [[1,3],[2,4]] gives [[3,2],[4,2]].
        let x = vec![col(&[1, 3, 2, 4])];
        let y = vec![col(&[3, 2, 4, 2])];
        assert_eq!(product(4, &u, &x, b).unwrap(), y);
        assert_eq!(product(4, &v, &y, b).unwrap(), x);
        assert_ne!(u, v);
    }

    #[test]
    fn one_way_and_two_way_observations() {
        let b = &mut meter();
        let p = m(0, 1, 1, 0);
        let both = [m(1, 0, 0, 0), m(0, 0, 0, 1)];
        let first = &both[..1];
        let two = trace_transport(&p, &both, &both, b).unwrap();
        assert!(two.equivalent());
        assert_eq!(two.forward, Transfer::Map(p.clone()));
        let one = trace_transport(&p, &both, first, b).unwrap();
        assert!(!one.equivalent());
        assert_eq!(one.forward, Transfer::Map(vec![col(&[0]), col(&[1])]));
        assert_eq!(
            one.reverse,
            Transfer::Obstruction {
                probe: 0,
                delta: both[1].clone()
            }
        );
        let neither = trace_transport(&p, first, first, b).unwrap();
        assert!(matches!(neither.forward, Transfer::Obstruction { .. }));
        assert_eq!(neither.reverse, neither.forward);
        let repeated = [both[1].clone(), both[0].clone(), both[1].clone()];
        assert!(trace_transport(&p, &both, &repeated, b)
            .unwrap()
            .equivalent());
        assert!(trace_transport(&m(1, 0, 0, 0), &both, &both, b).is_err());
        assert_eq!(
            trace_transport(&p, &both, &both, &mut Meter::new(1, 256)).unwrap_err(),
            "budget"
        );
    }
}
