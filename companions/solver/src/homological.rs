//! Small exact based complexes. Matrices on this wire are lists of columns.
//! Rational entries use canonical reduced strings. Every basis is ordered.
use crate::{Construction, Meter};
use enc_arbitrary::linear::{self as lin, Budget, SparseMatrix};
use enc_core::{
    chain_map, graded, signed_action,
    wide::{Rational128 as W, Rational128Matrix as WM},
};
use num_bigint::BigInt as Z;
use num_rational::BigRational as Q;
use num_traits::{One, ToPrimitive, Zero};
use serde_json::{json, Value as V};
use std::collections::BTreeSet;

mod algebra;
mod field;
pub(crate) use field::Field;
mod flag_ranks;
mod operad;
mod pages;
type R<T> = Result<T, String>;
type Col = Vec<Q>;
type Mat = Vec<Col>;

const MAX_COMPLEX_GENERATORS: usize = 24;
const MAX_GENERATORS: usize = 32;
const MAX_RELATIONS: usize = 48;
const MAX_TOTAL_GENERATORS: usize = 128;

fn complex_limit() -> String {
    format!("complex exceeds max_generators = {MAX_COMPLEX_GENERATORS}")
}
fn presentation_limit() -> String {
    format!(
        "presentation exceeds max_generators = {MAX_GENERATORS} or max_relations = {MAX_RELATIONS} \
         (explicit columns may include zero rows up to {MAX_TOTAL_GENERATORS} total generators)"
    )
}

/// The Rust solver returns string errors. Expose hard limits as numeric CLI
/// fields without changing the open checkpoint protocol for exhausted work.
pub fn size_limit_diagnostic(error: &str) -> Option<V> {
    if error == complex_limit() {
        Some(json!({"error":error,"max_generators":MAX_COMPLEX_GENERATORS}))
    } else if error == presentation_limit() {
        Some(json!({"error":error,"max_generators":MAX_GENERATORS,
                    "max_relations":MAX_RELATIONS,"max_total_generators":MAX_TOTAL_GENERATORS}))
    } else {
        None
    }
}

