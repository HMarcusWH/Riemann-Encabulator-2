//! Homomorphisms Z^n / im P → Z^m / im Q. A target lift is a solution
//! modulo Q. Splitting additionally requires respecting all target relations.
//! All integer arrays on the wire use canonical decimal strings.
use enc_arbitrary::linear::{self, Budget, LinearError, SmithCertificate as Smith, SparseMatrix};
use num_bigint::BigInt as Z;
use num_rational::BigRational;
use num_traits::{One, Zero};
use serde_json::{json, Value as V};

type R<T> = Result<T, String>;
type Matrix = Vec<Vec<Z>>;
const EXTENT: usize = 6;
const WORK: u64 = 10_000_000;

fn require(ok: bool, why: &str) -> R<()> {
    if ok {
        Ok(())
    } else {
        Err(why.to_string())
    }
}

fn sequence(v: &V) -> R<&[V]> {
    v.as_array()
        .map(Vec::as_slice)
        .ok_or("expected array".into())
}

fn vector(v: &V, len: usize) -> R<Vec<Z>> {
    let a = sequence(v)?;
    require(a.len() == len, "wrong vector length")?;
    a.iter()
        .map(|x| {
            let s = x.as_str().ok_or("expected signed decimal string")?;
            require(s.len() <= 79, "budget")?;
            let t: Z = s.parse().map_err(|_| "invalid integer")?;
            require(t.to_string() == s, "noncanonical integer")?;
            require(t.bits() <= 256, "budget")?;
            Ok(t)
        })
        .collect()
}

fn matrix(v: &V) -> R<Matrix> {
    let a = sequence(v)?;
    require(
        (1..=EXTENT).contains(&a.len()),
        "expected one to six generators",
    )?;
    let width = sequence(&a[0])?.len();
    require(width <= EXTENT, "at most six columns")?;
    a.iter().map(|r| vector(r, width)).collect()
}

fn wire(x: &[Z]) -> V {
    V::Array(x.iter().map(|e| V::String(e.to_string())).collect())
}

fn rows(a: &[Vec<Z>]) -> V {
    V::Array(a.iter().map(|r| wire(r)).collect())
}

fn smith_wire(s: &Smith) -> V {
    json!({"u":rows(&s.u), "u_inverse":rows(&s.u_inverse), "v":rows(&s.v),
           "v_inverse":rows(&s.v_inverse), "diagonal":wire(&s.invariants)})
}

fn bound(a: &[Z]) -> R<()> {
    require(a.iter().all(|z| z.bits() <= 4096), "budget")
}

fn err(e: LinearError) -> String {
    match e {
        LinearError::WorkLimit | LinearError::Capacity => "budget".into(),
        other => other.to_string(),
    }
}

fn smith(a: &[Vec<Z>], width: usize, work: &mut Budget) -> R<Smith> {
    let mut entries = Vec::new();
    for (i, row) in a.iter().enumerate() {
        require(row.len() == width, "matrix width")?;
        bound(row)?;
        for (j, z) in row.iter().enumerate() {
            if !z.is_zero() {
                entries.push((i, j, BigRational::from_integer(z.clone())));
            }
        }
    }
    let input = SparseMatrix::new(a.len(), width, entries).map_err(err)?;
    let c = linear::smith_form(&input, work).map_err(err)?;
    for v in
        c.u.iter()
            .chain(&c.u_inverse)
            .chain(&c.v)
            .chain(&c.v_inverse)
    {
        bound(v)?;
    }
    bound(&c.invariants)?;
    linear::check_smith(&input, &c, work).map_err(err)?;
    Ok(c)
}

fn apply(a: &[Vec<Z>], x: &[Z]) -> R<Vec<Z>> {
    let mut ans = vec![];
    for row in a {
        require(row.len() == x.len(), "product shape")?;
        ans.push(row.iter().zip(x).map(|(r, t)| r * t).sum());
    }
    bound(&ans)?;
    Ok(ans)
}

fn col(a: &[Vec<Z>], j: usize) -> Vec<Z> {
    a.iter().map(|row| row[j].clone()).collect()
}

enum Response {
    Solution(Vec<Z>),
    Separator(Vec<Z>, Z),
}

impl Response {
    fn member(&self) -> bool {
        matches!(self, Self::Solution(_))
    }

