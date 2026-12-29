//! Labelled block equations. Include target-only and cancelled terms before
//! normalization. A single column index means one unknown across every block.
use crate::{array, exact, hash, Meter, Res};
use enc_arbitrary::linear::{self as lin, Budget, SolveCertificate as Cert, SparseMatrix as Mat};
use num_bigint::BigInt as Z;
use num_rational::BigRational as Q;
use num_traits::{ToPrimitive, Zero};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};

type Key = (String, String);
type Entry = (usize, usize, Q);
pub(crate) struct System {
    keys: Vec<Key>,
    matrix: Mat,
    rhs: Vec<Vec<Q>>,
    integral: bool,
    batch: bool,
}
fn problem(e: lin::LinearError) -> String {
    match e {
        lin::LinearError::WorkLimit | lin::LinearError::Capacity => "budget".into(),
        _ => e.to_string(),
    }
}
fn label(v: &Value) -> Res<&str> {
    v.as_str()
        .filter(|s| {
            s.len() <= 64
                && s.starts_with(|c: char| c.is_ascii_lowercase())
                && s.bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_' || c == b'-')
        })
        .ok_or_else(|| "invalid row, block or variable name".into())
}
fn scalar(v: &Value, bits: usize) -> Res<Q> {
    let s = v
        .as_str()
        .filter(|s| s.len() <= 2050)
        .ok_or("expected canonical rational text")?;
    let q = lin::parse_rational(s, bits as u64).map_err(problem)?;
    if q.is_zero() || lin::rational_text(&q) != s {
        return Err("zero or noncanonical term".into());
    }
    Ok(q)
}
fn width(q: &Q, m: &Meter) -> Res<()> {
    if lin::matrix::bit_length(q) > m.max_bits as u64 {
        return Err("budget".into());
    }
    Ok(())
}
pub(crate) fn compile(g: &Value, m: &mut Meter) -> Res<System> {
    let batch = g["kind"] == "relation.batch";
    let integral = g["ring"] == "Z";
    if g["ring"] != "Q" && !integral || batch && integral {
        return Err("unsupported coefficient ring".into());
    }
    let mut names = vec!["format", "kind", "ring", "variables", "blocks"];
    if g.get("method").is_some() {
        names.push("method")
    }
    if g.get("rank").is_some() {
        names.push("rank")
    }
    exact(g, &names)?;
    let vars = array(&g["variables"])?;
    let n = vars.len();
    let blocks = array(&g["blocks"])?;
    if !(1..=40000).contains(&n) || !(1..=64).contains(&blocks.len()) {
        return Err("block or variable count".into());
    }
    if vars.iter().map(label).collect::<Res<BTreeSet<_>>>()?.len() != n {
        return Err("duplicate variable".into());
    }
    let k = if batch {
        array(&blocks[0]["targets"])?.len()
    } else {
        1
    };
    if !(1..=64).contains(&k) {
        return Err("batch size".into());
    }
    m.charge(1 + n + blocks.len())?;
    let mut ids = BTreeSet::new();
    let mut rows: BTreeMap<Key, BTreeMap<usize, Q>> = BTreeMap::new();
    let mut count = 0;
    for block in blocks {
        exact(
            block,
            &["id", "columns", if batch { "targets" } else { "target" }],
        )?;
        let id = label(&block["id"])?;
        if !ids.insert(id) {
            return Err("duplicate block".into());
        }
        let cols = array(&block["columns"])?;
        let targets = if batch {
            array(&block["targets"])?
        } else {
            std::slice::from_ref(&block["target"])
        };
        if cols.len() != n || targets.len() != k {
            return Err("incompatible variable or target order".into());
        }
        for (j, terms) in cols.iter().chain(targets).enumerate() {
            let terms = array(terms)?;
            count += terms.len();
            if count > 1_000_000 {
                return Err("budget".into());
            }
            m.charge(terms.len())?;
            for term in terms {
                let [key, v] = array(term)? else {
                    return Err("malformed term".into());
                };
                let q = scalar(v, m.max_bits)?;
                if integral && !q.is_integer() {
                    return Err("fraction in integral system".into());
                }
                let z = rows
                    .entry((id.into(), label(key)?.into()))
                    .or_default()
                    .entry(j)
                    .or_default();
                *z += q;
                width(z, m)?;
            }
        }
    }
    let h = rows.len();
    if h > 40000 || h * (n + k) > 4_040_000 || integral && h.max(n) > 384 {
        return Err("budget".into());
    }
    m.charge(h * k)?;
    let mut rhs = vec![vec![Q::zero(); h]; k];
    let mut keys = Vec::with_capacity(h);
    let mut entries = Vec::new();
    for (i, (key, row)) in rows.into_iter().enumerate() {
        keys.push(key);
        for (j, v) in row {
            if j >= n {
                rhs[j - n][i] = v
            } else if !v.is_zero() {
                entries.push((i, j, v))
            }
        }
    }
    let matrix = Mat::new(h, n, entries).map_err(problem)?;
    Ok(System {
        keys,
        matrix,
        rhs,
        integral,
        batch,
    })
}
fn vec_json(v: &[Q]) -> Value {
    Value::Array(
        v.iter()
            .enumerate()
            .filter(|(_, t)| !t.is_zero())
            .map(|(i, t)| json!([i, lin::rational_text(t)]))
            .collect(),
    )
}
fn read_vec(v: &Value, n: usize, m: &Meter) -> Res<Vec<Q>> {
    let mut out = vec![Q::zero(); n];
    let mut prev = None;
    for term in array(v)? {
        let [idx, x] = array(term)? else {
            return Err("invalid sparse pair".into());
        };
        let j = idx
            .as_u64()
            .filter(|i| *i < n as u64)
            .ok_or("index outside vector")? as usize;
        if prev.is_some_and(|p| j <= p) {
            return Err("repeated or unordered index".into());
        }
        prev = Some(j);
        out[j] = scalar(x, m.max_bits)?;
    }
    Ok(out)
}
fn leaf(matrix_digest: &str, b: &[Q], cert: &Cert) -> Value {
    let (x, y) = match cert {
        Cert::Solution(x) => (vec_json(x), Value::Null),
        Cert::Inconsistent(y) => (Value::Null, vec_json(y)),
    };
    json!({"format":"encabulator/linear-certificate-v1","kind":"solve",
        "matrix_sha256":matrix_digest,"rhs_sha256":hash(vec_json(b).to_string().as_bytes()),
        "certificate":{"solution":x,"witness":y}})
}
// Partition the bipartite graph, including isolated target rows. Group entries
// in a single pass so the disconnected path stays linear in sparse input size.
#[derive(Default)]
struct Part {
    rows: Vec<usize>,
    cols: Vec<usize>,
    entries: Vec<Entry>,
}
// One-dimensional components need no block allocation or elimination.
fn matching(a: &Mat) -> bool {
    let mut cols = vec![false; a.columns()];
    let mut last = None;
    for &(i, j, _) in a.entries() {
        if last == Some(i) || cols[j] {
            return false;
        }
        last = Some(i);
        cols[j] = true;
    }
    true
}
fn has_multiple_components(a: &Mat) -> bool {
    if a.nonzeros() < 2 {
        return false;
    }
    if matching(a) {
        return true;
    }
    parts(a)
        .iter()
        .filter(|p| !p.entries.is_empty())
        .nth(1)
        .is_some()
}
fn parts(a: &Mat) -> Vec<Part> {
    fn find(p: &mut [usize], mut i: usize) -> usize {
        while i != p[i] {
            p[i] = p[p[i]];
            i = p[i]
        }
        i
    }
    let h = a.rows();
    let mut p: Vec<_> = (0..h + a.columns()).collect();
    for &(i, j, _) in a.entries() {
        let x = find(&mut p, i);
        let y = find(&mut p, h + j);
        p[x] = y;
    }
    let mut map: BTreeMap<usize, Part> = BTreeMap::new();
    let mut ix = vec![0; p.len()];
    for (i, index) in ix.iter_mut().enumerate() {
        let part = map.entry(find(&mut p, i)).or_default();
        let indices = if i < h {
            &mut part.rows
        } else {
            &mut part.cols
        };
        *index = indices.len();
        indices.push(if i < h { i } else { i - h });
    }
    for (i, j, t) in a.entries() {
        map.get_mut(&find(&mut p, *i))
            .unwrap()
            .entries
            .push((ix[*i], ix[h + *j], t.clone()))
    }
    map.into_values().collect()
}
fn components(a: &Mat, b: &[Q], work: &mut Budget) -> Res<Cert> {
    work.charge((a.rows() + a.columns() + a.nonzeros()) as u64)
        .map_err(problem)?;
    let mut x = vec![Q::zero(); a.columns()];
    if matching(a) {
        let mut entries = a.entries().iter().peekable();
        for (i, t) in b.iter().enumerate() {
            if let Some((_, j, q)) = entries.next_if(|(r, _, _)| *r == i) {
                if !t.is_zero() {
                    x[*j] = t / q;
                }
            } else if !t.is_zero() {
                let mut y = vec![Q::zero(); a.rows()];
                y[i] = Q::from_integer(1.into());
                return Ok(Cert::Inconsistent(y));
            }
        }
        return Ok(Cert::Solution(x));
    }
    for part in parts(a) {
        // Every homogeneous block already has the zero solution in x.
        // Leave those columns alone. An isolated nonzero target row still
        // needs a separator and must pass through the local solver.
        if part.rows.iter().all(|&i| b[i].is_zero()) {
            continue;
        }
        let block = Mat::new(part.rows.len(), part.cols.len(), part.entries).map_err(problem)?;
        let target: Vec<_> = part.rows.iter().map(|&i| b[i].clone()).collect();
        match lin::solve(&block, &target, work).map_err(problem)? {
            Cert::Solution(local) => {
                for (i, v) in part.cols.into_iter().zip(local) {
                    x[i] = v
                }
            }
            Cert::Inconsistent(local) => {
                let mut y = vec![Q::zero(); a.rows()];
                for (i, v) in part.rows.into_iter().zip(local) {
                    y[i] = v
                }
                return Ok(Cert::Inconsistent(y));
            }
        }
    }
    Ok(Cert::Solution(x))
}
fn prepared(a: &Mat, b: &[Q], rank: &Value, m: &mut Meter, check_only: bool) -> Res<Option<Cert>> {
    use enc_core::{
        elimination::RankCertificate,
        solve::{prepare_linear_system, solve_into, SolveOutcome},
        wide::{Rational128 as W, Rational128Matrix},
    };
    let small = |q: &Q| {
        W::new(
            q.numer().to_i128().ok_or("budget")?,
            q.denom().to_i128().ok_or("budget")?,
        )
        .map_err(|_| "budget")
    };
    let big = |x: W| Q::new(x.numerator().into(), x.denominator().into());
    exact(rank, &["rows", "columns", "coefficients"])?;
    let ids = |v: &Value, n: usize| {
        array(v)?
            .iter()
            .map(|i| {
                i.as_u64()
                    .filter(|&i| i < n as u64)
                    .map(|i| i as usize)
                    .ok_or_else(|| "invalid minor".to_string())
            })
            .collect::<Res<Vec<_>>>()
    };
    let rows = ids(&rank["rows"], a.rows())?;
    let cols = ids(&rank["columns"], a.columns())?;
    let r = rows.len();
    if cols.len() != r || r > a.columns().min(a.rows()) || a.rows() * a.columns() > 250_000 {
        return Err("invalid or oversized minor".into());
    }
    m.charge((r + 1) * (a.rows() + 1) * (a.columns() + 1))?;
    let coeffs = array(&rank["coefficients"])?
        .iter()
        .map(|v| {
            if v == "0" {
                Ok(W::ZERO)
            } else {
                Ok(small(&scalar(v, m.max_bits)?)?)
            }
        })
        .collect::<Res<Vec<_>>>()?;
    let rank = RankCertificate {
        row_indices: &rows,
        column_indices: &cols,
        coefficients: &coeffs,
    };
    let mut dense = vec![W::ZERO; a.rows() * a.columns()];
    for (i, j, q) in a.entries() {
        dense[i * a.columns() + j] = small(q)?
    }
    if check_only {
        use enc_core::elimination::{check_rank_certificate, RankVerdict};
        let verdict = check_rank_certificate(
            Rational128Matrix::new(a.rows(), a.columns(), &dense).map_err(|e| e.to_string())?,
            rank,
            &mut vec![W::ZERO; r * r],
        )
        .map_err(|e| e.to_string())?;
        if !matches!(verdict, RankVerdict::Verified) {
            return Err("invalid supplied rank".into());
        }
        return Ok(None);
    }
    let rhs = b.iter().map(small).collect::<Result<Vec<_>, _>>()?;
    let mut lu = vec![W::ZERO; r * r];
    let mut pivots = vec![0; r];
    let s = prepare_linear_system(
        Rational128Matrix::new(a.rows(), a.columns(), &dense).map_err(|e| e.to_string())?,
        rank,
        &mut lu,
        &mut pivots,
    )
    .map_err(|e| e.to_string())?;
    let mut x = vec![W::ZERO; a.columns()];
    let mut y = vec![W::ZERO; a.rows()];
    match solve_into(&s, &rhs, &mut x, &mut y, &mut vec![W::ZERO; r]).map_err(|e| e.to_string())? {
        SolveOutcome::Consistent => Ok(Some(Cert::Solution(x.into_iter().map(big).collect()))),
        SolveOutcome::Inconsistent => {
            Ok(Some(Cert::Inconsistent(y.into_iter().map(big).collect())))
        }
    }
}
fn integral(a: &Mat, b: &[Q], work: &mut Budget) -> Res<Value> {
    let smith = lin::smith_form(a, work).map_err(problem)?;
    lin::check_smith(a, &smith, work).map_err(problem)?;
    let mut z = vec![Z::zero(); a.columns()];
    for (i, row) in smith.u.iter().enumerate() {
        let u: Z = row.iter().zip(b).map(|(v, t)| v * t.numer()).sum();
        let d = smith.invariants.get(i).cloned().unwrap_or_default();
        if if d.is_zero() {
            !u.is_zero()
        } else {
            (&u % &d) != Z::zero()
        } {
            return Ok(
                json!({"modulus":d.to_string(),"witness":vec_json(&row.iter().cloned().map(Q::from_integer).collect::<Vec<_>>())}),
            );
        }
        if !d.is_zero() {
            z[i] = u / d
        }
    }
    let x: Vec<Q> = smith
        .v
        .iter()
        .map(|row| Q::from_integer(row.iter().zip(&z).map(|(v, t)| v * t).sum()))
        .collect();
    Ok(json!({"solution":vec_json(&x)}))
}
fn batch(a: &Mat, rhs: &[Vec<Q>], work: &mut Budget) -> Res<Vec<Cert>> {
    let t = Mat::from_columns(a.rows(), rhs).map_err(problem)?;
    // The local constructor has already replayed the identities. The route
    // checker separately verifies each returned solution or separating row.
    let c = lin::certify_reduction_shared(a, &t, work).map_err(problem)?;
    work.charge(
        (rhs.len()
            + c.coordinates.nonzeros()
            + c.duals.nonzeros()
            + c.coefficients.nonzeros()
            + c.duals.rows()) as u64,
    )
    .map_err(problem)?;
    // Row-major entries give the first nonzero residual row for every
    // target in one pass. Index the duals once, including any repeated hits.
    let mut first = vec![None; rhs.len()];
    for (i, j, _) in c.coordinates.entries() {
        first[*j].get_or_insert(*i);
    }
    let mut rows = vec![vec![]; c.duals.rows()];
    for (i, j, x) in c.duals.entries() {
        rows[*i].push((*j, x));
    }
    let mut out = Vec::with_capacity(rhs.len());
    for obstruction in first {
        if let Some(i) = obstruction {
            work.charge((a.rows() + rows[i].len()) as u64)
                .map_err(problem)?;
            let mut y = vec![Q::zero(); a.rows()];
            for &(j, x) in &rows[i] {
                y[j] = x.clone();
            }
            out.push(Cert::Inconsistent(y))
        } else {
            work.charge(a.columns() as u64).map_err(problem)?;
            out.push(Cert::Solution(vec![Q::zero(); a.columns()]))
        }
    }
    for (i, j, x) in c.coefficients.entries() {
        if let Cert::Solution(v) = &mut out[*j] {
            v[*i] = x.clone();
        }
    }
    Ok(out)
}
impl System {
    /// Borrow the canonical, sorted equations so a panel proposer never
    /// reconstructs row order, cancelled rows or the certificate bindings.
    pub(crate) fn panel_data(&self) -> Res<(&Mat, &[Q])> {
        if self.integral || self.batch {
            return Err("expected a single rational panel system".into());
        }
        Ok((&self.matrix, &self.rhs[0]))
    }
    pub(crate) fn panel_leaf(&self, cert: &Cert) -> Res<Value> {
        let (a, b) = self.panel_data()?;
        Ok(leaf(&hash(a.canonical().as_bytes()), b, cert))
    }