fn need(ok: bool, msg: &str) -> R<()> {
    if ok {
        Ok(())
    } else {
        Err(msg.to_string())
    }
}
fn text(v: &V) -> R<&str> {
    v.as_str().ok_or("string required".into())
}
fn arr(v: &V) -> R<&Vec<V>> {
    v.as_array().ok_or("array required".into())
}
fn nat(v: &V, max: usize) -> R<usize> {
    v.as_u64()
        .and_then(|a| usize::try_from(a).ok())
        .filter(|&i| i <= max)
        .ok_or("index outside range".into())
}
fn deg(v: &V) -> R<i32> {
    v.as_i64()
        .filter(|n| (-1024..=1024).contains(n))
        .map(|n| n as i32)
        .ok_or("degree outside range".into())
}
fn keys(v: &V, fields: &str) -> R<()> {
    let obj = v.as_object().ok_or("expected object")?;
    need(
        obj.len() == fields.split_whitespace().count()
            && fields.split_whitespace().all(|k| obj.contains_key(k)),
        "wrong fields",
    )
}
fn goal(g: &V, kind: &str, ring: &str, fields: &str) -> R<()> {
    keys(g, &format!("format kind method ring {fields}"))?;
    need(
        g["kind"] == kind && g["format"] == "encabulator/solver-goal-v1" && g["ring"] == ring,
        "wrong goal kind, format or coefficient ring",
    )
}
fn answer(g: &V, scope: &str, mut conclusion: V, proof: V) -> V {
    conclusion["type"] = g["method"].clone();
    json!({"route":g["method"],"scope":scope,"conclusion":conclusion,"proof":proof})
}
/// Bind the transfer rule to a reviewed core Lean source at build time.
/// This is a dependency record. Offline qualification reruns the kernel.
fn theorem(name: &str) -> V {
    use sha2::{Digest, Sha256};
    let file: &[u8] = if name.starts_with("KCoordinates.") {
        include_bytes!("../lean/KCoordinates.lean")
    } else {
        include_bytes!("../lean/FilteredTowers.lean")
    };
    json!({"declaration":format!("RE2.{name}"),"source_sha256":format!("{:x}",Sha256::digest(file)),"lean":"4.37.1"})
}
fn rat(v: &V, b: &Meter) -> R<Q> {
    lin::parse_rational(text(v)?, b.max_bits.min(96) as u64).map_err(|e| e.to_string())
}
fn int(n: i32) -> Q {
    Q::from_integer(n.into())
}
fn mat(v: &V, n: usize, m: usize, b: &Meter) -> R<Mat> {
    let a = arr(v)?;
    need(a.len() == m, "column count")?;
    a.iter()
        .map(|x| {
            let c = arr(x)?;
            need(c.len() == n, "row count")?;
            c.iter().map(|x| rat(x, b)).collect()
        })
        .collect()
}
fn pack(a: &[Col]) -> V {
    json!(a
        .iter()
        .map(|c| c.iter().map(Q::to_string).collect::<Vec<_>>())
        .collect::<Vec<_>>())
}
fn unit(n: usize, i: usize) -> Col {
    let mut e = vec![Q::zero(); n];
    e[i] = Q::one();
    e
}
fn eye(n: usize) -> Mat {
    (0..n).map(|i| unit(n, i)).collect()
}
fn axpy(dst: &mut [Q], src: &[Q], w: &Q) {
    if !w.is_zero() {
        for (y, x) in dst.iter_mut().zip(src) {
            *y += x * w;
        }
    }
}
fn apply(a: &[Col], x: &[Q], rows: usize) -> Col {
    let mut y = vec![Q::zero(); rows];
    for (col, w) in a.iter().zip(x) {
        axpy(&mut y, col, w);
    }
    y
}
fn composite(a: &[Col], d: &[Col], rows: usize) -> Mat {
    d.iter().map(|x| apply(a, x, rows)).collect()
}
fn zero(a: &[Col]) -> bool {
    a.iter().flatten().all(Zero::is_zero)
}
fn wide(a: &[Col]) -> R<Vec<W>> {
    a.iter()
        .flatten()
        .map(|v| {
            W::new(
                v.numer().to_i128().ok_or("coefficient overflow")?,
                v.denom().to_i128().ok_or("denominator overflow")?,
            )
            .map_err(|e| e.to_string())
        })
        .collect()
}
fn view(n: usize, m: usize, x: &[W]) -> R<WM<'_>> {
    WM::new(m, n, x)
        .map(WM::transpose)
        .map_err(|e| e.to_string())
}
fn sub(a: &[Col], d: &[Col]) -> Mat {
    a.iter()
        .zip(d)
        .map(|(x, y)| x.iter().zip(y).map(|(u, v)| u - v).collect())
        .collect()
}
fn transpose(a: &[Col], n: usize) -> Mat {
    (0..n)
        .map(|i| a.iter().map(|v| v[i].clone()).collect())
        .collect()
}
fn cols(a: &[Col], idx: &[usize]) -> Mat {
    idx.iter().map(|&j| a[j].clone()).collect()
}