    fn json(&self) -> V {
        match self {
            Self::Solution(x) => json!({"solution":wire(x)}),
            Self::Separator(r, m) => json!({"row":wire(r),"modulus":m.to_string()}),
        }
    }
}

fn response(c: &Smith, y: &[Z]) -> R<Response> {
    let mut x = vec![Z::zero(); c.v.len()];
    for (i, t) in apply(&c.u, y)?.into_iter().enumerate() {
        let d = c.invariants.get(i).cloned().unwrap_or_default();
        if d.is_zero() {
            if t.is_zero() {
                continue;
            }
        } else if (&t % &d).is_zero() {
            x[i] = t / d;
            continue;
        }
        return Ok(Response::Separator(c.u[i].clone(), d));
    }
    Ok(Response::Solution(apply(&c.v, &x)?))
}

fn group(s: &Smith) -> V {
    let torsion: Vec<String> = s
        .invariants
        .iter()
        .filter(|t| !t.is_one())
        .map(Z::to_string)
        .collect();
    json!({"free_rank": s.u.len()-s.invariants.len(), "torsion": torsion})
}

fn joined(f: &[Vec<Z>], q: &[Vec<Z>], keep: &[usize]) -> Matrix {
    f.iter()
        .zip(q)
        .map(|(r, t)| {
            keep.iter()
                .map(|&j| r[j].clone())
                .chain(t.iter().cloned())
                .collect()
        })
        .collect()
}

/// Reverse deletion gives an inclusion-minimal subset of the original
/// generators. Each omission is witnessed modulo Q. Each retained generator
/// has a separator against even the larger set available at its decision.
fn pivots(f: &[Vec<Z>], q: &[Vec<Z>], work: &mut Budget) -> R<(Vec<usize>, Vec<V>)> {
    let mut keep: Vec<usize> = (0..f[0].len()).collect();
    let mut trace = Vec::new();
    for j in (0..f[0].len()).rev() {
        keep.remove(j);
        let c = smith(&joined(f, q, &keep), keep.len() + q[0].len(), work)?;
        let answer = response(&c, &col(f, j))?;
        if !answer.member() {
            keep.insert(j, j);
        }
        trace.push(answer.json());
    }
    Ok((keep, trace))
}

/// A lift on each cyclic summand of the target defines a section precisely
/// when it also kills that summand's order. Order zero is a free summand.
fn section(
    f: &[Vec<Z>],
    p: &[Vec<Z>],
    q: &[Vec<Z>],
    target: &Smith,
    work: &mut Budget,
) -> R<(bool, Vec<V>)> {
    let n = p.len();
    let mut trace = Vec::new();
    let mut split = true;
    for i in 0..q.len() {
        let d = target.invariants.get(i).cloned().unwrap_or_default();
        let k = n + q[0].len() + p[0].len();
        let mut a = joined(f, q, &(0..n).collect::<Vec<_>>());
        for row in &mut a {
            row.resize(k, Z::zero());
        }
        for (j, r) in p.iter().enumerate() {
            let mut row = vec![Z::zero(); k];
            row[j] = d.clone();
            row[k - r.len()..].clone_from_slice(r);
            a.push(row);
        }
        let mut b = col(&target.u_inverse, i);
        b.resize(q.len() + n, Z::zero());
        let reply = response(&smith(&a, k, work)?, &b)?;
        split &= reply.member();
        trace.push(reply.json());
    }
    Ok((split, trace))
}

struct Problem<'a> {
    p: Matrix,
    q: Matrix,
    f: Matrix,
    objective: &'a str,
    rhs: Vec<Z>,
    target: Smith,
    lifts: Vec<V>,
    relations: Matrix,
}

fn parse<'a>(s: &'a V, work: &mut Budget) -> R<Problem<'a>> {
    let names = [
        "kind",
        "source_relations",
        "target_relations",
        "map",
        "rhs",
        "objective",
    ];
    require(
        s.as_object()
            .is_some_and(|o| o.len() == names.len() && names.iter().all(|k| o.contains_key(*k)))
            && s["kind"] == "presented_map",
        "wrong presented map fields",
    )?;
    let objective = s["objective"]
        .as_str()
        .ok_or("missing presented objective")?;
    require(
        matches!(objective, "member" | "primitive" | "section"),
        "unsupported presented objective",
    )?;
    let p = matrix(&s["source_relations"])?;
    let q = matrix(&s["target_relations"])?;
    let f = matrix(&s["map"])?;
    let (n, m, k, h) = (p.len(), q.len(), p[0].len(), q[0].len());
    require(f.len() == m && f[0].len() == n, "map dimension")?;
    let rhs = vector(&s["rhs"], m)?;
    let target = smith(&q, h, work)?;
    let mut lifts = Vec::new();
    let mut relations = Vec::new();
    for j in 0..k {
        let mut v = col(&p, j);
        let Response::Solution(y) = response(&target, &apply(&f, &v)?)? else {
            return Err("source relation does not descend in target".into());
        };
        lifts.push(wire(&y));
        v.extend(y.into_iter().map(|x| -x));
        relations.push(v);
    }
    Ok(Problem {
        p,
        q,
        f,
        objective,
        rhs,
        target,
        lifts,
        relations,
    })
}

