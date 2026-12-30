//! Joint receivers reconstruct the actual window once. A synthetic identity
//! covers both physical kernels but can never supply the canonical source.
use super::*;

fn finite(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let progression = g["op"] == "progression";
    let (begin, end, stride, tests) = if progression {
        let start = count(&g["origin"], 0, 2_000_000)?;
        let step = count(&g["stride"], 1, 2_000_000)?;
        let suppliers = array(&g["suppliers"])?;
        need(
            !suppliers.is_empty() && suppliers.len() <= 64,
            "no common supplier",
        )?;
        for t in suppliers {
            exact(t, &["origin", "stride"])?;
            let o = count(&t["origin"], 0, start)?;
            let s = count(&t["stride"], 1, step)?;
            need(
                (start - o) % s == 0 && step % s == 0,
                "unlinked cofinal progressions",
            )?;
        }
        (start, None, step, array(&g["thresholds"])?)
    } else {
        let s = &g["selection"];
        exact(s, &["start", "end"])?;
        let start = count(&s["start"], 2, 2_000_000)?;
        let end = count(&s["end"], start, 2_000_000)?;
        need(
            g["scale"] == "cubic" && g["parents"] == json!({"Y":"r^2","X":"r^3"}),
            "incompatible variables",
        )?;
        (start, Some(end as u128), 1, array(&g["predicates"])?)
    };
    need((1..=64).contains(&tests.len()), "predicate count")?;
    m.charge(tests.len() * 64)?;
    // A strict u64 onset may equal 2^64. Only an explicit selection
    // has an end. A cofinal arithmetic progression is solved in closed form.
    let begin = begin as u128;
    let stride = stride as u128;
    let mut lower = begin;
    let mut onsets = vec![];
    for t in tests {
        exact(t, &["variable", "relation", "threshold"])?;
        let degree = match text(&t["variable"])? {
            "r" => 1,
            "Y" => 2,
            "X" => 3,
            _ => return Err("selection variable".into()),
        };
        let bound = t["threshold"].as_u64().ok_or("integer onset")?;
        let target = match text(&t["relation"])? {
            ">" => Z::from(bound) + Z::one(),
            ">=" => Z::from(bound),
            _ => return Err("threshold direction".into()),
        };
        let r = target.nth_root(degree);
        let hit = r.to_u128().ok_or("capacity")? + u128::from(r.pow(degree) < target);
        lower = lower.max(hit);
        onsets.push(hit);
    }
    let hit = if end.is_some_and(|upper| lower > upper) {
        None
    } else {
        let steps = (lower - begin).div_ceil(stride);
        let next = steps
            .checked_mul(stride)
            .and_then(|d| begin.checked_add(d))
            .ok_or("capacity")?;
        Some(next).filter(|n| end.is_none_or(|upper| *n <= upper))
    };
    answer(
        json!({"hit":hit,"checks":onsets,"found":hit.is_some()}),
        json!({"lower":lower,"stride":stride,"origin":begin}),
        "exact",
    )
}
fn small_power(x: &Q) -> Res<(i32, i32)> {
    need(
        x.is_positive() && x.numer().bits() <= 8 && x.denom().bits() <= 8,
        "bounded positive exponent",
    )?;
    Ok((x.numer().to_i32().unwrap(), x.denom().to_i32().unwrap()))
}
fn root_ratio(v: &Q, y: usize, a: i32, b: i32, up: bool) -> Q {
    let t = int(Z::one() << 96usize);
    let z = (v * &t).pow(b) / int(y).pow(a);
    let r = z.floor().to_integer().nth_root(b as u32);
    let pad = usize::from(up && int(r.pow(b as u32)) != z);
    int(r + pad) / t
}
fn c1(g: &V, window: &V, e: &V, positive: &V, m: &mut Meter) -> Res<(V, V)> {
    let (y, _) = energy::window(window)?;
    let n = count(&g["n"], 1, 1000000)?;
    let delta = q(&g["delta"])?;
    let (a, b) = small_power(&delta)?;
    let pair = &g["pair"];
    need(
        g["energy"] == "positive_part" && g["scale"] == *window,
        "wrong comparison energy",
    )?;
    let (lo, hi) = range::ln(&int(y))?;
    let k = lo.pow(4).ceil().to_integer().to_usize().ok_or("cutoff")?;
    need(
        hi.pow(4).ceil() == int(k) && (lo >= int(n + 2)) == (hi >= int(n + 2)),
        "uncertain cutoff or aperture",
    )?;
    let mut checks = json!({"aperture":lo>=int(n+2)});
    let (pl, ph) = interval(positive)?;
    let (fl, fh) = interval(e)?;
    need(pl >= int(0) && pl <= fl && ph <= fh, "energy dominance")?;
    m.charge(16 * (a + b) as usize + 128)?;
    let tol = (
        root_ratio(&pl, y, a, b, false),
        root_ratio(&ph, y, a, b, true),
    );
    checks["ratio"] = json!((&ph * int(n)).pow(b) <= int(y).pow(a));
    let t = (&delta / int(12)).min(frac(1, 8));
    let mut proof = json!({"Y":y,"cutoff":k,"t":t.to_string(),"delta_minus_3t":(&delta-int(3)*t).to_string(),
        "tolerance":bounds(&tol.0,&tol.1),"positive":positive,"full":e});
    let rank_one = pair["kind"] == "synthetic_rank_one";
    let shift = if rank_one {
        exact(
            pair,
            &[
                "kind", "cutoff", "even", "odd", "metric", "level", "shift", "rho",
            ],
        )?;
        need(q(&pair["rho"])? >= int(0), "negative rank-one weight")?;
        q(&pair["shift"])?
    } else {
        exact(pair, &["kind", "cutoff", "even", "odd", "metric", "level"])?;
        int(1)
    };
    need(
        pair["level"] == window["level"] && pair["cutoff"] == k && pair["metric"] == "euclidean",
        "source mismatch",
    )?;
    let mut margins = json!({"even":null,"odd":null,"common":null});
    let supplied = rank_one || pair["kind"] == "synthetic_identity";
    need(
        supplied || pair["kind"] == "canonical_unproved",
        "unregistered source",
    )?;
    for (name, expected) in [("even", "moment_4"), ("odd", "moments_3_5")] {
        let v = &pair[name];
        need(*v == expected || v.is_null(), "changed parity slice")?;
        checks[name] = json!(supplied && *v == expected && k > 2 && &shift + &tol.0 >= int(0));
        if checks[name] == true {
            margins[name] = json!((&shift + &tol.0).to_string())
        }
    }
    // The rank-one even constraint is detected at 1. The odd minor on
    // columns 1,2 has determinant 2^5-2^3, nonzero for K>=2.
    proof["physical_dimensions"] = json!([k, k.saturating_sub(2)]);
    if k >= 2 {
        proof["odd_minor"] = json!(24)
    }
    let paired = checks["even"] == true && checks["odd"] == true;
    if paired {
        margins["common"] = margins["even"].clone()
    }
    let ok = paired && checks["aperture"] == true && checks["ratio"] == true;
    let mut open = vec![];
    if !paired {
        open.push("complete_physical_slices")
    }
    if supplied {
        open.push("canonical_source")
    }
    Ok((
        json!({"checks":checks,"margins":margins,"open_obligations":open,"qualified":ok,"source_kind":pair["kind"]}),
        proof,
    ))
}
fn s5(g: &V, window: &V, e: &V, m: &mut Meter) -> Res<(V, V)> {
    let (_, x) = energy::window(window)?;
    let eps = q(&g["epsilon"])?;
    let (a, b) = small_power(&eps)?;
    let proof = &g["quotient"];
    exact(proof, &["method", "order", "energy", "upper"])?;
    let upper = q(&proof["upper"])?;
    need(
        g["scale"] == *window
            && !upper.is_negative()
            && proof["order"] == 1
            && proof["energy"] == "full"
            && g["predicates"] == json!(["q", "1+q"]),
        "unproved or inappropriate quotient upper",
    )?;
    let (bound, mut w) = green::quotient(window, e, text(&proof["method"])?, m)?;
    need(upper >= bound, "claimed quotient upper too small")?;
    m.charge(16 * (a + b) as usize)?;
    let qok = upper.pow(b) <= int(x).pow(a);
    let plus = (int(1) + &upper).pow(b) <= int(x).pow(a);
    w["epsilon_num"] = json!(a);
    w["epsilon_den"] = json!(b);
    w["certified_upper"] = json!(bound.to_string());
    let open = if plus {
        json!([])
    } else {
        json!(["sharper_quotient_upper"])
    };
    Ok((
        json!({"checks":{"q":qok,"one_plus_q":plus},"open_obligations":open,"qualified":plus,"upper":upper.to_string()}),
        w,
    ))
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let op = text(&g["op"])?;
    if op == "finite" || op == "progression" {
        return finite(g, m);
    }
    let window = &g["scale"];
    let (y, x) = energy::window(window)?;
    let r = count(&window["level"], 2, 400)?;
    need(
        g["parents"]
            == json!({"window":window,"formula":"literalG-v1","measure":"dx/x^2","mode":"reconstruct"}),
        "unbound source or window",
    )?;
    let combined = op == "combined";
    let (c, s) = if combined {
        let sel = &g["selection"];
        exact(sel, &["origin", "stride", "thresholds", "suppliers"])?;
        let mut selection = sel.clone();
        selection["op"] = json!("progression");
        let (hit, _) = finite(&selection, m)?;
        need(hit["hit"] == r, "selection and window differ")?;
        let c = &g["c1"];
        let s = &g["s5"];
        exact(c, &["scale", "energy", "pair", "delta", "n"])?;
        exact(s, &["scale", "quotient", "epsilon", "predicates"])?;
        need(
            c["scale"] == *window && s["scale"] == *window,
            "unlinked witness windows",
        )?;
        (c, s)
    } else {
        (g, g)
    };
    let energy = energy::integrate(window, m)?;
    let e = energy::pair(&energy.full);
    let p = energy::pair(&energy.positive);
    let mut w = json!({"window":window,"full":e,"positive":p,"cells":energy.cells});
    let out = if combined {
        let (a, wa) = c1(c, window, &e, &p, m)?;
        let (b, wb) = s5(s, window, &e, m)?;
        let t = q(&wa["t"])?;
        let eta = t.min(q(&s["epsilon"])?);
        let (num, den) = small_power(&eta)?;
        let bound = interval(&e)?.1.pow(den) <= int(y).pow(num);
        let ok = bound && a["qualified"] == true && b["qualified"] == true;
        let mut open = array(&a["open_obligations"])?.to_vec();
        open.extend_from_slice(array(&b["open_obligations"])?);
        if !bound {
            open.push(json!("common_energy_bound"))
        }
        w["c1"] = wa;
        w["s5"] = wb;
        w["eta"] = json!(eta.to_string());
        json!({"hit":r,"X":x,"checks":{"c1":a["qualified"],"s5":b["qualified"],"common_energy":bound},
            "source_kind":a["source_kind"],"qualified":ok,"open_obligations":open})
    } else {
        let (v, details) = if op == "c1" {
            c1(c, window, &e, &p, m)?
        } else {
            s5(s, window, &e, m)?
        };
        w[op] = details;
        v
    };
    let unresolved = op != "s5" && out["qualified"] == false;
    answer(out, w, if unresolved { "unresolved" } else { "enclosed" })
}