/// Incremental column reduction. Each pivot stores its expression in the
/// original columns so computed lifts and kernel vectors share coordinates.
pub(crate) struct Reduction {
    field: Field,
    basis: Vec<(usize, Col, Col)>,
    free: Mat,
    independent: Vec<usize>,
    n: usize,
}
impl Reduction {
    pub(crate) fn new(a: &[Col], b: &mut Meter) -> R<Self> {
        Self::over(Field::Rational, a, b)
    }
    fn over(field: Field, a: &[Col], b: &mut Meter) -> R<Self> {
        let mut r = Self {
            field,
            basis: vec![],
            free: vec![],
            independent: vec![],
            n: a.len(),
        };
        for (k, c) in a.iter().enumerate() {
            let (mut y, mut t) = r.reduce(c.clone(), unit(r.n, k), b)?;
            if let Some(i) = y.iter().position(|v| !v.is_zero()) {
                let inverse = field.inverse(&y[i])?;
                for v in y.iter_mut().chain(&mut t) {
                    *v *= &inverse;
                    field.normalize(v);
                    width(v, b)?;
                }
                r.basis.push((i, y, t));
                r.independent.push(k);
            } else {
                r.free.push(t)
            }
        }
        Ok(r)
    }
    fn reduce(&self, mut c: Col, mut t: Col, b: &mut Meter) -> R<(Col, Col)> {
        b.charge(c.len() + t.len())?;
        for (i, p, q) in &self.basis {
            let u = -&c[*i];
            if !u.is_zero() {
                b.charge(c.len() + t.len())?;
                axpy(&mut c, p, &u);
                axpy(&mut t, q, &u);
                for v in c.iter_mut().chain(&mut t) {
                    self.field.normalize(v);
                    width(v, b)?;
                }
            }
        }
        Ok((c, t))
    }
    pub(crate) fn pivots(&self) -> impl Iterator<Item = (usize, usize)> + '_ {
        self.independent
            .iter()
            .zip(&self.basis)
            .map(|(&j, (i, _, _))| (j, *i))
    }
    pub(crate) fn lift(&self, v: &[Q], b: &mut Meter) -> R<Col> {
        let mut neg: Col = v.iter().map(|q| -q).collect();
        for x in &mut neg {
            self.field.normalize(x);
        }
        let (r, x) = self.reduce(neg, vec![Q::zero(); self.n], b)?;
        need(r.iter().all(Zero::is_zero), "failed lift")?;
        Ok(x)
    }
}
fn width(v: &Q, b: &Meter) -> R<()> {
    need(
        v.numer().bits().max(v.denom().bits()) <= b.max_bits.min(4096) as u64,
        "budget",
    )
}
fn image(a: &[Col], b: &mut Meter) -> R<Mat> {
    Field::Rational.image(a, b)
}
fn ker(a: &[Col], b: &mut Meter) -> R<Mat> {
    Field::Rational.kernel(a, b)
}
fn quotient(z: &[Col], d: &[Col], b: &mut Meter) -> R<Mat> {
    Field::Rational.quotient(z, d, b)
}
fn sparse(a: &[Col], rows: usize) -> R<SparseMatrix> {
    SparseMatrix::from_columns(rows, a).map_err(|e| e.to_string())
}
fn exact<T>(b: &mut Meter, f: impl FnOnce(&mut Budget) -> Result<T, lin::LinearError>) -> R<T> {
    let mut budget = Budget::new(b.remaining() as u64);
    let r = f(&mut budget);
    b.charge(budget.used() as usize)?;
    r.map_err(|e| {
        if e == lin::LinearError::WorkLimit {
            "budget".into()
        } else {
            e.to_string()
        }
    })
}
struct Complex {
    degrees: Vec<i32>,
    d: Mat,
}
impl Complex {
    fn read(v: &V, b: &mut Meter) -> R<Self> {
        Self::read_over(v, Field::Rational, b)
    }
    fn read_over(v: &V, field: Field, b: &mut Meter) -> R<Self> {
        keys(v, "grading degrees d")?;
        let grading = match text(&v["grading"])? {
            "chain" => graded::Grading::Chain,
            "cochain" => graded::Grading::Cochain,
            _ => return Err("grading".into()),
        };
        let degs = arr(&v["degrees"])?;
        let n = degs.len();
        if field != Field::Rational {
            need(
                n <= field.page_limit(),
                "F_p pages support up to 36 generators",
            )?;
        } else if n > MAX_COMPLEX_GENERATORS {
            return Err(complex_limit());
        }
        b.charge(1 + n * n * n)?;
        let degrees = degs
            .iter()
            .map(|v| graded::degree(deg(v)?, grading, 0).map_err(|e| e.to_string()))
            .collect::<R<Vec<_>>>()?;
        let d = field.matrix(&v["d"], n, n, b)?;
        let data = wide(&d)?;
        let m = view(n, n, &data)?;
        need(
            graded::homogeneous(&degrees, &degrees, m, 1).map_err(|e| e.to_string())?,
            "differential degree",
        )?;
        need(
            match field {
                Field::Rational => chain_map::zero_composite(m, m).map_err(|e| e.to_string())?,
                Field::Prime(_) => zero(&field.compose(&d, &d, n)),
            },
            "nonzero square",
        )?;
        Ok(Self { degrees, d })
    }
    fn n(&self) -> usize {
        self.degrees.len()
    }
    fn map(&self, target: &Self, v: &V, b: &mut Meter) -> R<Mat> {
        self.map_over(target, v, Field::Rational, b)
    }
    fn map_over(&self, target: &Self, v: &V, field: Field, b: &mut Meter) -> R<Mat> {
        let f = field.matrix(v, target.n(), self.n(), b)?;
        let (a, t, h) = (wide(&self.d)?, wide(&target.d)?, wide(&f)?);
        let x = view(target.n(), self.n(), &h)?;
        need(
            graded::homogeneous(&self.degrees, &target.degrees, x, 0).map_err(|e| e.to_string())?,
            "map degree",
        )?;
        need(
            match field {
                Field::Rational => chain_map::commutes(
                    view(self.n(), self.n(), &a)?,
                    view(target.n(), target.n(), &t)?,
                    x,
                )
                .map_err(|e| e.to_string())?,
                Field::Prime(_) => {
                    field.compose(&f, &self.d, target.n())
                        == field.compose(&target.d, &f, target.n())
                }
            },
            "cochain map",
        )?;
        Ok(f)
    }
    fn degree(&self, x: &Col) -> R<i32> {
        let mut nz = x
            .iter()
            .zip(&self.degrees)
            .filter_map(|(q, &k)| (!q.is_zero()).then_some(k));
        let k = nz.next().ok_or("zero vector")?;
        need(nz.all(|u| u == k), "mixed degrees")?;
        Ok(k)
    }
}
fn homo(c: &Complex, b: &mut Meter) -> R<Mat> {
    quotient(&ker(&c.d, b)?, &c.d, b)
}
fn grades(c: &Complex, h: &[Col]) -> R<Vec<i32>> {
    h.iter().map(|x| c.degree(x)).collect()
}

