//! Finite suppliers, exact energy models, declared proof ancestry and fixture coverage.
//! Every positive answer is confined to its supplied family or finite model.
use crate::Meter;
use num_bigint::BigInt as Z;
use num_rational::BigRational as Q;
use num_traits::{One, Signed, Zero};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};

mod energy;
mod graph;

type Response = Result<Value, String>;

fn require(ok: bool, reason: &str) -> Result<(), String> {
    if ok {
        Ok(())
    } else {
        Err(reason.into())
    }
}

fn object(v: &Value, fields: &[&str]) -> Result<(), String> {
    let obj = v.as_object().ok_or("object expected")?;
    require(
        obj.len() == fields.len() && fields.iter().all(|k| obj.contains_key(*k)),
        "missing or unexpected field",
    )
}

fn array(v: &Value, min: usize, max: usize) -> Result<&[Value], String> {
    let a = v.as_array().ok_or("array expected")?;
    require(
        (min..=max).contains(&a.len()),
        "array outside supported bounds",
    )?;
    Ok(a)
}

fn name(v: &Value) -> Result<&str, String> {
    let s = v.as_str().ok_or("identifier expected")?;
    require(
        (1..=192).contains(&s.len())
            && s.bytes()
                .all(|x| x.is_ascii_alphanumeric() || b"._-/".contains(&x)),
        "invalid identifier",
    )?;
    Ok(s)
}

fn index(v: &Value, min: usize, max: usize) -> Result<usize, String> {
    let n = usize::try_from(v.as_u64().ok_or("natural integer expected")?)
        .map_err(|_| "index overflow")?;
    require((min..=max).contains(&n), "integer outside supported bounds")?;
    Ok(n)
}

fn rational(v: &Value) -> Result<Q, String> {
    let s = v.as_str().ok_or("rational string expected")?;
    require(
        (1..=96).contains(&s.len()) && s.bytes().all(|c| c.is_ascii_digit() || b"-/".contains(&c)),
        "invalid rational syntax",
    )?;
    let q = s.parse::<Q>().map_err(|_| "invalid rational")?;
    require(q.to_string() == s, "noncanonical rational")?;
    Ok(q)
}

fn response(route: &str, scope: &str, conclusion: Value, proof: Value) -> Value {
    json!({"route":route,"scope":scope,"conclusion":conclusion,"proof":proof})
}

fn digest(data: &[u8]) -> String {
    format!("{:x}", Sha256::digest(data))
}

const MAX_SCALE: usize = 1_000_000_000;

