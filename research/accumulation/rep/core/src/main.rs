//! Candidate generator for all-word rational observables. No candidate is
//! reported as certified until the separate verifier accepts it.
#![forbid(unsafe_code)]
use ap::Arithmetic;
use num_bigint::BigInt as Z;
use num_integer::Integer;
use num_traits::{One, Signed, Zero};
use serde_json::{json, Value};
use std::{
    collections::BTreeMap,
    io::{self, BufRead, Write},
    time::Instant,
};
type Row = Vec<Z>;
type Mat = Vec<Row>;
type Answer<T> = Result<T, &'static str>;
type Sparse = Vec<Vec<(usize, Z)>>;
type Tick = u128;
fn ns(start: Instant) -> Tick {
    start.elapsed().as_nanos()
}
fn ints(v: &Row) -> Vec<String> {
    v.iter().map(ToString::to_string).collect()
}
fn array(x: &Value) -> Answer<&Vec<Value>> {
    x.as_array().ok_or("array")
}
struct Work {
    ap: Arithmetic,
    peak: u64,
    ops: u64,
    plain: bool,
}
impl Work {
    fn parse(&mut self, v: &Value) -> Answer<Z> {
        let s = v.as_str().ok_or("integer")?;
        let z = self.ap.parse_integer(s).map_err(|_| "input-width")?;
        if z.to_string() != s {
            return Err("noncanonical");
        }
        self.track(z)
    }
    fn track(&mut self, x: Z) -> Answer<Z> {
        self.ops += 1;
        if self.ops > 75_000_000 {
            return Err("work");
        }
        self.peak = self.peak.max(x.bits());
        if self.peak > self.ap.max_bits() {
            return Err("width");
        }
        Ok(x)
    }
    fn add(&mut self, a: &Z, b: &Z) -> Answer<Z> {
        let x = if self.plain {
            a + b
        } else {
            self.ap.add_integer(a, b).map_err(|_| "width")?
        };
        self.track(x)
    }
    fn mul(&mut self, a: &Z, b: &Z) -> Answer<Z> {
        let x = if self.plain {
            a * b
        } else {
            self.ap.multiply_integer(a, b).map_err(|_| "width")?
        };
        self.track(x)
    }
    fn row(&mut self, v: &Value, n: usize) -> Answer<Row> {
        let a = array(v)?;
        if a.len() != n {
            return Err("width-of-row");
        }
        a.iter().map(|x| self.parse(x)).collect()
    }
    fn matrix(&mut self, v: &Value, n: usize, source: bool) -> Answer<Mat> {
        let a = array(v)?;
        if a.is_empty() || a.len() > 128 || (!source && a.len() != n) {
            return Err("height");
        }
        a.iter().map(|x| self.row(x, n)).collect()
    }
    fn act(&mut self, x: &Row, op: &Sparse) -> Answer<Row> {
        let mut y = vec![Z::ZERO; x.len()];
        for (a, row) in x.iter().zip(op) {
            if a.is_zero() {
                continue;
            }
            for (j, b) in row {
                let z = self.mul(a, b)?;
                y[*j] = self.add(&z, &y[*j])?
            }
        }
        Ok(y)
    }
    fn gcd_reduce(&mut self, row: &mut Row) -> Answer<()> {
        let mut g = Z::ZERO;
        for x in row.iter().filter(|x| !x.is_zero()) {
            g = self.track(g.gcd(x))?;
            if g.is_one() {
                return Ok(());
            }
        }
        if !g.is_zero() {
            for x in row.iter_mut().filter(|x| !x.is_zero()) {
                *x = self.track(&*x / &g)?
            }
        }
        Ok(())
    }
}
fn sparse(a: &Mat) -> Sparse {
    a.iter()
        .map(|v| {
            v.iter()
                .cloned()
                .enumerate()
                .filter(|(_, a)| !a.is_zero())
                .collect()
        })
        .collect()
}
fn unit(n: usize, j: usize) -> Row {
    let mut r = vec![Z::ZERO; n];
    r[j] = Z::one();
    r
}
#[derive(Clone)]
struct Scaled {
    row: Row,
    d: Z,
}
impl Scaled {
    fn int(row: Row) -> Self {
        Self { row, d: Z::one() }
    }
    fn json(&self) -> Value {
        json!([self.d.to_string(), ints(&self.row)])
    }
    fn apply(&self, x: &Row, w: &mut Work) -> Answer<Z> {
        if self.row.len() != x.len() {
            return Err("shape");
        }
        let mut s = Z::ZERO;
        for (a, b) in self.row.iter().zip(x) {
            if a.is_zero() || b.is_zero() {
                continue;
            }
            let z = w.mul(a, b)?;
            s = w.add(&s, &z)?
        }
        if self.d.is_one() {
            return Ok(s);
        }
        let (q, r) = s.div_rem(&self.d);
        if !r.is_zero() {
            return Err("nonintegral trajectory");
        }
        w.track(q)
    }
}
type Table = Vec<Scaled>;
fn mv(a: &Table, x: &Row, w: &mut Work) -> Answer<Row> {
    a.iter().map(|v| v.apply(x, w)).collect()
}
struct Model {
    kind: &'static str,
    b: Table,
    g: Vec<Table>,
    r: Table,
}
impl Model {
    fn cost(&self) -> (usize, usize, u64) {
        let mut k = 0;
        let mut bits = 0;
        for v in self.b.iter().chain(&self.r).chain(self.g.iter().flatten()) {
            bits += v.d.bits();
            for x in &v.row {
                if !x.is_zero() {
                    k += 1;
                    bits += x.bits()
                }
            }
        }
        (self.b.len(), k, bits)
    }
    fn cert(&self) -> Value {
        let m = |a: &Table| a.iter().map(Scaled::json).collect::<Vec<_>>();
        json!({"kind":self.kind,"rank":self.b.len(),"W":self.b.iter().map(|v|ints(&v.row)).collect::<Vec<_>>(),"R":m(&self.r),"G":self.g.iter().map(m).collect::<Vec<_>>()})
    }
    fn words(&self, x: &Row, w: &mut Work) -> Answer<(Vec<Vec<String>>, Tick, Tick)> {
        let t = Instant::now();
        let y = mv(&self.b, x, w)?;
        let project = ns(t);
        let t = Instant::now();
        let mut ans = vec![];
        for len in [8, 16] {
            let mut z = y.clone();
            for j in 0..len {
                z = mv(&self.g[if len == 8 { 0 } else { j % self.g.len() }], &z, w)?
            }
            ans.push(ints(&mv(&self.r, &z, w)?))
        }
        Ok((ans, project, ns(t)))
    }
}
struct Span {
    basis: Mat,
    pivots: Vec<(usize, Row)>,
    n: usize,
}
impl Span {
    // A work row stores [residual | coefficient of current candidate | coefficients of basis].
    // Keep an unnormalised, integral history basis. Only dependent images need denominators.
    fn insert(&mut self, input: Row, w: &mut Work) -> Answer<Scaled> {
        let n = self.n;
        let r = self.basis.len();
        let mut v = input.clone();
        v.push(Z::one());
        v.resize(n + 1 + r, Z::ZERO);
        for (p, row) in &self.pivots {
            if v[*p].is_zero() {
                continue;
            }
            let a = row[*p].clone();
            let b = -&v[*p];
            for (j, item) in v.iter_mut().enumerate() {
                if item.is_zero() && row.get(j).is_none_or(Zero::is_zero) {
                    continue;
                }
                let l = w.mul(&a, item)?;
                *item = if let Some(q) = row.get(j) {
                    let h = w.mul(&b, q)?;
                    w.add(&l, &h)?
                } else {
                    l
                };
            }
            w.gcd_reduce(&mut v)?;
        }
        if let Some(p) = v[..n].iter().position(|x| !x.is_zero()) {
            let c = std::mem::take(&mut v[n]);
            v.push(c);
            self.pivots.push((p, v));
            self.basis.push(input);
            Ok(Scaled::int(unit(r + 1, r)))
        } else {
            let d = v[n].clone();
            if d.is_zero() {
                return Err("singular denominator");
            }
            Ok(Scaled {
                row: v[n + 1..]
                    .iter()
                    .map(|z| if d.is_positive() { -z } else { z.clone() })
                    .collect(),
                d: d.abs(),
            })
        }
    }
}
fn closure(a: &[Sparse], c: &Mat, n: usize, w: &mut Work) -> Answer<Model> {
    let mut s = Span {
        basis: vec![],
        pivots: vec![],
        n,
    };
    let mut r: Table = vec![];
    let mut g = vec![vec![]; a.len()];
    for row in c {
        r.push(s.insert(row.clone(), w)?)
    }
    let mut i = 0;
    while i < s.basis.len() {
        for (j, m) in a.iter().enumerate() {
            let row = w.act(&s.basis[i], m)?;
            g[j].push(s.insert(row, w)?)
        }
        i += 1;
    }
    for z in r.iter_mut().chain(g.iter_mut().flatten()) {
        z.row.resize(i, Z::ZERO)
    }
    Ok(Model {
        kind: "krylov",
        b: s.basis.into_iter().map(Scaled::int).collect(),
        r,
        g,
    })
}
fn colors(keys: Vec<Row>) -> (Vec<usize>, usize) {
    let mut map = BTreeMap::new();
    let v = keys
        .into_iter()
        .map(|k| {
            let id = map.len();
            *map.entry(k).or_insert(id)
        })
        .collect();
    (v, map.len())
}
fn partition(a: &[Sparse], c: &Mat, n: usize, w: &mut Work) -> Answer<Model> {
    let (mut ids, mut k) = colors(
        (0..n)
            .map(|j| c.iter().map(|v| v[j].clone()).collect())
            .collect(),
    );
    loop {
        let mut keys: Vec<Row> = ids
            .iter()
            .map(|i| {
                let mut row = vec![Z::from(*i)];
                row.resize(k * a.len() + 1, Z::ZERO);
                row
            })
            .collect();
        for (t, m) in a.iter().enumerate() {
            for (i, row) in m.iter().enumerate() {
                for (j, x) in row {
                    let z = 1 + k * t + ids[i];
                    keys[*j][z] = w.add(&keys[*j][z], x)?;
                }
            }
        }
        let (next, count) = colors(keys.clone());
        if count == k {
            let mut ix = vec![0; k];
            for (i, z) in ids.iter().enumerate() {
                ix[*z] = i
            }
            let b = (0..k)
                .map(|i| Scaled::int(ids.iter().map(|z| Z::from(usize::from(i == *z))).collect()))
                .collect();
            let g = (0..a.len())
                .map(|t| {
                    (0..k)
                        .map(|i| {
                            Scaled::int(
                                ix.iter().map(|j| keys[*j][1 + t * k + i].clone()).collect(),
                            )
                        })
                        .collect()
                })
                .collect();
            let r = c
                .iter()
                .map(|v| Scaled::int(ix.iter().map(|j| v[*j].clone()).collect()))
                .collect();
            return Ok(Model {
                kind: "partition",
                b,
                r,
                g,
            });
        }
        ids = next;
        k = count;
    }
}
fn identity(a: &[Mat], c: &Mat, n: usize) -> Model {
    let convert = |m: &Mat| m.iter().cloned().map(Scaled::int).collect::<Table>();
    Model {
        kind: "identity",
        b: (0..n).map(|j| Scaled::int(unit(n, j))).collect(),
        r: convert(c),
        g: a.iter().map(convert).collect(),
    }
}
fn solve(data: &Value) -> Answer<Value> {
    let started = Instant::now();
    let n = data["n"]
        .as_u64()
        .filter(|n| (1..=128).contains(n))
        .ok_or("dimension")? as usize;
    let bits = data["bits"]
        .as_u64()
        .filter(|b| (1..=16384).contains(b))
        .ok_or("budget")?;
    let route = data["route"].as_str().ok_or("route")?;
    if !["portfolio", "krylov", "partition", "plain", "direct"].contains(&route) {
        return Err("route");
    }
    let mut w = Work {
        ap: Arithmetic::new(bits).map_err(|_| "budget")?,
        peak: 0,
        ops: 0,
        plain: route == "plain",
    };
    let ops = array(&data["A"])?;
    if ops.is_empty() || ops.len() > 20 {
        return Err("operator count");
    }
    let a = ops
        .iter()
        .map(|v| w.matrix(v, n, false))
        .collect::<Answer<Vec<_>>>()?;
    let c = w.matrix(&data["C"], n, true)?;
    let x = w.row(&data["x"], n)?;
    let sp = a.iter().map(sparse).collect::<Vec<_>>();
    let prep = ns(started);
    if route == "direct" {
        let setup = w.ops;
        let t = Instant::now();
        let mut ys = vec![];
        let project = ns(t);
        let f = |op: &Sparse, y: &Row, w: &mut Work| -> Answer<Row> {
            op.iter()
                .map(|row| {
                    let mut sum = Z::ZERO;
                    for (j, b) in row {
                        let p = w.mul(&y[*j], b)?;
                        sum = w.add(&p, &sum)?;
                    }
                    Ok(sum)
                })
                .collect()
        };
        let sc = sparse(&c);
        for len in [8, 16] {
            let mut y = x.clone();
            for j in 0..len {
                y = f(&sp[if len == 8 { 0 } else { j % sp.len() }], &y, &mut w)?;
            }
            ys.push(ints(&f(&sc, &y, &mut w)?));
        }
        return Ok(
            json!({"ok":true,"y":ys,"prep_ns":prep,"project_ns":project,"eval_ns":ns(t),"ops":w.ops,"setup_ops":setup,"peak":w.peak}),
        );
    }
    let mut models = vec![];
    let mut discovery = 0;
    let mut refine = 0;
    if route == "portfolio" || route == "krylov" || route == "plain" {
        let t = Instant::now();
        models.push(closure(&sp, &c, n, &mut w)?);
        discovery = ns(t)
    }
    if route == "portfolio" || route == "partition" {
        let t = Instant::now();
        models.push(partition(&sp, &c, n, &mut w)?);
        refine = ns(t)
    }
    let t = Instant::now();
    if route == "portfolio" || route == "direct" {
        models.push(identity(&a, &c, n))
    }
    let options = models
        .iter()
        .map(|m| json!([m.kind, m.cost()]))
        .collect::<Vec<_>>();
    let best = models.iter().min_by_key(|m| m.cost()).ok_or("empty")?;
    let cert = best.cert();
    let assembly = ns(t);
    let makeup = w.ops;
    let prepeak = w.peak;
    let (ys, project, eval) = best.words(&x, &mut w)?;
    Ok(
        json!({"ok":true,"cert":cert,"y":ys,"options":options,"prep_ns":prep,"closure_ns":discovery,"refine_ns":refine,"assemble_ns":assembly,"project_ns":project,"eval_ns":eval,"ops":w.ops,"setup_ops":makeup,"peak":w.peak,"setup_peak":prepeak}),
    )
}
fn main() {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        let v = if line.len() > 8_388_608 {
            Err("input")
        } else {
            serde_json::from_str(&line)
                .map_err(|_| "json")
                .and_then(|v| solve(&v))
        };
        let result = v.unwrap_or_else(|s| json!({"ok":false,"error":s}));
        if writeln!(out, "{result}").and_then(|_| out.flush()).is_err() {
            break;
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn demo() -> Value {
        json!({"n":2,"A":[[["1","0"],["0","3"]]],"C":[["1","1"]],"x":["2","3"],"route":"portfolio","bits":1024})
    }
    #[test]
    fn diagonal() {
        let s = solve(&demo()).unwrap();
        assert_eq!(s["cert"]["rank"], 2);
        assert_eq!(s["y"][0][0], "19685");
    }
    #[test]
    fn lower() {
        let mut d = demo();
        d["A"][0][1][1] = json!("1");
        let s = solve(&d).unwrap();
        assert_eq!(s["cert"]["rank"], 1);
    }
    #[test]
    fn capacity() {
        let mut d = demo();
        d["bits"] = json!(3);
        assert!(solve(&d).is_err());
        d["n"] = json!(129);
        assert!(solve(&d).is_err());
    }
    #[test]
    fn canonical() {
        let mut d = demo();
        d["C"][0][0] = json!("+1");
        assert!(solve(&d).is_err());
    }
}
