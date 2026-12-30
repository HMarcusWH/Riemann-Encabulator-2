//! Direct transforms in angular frequency, local Laurent products and filters.
use super::*;
use moment::{add_scaled, exp_integral, exponential, integral, ratpow};
use std::collections::BTreeMap;
type C = (Q, Q);
const FOURIER: &str = "exp(+izu)";
const MELLIN: &str = "x^(s-1)";
const LAPLACE: &str = "exp(-su)";
fn zero() -> C {
    (Q::zero(), Q::zero())
}
fn c(x: &V) -> Res<C> {
    let p = array(x)?;
    need(p.len() == 2, "complex pair")?;
    Ok((q(&p[0])?, q(&p[1])?))
}
fn show(x: &C) -> V {
    bounds(&x.0, &x.1)
}
fn mul(a: &C, b: &C) -> C {
    fn small(z: &C) -> Option<enc_complex::GaussianRational> {
        Some(enc_complex::GaussianRational::new(
            fixed(&z.0)?,
            fixed(&z.1)?,
        ))
    }
    if let (Some(x), Some(y)) = (small(a), small(b)) {
        if let Ok(z) = x.checked_mul(y) {
            return (widen(z.real()), widen(z.imaginary()));
        }
    }
    (&a.0 * &b.0 - &a.1 * &b.1, &a.0 * &b.1 + &a.1 * &b.0)
}
fn add(a: &mut C, b: C) {
    a.0 += b.0;
    a.1 += b.1;
}
fn times(a: &C, r: &Q) -> C {
    (&a.0 * r, &a.1 * r)
}
fn poly(v: &V) -> Res<Vec<Q>> {
    let cs = array(v)?;
    need((1..=33).contains(&cs.len()), "degree")?;
    cs.iter().map(q).collect()
}
fn eval(cs: &[Q], x: &Q) -> Q {
    cs.iter().rev().fold(Q::zero(), |t, a| x * t + a)
}
fn deriv(cs: &[Q]) -> Vec<Q> {
    cs.iter()
        .enumerate()
        .skip(1)
        .map(|(i, a)| int(i) * a)
        .collect()
}
fn exact_phase(arg: &V, x: &Q) -> Res<C> {
    exact(arg, &["pi"])?;
    let k = q(&arg["pi"])? * x * int(2);
    need(k.is_integer(), "phase is not a quarter turn")?;
    Ok(
        match (k.to_integer() % Z::from(4))
            .to_i32()
            .unwrap()
            .rem_euclid(4)
        {
            0 => (int(1), int(0)),
            1 => (int(0), int(1)),
            2 => (int(-1), int(0)),
            _ => (int(0), int(-1)),
        },
    )
}
// Uniform exponential series on the complete cell. Bound the remainder in
// the complex one-norm before multiplying by an L1 bound on each monomial.
fn oscillatory(cs: &[Q], a: &Q, b: &Q, rate: &Q, arg: &V, m: &mut Meter) -> Res<(C, Q)> {
    exact(arg, &["angular"])?;
    let freq = q(&arg["angular"])?;
    let t = a.abs().max(b.abs());
    let z = (&rate.abs() + freq.abs()) * &t;
    need(
        z <= int(16) && [&freq, rate, a, b].iter().all(|x| x.denom().bits() <= 64),
        "oscillatory range",
    )?;
    m.charge(145 * cs.len() * 8)?;
    let mut term = (Q::one(), Q::zero());
    let mut sum = zero();
    let mut pow_a = a.clone();
    let mut pow_b = b.clone();
    let mut tail = Q::one();
    let w = (rate.clone(), freq);
    for j in 0..=144 {
        let (mut ax, mut bx) = (pow_a.clone(), pow_b.clone());
        let mut moment = Q::zero();
        for (i, u) in cs.iter().enumerate() {
            moment += u * (&bx - &ax) / int(i + j + 1);
            ax *= a;
            bx *= b;
        }
        add(&mut sum, times(&term, &moment));
        term = times(&mul(&term, &w), &frac(1, j + 1));
        pow_a *= a;
        pow_b *= b;
        if j > 0 {
            tail = tail * &z / int(j);
        }
        if z.is_zero() {
            break;
        }
    }
    let mass = cs
        .iter()
        .enumerate()
        .map(|(i, u)| u.abs() * t.pow(i as i32))
        .sum::<Q>()
        * (b - a);
    Ok((sum, mass * tail * &z / (int(145) - &z)))
}
fn real(pair: &C) -> Res<(V, Q)> {
    if pair.0 == pair.1 {
        return Ok((json!(pair.0.to_string()), int(0)));
    }
    let v = dyadic(&pair.0, &pair.1, 96);
    let (a, b) = interval(&v)?;
    Ok((v, b - a))
}
fn finish(sum: C, err: Q, fourier: bool, w: V) -> Res<Evaluation> {
    let (value, error) = if !fourier {
        real(&sum)?
    } else if err.is_zero() {
        (show(&sum), int(0))
    } else {
        let axis = |x: Q| real(&(&x - &err, &x + &err));
        let (r, x) = axis(sum.0)?;
        let (i, y) = axis(sum.1)?;
        (json!([r, i]), x.max(y))
    };
    answer(
        json!({"value":value,"error":error.to_string()}),
        w,
        if error.is_zero() { "exact" } else { "enclosed" },
    )
}
fn infinite(g: &V, m: &mut Meter, mellin: bool) -> Res<Evaluation> {
    let f = &g["function"];
    exact(f, &["kind", "terms"])?;
    let s = q(&g["argument"])?;
    need(
        g["tails"] == "integrated"
            && if mellin {
                f["kind"] == "negative_log" && g["domain"] == json!(["0", "1"])
            } else {
                f["kind"] == "exp_sum" && g["domain"] == json!(["0", "infinity"])
            },
        "half-line convention",
    )?;
    let terms = array(&f["terms"])?;
    need((1..=64).contains(&terms.len()), "term count")?;
    m.charge(128 * terms.len())?;
    // u^d exp(a u) contributes d!/(s-a)^(d+1). Test convergence
    // only after cancelling the terms of the same degree at the same rate.
    let mut parts = BTreeMap::new();
    for t in terms {
        exact(t, &["weight", "degree", "rate"])?;
        let d = count(&t["degree"], 0, 32)?;
        let coefficient = (1..=d).fold(q(&t["weight"])?, |v, j| v * int(j));
        *parts.entry((q(&t["rate"])?, d + 1)).or_insert_with(Q::zero) += coefficient;
    }
    let mut value = int(0);
    let mut pieces = vec![];
    for ((rate, order), coefficient) in parts {
        if coefficient.is_zero() {
            continue;
        }
        let r = &s - &rate;
        need(r.is_positive(), "outside absolute convergence domain")?;
        let v = &coefficient / r.pow(order as i32);
        pieces.push(json!({"rate":rate.to_string(),"order":order,
            "coefficient":coefficient.to_string(),"value":v.to_string()}));
        value += v;
    }
    finish(
        (value.clone(), value),
        int(0),
        false,
        json!({"terms":pieces,"jacobian":if mellin{"dx=-x dt"}else{"dt"}}),
    )
}
fn shift(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let tr = &g["transform"];
    exact(
        tr,
        &[
            "op",
            "function",
            "domain",
            "convention",
            "tails",
            "argument",
        ],
    )?;
    need(g["convention"] == tr["convention"], "changed transform")?;
    let h = q(&g["shift"])?;
    let (before, _) = evaluate_direct(tr, m)?;
    if tr["op"] == "laplace" {
        need(
            tr["function"]["kind"] == "exp_sum" && g["domain"] == tr["domain"],
            "reweight a half-line transform",
        )?;
        let mut new = tr.clone();
        new["argument"] = json!((q(&tr["argument"])? + &h).to_string());
        let (after, w) = evaluate_direct(&new, m)?;
        // The surviving terms are sorted by (rate, order). The last
        // nonzero principal coefficient fixes the order at each location.
        let mut orders = BTreeMap::new();
        for t in array(&w["terms"])? {
            orders.insert(q(&t["rate"])? - &h, &t["order"]);
        }
        let poles = orders.keys().map(Q::to_string).collect::<Vec<_>>();
        let pole_orders = orders.values().collect::<Vec<_>>();
        return answer(
            json!({"multiplier":"exp(-bv)","value":after["value"],"poles":poles,"pole_orders":pole_orders}),
            json!({"before":before,"shifted":w,"argument":new["argument"]}),
            "exact",
        );
    }
    need(
        tr["op"] == "fourier" && before["error"] == "0",
        "exact Fourier shift",
    )?;
    let (a, b) = interval(&tr["domain"])?;
    let (u, v) = interval(&g["domain"])?;
    need(u <= a + &h && b + &h <= v, "translated support")?;
    let phase = exact_phase(&tr["argument"], &h)?;
    let val = mul(&c(&before["value"])?, &phase);
    answer(
        json!({"multiplier":show(&phase),"value":show(&val)}),
        json!({"before":before}),
        "exact",
    )
}
fn differentiate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    need(
        g["convention"] == FOURIER && g["regularity"] == "classical",
        "classical Fourier derivative",
    )?;
    let n = count(&g["order"], 1, 16)?;
    let f = &g["function"];
    exact(f, &["kind", "coefficients"])?;
    need(
        f["kind"] == "polynomial",
        "jump requires a distribution rule",
    )?;
    let (a, b) = interval(&g["domain"])?;
    let mut cs = poly(&f["coefficients"])?;
    let z = &g["argument"];
    exact(z, &["angular"])?;
    let freq = q(&z["angular"])?;
    let mut edges = Vec::new();
    m.charge(64 * n)?;
    for _ in 0..n {
        edges.push(json!({"left":eval(&cs,&a).to_string(),"right":eval(&cs,&b).to_string()}));
        cs = deriv(&cs);
    }
    let (v, e) = oscillatory(&cs, &a, &b, &int(0), z, m)?;
    let (mut out, w) = finish(
        v,
        e,
        true,
        json!({"multiplier":show(&(int(0),-freq)),"endpoints":g["domain"],"order":n}),
    )?;
    out["boundary"] = json!(edges);
    Ok((out, w))
}
fn evaluate_direct(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let op = text(&g["op"])?;
    let (fourier, mellin) = (op == "fourier", op == "mellin");
    need(
        g["convention"]
            == match op {
                "fourier" => FOURIER,
                "mellin" => MELLIN,
                "laplace" => LAPLACE,
                _ => return Err("unknown transform".into()),
            },
        "wrong sign or Jacobian",
    )?;
    let f = &g["function"];
    let arg = &g["argument"];
    if !fourier && g["tails"] == "integrated" {
        return infinite(g, m, mellin);
    }
    let (a, b) = interval(&g["domain"])?;
    need(
        g["tails"] == "compact"
            && (fourier
                || if mellin {
                    a.is_positive()
                } else {
                    !a.is_negative()
                }),
        "unpriced tail or bad domain",
    )?;
    let s = if fourier { int(0) } else { q(arg)? };
    let mut sum = zero();
    let mut err = int(0);
    let mut pieces = vec![];
    if f["kind"] == "atoms" {
        exact(f, &["kind", "atoms"])?;
        let atoms = array(&f["atoms"])?;
        need((1..=256).contains(&atoms.len()), "atom count")?;
        m.charge(320 * atoms.len())?;
        for t in atoms {
            exact(t, &["x", "mass"])?;
            let x = q(&t["x"])?;
            let mass = q(&t["mass"])?;
            need(a <= x && x <= b, "atom outside support")?;
            if fourier {
                let v = times(&exact_phase(arg, &x)?, &mass);
                pieces.push(show(&v));
                add(&mut sum, v);
            } else {
                let pair = if mellin {
                    let v = ratpow(&x, &(&s - int(1)))?;
                    (v.clone(), v)
                } else {
                    exponential(&(-&s * x))?
                };
                add_scaled(&mut sum, &mass, pair);
                pieces.push(real(&sum)?.0);
            }
        }
    } else {
        exact(f, &["kind", "pieces"])?;
        let cells = array(&f["pieces"])?;
        need(
            f["kind"] == "piecewise" && (1..=64).contains(&cells.len()),
            "piece count",
        )?;
        let mut last = a;
        for t in cells {
            exact(t, &["domain", "rate", "coefficients"])?;
            let (x, y) = interval(&t["domain"])?;
            need(last <= x && x < y && y <= b, "overlap or unsupported cell")?;
            let cs = poly(&t["coefficients"])?;
            let rate = q(&t["rate"])?;
            m.charge(32 * cs.len())?;
            if fourier {
                let (v, e) = oscillatory(&cs, &x, &y, &rate, arg, m)?;
                add(&mut sum, v);
                err += e;
                pieces.push(json!(cs.len()));
            } else {
                let r = if mellin { rate } else { rate - &s };
                for (i, u) in cs.iter().enumerate() {
                    let e = if mellin { int(i) + &s - int(1) } else { int(i) };
                    let v = if r.is_zero() {
                        integral(&x, &y, &e)?
                    } else {
                        exp_integral(&x, &y, &e, &r, m)?
                    };
                    add_scaled(&mut sum, u, v);
                }
                pieces.push(real(&sum)?.0);
            }
            last = y;
        }
    }
    finish(
        sum,
        err,
        fourier,
        json!({"pieces":pieces,"kernel":g["convention"],"support":g["domain"]}),
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    match text(&g["op"])? {
        "shift" => shift(g, m),
        "differentiate" => differentiate(g, m),
        _ => evaluate_direct(g, m),
    }
}

fn principal(v: &V) -> Res<Vec<C>> {
    exact(v, &["radius", "principal"])?;
    need(q(&v["radius"])?.is_positive(), "isolating radius")?;
    let terms = array(&v["principal"])?;
    need((1..=32).contains(&terms.len()), "principal coefficients")?;
    let terms = terms.iter().map(c).collect::<Res<Vec<_>>>()?;
    need(terms[0] != zero(), "incorrect pole order")?;
    Ok(terms)
}
fn product(xs: &[C], ys: &[C]) -> Vec<C> {
    let mut v = vec![zero(); xs.len()];
    for (j, a) in xs.iter().enumerate() {
        for (u, y) in v[j..].iter_mut().zip(ys) {
            add(u, mul(a, y))
        }
    }
    v.into_iter().skip_while(|x| *x == zero()).collect()
}
fn trial(g: &V) -> Res<V> {
    let t = &g["trial"];
    if g["regularity"] == "local_germ" {
        need(
            *t == "local" && g["multiplier"] == "s^2-1/4",
            "Laplace germ",
        )?;
        return Ok(json!({"identity":"local_only"}));
    }
    exact(t, &["coefficients", "domain"])?;
    need(
        g["regularity"] == "compact_C2" && g["multiplier"] == "-(z^2+1/4)",
        "uncontrolled filter",
    )?;
    let (a, b) = interval(&t["domain"])?;
    let mut cs = poly(&t["coefficients"])?;
    let mut integral = int(0);
    for (j, u) in cs.iter().enumerate() {
        integral += u * (b.pow(j as i32 + 1) - a.pow(j as i32 + 1)) / int(j + 1)
    }
    need(!integral.is_zero(), "zero mean filter trial")?;
    for _ in 0..3 {
        need(
            eval(&cs, &a).is_zero() && eval(&cs, &b).is_zero(),
            "boundary derivatives",
        )?;
        cs = deriv(&cs);
    }
    Ok(
        json!({"identity":"compact_C2","mean":integral.to_string(),"filtered_zero":(-integral/int(4)).to_string()}),
    )
}
pub(super) fn poles(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let op = text(&g["op"])?;
    if op == "residue" || op == "remove" {
        let center = c(&g["center"])?;
        let p = principal(&g["series"])?;
        m.charge(p.len() * 64)?;
        if op == "residue" {
            need(count(&g["order"], 1, 32)? == p.len(), "wrong order")?;
            return answer(
                json!({"residue":show(p.last().unwrap())}),
                json!({"center":show(&center),"principal":g["series"]["principal"]}),
                "exact",
            );
        }
        let amounts = array(&g["orders"])?;
        let mult = array(&g["multiplier"])?;
        need(
            (1..=33).contains(&mult.len()) && *amounts == [json!(p.len()), json!(mult.len() - 1)],
            "truncated product",
        )?;
        let coeff = mult.iter().map(c).collect::<Res<Vec<_>>>()?;
        let ps = product(&p, &coeff);
        return answer(
            json!({"surviving":ps.len(),"principal_parts":ps.iter().map(show).collect::<Vec<_>>()}),
            json!({"center":show(&center),"removable":ps.is_empty()}),
            "exact",
        );
    }
    let centers = array(&g["centers"])?;
    let inputs = array(&g["series"])?;
    need(
        centers.len() == inputs.len() && (1..=32).contains(&centers.len()),
        "one series per center",
    )?;
    let filter = op == "filter";
    let mut proof = if filter {
        trial(g)?
    } else {
        need(
            g["neighborhood"] == "disjoint_discs" && array(&g["orders"])?.len() == inputs.len(),
            "isolation or orders",
        )?;
        json!({"identity":"finite_germs"})
    };
    m.charge(256 * inputs.len() + inputs.len() * inputs.len())?;
    let mut ps = vec![];
    let mut orders = vec![];
    let mut residues = vec![];
    let mut discs: Vec<(C, Q)> = vec![];
    for (i, t) in inputs.iter().enumerate() {
        let center = c(&centers[i])?;
        let r = q(&t["radius"])?;
        for (x, d) in &discs {
            need(
                (&center.0 - &x.0).pow(2) + (&center.1 - &x.1).pow(2) > (&r + d).pow(2),
                "discs overlap",
            )?;
        }
        let mut p = principal(t)?;
        if filter {
            let sign = if g["regularity"] == "local_germ" {
                int(1)
            } else {
                int(-1)
            };
            let mut k = times(&mul(&center, &center), &sign);
            k.0 -= frac(1, 4);
            p = product(&p, &[k, times(&center, &(&sign * int(2))), (sign, int(0))]);
        } else {
            need(
                count(&g["orders"][i], 1, 32)? == p.len(),
                "insufficient principal terms",
            )?
        }
        orders.push(p.len());
        residues.push(show(&p.last().cloned().unwrap_or_else(zero)));
        ps.push(p.iter().map(show).collect::<Vec<_>>());
        discs.push((center, r));
    }
    proof["centers"] = g["centers"].clone();
    answer(
        json!({"surviving":orders,"residues":residues,"principal_parts":ps}),
        proof,
        "exact",
    )
}
