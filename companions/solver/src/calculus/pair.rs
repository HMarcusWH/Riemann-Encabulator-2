//! Reflection channels. Ambient, constrained and supplied image bases remain distinct.
use super::{matrix::*, *};

fn invariant(a: &Mat) -> bool {
    a.iter()
        .zip(a.iter().rev())
        .all(|(r, s)| r.iter().eq(s.iter().rev()))
}
fn parity(v: &[Q], odd: bool) -> bool {
    v.iter()
        .zip(v.iter().rev())
        .all(|(x, y)| if odd { x == &-y } else { x == y })
}
fn channel(n: usize, odd: bool, physical: bool) -> Mat {
    let mut b = vec![];
    for i in 0..n / 2 {
        let mut row = vec![Q::zero(); n];
        row[i] = Q::one();
        row[n - 1 - i] = int(if odd { -1 } else { 1 });
        b.push(row);
    }
    if !odd && n % 2 == 1 {
        b.push(eye(n)[n / 2].clone());
    }
    if physical {
        for &order in if odd { &[3, 5][..] } else { &[4][..] } {
            let moments: Vec<_> = (0..n)
                .map(|i| int(i as i64 - (n / 2) as i64).pow(order))
                .collect();
            if let Some(i) = b.iter().position(|v| !dot(v, &moments).is_zero()) {
                let pivot = b.remove(i);
                let d = dot(&pivot, &moments);
                for v in &mut b {
                    let t = dot(v, &moments) / &d;
                    for (x, y) in v.iter_mut().zip(&pivot) {
                        *x -= &t * y;
                    }
                }
            }
        }
    }
    b
}
fn checked_slice(n: usize, v: &V, odd: bool) -> Res<(Mat, String)> {
    let name = if odd { "odd" } else { "even" };
    if let Some(s) = v.as_str() {
        for kind in ["ambient", "physical"] {
            if s == format!("{kind}_{name}") {
                return Ok((channel(n, odd, kind == "physical"), kind.into()));
            }
        }
        return Err("wrong parity selector".into());
    }
    let b = basis(v, n)?;
    need(b.iter().all(|v| parity(v, odd)), "image has wrong parity")?;
    Ok((b, "image".into()))
}
fn projected(a: &Mat, h: &Mat, b: &Mat) -> V {
    if b.is_empty() {
        return json!({"dimension":0,"basis":[],"form":[],"metric":[]});
    }
    json!({"dimension":b.len(),"basis":wire(b),"form":wire(&congruence(a,b)),"metric":wire(&congruence(h,b))})
}
fn direction(a: &Mat, rows: &V, trial: &V, odd: bool) -> Res<V> {
    let n = a.len();
    let map = basis(rows, n)?;
    let v = vector(trial, map.len())?;
    let image = apply(&transpose(&map), &v);
    need(parity(&image, odd), "transport changed parity")?;
    let norm = dot(&image, &image);
    need(norm.is_positive(), "empty transport")?;
    Ok(
        json!({"norm_squared":norm.to_string(),"form":dot(&image,&apply(a,&image)).to_string(),
        "trial_norm_squared":dot(&v,&v).to_string(),"image":vec_json(&image)}),
    )
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let s = &g["source"];
    if s["kind"] == "synthetic_rank_one" {
        return rank_one(g, s, m);
    }
    exact(s, &["kind", "matrix", "level", "cutoff"])?;
    need(s["kind"] == "synthetic", "unsupported canonical source")?;
    let n = dim(&s["matrix"], m)?;
    need(
        n == 2 * count(&s["cutoff"], 1, 31)? + 1,
        "centered source shape",
    )?;
    count(&s["level"], 2, 2_000_000)?;
    let a = matrix(&s["matrix"], n)?;
    need(invariant(&a), "reflection does not preserve the form")?;
    let op = text(&g["op"])?;
    let mut w = json!({"source":digest(s),"reflection":"reversal"});
    if op == "project" {
        let h = matrix(&g["metric"], n)?;
        need(
            g["reflection"] == "reversal"
                && g["basis"] == "centered"
                && invariant(&h)
                && inertia(h.clone())[0] == n,
            "invalid reflection metric",
        )?;
        need(
            g["slices"] == "ambient" || g["slices"] == "physical",
            "unknown parity space",
        )?;
        let physical = g["slices"] == "physical";
        let e = channel(n, false, physical);
        let o = channel(n, true, physical);
        return answer(
            json!({"even":projected(&a,&h,&e),"odd":projected(&a,&h,&o),"residual":"0"}),
            w,
            "exact",
        );
    }
    need(
        g["scale"] == json!({"level":s["level"],"cutoff":s["cutoff"]}),
        "mismatched scale",
    )?;
    if op == "transport" {
        let (maps, trials) = (&g["maps"], &g["trials"]);
        for v in [maps, trials] {
            exact(v, &["even", "odd"])?;
        }
        exact(&g["error"], &["padding", "complement", "truncation"])?;
        for v in g["error"].as_object().unwrap().values() {
            need(!q(v)?.is_negative(), "negative error")?;
        }
        return answer(
            json!({"even":direction(&a,&maps["even"],&trials["even"],false)?,
            "odd":direction(&a,&maps["odd"],&trials["odd"],true)?,"costs":g["error"]}),
            w,
            "exact",
        );
    }
    let (e, space) = checked_slice(n, &g["even"], false)?;
    let (o, other) = checked_slice(n, &g["odd"], true)?;
    need(
        !e.is_empty() && !o.is_empty() && other == space,
        "both slices must be nonempty and of the same kind",
    )?;
    let (lo, hi) = interval(&g["tolerance"])?;
    need(!lo.is_negative(), "nonnegative tolerance required")?;
    // Exact congruence can certify a unit margin even when a crude
    // ambient row-sum bound loses all positivity on a small image.
    let mut image_lower = |b: &Mat| -> Res<Q> {
        let v = lower(&a, b)?;
        if space == "image" && v < int(1) {
            m.charge(b.len() * b.len() * (n + b.len()))?;
            let mut shifted = congruence(&a, b);
            add(&mut shifted, &(-int(1)), &congruence(&eye(n), b));
            if inertia(shifted)[1] == 0 {
                return Ok(int(1));
            }
        }
        Ok(v)
    };
    let l = image_lower(&e)? + &lo;
    let r = image_lower(&o)? + &lo;
    w["tolerance_upper"] = json!(hi.to_string());
    w["ranks"] = json!([e.len(), o.len()]);
    let lower = l.clone().min(r.clone());
    answer(
        json!({"even_margin":l.to_string(),"odd_margin":r.to_string(),"common_margin":lower.to_string(),
        "both":!lower.is_negative(),"space":space,"source_kind":"synthetic"}),
        w,
        if lower.is_negative() {
            "unresolved"
        } else {
            "exact"
        },
    )
}

