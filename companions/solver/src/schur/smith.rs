//! The unrestricted Smith form decides original image membership. Separate
//! Smith forms on the associated graded give filtered cancellation coordinates.
use super::*;
use matrix::{bounded, encode, integer, rows, vector};
type Smith = lin::SmithCertificate;

fn with_budget<T>(
    b: &mut Meter,
    f: impl FnOnce(&mut lin::Budget) -> Result<T, lin::LinearError>,
) -> R<T> {
    let mut budget = lin::Budget::new(b.remaining() as u64);
    let r = f(&mut budget);
    // A reservation can fail before the linear backend spends any work.
    if matches!(&r, Err(lin::LinearError::WorkLimit)) {
        b.work_refused = true;
    }
    b.charge(budget.used() as usize)?;
    r.map_err(|e| match e {
        lin::LinearError::WorkLimit | lin::LinearError::Capacity => "budget".into(),
        e => e.to_string(),
    })
}

pub(super) fn wire(c: &Smith) -> V {
    json!({"u":rows(&c.u),"v":rows(&c.v),"u_inverse":rows(&c.u_inverse),"v_inverse":rows(&c.v_inverse),
       "diagonal":encode(&c.invariants),"rank":c.invariants.len()})
}

fn parse(v: &V, m: usize, n: usize, bits: usize) -> R<Smith> {
    fields(v, "u v u_inverse v_inverse diagonal rank")?;
    let rank = index(&v["rank"], m.min(n) + 1)?;
    let square = |key: &str, k| Mat::parse(&v[key], k, k, bits).map(Mat::into_dense);
    Ok(Smith {
        u: square("u", m)?,
        v: square("v", n)?,
        u_inverse: square("u_inverse", m)?,
        v_inverse: square("v_inverse", n)?,
        invariants: vector(&v["diagonal"], rank, bits)?,
    })
}

/// When replaying, use the submitted witnesses. There is no Smith search
/// on that path, and an alternative valid unimodular basis is admissible.
pub(super) fn certified(d: &Mat, supplied: Option<&V>, b: &mut Meter) -> R<Smith> {
    let sparse = d.sparse()?;
    let c = match supplied {
        Some(cert) => parse(cert, d.nrows(), d.ncols(), b.max_bits)?,
        None => with_budget(b, |w| lin::smith_form(&sparse, w))?,
    };
    for x in
        c.u.iter()
            .chain(&c.u_inverse)
            .chain(&c.v)
            .chain(&c.v_inverse)
            .flatten()
            .chain(&c.invariants)
    {
        bounded(x, b.max_bits)?;
    }
    with_budget(b, |w| lin::check_smith(&sparse, &c, w))?;
    Ok(c)
}

fn divisible(x: &Z, m: &Z) -> bool {
    if m.is_zero() {
        x.is_zero()
    } else {
        (x % m).is_zero()
    }
}

fn apply(a: &[Vec<Z>], x: &[Z], b: &mut Meter) -> R<Vec<Z>> {
    b.charge(a.len() * x.len())?;
    a.iter()
        .map(|row| {
            let y = row.iter().zip(x).map(|(r, t)| r * t).sum();
            bounded(&y, b.max_bits)?;
            Ok(y)
        })
        .collect()
}

fn construct(c: &Smith, rhs: &[Z], b: &mut Meter) -> R<V> {
    let mut coords = vec![Z::zero(); c.v.len()];
    let zero = Z::zero();
    for (i, y) in apply(&c.u, rhs, b)?.iter().enumerate() {
        let d = c.invariants.get(i).unwrap_or(&zero);
        if !divisible(y, d) {
            return Ok(json!({"obstruction":encode(&c.u[i]),"modulus":d.to_string()}));
        }
        if !d.is_zero() {
            coords[i] = y / d;
        }
    }
    Ok(json!({"solution":encode(&apply(&c.v,&coords,b)?)}))
}

/// A rational separating row cannot detect every integral obstruction.
/// Modulus zero means literal equality, testing the free part.
pub(super) fn response(problem: &Problem, c: &Smith, supplied: Option<&V>, b: &mut Meter) -> R<V> {
    let Some(rhs) = &problem.rhs else {
        need(supplied.is_none_or(V::is_null), "unexpected response")?;
        return Ok(V::Null);
    };
    let d = &problem.d[problem.degree];
    let proof = match supplied {
        Some(p) => p.clone(),
        None => construct(c, rhs, b)?,
    };
    if let Some(v) = proof.get("solution") {
        fields(&proof, "solution")?;
        let x = vector(v, d.ncols(), b.max_bits)?;
        need(
            d.mul(&Mat::column(&x), b)? == Mat::column(rhs),
            "invalid integral solution",
        )?;
    } else {
        fields(&proof, "obstruction modulus")?;
        let m = integer(&proof["modulus"], b.max_bits)?;
        need(m.is_zero() || m > Z::one(), "invalid obstruction modulus")?;
        let y = Mat::row(&vector(&proof["obstruction"], d.nrows(), b.max_bits)?);
        let relation = y.mul(d, b)?;
        let value = y.mul(&Mat::column(rhs), b)?;
        need(
            relation.dense()[0].iter().all(|x| divisible(x, &m))
                && !divisible(&value.dense()[0][0], &m),
            "invalid integral obstruction",
        )?;
    }
    Ok(proof)
}

/// A single common denominator is required for all rows of a rational
/// problem. A free separating row remains an obstruction over Q.
pub(super) fn simultaneous(
    d: &Mat,
    rhs: &[Z],
    rational: bool,
    prior: Option<&V>,
    b: &mut Meter,
) -> R<V> {
    let c = certified(d, prior.map(|p| &p["smith"]), b)?;
    let mut scale = Z::one();
    if rational {
        let y = apply(&c.u, rhs, b)?;
        for (t, k) in y.iter().zip(&c.invariants) {
            if k.is_zero() {
                break;
            }
            let r = num_rational::BigRational::new(t * &scale, k.clone());
            scale *= r.denom();
            bounded(&scale, b.max_bits)?;
        }
    }
    let shifted = rhs.iter().map(|x| x * &scale).collect::<Vec<_>>();
    for x in &shifted {
        bounded(x, b.max_bits)?;
    }
    let ev = construct(&c, &shifted, b)?;
    if rational && ev.get("obstruction").is_some() {
        need(ev["modulus"] == "0", "rational obstruction must be exact")?;
    }
    let wire = json!({"smith":wire(&c),"scale":scale.to_string(),"response":ev});
    need(prior.is_none_or(|p| p == &wire), "changed joint solution")?;
    Ok(wire)
}
