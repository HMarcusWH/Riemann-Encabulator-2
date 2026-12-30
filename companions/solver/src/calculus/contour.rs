//! The original line and both stored verticals run upward. The top goes
//! left. The literal Mellin denominator is s(s-1), with the pole at one
//! counted to order two. A strip premise is never a measured constant.
use super::range::{add, enc, hi, ln, mul, pt, scale, sub, sym, I};
use super::*;

fn literal(v: &V) -> Res<Q> {
    exact(v, &["kind", "x", "kernel", "normalization"])?;
    need(
        v["kind"] == "-zeta'/zeta" && v["kernel"] == "s(s-1)" && v["normalization"] == "1/(2*pi*i)",
        "literal Perron normalization",
    )?;
    let x = q(&v["x"])?;
    need(x >= int(2) && x <= int(100000), "ramp argument")?;
    Ok(x)
}
fn power(x: &Q, e: &Q) -> Res<I> {
    let d = e
        .denom()
        .to_u32()
        .filter(|v| *v <= 128)
        .ok_or("denominator bound")?;
    let n = e
        .numer()
        .to_i32()
        .filter(|v| v.unsigned_abs() <= 256)
        .ok_or("power bound")?;
    let scaled = x.pow(n) * int(Z::one() << (d * 128) as usize);
    let z = scaled.floor().to_integer().nth_root(d);
    let up = usize::from(int(z.pow(d)) != scaled);
    Ok((
        frac(z.clone(), Z::one() << 128usize),
        frac(z + up, Z::one() << 128usize),
    ))
}
fn truncate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let x = literal(&g["integrand"])?;
    let c = q(&g["c"])?;
    let t = q(&g["height"])?;
    let d = &g["majorant"];
    exact(d, &["through", "beyond"])?;
    let n = count(&d["through"], 3, 100000)?;
    need(
        c > int(1)
            && c <= int(16)
            && t > int(0)
            && g["orientation"] == "up"
            && d["beyond"] == "log_integral",
        "line or tail",
    )?;
    m.charge(n + 256)?;
    let mut head = pt(int(0));
    for (a, p) in energy::events(n) {
        m.charge(192)?;
        head = add(head, mul(ln(&int(p))?, power(&int(a), &(-&c))?))
    }
    let inv = (&c - int(1)).recip();
    let omitted = mul(
        power(&int(n), &(int(1) - &c))?,
        add(scale(ln(&int(n))?, inv.clone()), pt(inv.pow(2))),
    );
    let dc = hi(&(&head.1 + &omitted.1));
    // pi > 3, by the inscribed regular hexagon.
    let budget = hi(&(power(&x, &c)?.1 * &dc / (int(3) * t)));
    let (p, r) = arithmetic::ramp(&x, m)?;
    let interval = add(p.clone(), sym(budget.clone()));
    answer(
        json!({"segments":{"original_up":enc(&interval)},"tail":budget.to_string(),"ramp":enc(&p),
        "double":x.to_string(),"residue":enc(&r),"centered":enc(&sub(p,r))}),
        json!({"head":enc(&head),"omitted":hi(&omitted.1).to_string(),"D_c":dc.to_string(),
        "pi_lower":"3","kernel":"s(s-1)","sides":2}),
        "enclosed",
    )
}
fn shift(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let rect = &g["contour"];
    let f = &g["integrand"];
    let ts = &g["tails"];
    exact(rect, &["real", "imag", "edges"])?;
    let (a, b) = interval(&rect["real"])?;
    let (c, d) = interval(&rect["imag"])?;
    need(
        a < b
            && c < d
            && rect["edges"] == json!(["right_up", "top_left", "minus_left_up", "bottom_right"]),
        "rectangle orientation",
    )?;
    exact(ts, &["right", "left", "top", "bottom"])?;
    let mut costs = vec![];
    for key in ["right", "top", "left", "bottom"] {
        let t = q(&ts[key])?;
        need(!t.is_negative(), "segment budget")?;
        costs.push(t)
    }
    let one = f["kind"] == "simple";
    let (x, y, r, pole, order) = if one {
        exact(f, &["kind", "pole", "residue", "normalization"])?;
        let p = array(&f["pole"])?;
        need(
            p.len() == 2
                && f["normalization"] == "1/(2*pi*i)"
                && g["regularity"] == "rational_complete",
            "simple pole model",
        )?;
        let w = q(&f["residue"])?;
        need(!w.is_zero(), "zero residue")?;
        (q(&p[0])?, q(&p[1])?, pt(w), f["pole"].clone(), 1)
    } else {
        let u = literal(f)?;
        need(
            a > int(0)
                && a < int(1)
                && b > int(1)
                && c < int(0)
                && d > int(0)
                && g["regularity"] == "conditional_zeta_nonzero_on_rectangle_except_1",
            "strip coverage",
        )?;
        let (_, v) = arithmetic::ramp(&u, m)?;
        (int(1), int(0), v, json!(["1", "0"]), 2)
    };
    need(
        g["singularities"] == json!([{"pole":pole,"order":order}]),
        "incomplete singularity inventory",
    )?;
    let on = (x == a || x == b) && c <= y && y <= d || (y == c || y == d) && a <= x && x <= b;
    if on {
        return answer(
            json!({"residues":null,"errors":null,"reason":"singularity_on_boundary"}),
            json!({"pole":pole}),
            "unresolved",
        );
    }
    let inside = a < x && x < b && c < y && y < d;
    let v = if inside { r.clone() } else { pt(int(0)) };
    let mut proof =
        json!({"inside":inside,"orientation":rect["edges"],"order":order,"local_residue":enc(&r)});
    let mut claim = json!({"residues":enc(&v),"errors":ts,"total":costs.iter().cloned().sum::<Q>().to_string(),"identity":"right+top-left+bottom"});
    if one {
        // A complete rational circuit has an exact normalized integral.
        // No segment estimates have been substituted for that integral.
        need(
            costs.iter().all(Q::is_zero),
            "unneeded truncation in exact circuit",
        )?;
        proof["winding"] = json!(usize::from(inside));
        answer(claim, proof, "exact")
    } else {
        claim["obligations"] = json!([{"name":"nonvanishing_away_from_one","rectangle":rect},
            {"name":"proved_segment_budgets","integrand":f,"contour":rect,"amounts":ts}]);
        answer(claim, proof, "conditional")
    }
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    m.charge(128)?;
    match text(&g["op"])? {
        "truncate" => truncate(g, m),
        "shift" => shift(g, m),
        _ => {
            let _ = literal(&g["integrand"])?;
            let b = q(&g["beta"])?;
            let s = q(&g["sigma"])?;
            need(
                b >= frac(1, 2)
                    && b < s
                    && s < int(1)
                    && g["zero_free"]
                        == json!({"region":"Re(s)>beta_except_1","beta":g["beta"],"source":"hypothesis"})
                    && g["growth"] == "fixed_strip_log_derivative",
                "fixed strip hypotheses",
            )?;
            let ob = json!([{"name":"zeta_nonzero","premise":g["zero_free"]},{"name":"fixed_strip_log_derivative","sigma":g["sigma"],"beta":g["beta"]}]);
            answer(
                json!({"envelope":{"lhs":"abs(G(x))","direction":"<=","exponent":g["sigma"],"constant":"exists_C(beta,sigma)","onset":"2"},"obligations":ob}),
                json!({"kernel":"s(s-1)","gap":(s-b).to_string(),"coefficient":"existential"}),
                "conditional",
            )
        }
    }
}