// The receivers test supplied finite observations only. They do not prove
// either analytic supplier and neither one calls the other.
fn receiver(r: &Value, common: usize, meter: &mut Meter) -> Response {
    meter.charge(128)?;
    require(meter.max_bits >= 2048, "budget")?;
    match r["kind"].as_str() {
        Some("S5") => {
            object(
                r,
                &["kind", "horizon", "epsilon_num", "epsilon_den", "growth"],
            )?;
            require(
                index(&r["horizon"], 81, 2 * MAX_SCALE)? == common,
                "S5 requires the same admissible horizon",
            )?;
            let a = index(&r["epsilon_num"], 1, 64)?;
            let b = index(&r["epsilon_den"], 1, 64)?;
            let y = Z::from(index(&r["growth"], 0, MAX_SCALE)?);
            let ceiling = Z::from(common).pow(a as u32);
            // The log inequality is equivalent to (1+y)^b <= X^a for X>1.
            Ok(json!({"type":"S5","absolute":y.pow(b as u32)<=ceiling,
                "contraction":(y+1u32).pow(b as u32)<=ceiling}))
        }
        Some("C1") => {
            object(r, &["kind", "n", "delta", "even", "odd"])?;
            let n = index(&r["n"], 1, 8190)?;
            require(
                (n + 2..=8192).contains(&common),
                "C1 onset or aperture outside range",
            )?;
            let delta = rational(&r["delta"])?;
            let t = (&delta / Z::from(12)).min(Q::new(1.into(), 8.into()));
            let margin = delta - &t * Z::from(3);
            require(
                t.is_positive() && margin.is_positive(),
                "nonpositive parity margin",
            )?;
            let tolerance = Q::new(1.into(), n.into());
            let mut ok = true;
            for k in ["even", "odd"] {
                let p = &r[k];
                object(p, &["aperture", "cutoff", "error"])?;
                require(
                    p["aperture"].as_u64() == Some(common as u64)
                        && p["cutoff"].as_u64() == Some((common as u64).pow(4)),
                    "C1 aperture or quartic cutoff mismatch",
                )?;
                let e = rational(&p["error"])?;
                require(!e.is_negative(), "negative error")?;
                ok &= e <= tolerance;
            }
            Ok(
                json!({"type":"C1","both":ok,"exponent":t.to_string(),"margin":margin.to_string(),"tolerance":tolerance.to_string()}),
            )
        }
        Some("shared_window") => {
            object(
                r,
                &["kind", "level", "epsilon", "delta", "n", "full", "positive"],
            )?;
            require(
                index(&r["level"], 2, 1_000_000)? == common,
                "different window",
            )?;
            require(meter.max_bits >= 24576, "budget")?;
            meter.charge(4096)?;
            let n = index(&r["n"], 1, 64)?;
            let delta = rational(&r["delta"])?;
            let t = (&delta / Z::from(12)).min(Q::new(1.into(), 8.into()));
            let eta = rational(&r["epsilon"])?.min(t.clone());
            require(eta.is_positive(), "positive common exponent required")?;
            let den = u32::try_from(eta.denom()).map_err(|_| "exponent out of range")?;
            require(den <= 64, "exponent out of range")?;
            let num = u32::try_from(eta.numer()).map_err(|_| "exponent out of range")?;
            let y = (common as u64).pow(2);
            let x = y * common as u64;
            // 2/3 < log(2) < 7/10, so these integer comparisons suffice for
            // X/log^2(X) >= Y and log Y >= n+2 at the same window.
            let u = (x.ilog2() + 1) as usize;
            require(100 * common >= 49 * u * u, "unverified S5 subwindow")?;
            require(2 * y.ilog2() as usize >= 3 * (n + 2), "unverified C1 onset")?;
            let full = rational(&r["full"])?;
            let positive = rational(&r["positive"])?;
            require(
                Q::zero() <= positive && positive <= full,
                "positive-part domination failed",
            )?;
            require(
                full.numer().pow(den) <= Z::from(y).pow(num) * full.denom().pow(den),
                "supplied full energy exceeds common power",
            )?;
            Ok(json!({"type":"conditional_window","Y":y,"X":x,
                "exponent":eta.to_string(),"margin":(delta - t * Z::from(3)).to_string(),
                "subwindow_contained":true,"positive_le_full":true,"full_le_power":true,
                "obligations":["literal_energy_identification","cofinal_one_sided_cross_bound",
                    "S5_transport","C1_both_parity_comparison"]}))
        }
        _ => Err("unsupported receiver".into()),
    }
}

// A frequent event is specified by a nonempty arithmetic progression.
// Eventual claims are the literal tails, not names of abstract predicates.
fn joint(goal: &Value, meter: &mut Meter) -> Response {
    let mut keys = vec![
        "kind",
        "format",
        "family",
        "frequent",
        "eventual",
        "threshold",
    ];
    if goal.get("receiver").is_some() {
        keys.push("receiver");
    }
    object(goal, &keys)?;
    let family = name(&goal["family"])?;
    let event = &goal["frequent"];
    object(event, &["family", "origin", "stride"])?;
    require(
        name(&event["family"])? == family,
        "different frequent family",
    )?;
    let origin = index(&event["origin"], 0, MAX_SCALE)?;
    let stride = index(&event["stride"], 1, MAX_SCALE)?;
    let mut lower = index(&goal["threshold"], 0, MAX_SCALE)?;
    let mut ids = BTreeSet::new();
    let tails = array(&goal["eventual"], 1, 128)?;
    meter.charge(tails.len() + 1)?;
    require(meter.max_bits >= 32, "budget")?;
    for tail in tails {
        object(tail, &["id", "family", "from"])?;
        require(
            name(&tail["family"])? == family && ids.insert(name(&tail["id"])?),
            "mismatched or duplicate tail",
        )?;
        lower = lower.max(index(&tail["from"], 0, MAX_SCALE)?);
    }
    let n = lower.saturating_sub(origin).div_ceil(stride);
    let common = origin + n * stride;
    let mut conclusion = json!({"type":"joint_witness","family":family,"first":common,"tails":ids});
    if let Some(r) = goal.get("receiver") {
        if r["kind"] == "shared_window" {
            require(
                ids == BTreeSet::from(["S5", "C1"]),
                "expected both window onsets",
            )?;
        }
        conclusion["receiver"] = receiver(r, common, meter)?;
    }
    Ok(response(
        "frequent_eventual",
        "progression_tail",
        conclusion,
        json!({"onset":lower,"progression_index":n,"step":stride}),
    ))
}

