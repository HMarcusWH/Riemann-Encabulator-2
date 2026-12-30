//! Detect a nonzero polynomial cokernel class in every filtration step.
//!
//! The invertible row operation U = [[1,0],[H,I]] has polynomial inverse
//! with -H.  If UD has first column u(1-az)e, u = ±1, then [e] = az[e].
//! A rational row functional killing UD(1/a) and taking e to one rules
//! out a polynomial preimage. This says nothing about product assemblies.
use super::*;
use num_rational::BigRational as Q;

fn small(q: Q) -> Option<Q> {
    (q.numer().bits() <= 1024 && q.denom().bits() <= 1024).then_some(q)
}

fn evaluate(f: &Polynomial, z: &Q) -> Option<Q> {
    let mut t = Q::zero();
    for x in f.0.iter().rev() {
        t = small(t * z + Q::from_integer(x.clone()))?;
    }
    Some(t)
}

/// S = z^delay T with T unimodular. Use adjugate multiplication to find
/// L = [1, -B(1/a) T⁻¹ a^delay]. The reviewer instead checks L U D = 0.
pub(super) fn detect(problem: &Problem, r: &Reduction) -> Option<Value> {
    let p = &r.det.0;
    if !problem.finite_support
        || !problem.require_strong
        || p.len() != 2
        || !p[0].abs().is_one()
        || problem.a.width != 1
        || problem.f.rows.len() != problem.f.width
    {
        return None;
    }
    let factor = -&p[1] * &p[0];
    let z = Q::new(Z::one(), factor.clone());
    let mut h = problem.c.clone();
    for row in &mut h.rows {
        row[0] = projection::divide(&row[0], &r.det)?;
        row[0].negate();
    }
    let mut s = problem.f.clone();
    for (row, t) in s.rows.iter_mut().zip(h.rows.iter()) {
        for (f, b) in row.iter_mut().zip(&problem.b.rows[0]) {
            f.add_product(&t[0], b, false);
            if f.0.iter().any(|a| a.bits() > 256) {
                return None;
            }
        }
    }
    let (delay, matrix) = s.monomial_quotient(&Polynomial::one())?;
    let (det, adj) = matrix.det_adj();
    let unit = det.coefficient(0);
    if !unit.abs().is_one() {
        return None;
    }
    let weight = Q::from_integer(-unit * factor.pow(delay as u32));
    let mut row = vec![Q::one()];
    for j in 0..s.width {
        let mut y = Q::zero();
        for (b, a) in problem.b.rows[0].iter().zip(&adj.rows) {
            let scalar = Q::from_integer(a[j].coefficient(0));
            y = small(y + small(evaluate(b, &z)? * scalar)?)?;
        }
        row.push(small(y * &weight)?);
    }
    let mut class = vec!["0"; 1 + s.width];
    class[0] = "1";
    Some(json!({
        "rule":"nonseparation_v1", "shear":h.series(h.length()),
        "class":class, "shift_factor":factor.to_string(), "pivot_unit":p[0].to_string(),
        "evaluation":z.to_string(), "functional":row.iter().map(ToString::to_string).collect::<Vec<_>>()
    }))
}
