//! Finite calculus providers. The data table authorizes shapes, never answers.
//! Both phases reserve work on the caller's ledger and bind the original input.
use crate::{
    api::{array, exact},
    digest, Meter, Res,
};
use num_bigint::BigInt as Z;
use num_rational::BigRational as Q;
use num_traits::{One, Signed, ToPrimitive, Zero};
use serde_json::{json, Value as V};
use std::sync::OnceLock;

mod arithmetic;
mod contour;
mod energy;
mod green;
mod matrix;
mod moment;
mod obstruction;
mod operator;
mod pair;
mod projection;
mod range;
mod scale;
mod series;
mod transform;
mod witness;

/// The expanded common-window plan reserves space for the actual
/// centered basis. Require agreement of both logarithm endpoints.
pub(crate) fn window_dimension(r: usize) -> Res<usize> {
    need((5..=400).contains(&r), "invalid common level")?;
    let (a, b) = scale::log(&int(r), 96)?;
    let cutoff = |x: Q| (x * int(2)).pow(4).ceil().to_integer();
    let k = cutoff(a);
    need(k == cutoff(b), "ambiguous common cutoff")?;
    let k = k.to_usize().ok_or("spectral dimension")?;
    need(k <= 21_000, "spectral dimension")?;
    Ok(2 * k + 1)
}

pub fn contracts() -> &'static V {
    static DATA: OnceLock<V> = OnceLock::new();
    DATA.get_or_init(|| {
        serde_json::from_str(include_str!("../data/calculus.json")).expect("calculus contracts")
    })
}

fn need(ok: bool, message: &str) -> Res<()> {
    if ok {
        Ok(())
    } else {
        Err(message.into())
    }
}
fn text(v: &V) -> Res<&str> {
    v.as_str().ok_or_else(|| "expected text".into())
}
fn count(v: &V, lo: usize, hi: usize) -> Res<usize> {
    v.as_u64()
        .and_then(|n| usize::try_from(n).ok())
        .filter(|n| (lo..=hi).contains(n))
        .ok_or_else(|| format!("integer outside {lo}..{hi}"))
}
fn int(n: impl Into<Z>) -> Q {
    Q::from_integer(n.into())
}
fn frac(n: impl Into<Z>, d: impl Into<Z>) -> Q {
    Q::new(n.into(), d.into())
}
fn fixed(x: &Q) -> Option<enc_real::Rational128> {
    enc_real::Rational128::new(x.numer().to_i128()?, x.denom().to_i128()?).ok()
}

fn widen(x: enc_real::Rational128) -> Q {
    frac(x.numerator(), x.denominator())
}