pub(super) struct Prepared<'a>(Problem<'a>, Budget);

pub(super) fn prepare(s: &V) -> R<Prepared<'_>> {
    let mut work = Budget::new(WORK);
    Ok(Prepared(parse(s, &mut work)?, work))
}

/// Validate the presentation, including descent, before constructing a result.
pub fn validate(s: &V) -> R<()> {
    prepare(s).map(|_| ())
}

/// Produce an integral response together with evidence for descent, actual
/// kernel, image, cokernel, quotient pivots and splitting.
pub fn solve(s: &V) -> R<V> {
    solve_prepared(prepare(s)?)
}

pub(super) fn solve_prepared(Prepared(problem, mut work): Prepared<'_>) -> R<V> {
    let Problem {
        p,
        q,
        f,
        objective,
        rhs,
        target,
        lifts,
        mut relations,
    } = problem;
    let (n, m, k, h) = (p.len(), q.len(), p[0].len(), q[0].len());
    let source = smith(&p, k, &mut work)?;
    let a = joined(&f, &q, &(0..n).collect::<Vec<_>>());
    let c = smith(&a, n + h, &mut work)?;
    let r = c.invariants.len();
    let answer = response(&c, &rhs)?;
    // Project ker[F Q] to the source quotient. The kernel of this projection
    // is generated by (P_j,-lift_j) and (0,ker Q), including dependencies
    // between target relations. Coordinates come from the unimodular V⁻¹.
    for j in target.invariants.len()..h {
        let mut v = vec![Z::zero(); n];
        v.extend(col(&target.v, j));
        relations.push(v);
    }
    let mut kp = vec![vec![]; n + h - r];
    for v in &relations {
        let x = apply(&c.v_inverse, v)?;
        require(x[..r].iter().all(Z::is_zero), "invalid relation lift")?;
        for (row, t) in kp.iter_mut().zip(x.into_iter().skip(r)) {
            row.push(t);
        }
    }
    let projection: Matrix = c.v[..n].iter().map(|row| row[r..].to_vec()).collect();
    let kernel = smith(&kp, relations.len(), &mut work)?;
    let image = smith(&projection, n + h - r, &mut work)?;
    let (keep, trace) = pivots(&f, &q, &mut work)?;
    let (split, sections) = section(&f, &p, &q, &target, &mut work)?;
    let primitive = c.invariants.iter().all(Z::is_one);
    let index = if r == m {
        V::String(c.invariants.iter().product::<Z>().to_string())
    } else {
        V::Null
    };
    let surjective = primitive && r == m;
    let section_status = if split {
        "split"
    } else if surjective {
        "nonsplit"
    } else {
        "not_surjective"
    };
    let met = match objective {
        "member" => answer.member(),
        "primitive" => primitive,
        _ => split,
    };
    Ok(json!({
        "conclusion":{"status": if met {"certified"} else {"obstructed"}, "objective":objective,
                      "source":group(&source),"target":group(&target),"kernel":group(&kernel),
                      "image":group(&image),"cokernel":group(&c),"image_index":index,
                      "member":answer.member(),"primitive":primitive,"surjective":surjective, "section_status":section_status,
                      "section_exists":split,"retained_columns":keep},
        "witness":{"source":smith_wire(&source),"target":smith_wire(&target),
                   "augmented":smith_wire(&c),"descent":lifts,"response":answer.json(),
                   "kernel_generators": rows(&projection),"kernel_relations": rows(&kp),
                   "kernel":smith_wire(&kernel),"image":smith_wire(&image),
                   "reverse_deletion":trace,"section_lifts":sections}
    }))
}