    pub(crate) fn shape(&self) -> Value {
        json!({"rows":self.keys.len(),"columns":self.matrix.columns(),"entries":self.matrix.nonzeros()})
    }
    pub(crate) fn route(&self, g: &Value, auto: bool) -> Res<String> {
        let a = &self.matrix;
        let default = if self.integral {
            "integral_transform"
        } else if self.batch {
            "shared_reduction"
        } else if g.get("rank").is_some() {
            "q_prepared"
        } else if auto && a.columns() > 1 && has_multiple_components(a) {
            "q_components"
        } else {
            "q_sparse"
        };
        let route = g
            .get("method")
            .map(|v| v.as_str().ok_or("bad method"))
            .transpose()?
            .unwrap_or(default);
        if self.integral || self.batch {
            if route != default || g.get("rank").is_some() {
                return Err("wrong domain".into());
            }
        } else if !matches!(route, "q_prepared" | "q_components" | "q_sparse")
            || (route == "q_prepared") != g.get("rank").is_some()
            || route == "q_components" && default != "q_components" && parts(a).len() < 2
        {
            return Err("inapplicable route".into());
        }
        Ok(route.into())
    }
    pub(crate) fn solve(&self, g: &Value, route: &str, m: &mut Meter) -> Res<Value> {
        let a = &self.matrix;
        let b = &self.rhs[0];
        let mut w = Budget::new(m.remaining() as u64);
        let proof = if self.integral {
            integral(a, b, &mut w)?
        } else if self.batch {
            let digest = hash(a.canonical().as_bytes());
            Value::Array(
                batch(a, &self.rhs, &mut w)?
                    .iter()
                    .zip(&self.rhs)
                    .map(|(c, v)| leaf(&digest, v, c))
                    .collect(),
            )
        } else {
            let cert = match route {
                "q_components" => components(a, b, &mut w)?,
                "q_prepared" => {
                    prepared(a, b, &g["rank"], m, false)?.ok_or("missing prepared solve")?
                }
                _ => lin::solve(a, b, &mut w).map_err(problem)?,
            };
            leaf(&hash(a.canonical().as_bytes()), b, &cert)
        };
        m.charge(w.used() as usize)?;
        Ok(proof)
    }
    pub(crate) fn check(&self, goal: &Value, proof: &Value, m: &mut Meter) -> Res<Value> {
        if let Some(rank) = goal.get("rank") {
            prepared(&self.matrix, &self.rhs[0], rank, m, true)?;
        }
        let a = &self.matrix;
        let b = &self.rhs[0];
        let mut w = Budget::new(m.remaining() as u64);
        let ans = if self.integral {
            let member = proof.get("solution").is_some();
            if member {
                exact(proof, &["solution"])?;
                let x = read_vec(&proof["solution"], a.columns(), m)?;
                if x.iter().any(|q| !q.is_integer()) || a.apply(&x) != *b {
                    return Err("invalid integral solution".into());
                }
            } else {
                exact(proof, &["modulus", "witness"])?;
                let y = read_vec(&proof["witness"], a.rows(), m)?;
                let d = proof["modulus"].as_str().ok_or("modulus")?;
                let n = d.parse::<Z>().map_err(|_| "modulus")?;
                if n.to_string() != d
                    || n < Z::zero()
                    || n.bits() > m.max_bits as u64
                    || y.iter().any(|q| !q.is_integer())
                {
                    return Err("bad integral obstruction".into());
                }
                let vanishes = |q: &Q| {
                    if n.is_zero() {
                        q.is_zero()
                    } else {
                        (q.numer() % &n).is_zero()
                    }
                };
                if !a.apply_left(&y).iter().all(vanishes)
                    || vanishes(&y.iter().zip(b).map(|(u, v)| u * v).sum())
                {
                    return Err("invalid divisibility witness".into());
                }
            }
            m.charge(a.nonzeros() + a.rows() + a.columns())?;
            json!({"type":"relation_member","decided":true,"member":member})
        } else {
            let digest = hash(a.canonical().as_bytes());
            let leaves = if self.batch {
                array(proof)?
            } else {
                std::slice::from_ref(proof)
            };
            if leaves.len() != self.rhs.len() {
                return Err("target coverage".into());
            }
            let mut members = vec![];
            for (v, b) in leaves.iter().zip(&self.rhs) {
                let t = &v["certificate"];
                let cert = if t["solution"].is_null() {
                    Cert::Inconsistent(read_vec(&t["witness"], a.rows(), m)?)
                } else {
                    Cert::Solution(read_vec(&t["solution"], a.columns(), m)?)
                };
                if &leaf(&digest, b, &cert) != v {
                    return Err("incorrect leaf bindings".into());
                }
                lin::check_solve(a, b, &cert, &mut w).map_err(problem)?;
                members.push(matches!(cert, Cert::Solution(_)));
            }
            if self.batch {
                json!({"type":"relation_batch","decided":true,"members":members})
            } else {
                json!({"type":"relation_member","decided":true,"member":members[0]})
            }
        };
        m.charge(w.used() as usize)?;
        Ok(ans)
    }
    pub(crate) fn key_hash(&self) -> String {
        crate::digest(&json!(self.keys))
    }
}

