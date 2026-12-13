//! Bounded exact conjecture search. Adapted Work and Sparse from PR 22.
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
fn kernel(mut a: Mat, n: usize, w: &mut Work, tr: &mut Vec<Value>, name: String) -> Answer<Mat> {
    if n > 120 || tr.len() >= 16 || a.iter().any(|r| r.len() != n) {
        return Err("kernel-budget");
    }
    let mut piv = vec![];
    for j in 0..n {
        let i = piv.len();
        let Some(k) = (i..a.len()).find(|&k| !a[k][j].is_zero()) else {
            continue;
        };
        a.swap(i, k);
        w.gcd_reduce(&mut a[i])?;
        for l in 0..a.len() {
            if l == i || a[l][j].is_zero() {
                continue;
            }
            let b = -&a[l][j];
            for c in 0..n {
                if a[l][c].is_zero() && a[i][c].is_zero() {
                    continue;
                }
                let z = w.mul(&a[i][j], &a[l][c])?;
                let y = w.mul(&b, &a[i][c])?;
                a[l][c] = w.add(&y, &z)?;
            }
            w.gcd_reduce(&mut a[l])?;
        }
        piv.push(j);
    }
    let mut out = vec![];
    for f in (0..n).filter(|j| !piv.contains(j)) {
        let mut v = vec![Z::ZERO; n];
        let mut d = Z::one();
        for (k, &j) in piv.iter().enumerate() {
            if !a[k][f].is_zero() {
                d = w.track(d.lcm(&a[k][j]))?;
            }
        }
        for (k, &j) in piv.iter().enumerate() {
            if !a[k][f].is_zero() {
                v[j] = w.mul(&(-&a[k][f]), &(&d / &a[k][j]))?
            }
        }
        v[f] = d;
        w.gcd_reduce(&mut v)?;
        out.push(v);
    }
    tr.push(json!({"trial":name,"rows":a.len(),"cols":n,"nullity":out.len(),"ops":w.ops}));
    Ok(out)
}
fn lag(x: &Row, r: usize, name: &str, w: &mut Work, t: &mut Vec<Value>) -> Answer<Option<Row>> {
    let a = (r..x.len()).map(|i| x[i - r..=i].to_vec()).collect();
    let b = kernel(a, r + 1, w, t, format!("{name}-{r}"))?;
    Ok(b.into_iter().rev().find(|v| !v[r].is_zero()))
}
fn conv(x: &Row, y: &Row, w: &mut Work) -> Answer<Row> {
    let mut a = vec![Z::ZERO; x.len() + y.len() - 1];
    for (i, u) in x.iter().enumerate() {
        for (j, v) in y.iter().enumerate() {
            let z = w.mul(u, v)?;
            a[i + j] = w.add(&a[i + j], &z)?;
        }
    }
    w.gcd_reduce(&mut a)?;
    Ok(a)
}
fn fit(x: &Row, w: &mut Work, t: &mut Vec<Value>, single: bool) -> Answer<Value> {
    let rec = |v: Row| json!({"form":"rec","v":ints(&v)});
    for r in 1..=8 {
        if let Some(v) = lag(x, r, "shift", w, t)? {
            return Ok(rec(v));
        }
    }
    for d in 1..=4 {
        let mut a = vec![];
        for i in 0..x.len() - 1 {
            let mut row = vec![];
            for z in [&x[i], &x[i + 1]] {
                for j in 0..d {
                    row.push(w.mul(z, &Z::from(i.pow(j as u32)))?);
                }
            }
            a.push(row);
        }
        for v in kernel(a, 2 * d, w, t, format!("ratio-{}", d - 1))? {
            if v[d] > Z::ZERO && v[d..].iter().all(|q| !q.is_negative()) {
                return Ok(json!({"form":"ratio","v":ints(&v)}));
            }
        }
    }
    if single {
        for r in 9..=12 {
            if let Some(v) = lag(x, r, "shift", w, t)? {
                return Ok(rec(v));
            }
        }
    } else {
        let mut y = x.clone();
        let mut p = vec![Z::one()];
        let diff = vec![Z::from(-1), Z::one()];
        for _ in 0..2 {
            y = y
                .windows(2)
                .map(|z| w.add(&z[1], &(-&z[0])))
                .collect::<Answer<Row>>()?;
            p = conv(&p, &diff, w)?;
            if let Some(v) = lag(&y, 8, "difference", w, t)? {
                return Ok(rec(conv(&p, &v, w)?));
            }
        }
        let parity = |k| x.iter().skip(k).step_by(2).cloned().collect();
        let even = lag(&parity(0), 7, "even", w, t)?;
        let odd = lag(&parity(1), 7, "odd", w, t)?;
        if let (Some(a), Some(b)) = (even, odd) {
            let c = if a == b { a } else { conv(&a, &b, w)? };
            let mut v = vec![Z::ZERO; 2 * c.len() - 1];
            for (i, z) in c.into_iter().enumerate() {
                v[2 * i] = z
            }
            return Ok(rec(v));
        }
    }
    Ok(Value::Null)
}
type Exp = Vec<usize>;
fn exps(n: usize, d: usize) -> Vec<Exp> {
    if n == 0 {
        return if d == 0 { vec![vec![]] } else { vec![] };
    }
    let mut out = vec![];
    for i in 0..=d {
        for mut e in exps(n - 1, d - i) {
            e.push(i);
            out.push(e)
        }
    }
    out
}
fn eval_m(e: &Exp, x: &Row, w: &mut Work) -> Answer<Z> {
    let mut y = Z::one();
    for (i, &a) in e.iter().enumerate() {
        for _ in 0..a {
            y = w.mul(&y, &x[i])?
        }
    }
    Ok(y)
}
fn ode(v: &Value, w: &mut Work, t: &mut Vec<Value>) -> Answer<Value> {
    let f = array(&v["f"])?;
    let n = f.len();
    if !(1..=6).contains(&n) {
        return Err("dimension");
    }
    let u = w.row(&v["u"], n)?;
    let y = w.row(&v["v"], n)?;
    let decay = match v["goal"].as_str() {
        Some("separate") => false,
        Some("decay") => true,
        _ => return Err("goal"),
    };
    let mut terms = vec![];
    for (i, fi) in f.iter().enumerate() {
        for term in array(fi)? {
            let a = w.parse(&term[0])?;
            let b: Exp = array(&term[1])?
                .iter()
                .map(|z| {
                    z.as_u64()
                        .filter(|&u| u <= 3)
                        .map(|u| u as usize)
                        .ok_or("exponent")
                })
                .collect::<Answer<_>>()?;
            if b.len() != n || b.iter().sum::<usize>() > 3 {
                return Err("field-degree");
            }
            terms.push((i, a, b));
        }
    }
    let mut basis = vec![];
    for d in 1..=3 {
        if decay && d != 2 {
            continue;
        }
        basis.extend(exps(n, d));
        let m = basis.len();
        let cols = m + decay as usize;
        let mut a: BTreeMap<Exp, Row> = BTreeMap::new();
        for (j, e) in basis.iter().enumerate() {
            for (i, c, b) in &terms {
                if e[*i] == 0 {
                    continue;
                }
                let mut h: Exp = b.iter().zip(e).map(|(l, r)| l + r).collect();
                h[*i] -= 1;
                let row = a.entry(h).or_insert_with(|| vec![Z::ZERO; cols]);
                let z = w.mul(c, &Z::from(e[*i]))?;
                row[j] = w.add(&row[j], &z)?;
            }
        }
        if decay {
            for i in 0..n {
                let mut e = vec![0; n];
                e[i] = 2;
                a.entry(e).or_insert_with(|| vec![Z::ZERO; cols])[m] = Z::one();
            }
        }
        for b in kernel(a.into_values().collect(), cols, w, t, format!("lie-{d}"))? {
            let mut h = Z::ZERO;
            let mut out = vec![];
            for (j, e) in basis.iter().enumerate() {
                if !b[j].is_zero() {
                    let a1 = eval_m(e, &u, w)?;
                    let a2 = eval_m(e, &y, w)?;
                    let dif = w.add(&a1, &(-a2))?;
                    let z = w.mul(&dif, &b[j])?;
                    h = w.add(&h, &z)?;
                    out.push(json!([b[j].to_string(), e]));
                }
            }
            if (decay && !b[m].is_zero()) || (!decay && !h.is_zero()) {
                return Ok(
                    json!({"form":"poly","terms":out,"den":if decay{b[m].to_string()}else{"1".into()}}),
                );
            }
        }
    }
    Ok(Value::Null)
}
// A program is data. Its identity and lineage are checked by the controller.
// Only an exactly satisfied equation may cross the proposal boundary.
fn bind(x: &Row, taps: &Row, w: &mut Work) -> Answer<Row> {
    if taps.is_empty() || taps.len() > x.len() {
        return Err("taps");
    }
    let mut v = vec![];
    for chunk in x.windows(taps.len()) {
        let mut s = Z::ZERO;
        for (a, b) in chunk.iter().zip(taps) {
            if b.is_zero() {
                continue;
            }
            let k = w.mul(a, b)?;
            s = w.add(&s, &k)?;
        }
        v.push(s);
    }
    Ok(v)
}
fn machine(q: &Value, x: Row, w: &mut Work, t: &mut Vec<Value>) -> Answer<Value> {
    let found = |p: &Row, via: &str| json!({"form":"rec","via":via,"v":ints(p)});
    if q["wide"] == true {
        let a = (0..16).map(|i| x[i..i + 17].to_vec()).collect();
        if let Some(v) = kernel(a, 17, w, t, "full-Hankel".into())?.first() {
            let mut v = v.clone();
            while v.last().is_some_and(Zero::is_zero) {
                v.pop();
            }
            if v.last().is_some_and(Signed::is_negative) {
                for k in &mut v {
                    *k = -k.clone()
                }
            }
            return Ok(found(&v, "wide"));
        }
        return Ok(Value::Null);
    }
    let programs = array(&q["programs"])?;
    if programs.len() > 4 {
        return Err("program-budget");
    }
    let rank = q["rank"]
        .as_u64()
        .filter(|v| *v > 0 && *v <= 16)
        .ok_or("rank")? as usize;
    if q["probe"] != true {
        for r in 1..=8 {
            if let Some(v) = lag(&x, r, "shift", w, t)? {
                return Ok(found(&v, "direct"));
            }
        }
    }
    for p in programs {
        let id = p["id"].as_str().ok_or("id")?;
        let values = array(&p["value"])?;
        let guess = match p["kind"].as_str() {
            Some("filter") => {
                if values.len() < 2 || values.len() > rank {
                    return Err("filter-shape");
                }
                let f = w.row(&p["value"], values.len())?;
                if f.last() != Some(&Z::one()) {
                    return Err("filter-monic");
                }
                let y = bind(&x, &f, w)?;
                match lag(&y, rank + 1 - f.len(), id, w, t)? {
                    Some(a) => Some(conv(&f, &a, w)?),
                    None => None,
                }
            }
            Some("support") => {
                let idx = values
                    .iter()
                    .map(|v| {
                        v.as_u64()
                            .filter(|&k| k <= rank as u64)
                            .map(|k| k as usize)
                            .ok_or("power")
                    })
                    .collect::<Answer<Vec<_>>>()?;
                if idx.last() != Some(&rank)
                    || idx.len() < 2
                    || idx.windows(2).any(|p| p[0] >= p[1])
                {
                    return Err("powers");
                }
                let a = (0..=x.len() - rank - 1)
                    .map(|j| idx.iter().map(|i| x[j + i].clone()).collect())
                    .collect();
                kernel(a, idx.len(), w, t, id.into())?
                    .into_iter()
                    .find(|v| v.last() == Some(&Z::one()))
                    .map(|v| {
                        let mut y = vec![Z::ZERO; rank + 1];
                        for (j, z) in idx.iter().zip(v) {
                            y[*j] = z;
                        }
                        y
                    })
            }
            _ => return Err("program-type"),
        };
        if let Some(v) = guess {
            if v.len() == rank + 1
                && v.last() == Some(&Z::one())
                && bind(&x, &v, w)?.iter().all(Zero::is_zero)
            {
                return Ok(found(&v, id));
            }
        }
    }
    for r in 9..=12 {
        if let Some(v) = lag(&x, r, "shift", w, t)? {
            return Ok(found(&v, "direct"));
        }
    }
    Ok(Value::Null)
}