// A checked local implication. No numerical experiment certifies an arithmetic supplier.
fn compare(goal: &Value, meter: &mut Meter) -> Response {
    object(
        goal,
        &[
            "kind",
            "format",
            "failure",
            "context",
            "selector",
            "prices",
            "admissibility",
            "upper",
            "lower",
            "excess",
        ],
    )?;
    meter.charge(96)?;
    require(meter.max_bits >= 2048, "budget")?;
    let context = &goal["context"];
    object(
        context,
        &[
            "family",
            "field",
            "normality",
            "digit_prime",
            "scale",
            "automorphism",
        ],
    )?;
    for k in ["family", "field", "normality", "scale", "automorphism"] {
        name(&context[k])?;
    }
    let q = index(&context["digit_prime"], 1_000_000, MAX_SCALE)?;
    meter.charge(q.isqrt())?;
    require(
        !(2..=q.isqrt()).any(|i| q % i == 0),
        "digit prime is composite",
    )?;
    let selector = &goal["selector"];
    object(selector, &["threshold", "displacement"])?;
    let t = rational(&selector["threshold"])?;
    require(
        t > Q::zero() && rational(&selector["displacement"])? > t,
        "need strict positive threshold crossing",
    )?;
    let p = &goal["prices"];
    let c = &goal["admissibility"];
    let u = &goal["upper"];
    let l = &goal["lower"];
    let e = &goal["excess"];
    object(p, &["H", "J"])?;
    name(&p["H"])?;
    name(&p["J"])?;
    object(c, &["prices", "class"])?;
    let class = name(&c["class"])?;
    require(c["prices"] == *p, "admissibility must use the fixed prices")?;
    object(u, &["context", "prices", "class", "from", "cap"])?;
    object(l, &["context", "prices", "class", "from", "request"])?;
    object(e, &["context", "origin", "stride"])?;
    require(
        [u, l, e].iter().all(|r| r["context"] == *context),
        "context changed",
    )?;
    require(
        [u, l]
            .iter()
            .all(|r| r["prices"] == *p && r["class"] == *class),
        "prices or class changed",
    )?;
    let cap = rational(&u["cap"])?;
    let demand = rational(&l["request"])?;
    require(demand == &cap + Q::one(), "lower request must equal B(C)+1")?;
    let origin = index(&e["origin"], 0, MAX_SCALE)?;
    let step = index(&e["stride"], 1, MAX_SCALE)?;
    let onset = index(&u["from"], 0, MAX_SCALE)?.max(index(&l["from"], 0, MAX_SCALE)?);
    let first = origin + onset.saturating_sub(origin).div_ceil(step) * step;
    let branch = name(&goal["failure"])?;
    Ok(response(
        "gain_contradiction",
        "conditional_comparison",
        json!({"type":"branch_implication","branch":branch,"bounds_incompatible":true,"scale":first}),
        json!({"order":["prices","admissibility","cap","request","common_scale"],
            "context":context,"class":class,"upper":cap.to_string(),"lower":demand.to_string(),
            "hypotheses":["fixed_field_data","failure_supplies_progression","upper_on_admissible_excess","lower_builds_admissible"]}),
    ))
}

/// Derive a deterministic certificate on the named finite model.
pub fn solve(goal: &Value, budget: &mut Meter) -> Response {
    require(
        goal["format"] == "encabulator/solver-goal-v1",
        "wrong solver format",
    )?;
    match goal["kind"].as_str() {
        Some("witness.joint") => joint(goal, budget),
        Some("witness.compare") => compare(goal, budget),
        Some("proof.lineage") => graph::lineage(goal, budget),
        Some("energy.signed_window") => energy::window(goal, budget),
        Some("energy.prefix") => energy::prefix(goal, budget),
        Some("audit.coverage") => graph::coverage(goal, budget),
        _ => Err("unsupported Zeta or audit goal".into()),
    }
}

/// Fresh deterministic Rust replay. The Python checker uses separate algorithms.
pub fn check(goal: &Value, result: &Value, budget: &mut Meter) -> Result<(), String> {
    let expected = solve(goal, budget)?;
    require(*result == expected, "Zeta or coverage certificate mismatch")
}