#[cfg(test)]
mod indexed_batch_tests {
    use super::*;
    #[test]
    fn mixed_targets_replay_and_reject_moved_witnesses() {
        let q = |x: i32| Q::from_integer(x.into());
        let a = Mat::from_columns(
            4,
            &[vec![q(1), q(0), q(0), q(0)], vec![q(0), q(1), q(0), q(0)]],
        )
        .unwrap();
        for count in [1, 16, 64] {
            let rhs: Vec<_> = (0..count)
                .map(|j| vec![q(j + 1), q(-j), q(j % 2), q((j / 2) % 2)])
                .collect();
            let mut work = Budget::new(1_000_000);
            let result = batch(&a, &rhs, &mut work).unwrap();
            assert_eq!(result.len(), rhs.len());
            for (j, (v, cert)) in rhs.iter().zip(&result).enumerate() {
                let mut check = Budget::new(1_000_000);
                lin::check_solve(&a, v, cert, &mut check).unwrap();
                assert_eq!(matches!(cert, Cert::Solution(_)), j % 4 == 0);
                let mut bad = cert.clone();
                match &mut bad {
                    Cert::Solution(t) | Cert::Inconsistent(t) => t[0] += q(1),
                }
                assert!(lin::check_solve(&a, v, &bad, &mut check).is_err());
            }
            eprintln!("mixed batch count={count} work={}", work.used());
            assert!(batch(&a, &rhs, &mut Budget::new(work.used() - 1)).is_err());
        }
    }
}
