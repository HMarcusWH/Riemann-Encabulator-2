//! Meromorphic continuation for a finite exponential sum. The window
//! hypothesis is universally quantified and stays in the conclusion.
use super::*;
type C = (Q, Q);
fn point(a: &V) -> Res<C> {
    let p = array(a)?;
    need(p.len() == 2, "complex pair")?;
    Ok((q(&p[0])?, q(&p[1])?))
}
fn wire(x: &C) -> V {
    bounds(&x.0, &x.1)
}
fn conj(x: &C) -> C {
    (x.0.clone(), -&x.1)
}
fn distance(a: &C, b: &C) -> Q {
    (&a.0 - &b.0).pow(2) + (&a.1 - &b.1).pow(2)
}
pub(super) fn evaluate(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let tr = &g["transform"];
    exact(tr, &["terms", "shift", "kernel", "domain"])?;
    need(
        tr["kernel"] == "exp(-su)" && tr["domain"] == json!(["0", "infinity"]),
        "noncompact Laplace identity required",
    )?;
    let shift = q(&tr["shift"])?;
    let terms = array(&tr["terms"])?;
    need((1..=64).contains(&terms.len()), "finite exponential sum")?;
    m.charge(96 * terms.len() + terms.len() * terms.len())?;
    let mut poles = vec![];
    let mut norm = Q::zero();
    for t in terms {
        exact(t, &["exponent", "weight"])?;
        let mut z = point(&t["exponent"])?;
        let w = point(&t["weight"])?;
        z.0 -= &shift;
        need(
            (!w.0.is_zero() || !w.1.is_zero()) && !poles.iter().any(|(x, _)| x == &z),
            "combine repeated poles and delete zero residues",
        )?;
        norm += w.0.abs() + w.1.abs();
        poles.push((z, w));
    }
    let full: Vec<_> = poles
        .iter()
        .map(|(z, w)| json!({"pole":wire(z),"residue":wire(w)}))
        .collect();
    let mut proof =
        json!({"partial_fractions":full,"shift":tr["shift"],"domain":"Re(s)>max(rate-shift)"});
    if g["op"] == "landau" {
        let window = &g["window_rule"];
        exact(window, &["theta", "c", "L", "quantifiers", "majorant"])?;
        let theta = q(&window["theta"])? - &shift;
        let c = q(&window["c"])?;
        let l = q(&window["L"])?;
        need(
            theta > int(0)
                && theta < int(1)
                && c > int(0)
                && l > c
                && window["quantifiers"] == "every_eta>0,every_U0,exists_U>=U0"
                && window["majorant"] == "integrable_nonnegative_dominates",
            "window quantifiers, weight or width",
        )?;
        let mut right = vec![];
        let mut conflict = vec![];
        for (i, (z, w)) in poles.iter().enumerate() {
            need(
                z.0 <= int(2) && poles.contains(&(conj(z), conj(w))),
                "growth or real-valuedness",
            )?;
            if z.0 > int(0) {
                need(
                    !z.1.is_zero() || w.0 > int(0) && w.1.is_zero(),
                    "nonpositive residue at a real pole",
                )?;
                right.push(full[i].clone());
                if z.0 > theta {
                    conflict.push(wire(z))
                }
            }
        }
        need(
            g["pole_data"] == json!(right) && !conflict.is_empty(),
            "incomplete right half-plane divisor or no strict conflict",
        )?;
        need(
            g["growth"] == json!({"exponent":"2","bound":norm.to_string()}),
            "unverified growth majorant",
        )?;
        proof["theta"] = json!(theta.to_string());
        proof["delta"] = json!((l / c - int(1)).to_string());
        proof["measurable"] = json!("finite_exponential_sum");
        let obligations = json!([{"name":"WindowHypU","theta":theta.to_string(),"delta":proof["delta"],
          "source":tr,"bound":"integral_R_exp(-theta*u)<=exp(eta*U)","rule":window}]);
        return answer(
            json!({"implication":"incompatible_with_window","conflicting_poles":conflict,"obligations":obligations}),
            proof,
            "conditional",
        );
    }
    let detect = g["op"] == "detect";
    let domain = if detect {
        &g["neighborhood"]
    } else {
        &g["region"]
    };
    exact(domain, &["center", "radius"])?;
    let z = point(&domain["center"])?;
    let r = q(&domain["radius"])?;
    need(r > int(0), "positive radius")?;
    let mut residue = None;
    let mut gaps = vec![];
    for (x, w) in &poles {
        if detect && x == &z {
            residue = Some(w);
            continue;
        }
        let gap = distance(x, &z) - r.pow(2);
        need(gap > int(0), "disc intersects another singularity")?;
        gaps.push(gap.to_string());
    }
    proof["squared_gaps"] = json!(gaps);
    if detect {
        let w = residue.ok_or("no such pole")?;
        need(
            g["isolation"] == "all_denominators"
                && g["series"] == json!({"principal":[wire(w)],"radius":domain["radius"]}),
            "unmatched pole data",
        )?;
        answer(
            json!({"witness":{"pole":wire(&z),"residue":wire(w),"order":1}}),
            proof,
            "exact",
        )
    } else {
        need(
            g["coverage"] == json!(full) && g["hypotheses"] == "rational_extension",
            "full analytic coverage required",
        )?;
        answer(
            json!({"implication":"holomorphic_on_closed_disc","region":domain,"obligations":[]}),
            proof,
            "exact",
        )
    }
}
