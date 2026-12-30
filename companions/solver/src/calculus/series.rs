//! Inclusive Euler--Maclaurin at real endpoints and explicit tail budgets.
use super::range::{add, enc, hi, ln, mul, pt, scale, sub, sym, I};
use super::*;
fn factorial(j: usize) -> Q {
    (1..=j).map(int).product()
}
fn bernoulli(n: usize, x: Q) -> Q {
    // B_n(x)/n! via exp(xt) times t/(exp(t)-1).
    let mut b = vec![int(1)];
    for k in 1..=n {
        let mut v = x.pow(k as i32) / factorial(k);
        for (i, u) in b.iter().enumerate() {
            v -= u / factorial(k + 1 - i)
        }
        b.push(v);
    }
    b.pop().unwrap()
}
fn corr(n: usize, x: &Q, left: bool) -> Q {
    let mut f = x - x.floor();
    if left && f.is_zero() {
        f = int(1)
    }
    let c = bernoulli(n, f);
    if n % 2 == 1 {
        -c
    } else {
        c
    }
}
fn rem(n: usize, s: &Q, a: &Q, b: &Q) -> Q {
    bernoulli(2 * n, int(0)).abs() * (b - a) * s
}
enum Model {
    Poly(Vec<Q>),
    Log(Q),
}
impl Model {
    fn new(v: &V, a: &Q) -> Res<Self> {
        if v["kind"] == "polynomial" {
            exact(v, &["kind", "coefficients"])?;
            let cs = array(&v["coefficients"])?;
            need((1..=33).contains(&cs.len()), "degree")?;
            Ok(Self::Poly(cs.iter().map(q).collect::<Res<_>>()?))
        } else {
            exact(v, &["kind", "shift"])?;
            let h = q(&v["shift"])?;
            need(
                v["kind"] == "shifted_log" && (a + &h).is_positive(),
                "log domain",
            )?;
            Ok(Self::Log(h))
        }
    }
    fn primitive(&self, x: &Q) -> Res<I> {
        Ok(match self {
            Self::Poly(cs) => pt(cs
                .iter()
                .enumerate()
                .map(|(i, c)| c * x.pow(i as i32 + 1) / int(i + 1))
                .sum()),
            Self::Log(h) => {
                let y = x + h;
                sub(scale(ln(&y)?, y.clone()), pt(y))
            }
        })
    }
    fn derivative(&self, x: &Q, j: usize) -> Res<I> {
        Ok(match self {
            Self::Poly(cs) => pt(cs
                .iter()
                .enumerate()
                .skip(j)
                .map(|(i, c)| c * x.pow((i - j) as i32) * factorial(i) / factorial(i - j))
                .sum()),
            Self::Log(h) => {
                if j == 0 {
                    ln(&(x + h))?
                } else {
                    pt(int(if j % 2 == 1 { 1 } else { -1 }) * factorial(j - 1)
                        / (x + h).pow(j as i32))
                }
            }
        })
    }
    fn bound(&self, a: &Q, b: &Q, j: usize) -> Res<Q> {
        Ok(match self {
            Self::Poly(cs) => {
                let x = a.abs().max(b.abs());
                cs.iter()
                    .enumerate()
                    .skip(j)
                    .map(|(i, c)| c.abs() * x.pow((i - j) as i32) * factorial(i) / factorial(i - j))
                    .sum()
            }
            Self::Log(_) => self.derivative(a, j)?.0.abs(),
        })
    }
}
fn periodic(g: &V) -> Res<()> {
    need(
        g["periodic"] == "B2k(frac(x))/(2k)!",
        "periodic Bernoulli convention",
    )
}
fn sum(g: &V, m: &mut Meter, n: usize) -> Res<Evaluation> {
    let (a, b) = interval(&g["bounds"])?;
    if g["op"] == "remainder" {
        periodic(g)?;
        let d = q(&g["derivative_bound"])?;
        need(!d.is_negative(), "nonnegative derivative bound")?;
        let r = rem(n, &d, &a, &b);
        return answer(
            json!({"remainder":bounds(&(-&r),&r)}),
            json!({"absolute":r.to_string(),"derivative_order":2*n}),
            if r.is_zero() { "exact" } else { "enclosed" },
        );
    }
    need(
        g["derivatives"] == "symbolic",
        "checked derivatives required",
    )?;
    let f = Model::new(&g["summand"], &a)?;
    let first = a.ceil().to_integer();
    let last = b.floor().to_integer();
    let len = (&last - &first + Z::one())
        .to_usize()
        .filter(|x| *x <= 4096)
        .ok_or("sum width")?;
    m.charge(128 * len + 16 * n * n * n)?;
    let integral = sub(f.primitive(&b)?, f.primitive(&a)?);
    let mut total = integral.clone();
    let mut rows = vec![];
    for j in 1..=2 * n {
        let term = sub(
            scale(f.derivative(&b, j - 1)?, corr(j, &b, false)),
            scale(f.derivative(&a, j - 1)?, corr(j, &a, true)),
        );
        rows.push(enc(&term));
        total = add(total, term);
    }
    let bound = f.bound(&a, &b, 2 * n)?;
    let r = rem(n, &bound, &a, &b);
    let mut direct = pt(int(0));
    for j in 0..len {
        direct = add(direct, f.derivative(&int(&first + j), 0)?)
    }
    let delta = sub(direct.clone(), total.clone());
    need(
        delta.0 <= r && delta.1 >= -&r,
        "Euler remainder inconsistent",
    )?;
    let endpoint = rows.remove(0);
    answer(
        json!({"sum":enc(&direct),"integral":enc(&integral),"endpoint":endpoint,"corrections":rows,
        "remainder":bounds(&(-&r),&r),"derivative_bound":bound.to_string()}),
        json!({"expansion":enc(&total),"residual":enc(&delta),"count":len,"inclusion":"both"}),
        if direct.0 == direct.1 {
            "exact"
        } else {
            "enclosed"
        },
    )
}
fn primitive(u: &Q, t: &Q, l: &I) -> I {
    add(
        sub(
            scale(mul(l.clone(), l.clone()), u / int(2)),
            scale(l.clone(), t.clone()),
        ),
        pt(t - int(1)),
    )
}
fn literal(u: &Q, n: usize) -> Res<I> {
    let mut s = pt(int(0));
    for k in 2..=n {
        s = add(s, scale(ln(&int(k))?, u / int(k) - int(1)))
    }
    Ok(s)
}
fn type_i(g: &V, m: &mut Meter, n: usize) -> Res<Evaluation> {
    periodic(g)?;
    let u = q(&g["u"])?;
    need(
        u >= int(1) && u <= int(4096) && n == 1,
        "positive Type I range or order",
    )?;
    let k = u.floor().to_integer().to_usize().unwrap();
    let t = count(&g["tail"], 5, 4096)?;
    m.charge((t + k) * 128)?;
    let lu = ln(&u)?;
    let lt = ln(&int(t))?;
    let s = literal(&u, k)?;
    let ft = scale(lt.clone(), &u / int(t) - int(1));
    let dt = sub(
        scale(sub(pt(int(1)), lt.clone()), &u / int(t * t)),
        pt(frac(1, t)),
    );
    let lower = &u - int(1);
    // Exact integration by parts on [1,T]. Remaining affine coefficients
    // are integrable since T >= 5 and 2 log T - 3 > 0.
    let trunc = sub(
        add(
            add(primitive(&u, &int(t), &lt), scale(ft, frac(1, 2))),
            scale(sub(dt, pt(lower.clone())), frac(1, 12)),
        ),
        literal(&u, t)?,
    );
    let cost = hi(&((&u * (&lt.1 - int(1)) / int(t * t) + frac(1, t)) / int(12)));
    let d = sub(
        sub(primitive(&u, &u, &lu), pt(lower / int(12))),
        add(trunc.clone(), sym(cost.clone())),
    );
    let factor = bernoulli(2, &u - u.floor());
    let endpoint = scale(lu.clone(), -&factor / &u);
    let certified = lu.0 >= frac(3, 2);
    let r = hi(&((&lu.1 * int(2) + if certified { int(0) } else { int(3) }) / (&u * int(12))));
    let delta = sub(s.clone(), d.clone());
    need(delta.0 <= r && delta.1 >= -&r, "Type I residual")?;
    answer(
        json!({"sum":enc(&s),"background":enc(&d),"remainder":bounds(&(-&r),&r),"short_eligible":certified}),
        json!({"periodic":factor.to_string(),"endpoint":enc(&endpoint),"truncated":enc(&trunc),
            "tail_cost":cost.to_string(),"lower_derivative":(u-int(1)).to_string()}),
        "enclosed",
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let n = count(&g["order"], 1, 8)?;
    m.charge(128 * n * n)?;
    if g["op"] == "type_i" {
        type_i(g, m, n)
    } else {
        sum(g, m, n)
    }
}
fn merge(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let (a, b) = interval(&g["domain"])?;
    let parts = array(&g["parts"])?;
    let mult = array(&g["multiplicities"])?;
    let cs = array(&g["coefficients"])?;
    let n = parts.len();
    need(
        (1..=256).contains(&n) && n == cs.len() && n == mult.len() && a < b,
        "part counts",
    )?;
    m.charge(128 * n + n * n)?;
    let mut edges = std::collections::BTreeSet::from([a.clone(), b.clone()]);
    let mut pieces = vec![];
    let mut cost = int(0);
    let mut common = std::collections::BTreeMap::<String, (V, Q, Q)>::new();
    for (i, t) in parts.iter().enumerate() {
        exact(t, &["domain", "upper", "quantity"])?;
        let (x, y) = interval(&t["domain"])?;
        let upper = q(&t["upper"])?;
        need(
            a <= x && x < y && y <= b && !upper.is_negative(),
            "part domain or upper",
        )?;
        edges.extend([x.clone(), y.clone()]);
        let k = count(&mult[i], 1, 65536)?;
        pieces.push((x, y, k));
        let coeff = q(&cs[i])? * int(k);
        if t["quantity"].is_null() {
            cost += upper * coeff.abs()
        } else {
            // Exact repeated values support signed cancellation. A label
            // without a proof of equality is never sufficient.
            let v = q(&t["quantity"])?;
            need(v.abs() <= upper, "quantity exceeds bound")?;
            let entry = common
                .entry(digest(t))
                .or_insert((t.clone(), int(0), upper));
            need(entry.0 == *t, "quantity mismatch")?;
            entry.1 += coeff;
        }
    }
    for (_, c, u) in common.values() {
        cost += c.abs() * u
    }
    let edges: Vec<_> = edges.into_iter().collect();
    let mut coverage = Vec::new();
    for edge in edges.windows(2) {
        let members: Vec<_> = pieces
            .iter()
            .filter(|(x, y, _)| x <= &edge[0] && y >= &edge[1])
            .collect();
        need(
            !members.is_empty()
                && members
                    .iter()
                    .all(|(x, y, _)| x == &members[0].0 && y == &members[0].1),
            "gap or partial overlap",
        )?;
        coverage.push(json!({"domain":bounds(&edge[0],&edge[1]),"count":members.iter().map(|t|t.2).sum::<usize>()}));
    }
    answer(
        json!({"upper":cost.to_string(),"coverage":coverage}),
        json!({"signed_groups":common.len(),"partition":"half_open"}),
        "exact",
    )
}
pub(super) fn tail(g: &V, m: &mut Meter) -> Res<Evaluation> {
    if g["op"] == "merge" {
        return merge(g, m);
    }
    let n = count(&g["threshold"], 0, 4096)?;
    m.charge(64)?;
    let (upper, w) = match text(&g["op"])? {
        "geometric" => {
            let r = q(&g["ratio"])?;
            let x = q(&g["first"])?;
            need(
                !r.is_negative() && r < int(1) && !x.is_negative(),
                "divergent majorant",
            )?;
            (
                x / (int(1) - r),
                json!({"first_index":n,"first":g["first"]}),
            )
        }
        "integral" => {
            let f = &g["function"];
            exact(f, &["kind", "exponent", "coefficient"])?;
            let p = count(&f["exponent"], 2, 128)?;
            let c = q(&f["coefficient"])?;
            need(
                f["kind"] == "inverse_power"
                    && !c.is_negative()
                    && n > 0
                    && g["monotone"] == "decreasing"
                    && (g["inclusion"] == "inclusive" || g["inclusion"] == "exclusive"),
                "integral tail domain",
            )?;
            let term = c / int(n).pow(p as i32);
            let area = &term * int(n) / int(p - 1);
            let edge = if g["inclusion"] == "inclusive" {
                term
            } else {
                int(0)
            };
            (
                &area + &edge,
                json!({"integral":area.to_string(),"endpoint":edge.to_string()}),
            )
        }
        "factorial" => {
            let z = q(&g["argument"])?.abs();
            need(z <= int(512) && z.denom().bits() <= 128, "factorial range")?;
            let k = n.max(z.floor().to_integer().to_usize().unwrap());
            m.charge(8 * (k + 1))?;
            let r = &z / int(k + 1);
            need(
                g["ratio"] == "advance" || (k == n && q(&g["ratio"])? == r),
                "resplit factorial tail",
            )?;
            let mut first = int(1);
            let mut skipped = int(0);
            for j in 0..k {
                if j >= n {
                    skipped += &first
                }
                first = first * &z / int(j + 1)
            }
            let upper = &skipped + &first / (int(1) - &r);
            (
                upper,
                json!({"first":first.to_string(),"ratio":r.to_string(),"start":k,"retained":skipped.to_string()}),
            )
        }
        _ => return Err("unknown tail".into()),
    };
    answer(json!({"upper":upper.to_string()}), w, "exact")
}
