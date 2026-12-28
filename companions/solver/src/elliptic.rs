//! Finite elliptic and symbol providers. All row labels are rebuilt from the
//! question before replay. No dictionary result implies unrestricted generation.
mod flags;
mod grids;
mod ring;
mod symbols;
use crate::Meter;
use enc_arbitrary::linear::{self, Budget, SolveCertificate, SparseMatrix};
use num_bigint::BigInt as Z;
use num_rational::BigRational as Q;
use num_traits::{One, Signed, ToPrimitive, Zero};
use ring::{F, P};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap as Map, BTreeSet as Set};
use std::str::FromStr;
type Res<T> = Result<T, String>;
type Col = Map<Key, i64>;

#[derive(Debug, Clone, Ord, PartialOrd, Eq, PartialEq)]
enum Key {
    Faces(Vec<F>),
    Flag(F, Vec<P>),
    Symbol(String),
}
impl Key {
    fn raw(&self) -> String {
        match self {
            Self::Faces(r) => format!("[{}]", r.iter().map(F::raw).collect::<Vec<_>>().join(",")),
            Self::Flag(g, f) => format!(
                "[{},[{}]]",
                g.raw(),
                f.iter()
                    .map(|p| ring::numlist(p))
                    .collect::<Vec<_>>()
                    .join(",")
            ),
            Self::Symbol(t) => json!(t).to_string(),
        }
    }
    fn fits(&self, m: &Meter) -> bool {
        let ok = |x: &F| x.fits(m);
        match self {
            Self::Faces(r) => r.iter().all(ok),
            Self::Flag(g, f) => {
                ok(g)
                    && f.iter()
                        .flatten()
                        .all(|z| z.bits() <= m.max_bits.min(4096) as u64)
            }
            Self::Symbol(_) => true,
        }
    }
    fn height(&self) -> usize {
        match self {
            Self::Faces(r) => r.iter().map(F::degree).max().unwrap_or_default(),
            _ => 0,
        }
    }
}
fn require(valid: bool, msg: &str) -> Res<()> {
    if valid {
        Ok(())
    } else {
        Err(msg.to_string())
    }
}
fn arr(v: &Value, max: usize) -> Res<&[Value]> {
    let a = v.as_array().ok_or("expected array")?;
    require(a.len() <= max, "array limit exceeded")?;
    Ok(a)
}
fn list(v: &Value, n: usize) -> Res<&[Value]> {
    let a = arr(v, n)?;
    require(a.len() == n, "length mismatch")?;
    Ok(a)
}
fn fields(g: &Value, keys: &[&str]) -> Res<()> {
    let h = g.as_object().ok_or("goal object required")?;
    require(
        h.len() == keys.len() + 3
            && keys.iter().all(|k| h.contains_key(*k))
            && g["format"] == "encabulator/solver-goal-v1"
            && h.contains_key("method")
            && h.contains_key("kind"),
        "unexpected elliptic input fields",
    )
}
fn int(v: &Value, m: &Meter) -> Res<Z> {
    let s = v.as_str().ok_or("expected integer string")?;
    require(s.len() <= 40, "large source integer")?;
    let i = Z::from_str(s).map_err(|_| "invalid integer")?;
    require(
        i.bits() <= m.max_bits.min(120) as u64 && i.to_string() == s,
        "invalid or oversized coefficient",
    )?;
    Ok(i)
}
fn rat(v: &Value, m: &Meter) -> Res<Q> {
    let s = v.as_str().ok_or("expected rational string")?;
    require(
        s.len() <= 2050
            && s.bytes()
                .all(|c| c.is_ascii_digit() || c == b'/' || c == b'-'),
        "oversized or invalid rational",
    )?;
    let q = Q::from_str(s).map_err(|_| "invalid rational")?;
    require(
        q.numer().bits().max(q.denom().bits()) <= m.max_bits as u64 && q.to_string() == s,
        "unreduced rational or bit limit",
    )?;
    Ok(q)
}
fn parity(t: &[usize]) -> i64 {
    if t.iter()
        .enumerate()
        .map(|(i, x)| t[..i].iter().filter(|y| *y > x).count())
        .sum::<usize>()
        % 2
        == 0
    {
        1
    } else {
        -1
    }
}
fn perms(t: &[usize]) -> Vec<Vec<usize>> {
    if t.is_empty() {
        return vec![vec![]];
    }
    let mut v = vec![];
    for i in 0..t.len() {
        let mut tail = t.to_vec();
        let a = tail.remove(i);
        for mut p in perms(&tail) {
            p.insert(0, a);
            v.push(p);
        }
    }
    v
}
fn triples(n: usize) -> Vec<Vec<usize>> {
    let mut v = vec![];
    for i in 0..n {
        for j in i + 1..n {
            for k in j + 1..n {
                v.push(vec![i, j, k]);
            }
        }
    }
    v
}
fn add_to(col: &mut Col, k: Key, z: i64) {
    *col.entry(k).or_default() += z;
}
fn hash(data: impl AsRef<[u8]>) -> String {
    format!("{:x}", Sha256::digest(data))
}
fn label_hash(rows: &[&Key]) -> String {
    let mut h = Sha256::new();
    h.update(b"[");
    for (i, key) in rows.iter().enumerate() {
        if i > 0 {
            h.update(b",");
        }
        h.update(key.raw());
    }
    h.update(b"]");
    format!("{:x}", h.finalize())
}
fn sparse(x: &[Q]) -> Value {
    Value::Array(
        x.iter()
            .enumerate()
            .filter(|(_, t)| !t.is_zero())
            .map(|(i, t)| json!([i, t.to_string()]))
            .collect(),
    )
}
fn weights(v: &Value, n: usize, m: &Meter) -> Res<Vec<i64>> {
    list(v, n)?
        .iter()
        .map(|v| {
            v.as_i64()
                .filter(|x| {
                    x.unsigned_abs() <= 1_000_000 && Z::from(*x).bits() <= m.max_bits as u64
                })
                .ok_or("expected small integral coefficient".to_string())
        })
        .collect()
}
fn combine(cols: &[Col], coeff: &[i64]) -> Col {
    let mut c = Col::new();
    for (col, t) in cols.iter().zip(coeff) {
        for (k, v) in col {
            add_to(&mut c, k.clone(), v * t);
        }
    }
    c.retain(|_, z| *z != 0);
    c
}
fn columns(v: &Value, n: usize) -> Res<Vec<usize>> {
    let idx = arr(v, n)?
        .iter()
        .map(|i| {
            i.as_u64()
                .and_then(|i| usize::try_from(i).ok())
                .filter(|&x| x < n)
                .ok_or("column index out of bounds".to_string())
        })
        .collect::<Res<Vec<_>>>()?;
    require(
        !idx.is_empty() && idx.windows(2).all(|p| p[0] < p[1]),
        "ordered nonempty column list required",
    )?;
    Ok(idx)
}
fn describe(route: &str, conclusion: Value, proof: Value) -> Value {
    json!({"route":route,"scope":"finite_equation","conclusion":conclusion,"proof":proof})
}
// Choose pivots on distinct augmented rows only. A dual vector is zero-extended
// to the original row union and every certificate is checked there.
fn produce(a: &SparseMatrix, b: &[Q], meter: &mut Meter) -> Res<SolveCertificate> {
    let mut rows = vec![vec![]; a.rows()];
    for (i, j, x) in a.entries() {
        rows[*i].push((*j, x.clone()));
    }
    let mut seen = Set::new();
    let mut projection = vec![];
    let mut ent = vec![];
    let mut target = vec![];
    for (i, row) in rows.into_iter().enumerate() {
        if seen.insert((row.clone(), b[i].clone())) {
            ent.extend(row.into_iter().map(|(j, x)| (target.len(), j, x)));
            projection.push(i);
            target.push(b[i].clone());
        }
    }
    let small = SparseMatrix::new(target.len(), a.columns(), ent).map_err(|e| e.to_string())?;
    let mut lim = Budget::new(meter.remaining() as u64);
    let cert = linear::solve(&small, &target, &mut lim);
    meter.charge(lim.used() as usize)?;
    match cert.map_err(|e| {
        if e == linear::LinearError::WorkLimit {
            "budget".to_string()
        } else {
            e.to_string()
        }
    })? {
        SolveCertificate::Inconsistent(y) => {
            let mut full = vec![Q::zero(); a.rows()];
            for (i, t) in projection.into_iter().zip(y) {
                full[i] = t;
            }
            Ok(SolveCertificate::Inconsistent(full))
        }
        x => Ok(x),
    }
}
fn parse_cert(e: &Value, a: &SparseMatrix, m: &Meter) -> Res<SolveCertificate> {
    let positive = e["member"].as_bool().ok_or("missing verdict")?;
    let n = if positive { a.columns() } else { a.rows() };
    let mut x = vec![Q::zero(); n];
    let mut next = 0;
    let mut denominator_bits = 0;
    for p in arr(&e["vector"], n.min(1024))? {
        let p = list(p, 2)?;
        let i = p[0]
            .as_u64()
            .and_then(|t| usize::try_from(t).ok())
            .filter(|&t| t < n)
            .ok_or("invalid support")?;
        require(i >= next, "sparse support out of order")?;
        next = i + 1;
        x[i] = rat(&p[1], m)?;
        denominator_bits += x[i].denom().bits();
        require(
            !x[i].is_zero() && denominator_bits <= 16384,
            "invalid or oversized sparse witness",
        )?;
    }
    Ok(if positive {
        SolveCertificate::Solution(x)
    } else {
        SolveCertificate::Inconsistent(x)
    })
}
struct Equation<'a> {
    rows: Vec<&'a Key>,
    cols: &'a [Col],
    target: Vec<Q>,
}
impl<'a> Equation<'a> {
    fn new(cols: &'a [Col], rhs: &'a Col) -> Self {
        let rows = cols
            .iter()
            .flat_map(Map::keys)
            .chain(rhs.keys())
            .collect::<Set<_>>()
            .into_iter()
            .collect::<Vec<_>>();
        let target = rows
            .iter()
            .map(|k| Q::from_integer((*rhs.get(*k).unwrap_or(&0)).into()))
            .collect();
        Self { rows, cols, target }
    }
    fn run(
        &self,
        idx: &[usize],
        m: &mut Meter,
        e: Option<&Value>,
    ) -> Res<(Value, SolveCertificate)> {
        require(self.rows.iter().all(|k| k.fits(m)), "row bit limit")?;
        let mut entries = vec![];
        let index = self
            .rows
            .iter()
            .enumerate()
            .map(|(i, k)| (*k, i))
            .collect::<Map<_, _>>();
        for (j, &col) in idx.iter().enumerate() {
            for (key, t) in &self.cols[col] {
                if *t != 0 {
                    entries.push((index[key], j, Q::from_integer((*t).into())));
                }
            }
        }
        entries.sort_unstable();
        m.charge(entries.len() + self.rows.len())?;
        let a =
            SparseMatrix::new(self.rows.len(), idx.len(), entries).map_err(|e| e.to_string())?;
        require(
            a.entries()
                .iter()
                .all(|(_, _, t)| t.numer().bits() <= m.max_bits as u64)
                && self
                    .target
                    .iter()
                    .all(|t| t.numer().bits() <= m.max_bits as u64),
            "target or entry bit limit",
        )?;
        let cert = match e {
            Some(v) => parse_cert(v, &a, m)?,
            None => produce(&a, &self.target, m)?,
        };
        let (member, x) = match &cert {
            SolveCertificate::Solution(x) => (true, x),
            SolveCertificate::Inconsistent(y) => (false, y),
        };
        let nz = x.iter().filter(|x| !x.is_zero()).collect::<Vec<_>>();
        require(
            nz.len() <= 1024 && nz.iter().map(|t| t.denom().bits()).sum::<u64>() <= 16384,
            "oversized sparse witness",
        )?;
        let mut budget = Budget::new(m.remaining() as u64);
        linear::check_solve(&a, &self.target, &cert, &mut budget).map_err(|e| {
            if e == linear::LinearError::WorkLimit {
                "budget".to_string()
            } else {
                e.to_string()
            }
        })?;
        m.charge(budget.used() as usize)?;
        require(
            x.iter()
                .chain(&self.target)
                .all(|t| t.numer().bits().max(t.denom().bits()) <= m.max_bits as u64),
            "certificate bit limit",
        )?;
        let mut leaf = json!({"member":member,"vector":sparse(x),"labels_sha256":label_hash(&self.rows),
     "rows":a.rows(),"columns":idx,"entries":a.nonzeros(),"matrix_sha256":hash(a.canonical()),
     "rhs_sha256":hash(sparse(&self.target).to_string())});
        if !member {
            let conflict = x
                .iter()
                .enumerate()
                .filter(|(_, y)| !y.is_zero())
                .map(|(i, _)| {
                    let key = self.rows[i];
                    let row = idx
                        .iter()
                        .map(|j| self.cols[*j].get(key).copied().unwrap_or_default())
                        .collect::<Vec<_>>();
                    json!([i, hash(key.raw()), row, self.target[i].to_string()])
                })
                .collect::<Vec<_>>();
            leaf["conflict"] = Value::Array(conflict);
        }
        Ok((leaf, cert))
    }
    fn answer(&self, g: &Value, m: &mut Meter, replay: Option<&Value>) -> Res<Value> {
        let idx = columns(&g["columns"], self.cols.len())?;
        let (initial, cert) = self.run(&idx, m, replay.map(|e| &e["initial"]))?;
        let mut proof = json!({"initial":initial});
        let mut member = initial["member"] == true;
        if g["method"] == "separator_enlargement" {
            let SolveCertificate::Inconsistent(y) = cert else {
                return Err("pool already feasible".into());
            };
            let mut scores = vec![];
            let mut chosen = idx;
            for (j, c) in self.cols.iter().enumerate() {
                if chosen.contains(&j) {
                    continue;
                }
                m.charge(self.rows.len())?;
                let p = self
                    .rows
                    .iter()
                    .zip(&y)
                    .filter_map(|(k, y)| c.get(*k).map(|a| y * Z::from(*a)))
                    .sum::<Q>();
                require(
                    p.numer().bits().max(p.denom().bits()) <= m.max_bits as u64,
                    "pairing bit limit",
                )?;
                scores.push((p.abs(), j, p.to_string()));
                chosen.push(j);
            }
            require(!scores.is_empty(), "no new columns")?;
            scores.sort_by(|x, y| y.0.cmp(&x.0).then(x.1.cmp(&y.1)));
            proof["priorities"] =
                Value::Array(scores.into_iter().map(|(_, j, s)| json!([j, s])).collect());
            chosen.sort_unstable();
            let (last, _) = self.run(&chosen, m, replay.map(|e| &e["expanded"]))?;
            member = last["member"] == true;
            proof["expanded"] = last;
        }
        Ok(
            json!({"route":g["method"],"scope":"finite_dictionary","conclusion":{"type":g["kind"],"member":member,"decided":true},"proof":proof}),
        )
    }
}
fn execute(g: &Value, m: &mut Meter, replay: Option<&Value>) -> Res<Value> {
    m.charge(1)?;
    let kind = g["kind"].as_str().ok_or("missing kind")?;
    let method = g["method"].as_str().ok_or("missing method")?;
    match (kind, method) {
        ("array.signed", "marked_minor_faces")
        | ("array.pool", "compatible_pool")
        | ("elliptic.repair", "prepared_signed_grid" | "separator_enlargement")
        | ("elliptic.block_image", "order_six_blocks")
        | ("elliptic.terminal_member", "terminal_comparison")
        | ("curve.project", "both_planes") => grids::run(g, m, replay),
        ("elliptic.terminal_member", "joint_terminal_flags") => flags::run(g, m, replay),
        ("symbols.relation", "symbol_templates") => symbols::run(g, m, replay),
        _ => Err("unsupported elliptic goal or method".into()),
    }
}
/// Construct a finite source-bound certificate.
pub fn solve(goal: &Value, budget: &mut Meter) -> Res<Value> {
    execute(goal, budget, None)
}
/// Rebuild the source equations and substitute the supplied certificate.
pub fn check(goal: &Value, result: &Value, budget: &mut Meter) -> Res<()> {
    require(
        execute(goal, budget, Some(&result["proof"]))? == *result,
        "elliptic result differs from replay",
    )
}