fn chains(g: &V, b: &mut Meter) -> R<V> {
    let method = text(&g["method"])?;
    if method == "based_homology" {
        let ring = text(&g["ring"])?;
        goal(g, "chain.homology", ring, "complex")?;
        let c = Complex::read(&g["complex"], b)?;
        if ring == "Z" {
            return algebra::integral(g, &c, b);
        }
        need(ring == "Q", "unsupported ring")?;
        let h = homo(&c, b)?;
        return Ok(answer(
            g,
            "finite_complex",
            json!({"dimension":h.len(),"degrees":grades(&c,&h)?}),
            json!({"cycles":pack(&h),"boundaries":pack(&image(&c.d,b)?)}),
        ));
    }
    let (kind, fields) = match method {
        "homotopy_equations" => ("chain.homotopy", "f g"),
        "cone_comparison" => ("chain.cone", "f"),
        "koszul_tensor" => ("chain.tensor", ""),
        _ => return Err("unsupported chain method".into()),
    };
    goal(g, kind, "Q", &format!("source target {fields}"))?;
    let a = Complex::read(&g["source"], b)?;
    let t = Complex::read(&g["target"], b)?;
    let (n, m) = (a.n(), t.n());
    let mut d = Mat::new();
    let mut degrees = vec![];
    if method == "koszul_tensor" {
        let size = n * m;
        need(size <= 48, "budget")?;
        b.charge(size.pow(3))?;
        let mut braid = vec![];
        for i in 0..n {
            for j in 0..m {
                let x = a.degrees[i];
                let y = t.degrees[j];
                degrees.push(x + y);
                let (_, index) = graded::tensor_index((m, n), (j, i)).map_err(|e| e.to_string())?;
                braid.push([index as i32, i32::from(signed_action::koszul(x, y))]);
                let mut v = vec![Q::zero(); size];
                for k in 0..n {
                    v[k * m + j] += &a.d[i][k];
                }
                for k in 0..m {
                    v[i * m + k] += &t.d[j][k] * int(i32::from(signed_action::koszul(x, 1)));
                }
                d.push(v);
            }
        }
        need(zero(&composite(&d, &d, size)), "tensor square")?;
        return Ok(answer(
            g,
            "finite_complex",
            json!({"degrees":degrees}),
            json!({"d":pack(&d),"braid":braid}),
        ));
    }
    let f = a.map(&t, &g["f"], b)?;
    if method == "cone_comparison" {
        degrees.extend_from_slice(&t.degrees);
        degrees.extend(a.degrees.iter().map(|x| x - 1));
        for v in &t.d {
            let mut x = v.clone();
            x.resize(n + m, Q::zero());
            d.push(x)
        }
        for (col, da) in f.iter().zip(&a.d) {
            let mut v = col.clone();
            v.extend(da.iter().map(|x| -x));
            d.push(v);
        }
        b.charge((n + m).pow(3))?;
        need(zero(&composite(&d, &d, n + m)), "cone square")?;
        let cone = Complex { degrees, d };
        let h = homo(&cone, b)?;
        return Ok(answer(
            g,
            "finite_complex",
            json!({"quasi_isomorphism":h.is_empty(),"dimension":h.len()}),
            json!({"degrees":cone.degrees,"d":pack(&cone.d),"cycles":pack(&h)}),
        ));
    }
    need(n * m <= 144, "budget")?;
    let rhs = sub(&f, &a.map(&t, &g["g"], b)?).concat();
    let mut vars = vec![];
    let mut equations = Mat::new();
    for i in 0..n {
        for j in 0..m {
            if a.degrees[i] - 1 == t.degrees[j] {
                let mut v = vec![Q::zero(); n * m];
                axpy(&mut v[i * m..(i + 1) * m], &t.d[j], &Q::one());
                for k in 0..n {
                    v[k * m + j] += &a.d[k][i]
                }
                vars.push((i, j));
                equations.push(v);
            }
        }
    }
    let mut sys = equations.clone();
    sys.push(rhs.clone());
    if image(&sys, b)?.len() > image(&equations, b)?.len() {
        let mut e = vec![Q::zero(); vars.len()];
        e.push(Q::one());
        let dual = Reduction::new(&transpose(&sys, n * m), b)?.lift(&e, b)?;
        return Ok(answer(
            g,
            "finite_complex",
            json!({"homotopic":false}),
            json!({"separator":pack(&[dual])}),
        ));
    }
    let x = Reduction::new(&equations, b)?.lift(&rhs, b)?;
    let mut h = vec![vec![Q::zero(); m]; n];
    for ((i, j), v) in vars.into_iter().zip(x) {
        h[i][j] = v;
    }
    need(
        composite(&t.d, &h, m)
            .iter()
            .zip(composite(&h, &a.d, m))
            .flat_map(|(v, w)| v.iter().zip(w).map(|(x, y)| x + y))
            .eq(rhs),
        "homotopy lift",
    )?;
    Ok(answer(
        g,
        "finite_complex",
        json!({"homotopic":true}),
        json!({"h":pack(&h)}),
    ))
}

