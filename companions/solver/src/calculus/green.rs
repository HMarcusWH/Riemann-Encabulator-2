//! Causal Green kernels, finite Mobius identities and quotient upper bounds.
//! Any admissible background proves an upper. Only zero proves optimality here.
use super::range::{add, enc, hi, ln, pt, scale, sub};
use super::*;
use moment::exponential;

fn fact(k: usize) -> Q {
    (1..=k).map(int).product()
}
fn binom(n: usize, k: usize) -> Q {
    fact(n) / (fact(k) * fact(n - k))
}
fn sign(k: usize) -> Q {
    int(if k % 2 == 0 { 1 } else { -1 })
}
fn kernel(g: &V, j: usize, m: &mut Meter) -> Res<Evaluation> {
    let s = q(&g["argument"])?;
    let bits = count(&g["precision_bits"], 1, 512)?;
    m.charge(512 + j * j * 64)?;
    let mut polys = vec![];
    let mut derivatives = vec![int(0); 2 * j];
    let mut value = pt(int(0));
    for e in [1, -1] {
        let w = frac(e, 2);
        let mut cs = vec![];
        for k in 0..j {
            let l = j - 1 - k;
            let coefficient =
                binom(j + l - 1, l) * if e == 1 { sign(l) } else { sign(j) } / fact(k);
            for (p, d) in derivatives.iter_mut().enumerate().skip(k) {
                *d += &coefficient * fact(p) / fact(p - k) * w.pow((p - k) as i32)
            }
            cs.push(coefficient);
        }
        let v = cs.iter().rev().fold(Q::zero(), |t, a| t * &s + a);
        if !s.is_negative() {
            value = add(value, scale(exponential(&(&s * &w))?, v))
        }
        polys.push(cs.iter().map(ToString::to_string).collect::<Vec<_>>());
    }
    need(
        derivatives[2 * j - 1] == int(1) && derivatives[..2 * j - 1].iter().all(Q::is_zero),
        "kernel derivative identity",
    )?;
    let out = if value.0 == value.1 {
        enc(&value)
    } else {
        dyadic(&value.0, &value.1, bits)
    };
    let (a, b) = range::parse(&out)?;
    answer(
        json!({"value":out,"error":(&b-&a).to_string(),"right_derivatives":derivatives.iter().map(ToString::to_string).collect::<Vec<_>>()}),
        json!({"causal":true,"polynomials":polys,"denominator":"(p^2-1/4)^j"}),
        if a == b { "exact" } else { "enclosed" },
    )
}
fn polynomial(v: &V, k: usize) -> Res<Vec<Q>> {
    let cs = array(v)?;
    need((1..=k + 1).contains(&cs.len()), "background degree")?;
    cs.iter().map(q).collect()
}
fn difference(s: &V, b: &V, j: usize) -> Res<V> {
    for v in [s, b] {
        exact(v, &["plus", "minus"])?
    }
    let mut out = json!({});
    for side in ["plus", "minus"] {
        let mut a = polynomial(&s[side], 32)?;
        let cs = polynomial(&b[side], j + 1)?;
        a.resize(a.len().max(cs.len()), int(0));
        for (x, y) in a.iter_mut().zip(cs) {
            *x -= y
        }
        while a.len() > 1 && a.last().unwrap().is_zero() {
            a.pop();
        }
        out[side] = json!(a.iter().map(ToString::to_string).collect::<Vec<_>>());
    }
    Ok(out)
}
fn project(src: &V, bg: &V, j: usize, h: &V, m: &mut Meter) -> Res<(Q, V)> {
    m.charge(1024)?;
    let diff = difference(src, bg, j)?;
    let (a, b) = interval(h)?;
    let t = a.abs().max(b.abs());
    let mut bound = int(0);
    for (key, x) in [("plus", b.clone()), ("minus", -&a)] {
        let c = polynomial(&diff[key], 32)?;
        let v = c.iter().rev().fold(Q::zero(), |w, r| w * &t + r.abs());
        if !v.is_zero() {
            bound += v * exponential(&(x / int(2)))?.1
        }
    }
    Ok((hi(&(bound * (b - a))), diff))
}
fn transport(g: &V, j: usize, m: &mut Meter) -> Res<Evaluation> {
    let bg = &g["background"];
    let src = &g["source"];
    let split = &g["split"];
    let costs = &g["costs"];
    for z in [src, costs] {
        exact(z, &["local", "short"])?
    }
    exact(bg, &["local", "short", "long"])?;
    exact(split, &["horizon", "order", "identity"])?;
    need(
        split["horizon"] == g["horizon"]
            && split["order"] == j
            && split["identity"] == "long=local-short",
        "inconsistent split",
    )?;
    let mut upper = int(0);
    let mut w = json!({});
    for key in ["local", "short"] {
        let (bound, residual) = project(&src[key], &bg[key], j, &g["horizon"], m)?;
        let cost = q(&costs[key])?;
        need(bound <= cost, "underpriced field residual")?;
        upper += cost;
        w[key] = json!({"upper":bound.to_string(),"residual":residual});
    }
    need(
        difference(&bg["local"], &bg["short"], j)? == bg["long"],
        "long background is the difference",
    )?;
    w["long"] = difference(&src["local"], &src["short"], 32)?;
    answer(
        json!({"long_upper":upper.to_string(),"obligations":[],"optimal":upper.is_zero()}),
        w,
        "enclosed",
    )
}
pub(super) fn mobius(limit: usize) -> Vec<i32> {
    let mut mu = vec![0; limit + 1];
    mu[1] = 1;
    for k in 1..=limit {
        for j in (2 * k..=limit).step_by(k) {
            mu[j] -= mu[k]
        }
    }
    mu
}
fn cutoff(a: &Q, j: usize) -> usize {
    let d = 4 * j as u32;
    a.pow(d as i32 - 1)
        .floor()
        .to_integer()
        .nth_root(d)
        .to_usize()
        .unwrap()
}
fn split(g: &V, j: usize, m: &mut Meter) -> Res<Evaluation> {
    let src = &g["source"];
    exact(src, &["kind", "at"])?;
    let n = count(&src["at"], 2, 100000)?;
    let (a, x) = interval(&g["horizon"])?;
    need(
        src["kind"] == "von_mangoldt"
            && a >= int(2)
            && a < int(n)
            && int(n) <= x
            && ln(&x)?.0 >= int(4),
        "strict local support",
    )?;
    let cap = cutoff(&a, j);
    m.charge(128 + n * 16)?;
    let divisors: Vec<_> = (1..=n).filter(|d| n % d == 0).collect();
    need(
        g["cutoff"] == cap && g["divisors"] == json!(divisors),
        "divisor completeness",
    )?;
    let mu = mobius(n);
    let mut s = pt(int(0));
    let mut l = pt(int(0));
    let mut terms = vec![];
    for d in divisors {
        let v = scale(ln(&int(n / d))?, int(mu[d]));
        if d <= cap {
            s = add(s, v)
        } else {
            l = add(l, v)
        }
        terms.push((d, mu[d], n / d));
    }
    let local = match energy::events(n).find(|&(i, _)| i == n as u64) {
        Some((_, p)) => ln(&int(p))?,
        None => pt(int(0)),
    };
    let delta = sub(local.clone(), add(s.clone(), l.clone()));
    need(
        delta.0 <= int(0) && delta.1 >= int(0),
        "direct prime-power cross-check",
    )?;
    // Keep the tighter internal identity test above. The public residual
    // must account for rounding all three operands independently.
    let (local, short, long) = (enc(&local), enc(&s), enc(&l));
    let residual = sub(
        range::parse(&local)?,
        add(range::parse(&short)?, range::parse(&long)?),
    );
    answer(
        json!({"local":local,"short":short,"long":long,"error":(residual.1-residual.0).to_string()}),
        json!({"terms":terms,"left":"strict","short_end":"inclusive","alpha":frac(1,4*j).to_string()}),
        "enclosed",
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let j = count(&g["order"], 1, 16)?;
    if g["source"]["kind"] == "literalG-v1" {
        return cubic(g, j, m);
    }
    match text(&g["op"])? {
        "kernel" => kernel(g, j, m),
        "split" => split(g, j, m),
        "transport" => transport(g, j, m),
        _ => {
            need(
                g["residual"] == "reconstruct",
                "residual must be reconstructed",
            )?;
            let (upper, res) = project(&g["source"], &g["background"], j, &g["horizon"], m)?;
            answer(
                json!({"upper":upper.to_string(),"error":"0","optimal":upper.is_zero()}),
                json!({"residual":res,"measure":"dt","degree_cap":j+1}),
                if upper.is_zero() { "exact" } else { "enclosed" },
            )
        }
    }
}

pub(super) fn root(x: &Q, up: bool) -> Q {
    let t = Z::one() << 96usize;
    let n = (x * int(&t * &t)).floor().to_integer().sqrt();
    let v = frac(n, t.clone());
    if up && v.pow(2) < *x {
        v + frac(1, t)
    } else {
        v
    }
}
fn direct(lo: usize, x: usize, cap: usize, mu: &[i32], m: &mut Meter) -> Res<(Q, V)> {
    need(x <= 4096, "direct cell range")?;
    m.charge(x * (256 + cap))?;
    let (mut a, mut b) = (pt(int(0)), pt(int(0)));
    let mut total = int(0);
    let mut terms = 0;
    for n in lo..x {
        let mut v = pt(int(0));
        if n > lo {
            for (d, &weight) in mu.iter().enumerate().take(cap.min(n) + 1).skip(1) {
                if weight != 0 && n % d == 0 {
                    v = add(v, scale(ln(&int(n / d))?, int(weight)));
                    terms += 1
                }
            }
            a = add(a, scale(v.clone(), frac(1, n)));
            b = add(b, v);
        }
        let mut peak = int(0);
        for z in [n, n + 1] {
            let range = sub(scale(a.clone(), int(z)), b.clone());
            peak = peak.max(range.0.abs()).max(range.1.abs())
        }
        // On each half-open unit cell the numerator is affine. The first
        // cell is enlarged to floor(A); the support is empty there.
        total += hi(&(peak * ln(&frac(n + 1, n))?.1 / root(&int(n), false)));
    }
    Ok((
        total,
        json!({"method":"direct_cells","cells":x-lo,"terms":terms,"background":"0"}),
    ))
}
fn finite_tail(
    y: usize,
    x: usize,
    lo: usize,
    cap: usize,
    mu: &[i32],
    m: &mut Meter,
) -> Res<(Q, V)> {
    need(
        y <= lo && ln(&frac(y, cap))?.0 > frac(3, 2),
        "short branch lacks coverage",
    )?;
    m.charge(128 * cap)?;
    let mut terms = 0;
    let mut total = int(0);
    for (d, u) in mu.iter().enumerate().skip(1) {
        if *u != 0 {
            terms += 1;
            total += int(d) * (ln(&frac(y, d))?.1 + frac(2, 3))
        }
    }
    let bound = hi(&(total / (int(9 * y) * root(&int(y), false))));
    // The correction integral ends at the *same* integer X for every
    // divisor, so its coefficients are a finite affine function of u.
    // For u<=v<=X, f''>=0, integral(f'')<=log(u)/u. The endpoint and
    // integral each cost at most log(u)/(12u).
    Ok((
        bound,
        json!({"method":"finite_bernoulli","squarefree":terms,"T":x,
        "affine":"I_T(u)+f_u(T)/2+(f'_u(T)-f'_u(1))/12-sum_{k<=T}f_u(k)",
        "short_background":"sum_mu*(I_u(u)-(u-1)/12-affine-history)/sqrt(x)",
        "history_through":lo,"endpoint":"-B2(frac(u))*log(u)/(2u)",
        "tail":"integral[u,T](B2(frac(v))*f''_u(v)/2)","factor_bound":"1/12",
        "integrated":["1/9","2/3"],"mu":digest(&json!(&mu[1..]))}),
    ))
}
pub(super) fn quotient(window: &V, energy: &V, method: &str, m: &mut Meter) -> Res<(Q, V)> {
    let (y, x) = energy::window(window)?;
    let lx = ln(&int(x))?;
    let (a, b) = (int(x) / lx.1.pow(2), int(x) / lx.0.pow(2));
    need(
        lx.0 >= int(4) && a >= int(2) && a.floor() == b.floor(),
        "undecided lower boundary",
    )?;
    let lo = a.floor().to_integer().to_usize().unwrap();
    let cap = cutoff(&a, 1);
    need(
        cutoff(&b, 1) == cap && b < int(lo + 1),
        "undecided divisor cutoff",
    )?;
    let mu = mobius(cap);
    if method == "projected_cells" {
        return projection::project(window, energy, &lx, &a, &b, lo, cap, m);
    }
    let (short, details) = match method {
        "direct_cells" => direct(lo, x, cap, &mu, m)?,
        "finite_bernoulli" => finite_tail(y, x, lo, cap, &mu, m)?,
        _ => return Err("unknown short proof".into()),
    };
    let mut full = energy.clone();
    if lo < y {
        full = energy::pair(&energy::integrate_on(lo, x, m)?.full);
    }
    let (el, eh) = interval(&full)?;
    need(el >= int(0), "nonnegative full energy")?;
    let length = ln(&lx.1)?.1 * int(2);
    let local = root(&(length * &eh), true);
    let proof = json!({"local":local.to_string(),"short":short.to_string(),"proof":details,
        "full":full,"energy_start":lo.min(y),"M":cap,"floor_A":lo,"A":dyadic(&a,&b,96),
        "local_background":"(x*(log(x)-1-gamma)-H_A(x))/sqrt(x)","H_through":lo,
        "order":1,"degree_cap":2,"strict_left":true,"long_background":"local-short"});
    Ok((local + short, proof))
}

// A squarefree divisor of n corresponds to a subset of its distinct
// prime divisors. Toggling one fixed prime pairs equal numbers of both
// parities unless n=1. A prime of valuation e contributes log(p) for each
// of p,...,p^e to (1 * Lambda)(n). Both counts are bounded by floor(log2 X).
// Consequently mu*log = (mu*1)*Lambda = Lambda at every n <= X.
// Commit to the actual prefix used by the short sum, never to sampled n.
fn divisor_identity(y: usize, x: usize, lo: usize, cap: usize, m: &mut Meter) -> Res<V> {
    need(
        y <= lo && ln(&frac(y, cap))?.0 > frac(3, 2),
        "Bernoulli split lacks coverage",
    )?;
    let max = x.ilog2();
    m.charge(256 + 16 * cap + (max as usize + 1).pow(2))?;
    let mut parity = vec![[1u64, 0]];
    for j in 1..=max {
        parity.push([1u64 << (j - 1); 2]);
    }
    let mu = mobius(cap);
    Ok(json!({"identity":"mu*1=unit","through":x,"left":"strict",
        "construction":"squarefree_subsets_v1","even_odd":parity,
        "log_identity":"1*Lambda=log","prime_power_counts":(0..=max).collect::<Vec<_>>(),
        "prefix_end":cap,"mu":digest(&json!(&mu[1..]))}))
}

// A composition can request the actual arithmetic field. Reconstruct the
// parents even on a standalone call; no incoming full-energy scalar is trusted.
fn cubic(g: &V, j: usize, m: &mut Meter) -> Res<Evaluation> {
    let s = &g["source"];
    let window = &s["window"];
    exact(s, &["kind", "window"])?;
    need(
        j == 1 && g["horizon"] == *window,
        "order-one common horizon",
    )?;
    let (y, x) = energy::window(window)?;
    if g["op"] == "split" {
        let t = ln(&int(x))?;
        let (a, b) = (int(x) / t.1.pow(2), int(x) / t.0.pow(2));
        let cap = cutoff(&a, 1);
        need(
            t.0 >= int(4)
                && a >= int(2)
                && a.floor() == b.floor()
                && cap == cutoff(&b, 1)
                && g["cutoff"] == cap,
            "wrong divisor or horizon",
        )?;
        let lo = a.floor().to_integer().to_usize().ok_or("capacity")?;
        let claim =
            json!({"local":"Lambda","short":"m<=M","long":"m>M","error":"0","M":cap,"floor_A":lo});
        if g["divisors"] == "squarefree_subsets_v1" {
            return answer(claim, divisor_identity(y, x, lo, cap, m)?, "exact");
        }
        need(
            g["divisors"] == "all" && x <= 100000,
            "divisor enumeration range",
        )?;
        m.charge(x * 16)?;
        let mu = mobius(x);
        let mut check = vec![0i32; x + 1];
        for (d, v) in mu.iter().enumerate().skip(1) {
            for k in (d..=x).step_by(d) {
                check[k] += v
            }
        }
        // (mu*1)*Lambda=Lambda and 1*Lambda=log at each integer.
        need(
            check[1] == 1 && check[2..].iter().all(|v| *v == 0),
            "Mobius identity",
        )?;
        return answer(
            claim,
            json!({"mu":digest(&json!(&mu[1..])),"through":x,"left":"strict","identity":"mu*1=unit"}),
            "exact",
        );
    }
    let project = g["op"] == "project";
    let args = if project { &g["residual"] } else { &g["split"] };
    exact(args, &["method", "energy", "full"])?;
    need(
        args["energy"] == "full"
            && g["background"]
                == if project {
                    "local_centered"
                } else {
                    "local-short"
                },
        "source background or measure",
    )?;
    let full = energy::pair(&energy::integrate(window, m)?.full);
    need(full == args["full"], "wrong or partial energy")?;
    let (total, w) = quotient(window, &full, text(&args["method"])?, m)?;
    if project {
        answer(
            json!({"upper":w["local"],"error":"0","short":w["short"],"complete":total.to_string(),"optimal":false}),
            w,
            "enclosed",
        )
    } else {
        need(
            g["costs"] == json!({"local":w["local"],"short":w["short"]}),
            "field budgets differ",
        )?;
        answer(
            json!({"long_upper":total.to_string(),"obligations":[],"optimal":false}),
            w,
            "enclosed",
        )
    }
}