pub(crate) fn rational_value(v: &V) -> bool {
    q(v).is_ok()
}
fn q(v: &V) -> Res<Q> {
    let s = text(v)?;
    need(
        !s.is_empty() && s.len() <= 2050,
        "bounded rational string required",
    )?;
    let x = s.parse::<Q>().map_err(|_| "invalid rational")?;
    need(x.to_string() == s, "coefficient must be a reduced rational")?;
    Ok(x)
}
fn interval(v: &V) -> Res<(Q, Q)> {
    let pair = array(v)?;
    need(pair.len() == 2, "two endpoints required")?;
    let (a, b) = (q(&pair[0])?, q(&pair[1])?);
    need(a <= b, "reversed endpoints")?;
    Ok((a, b))
}
fn bounds(a: &Q, b: &Q) -> V {
    json!([a.to_string(), b.to_string()])
}
fn dyadic(lo: &Q, hi: &Q, bits: usize) -> V {
    let t = int(Z::one() << bits);
    bounds(&((lo * &t).floor() / &t), &((hi * &t).ceil() / &t))
}
fn check_width(v: &V, bits: usize) -> Res<()> {
    match v {
        V::Array(a) => {
            for x in a {
                check_width(x, bits)?
            }
        }
        V::Object(o) => {
            for x in o.values() {
                check_width(x, bits)?
            }
        }
        V::Number(n) => {
            let x = n
                .as_u128()
                .or_else(|| n.as_i64().map(|z| u128::from(z.unsigned_abs())))
                .ok_or("integer required")?;
            need((128 - x.leading_zeros()) as usize <= bits, "capacity")?;
        }
        V::String(s) => {
            need(s.len() <= 2050, "token too long")?;
            if !s.is_empty()
                && s.bytes()
                    .all(|c| c.is_ascii_digit() || c == b'-' || c == b'/')
            {
                let x = q(v)?;
                need(
                    x.numer().bits().max(x.denom().bits()) <= bits as u64,
                    "capacity",
                )?;
            }
        }
        _ => (),
    }
    Ok(())
}
pub(crate) fn spec(g: &V) -> Res<&'static V> {
    let entry = &contracts()["operations"][text(&g["kind"])?];
    let variant = &entry["variants"][text(&g["op"])?];
    let mut fields = vec!["format", "kind", "op"];
    for field in array(&variant["inputs"])? {
        fields.push(text(field)?);
    }
    exact(g, &fields)?;
    need(
        g["format"] == "encabulator/solver-goal-v1",
        "unknown goal format",
    )?;
    if let Some(p) = g.get("precision_bits") {
        count(p, 1, 65536)?;
    }
    Ok(entry)
}
fn size(v: &V) -> usize {
    serde_json::to_vec(v).expect("JSON").len()
}
fn price(g: &V, bits: usize) -> Res<usize> {
    let p = g
        .get("precision_bits")
        .map_or(Ok(0), |n| count(n, 1, 65536))?;
    need(p <= 512 && p <= bits, "capacity")?;
    // Reserve series terms, a precision-dependent limb cost and the input scan.
    Ok(16 + size(g).div_ceil(64) + p * 4 * p.div_ceil(64))
}
type Evaluation = (V, V);
fn answer(mut conclusion: V, witness: V, assessment: &str) -> Res<Evaluation> {
    conclusion["assessment"] = json!(assessment);
    Ok((conclusion, witness))
}
fn evaluate(g: &V, m: &mut Meter) -> Res<V> {
    let s = spec(g)?;
    let start = m.remaining();
    m.charge(price(g, m.max_bits)?)?;
    check_width(g, m.max_bits)?;
    let (mut c, witness) = match text(&g["kind"])? {
        "scale.certify" => scale::evaluate(g, m)?,
        "energy.literal_window" => energy::evaluate(g, m)?,
        "energy.moment" => moment::evaluate(g, m)?,
        "growth.bound" => moment::growth(g, m)?,
        "spectral.flow" => matrix::flow(g, m)?,
        "spectral.pair" => pair::evaluate(g, m)?,
        "structured.operator" => operator::evaluate(g, m)?,
        "transform.apply" => transform::evaluate(g, m)?,
        "analytic.poles" => transform::poles(g, m)?,
        "series.euler_maclaurin" => series::evaluate(g, m)?,
        "tail.bound" => series::tail(g, m)?,
        "analytic.obstruction" => obstruction::evaluate(g, m)?,
        "arithmetic.weighted_transfer" => arithmetic::evaluate(g, m)?,
        "contour.perron" => contour::evaluate(g, m)?,
        "green.quotient" => green::evaluate(g, m)?,
        "witness.synchronize" => witness::evaluate(g, m)?,
        _ => return Err("unknown calculus kind".into()),
    };
    c["type"] = g["kind"].clone();
    c["op"] = g["op"].clone();
    let mut object = g.clone();
    object.as_object_mut().unwrap().remove("precision_bits");
    let proof = json!({"algorithm":"encabulator/calculus-v1","input_sha256":digest(g),
        "object_sha256":digest(&object),"work":start-m.remaining(),
        "rounding":"outward-rational","witness":witness});
    let result = json!({"route":s["route"],"scope":s["scope"],"conclusion":c,"proof":proof});
    // Bound the replay wire before publishing a checked receipt. A small
    // conclusion may hide very large cancelling summands or a scaled root.
    check_width(&result, m.max_bits).map_err(|_| "capacity")?;
    m.charge(size(&result).div_ceil(64))?;
    Ok(result)
}
pub(crate) fn solve(g: &V, m: &mut Meter) -> Res<V> {
    evaluate(g, m)
}
pub(crate) fn check(g: &V, result: &V, m: &mut Meter) -> Res<()> {
    need(evaluate(g, m)? == *result, "calculus evidence changed")
}
pub(crate) fn admits(c: &V, wanted: &V) -> bool {
    // A null bracket decision carries no fact for a field objective.
    if c["type"] == "spectral.flow"
        && c["op"] == "bracket"
        && ["existence", "unique"]
            .iter()
            .any(|k| wanted.get(*k).is_some() && c[*k].is_null())
    {
        return false;
    }
    match c["assessment"].as_str() {
        Some("conditional" | "unresolved") => {
            wanted.get("assessment") == c.get("assessment")
                && (c["assessment"] != "conditional"
                    || wanted.get("obligations") == c.get("obligations"))
        }
        _ => true,
    }
}