// Algebraic compression of c I + rho 11^T. No projected dense matrix is
// necessary: the rank-one term is nonnegative on every physical kernel.
fn rank_one(g: &V, s: &V, m: &mut Meter) -> Res<Evaluation> {
    exact(s, &["kind", "level", "cutoff", "shift", "rho"])?;
    let r = count(&s["level"], 2, 400)?;
    let k = count(&s["cutoff"], 3, 21000)?;
    let (a, b) = range::ln(&int(r * r))?;
    need(
        a.pow(4).ceil() == int(k) && b.pow(4).ceil() == int(k),
        "stale aperture or cutoff",
    )?;
    let shift = q(&s["shift"])?;
    let rho = q(&s["rho"])?;
    need(!rho.is_negative(), "rank-one sign")?;
    let n = 2 * k + 1;
    m.charge(256 + n)?;
    let mut w = json!({"source":digest(s),"kernel_ranks":[1,2],"odd_minor":24,"ambient":n,"reflection":"reversal",
        "identity":"c*norm_squared+rho*sum_squared"});
    if g["op"] == "project" {
        need(
            g["basis"] == "centered"
                && g["metric"] == "identity"
                && g["slices"] == "physical"
                && g["reflection"] == "reversal",
            "projection convention",
        )?;
        return answer(
            json!({"even":{"dimension":k,"moments":[4]},"odd":{"dimension":k-2,"moments":[3,5]},"residual":"0"}),
            w,
            "exact",
        );
    }
    need(g["scale"] == json!({"level":r,"cutoff":k}), "source scale")?;
    if g["op"] == "transport" {
        need(
            g["maps"] == json!({"even":"physical_even","odd":"physical_odd"})
                && g["error"] == json!({"padding":"0","complement":"0","truncation":"0"}),
            "trial mapping or error",
        )?;
        exact(&g["trials"], &["even", "odd"])?;
        m.charge(n * 16)?;
        let mut out = json!({"costs":g["error"]});
        for (key, odd, orders) in [("even", false, &[4][..]), ("odd", true, &[3, 5][..])] {
            let v = vector(&g["trials"][key], n)?;
            let norm = dot(&v, &v);
            let sum = v.iter().cloned().sum::<Q>();
            need(
                norm.is_positive()
                    && parity(&v, odd)
                    && orders.iter().all(|p| {
                        v.iter()
                            .enumerate()
                            .map(|(i, x)| x * int(i as i64 - k as i64).pow(*p))
                            .sum::<Q>()
                            .is_zero()
                    }),
                "trial not in physical kernel",
            )?;
            out[key] = json!({"norm_squared":norm.to_string(),"form":(&shift*&norm+&rho*sum.pow(2)).to_string(),"sum":sum.to_string()});
        }
        return answer(out, w, "exact");
    }
    need(
        g["even"] == "physical_even" && g["odd"] == "physical_odd",
        "both channels required",
    )?;
    let (l, h) = interval(&g["tolerance"])?;
    need(!l.is_negative(), "negative tolerance")?;
    let value = &l + &shift;
    w["tolerance_upper"] = json!(h.to_string());
    let sign = !value.is_negative();
    answer(
        json!({"even_margin":value.to_string(),"odd_margin":value.to_string(),"common_margin":value.to_string(),
        "both":sign,"space":"physical","source_kind":s["kind"]}),
        w,
        if sign { "exact" } else { "unresolved" },
    )
}
