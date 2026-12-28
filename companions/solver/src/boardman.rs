//! Adapt indexed families to the existing solver. No caller-supplied premise
//! is allowed through this boundary. In particular W is never an input flag.
use crate::{exact, Meter, Res};
use serde_json::Value;

fn input<'a>(g: &'a Value, m: &mut Meter) -> Res<(&'a str, &'a Value)> {
    exact(g, &["format", "kind", "method", "data"])?;
    let method = g["method"].as_str().ok_or("expected Boardman method")?;
    let (kind, _) = enc_boardman::descriptor(method)?;
    if g["kind"] != kind {
        return Err("mismatched Boardman method".into());
    }
    let data = &g["data"];
    let bytes = serde_json::to_vec(data).map_err(|e| e.to_string())?.len();
    let matrix = matches!(data["family"]["kind"].as_str(), Some("matrix" | "diagram"));
    let (bits, units) = if matrix { (65536, 32768) } else { (4096, 4096) };
    if m.max_bits < bits || bytes > 131072 {
        return Err("budget".into());
    }
    m.charge(units + 4 * bytes)?;
    Ok((method, data))
}

pub(crate) fn solve(g: &Value, m: &mut Meter) -> Res<Value> {
    let (method, data) = input(g, m)?;
    let answer = enc_boardman::certify_in(&mut m.boardman, method, data)?;
    m.charge(
        serde_json::to_vec(&answer)
            .map_err(|e| e.to_string())?
            .len(),
    )?;
    finite_homology(data, &answer, m)?;
    Ok(answer)
}

pub(crate) fn check(g: &Value, r: &Value, m: &mut Meter) -> Res<()> {
    let (method, data) = input(g, m)?;
    m.charge(serde_json::to_vec(r).map_err(|e| e.to_string())?.len())?;
    enc_boardman::check_in(&mut m.boardman, method, data, r)?;
    finite_homology(data, r, m)
}

// Module diagrams cross the boundary in target rows. This adapter does not
// reinterpret the older homological JSON arrays, which are lists of columns.
fn finite_homology(data: &Value, r: &Value, m: &mut Meter) -> Res<()> {
    use enc_arbitrary::linear::{self as l, SparseMatrix};
    use enc_core::wide::{Rational128 as W, Rational128Matrix as Matrix};
    use num_rational::BigRational;
    let f = &data["family"];
    if data["ring"] != "Q" || f["kind"] != "diagram" || f["operation"] != "homology" {
        return Ok(());
    }
    fn problem(e: l::LinearError) -> String {
        match e {
            l::LinearError::Capacity | l::LinearError::WorkLimit => "budget".into(),
            _ => e.to_string(),
        }
    }
    fn matrix(rows: &Value) -> Res<(Vec<W>, SparseMatrix)> {
        let rows = crate::array(rows)?;
        let w = crate::array(rows.first().ok_or("empty matrix")?)?.len();
        let mut dense = Vec::new();
        let mut sparse = Vec::new();
        for (i, row) in rows.iter().enumerate() {
            let row = crate::array(row)?;
            if row.len() != w {
                return Err("ragged matrix".into());
            }
            for (j, entry) in row.iter().enumerate() {
                let v = entry.as_i64().ok_or("matrix entry")?;
                dense.push(W::from_i128(v.into()));
                if v != 0 {
                    sparse.push((i, j, BigRational::from_integer(v.into())))
                }
            }
        }
        Ok((
            dense,
            SparseMatrix::new(rows.len(), w, sparse).map_err(problem)?,
        ))
    }
    let (a, incoming) = matrix(&f["maps"][0])?;
    let (b, outgoing) = matrix(&f["maps"][1])?;
    let x = Matrix::new(incoming.rows(), incoming.columns(), &a).map_err(|_| "incoming shape")?;
    let y = Matrix::new(outgoing.rows(), outgoing.columns(), &b).map_err(|_| "outgoing shape")?;
    if !enc_core::chain_map::zero_composite(y, x).map_err(|_| "zero composite")? {
        return Err("diagram is not a complex".into());
    }
    let mut budget = l::Budget::new(m.remaining() as u64);
    let gap = if let Some(c) =
        l::exactness::certify_exactness(&outgoing, &incoming, &mut budget).map_err(problem)?
    {
        l::exactness::check_exactness(&outgoing, &incoming, &c, &mut budget).map_err(problem)?;
        0
    } else {
        let c = l::certify_gap(&outgoing, &incoming, None, &mut budget).map_err(problem)?;
        l::check_gap(&outgoing, &incoming, None, &c, &mut budget)
            .map_err(problem)?
            .0
    };
    m.charge(budget.used() as usize)?;
    let proof = &r["proof"]["facts"]["proof"];
    if proof["exact_at_middle"] != (gap == 0) || proof["rank"].as_u64() != Some(gap as u64) {
        return Err("independent diagram mismatch".into());
    }
    Ok(())
}