fn parity(g: &V, b: &mut Meter) -> R<V> {
    use enc_core::moment_space::{build_moment_basis_into, check_parity_sequence, Parity};
    goal(g, "chain.exact", "Q", "cutoff")?;
    let k = nat(&g["cutoff"], 32)?;
    need(k >= 4, "parity cutoff below four")?;
    b.charge(k * k * 8)?;
    let mut ev = vec![[W::ZERO; 4]; k - 3];
    let mut od = vec![[W::ZERO; 4]; k - 4];
    let even = build_moment_basis_into(k, Parity::Even, &mut ev).map_err(|e| e.to_string())?;
    let odd = build_moment_basis_into(k, Parity::Odd, &mut od).map_err(|e| e.to_string())?;
    need(
        check_parity_sequence(even, odd).map_err(|e| e.to_string())?,
        "parity failure",
    )?;
    let mut cols = Mat::new();
    for j in 0..odd.dimension() {
        let mut v = vec![Q::zero(); even.dimension()];
        v[j + 1] = int(j as i32 + 5);
        cols.push(v);
    }
    let out = vec![unit(k - 3, 0)];
    need(
        ker(&transpose(&out, k - 3), b)?.len() == image(&cols, b)?.len(),
        "parity rank",
    )?;
    Ok(answer(
        g,
        "finite_complex",
        json!({"exact":true,"odd":k-4,"even":k-3}),
        json!({"shift":pack(&cols),"center":pack(&out)}),
    ))
}
fn long_exact(g: &V, b: &mut Meter) -> R<V> {
    goal(
        g,
        "chain.exact",
        "Q",
        "left middle right inclusion projection",
    )?;
    let c = Complex::read(&g["left"], b)?;
    let m = Complex::read(&g["middle"], b)?;
    let r = Complex::read(&g["right"], b)?;
    let i = c.map(&m, &g["inclusion"], b)?;
    let p = m.map(&r, &g["projection"], b)?;
    need(
        c.n() + r.n() == m.n()
            && zero(&composite(&p, &i, r.n()))
            && image(&i, b)?.len() == c.n()
            && image(&p, b)?.len() == r.n(),
        "short sequence is not exact",
    )?;
    let (a, t, z) = (homo(&c, b)?, homo(&m, b)?, homo(&r, b)?);
    let induced = |vectors: &Mat, x: &Complex, h: &Mat, b: &mut Meter| -> R<Mat> {
        let basis = Reduction::new(&[h.clone(), x.d.clone()].concat(), b)?;
        vectors
            .iter()
            .map(|v| Ok(basis.lift(v, b)?[..h.len()].to_vec()))
            .collect()
    };
    let u = induced(&composite(&i, &a, m.n()), &m, &t, b)?;
    let v = induced(&composite(&p, &t, r.n()), &r, &z, b)?;
    let pi = Reduction::new(&p, b)?;
    let ii = Reduction::new(&i, b)?;
    let lifts = z.iter().map(|x| pi.lift(x, b)).collect::<R<Mat>>()?;
    let preimages = composite(&m.d, &lifts, m.n())
        .iter()
        .map(|x| ii.lift(x, b))
        .collect::<R<Mat>>()?;
    let delta = induced(&preimages, &c, &a, b)?;
    for (f, h, dim) in [
        (&u, &v, z.len()),
        (&v, &delta, a.len()),
        (&delta, &u, t.len()),
    ] {
        need(
            zero(&composite(h, f, dim)) && image(f, b)?.len() + image(h, b)?.len() == h.len(),
            "long sequence not exact",
        )?;
    }
    Ok(answer(
        g,
        "finite_complex",
        json!({"exact":true,"connecting_rank":image(&delta,b)?.len()}),
        json!({"left":pack(&a),"middle":pack(&t),"right":pack(&z),"lifts":pack(&lifts),"preimages":pack(&preimages),"inclusion":pack(&u),"projection":pack(&v),"delta":pack(&delta)}),
    ))
}
fn exactness(g: &V, b: &mut Meter) -> R<Construction> {
    if g["method"] == "parity_sequence" {
        return parity(g, b).map(Construction::Witness);
    }
    if g["method"] == "minor_pair" && g.get("left").is_some() {
        return long_exact(g, b).map(Construction::Witness);
    }
    goal(g, "chain.exact", "Q", "shape incoming outgoing")?;
    let s = arr(&g["shape"])?;
    need(s.len() == 3, "expected three dimensions")?;
    let (a, n, m) = (nat(&s[0], 64)?, nat(&s[1], 64)?, nat(&s[2], 64)?);
    b.charge(1 + n * (a + m))?;
    let i = sparse(&mat(&g["incoming"], n, a, b)?, n)?;
    let p = sparse(&mat(&g["outgoing"], m, n, b)?, m)?;
    if g["method"] == "minor_pair" {
        use lin::exactness::*;
        let Some(c) = exact(b, |w| certify_exactness(&p, &i, w))? else {
            // An absent sufficient minor is not evidence that the complex has a gap.
            return Ok(Construction::MissingMinor {
                minimum: 2 + n * (a + m),
            });
        };
        exact(b, |w| check_exactness(&p, &i, &c, w))?;
        let minor = |x: Minor| json!({"rows":x.rows,"columns":x.columns,"prime":x.prime});
        return Ok(Construction::Witness(answer(
            g,
            "finite_complex",
            json!({"exact":true}),
            json!({"incoming":minor(c.s),"outgoing":minor(c.m)}),
        )));
    }
    let c = exact(b, |w| lin::certify_gap(&p, &i, None, w))?;
    let (gap, _) = exact(b, |w| lin::check_gap(&p, &i, None, &c, w))?;
    Ok(Construction::Witness(answer(
        g,
        "finite_complex",
        json!({"exact":gap==0,"gap":gap}),
        json!({"representatives":pack(&c.total.representatives),"dual":pack(&c.total.functionals)}),
    )))
}