fn solve(q: &Value, w: &mut Work, t: &mut Vec<Value>) -> Answer<Value> {
    let v = &q["input"];
    match v["kind"].as_str() {
        Some("machine") => machine(v, w.row(&v["train"], 32)?, w, t),
        Some("apply") => {
            let x = w.row(&v["x"], array(&v["x"])?.len())?;
            let f = w.row(&v["f"], array(&v["f"])?.len())?;
            Ok(json!(ints(&bind(&x, &f, w)?)))
        }
        Some("seq") => fit(&w.row(&v["train"], 32)?, w, t, q["arm"] == "single"),
        Some("ode") => ode(v, w, t),
        Some("kernel") => {
            let n = v["cols"]
                .as_u64()
                .filter(|&x| x > 0 && x <= 120)
                .ok_or("cols")? as usize;
            let a = array(&v["rows"])?
                .iter()
                .map(|r| w.row(r, n))
                .collect::<Answer<_>>()?;
            Ok(json!(kernel(a, n, w, t, "external".into())?
                .iter()
                .map(ints)
                .collect::<Vec<_>>()))
        }
        Some("orbit") => {
            let n = array(&v["x"])?.len();
            if n == 0 || n > 120 {
                return Err("orbit-size");
            }
            let mut c = w.row(&v["c"], n)?;
            let x = w.row(&v["x"], n)?;
            let a: Sparse = array(&v["A"])?
                .iter()
                .map(|r| {
                    Ok(w.row(r, n)?
                        .into_iter()
                        .enumerate()
                        .filter(|(_, z)| !z.is_zero())
                        .collect())
                })
                .collect::<Answer<_>>()?;
            if a.len() != n {
                return Err("square");
            }
            let steps = v["steps"]
                .as_u64()
                .filter(|&k| k > 0 && k <= 256)
                .ok_or("steps")?;
            let mut seq = vec![];
            for _ in 0..steps {
                let mut s = Z::ZERO;
                for (z, y) in c.iter().zip(&x) {
                    let p = w.mul(z, y)?;
                    s = w.add(&s, &p)?
                }
                seq.push(s.to_string());
                c = w.act(&c, &a)?;
            }
            Ok(json!(seq))
        }
        _ => Err("grammar"),
    }
}
fn main() {
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        let Ok(q) = serde_json::from_str::<Value>(&line) else {
            println!("null");
            continue;
        };
        let mut t = vec![];
        let mut w = Work {
            ap: Arithmetic::new(16384).unwrap(),
            ops: 0,
            peak: 0,
            plain: q["arm"] == "plain",
        };
        let start = Instant::now();
        let r = solve(&q, &mut w, &mut t);
        let dt = ns(start);
        let (answer, err) = match r {
            Ok(v) => (v, None),
            Err(s) => (Value::Null, Some(s)),
        };
        println!(
            "{}",
            json!({"answer":answer,"error":err,"trials":t,"ns":dt,"ops":w.ops,"bits":w.peak})
        );
        io::stdout().flush().unwrap();
    }
}