/// Construct one precise finite statement or refuse before promotion.
pub fn solve(g: &V, b: &mut Meter) -> R<V> {
    propose(g, b)?.require()
}

pub(crate) fn propose(g: &V, b: &mut Meter) -> R<Construction> {
    b.charge(1)?;
    match text(&g["method"])? {
        "based_homology" | "cone_comparison" | "koszul_tensor" | "homotopy_equations" => {
            chains(g, b)
        }
        "minor_pair" | "gap_witness" | "parity_sequence" => return exactness(g, b),
        "field_classes" | "grothendieck_smith" | "symbol_derivation" | "higher_interface" => {
            algebra::solve(g, b)
        }
        "flag_joint" | "filtered_page_ranks" => flag_ranks::solve(g, b),
        "filtered_lifts" | "derived_couple" | "bounded_filtration" | "boardman_half"
        | "boardman_whole" => pages::solve(g, b),
        "bounded_barratt_eccles" => operad::solve(g, b),
        _ => Err("unknown homological route".into()),
    }
    .map(Construction::Witness)
}

/// Canonical Rust reconstruction from the caller's original question. The
/// independent semantic checker is verification/check_solver_homological.py.
pub fn check(g: &V, result: &V, b: &mut Meter) -> R<()> {
    if matches!(
        g["method"].as_str(),
        Some("flag_joint" | "filtered_page_ranks")
    ) {
        return flag_ranks::check(g, result, b);
    }
    need(&solve(g, b)? == result, "homological evidence rejected")
}
