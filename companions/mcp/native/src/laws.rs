//! Bridge the native integer recurrence and analytic libraries. Wide values
//! cross JSON as strings, including on the way back to JavaScript clients.
use enc_accumulation::{convolve, filter, support, Memory};
use enc_analytic::{minimum_rank, psd_budget, signed_comb_feasible, trace_rank, Rational};
use enc_discovery::{discover, replay, samples, Error as DiscoveryError};
use enc_theorems::{
    classify, conjecture, conjecture_on_support, screened_conjecture, verify_minimal, Decision,
    Route,
};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::error::Error;
use std::fmt::Write;

type Check<T> = Result<T, Box<dyn Error>>;

fn array(v: &Value) -> Check<&[Value]> {
    Ok(v.as_array().ok_or("expected an array")?)
}

fn number(v: &Value) -> Check<usize> {
    Ok(usize::try_from(
        v.as_u64().ok_or("expected a nonnegative integer")?,
    )?)
}

fn vector(v: &Value) -> Check<Vec<i128>> {
    array(v)?
        .iter()
        .map(|x| {
            let text = x.as_str().ok_or("expected decimal strings")?;
            let n: i128 = text.parse()?;
            if n.to_string() != text {
                return Err("noncanonical integer".into());
            }
            Ok(n)
        })
        .collect()
}

fn rows(v: &Value) -> Check<Vec<Vec<i128>>> {
    array(v)?.iter().map(vector).collect()
}

fn wire(v: &[i128]) -> Vec<String> {
    v.iter().map(i128::to_string).collect()
}

fn observable(v: &Value) -> Check<Value> {
    let a = rows(&v["matrix"])?;
    let c = vector(&v["output"])?;
    let result = if v["taps"].is_null() {
        discover(&a, &c)
    } else {
        replay(&a, &c, &vector(&v["taps"])?)
    };
    let reduction = match result {
        Err(DiscoveryError::InvalidCertificate) => {
            return Ok(json!({"status":"rejected","scope":"all_initial_states"}));
        }
        other => other?,
    };
    reduction.verify(&a, &c)?;
    let mut out = json!({
        "status":"verified", "scope":"all_initial_states", "order":reduction.rank(),
        "taps":wire(reduction.taps())
    });
    if v["include_basis"] == true {
        out["basis"] = json!(reduction
            .basis()
            .iter()
            .map(|r| wire(r))
            .collect::<Vec<_>>());
    }
    let count = number(&v["count"])?;
    if !v["initial"].is_null() {
        let x = vector(&v["initial"])?;
        let terms = reduction.samples(&x, count)?;
        if samples(&a, &c, &x, count)? != terms {
            return Err("reduction and direct evolution disagree".into());
        }
        out["terms"] = json!(wire(&terms));
    } else if count > 0 {
        return Err("provide an initial vector to generate terms".into());
    }
    Ok(out)
}

struct Orbit {
    matrix: Vec<Vec<i128>>,
    output: Vec<i128>,
    initial: Vec<i128>,
}

impl Orbit {
    fn parse(v: &Value) -> Check<Self> {
        Ok(Self {
            matrix: rows(&v["matrix"])?,
            output: vector(&v["output"])?,
            initial: vector(&v["initial"])?,
        })
    }

    fn minimal(&self, p: &[i128]) -> Check<bool> {
        Ok(verify_minimal(
            &self.matrix,
            &self.output,
            &self.initial,
            p,
        )?)
    }

    /// Validity and minimality are decided once each (issue #52, U4). With
    /// `detail`, both verdicts are reported separately and an open minimum
    /// keeps a proved validity. Without it the Boolean contract is unchanged:
    /// an unknown verdict is still an overflow error, never `false`.
    fn decision(&self, p: &[i128], detail: bool) -> Check<Value> {
        let law = classify(&self.matrix, &self.output, &self.initial, p)?;
        let status = match law.valid {
            Decision::Holds => "verified",
            Decision::Fails => "rejected",
            Decision::Open | Decision::NotRun => "open",
        };
        // A rejected law is not minimal; an open verdict is never filled in.
        let known = match (law.valid, law.minimal) {
            (_, Decision::Holds) => Some(true),
            (Decision::Fails, _) | (_, Decision::Fails) => Some(false),
            _ => None,
        };
        let mut out = json!({"status":status, "scope":"given_initial_state", "taps":wire(p)});
        if detail {
            out["validity"] = json!(law.valid.name());
            out["minimality"] = json!(law.minimal.name());
            if let Some(minimal) = known {
                out["minimal"] = json!(minimal);
            }
            return Ok(out);
        }
        match known {
            Some(minimal) => {
                out["minimal"] = json!(minimal);
                Ok(out)
            }
            None => Err(enc_theorems::Error::Overflow.into()),
        }
    }
}

fn fit(v: &Value) -> Check<Value> {
    let y = vector(&v["terms"])?;
    let mut out = json!({"status":"open", "scope":"samples"});
    let fit = if !v["powers"].is_null() {
        let powers = array(&v["powers"])?
            .iter()
            .map(number)
            .collect::<Check<Vec<_>>>()?;
        out["route"] = json!("support");
        conjecture_on_support(&y, &powers)?
    } else {
        let limit = number(&v["max_order"])?;
        if v["bounded_order"].is_null() && v["saved"].is_null() {
            out["route"] = json!("hankel");
            conjecture(&y, limit)?
        } else {
            let bound = if v["bounded_order"].is_null() {
                limit
            } else {
                number(&v["bounded_order"])?
            };
            let saved = if v["saved"].is_null() {
                vec![]
            } else {
                rows(&v["saved"])?
            };
            screened_conjecture(&y, saved.iter().map(Vec::as_slice), bound, limit)?.map(|law| {
                let route = match law.route {
                    Route::Stored(index) => {
                        out["stored_index"] = json!(index);
                        "stored"
                    }
                    Route::Bounded => "bounded",
                    Route::Fallback => "fallback",
                };
                out["route"] = json!(route);
                law.taps
            })
        }
    };
    if let Some(taps) = fit {
        out["status"] = json!("proposed");
        out["taps"] = json!(wire(&taps));
    }
    Ok(out)
}

fn transform(v: &Value) -> Check<Value> {
    let taps = vector(&v["taps"])?;
    let mut out = json!({"powers":support(&taps)?});
    if !v["terms"].is_null() {
        out["residual"] = json!(wire(&filter(&vector(&v["terms"])?, &taps)?));
    }
    if !v["factor"].is_null() {
        out["product"] = json!(wire(&convolve(&taps, &vector(&v["factor"])?)?));
    }
    Ok(out)
}

// The source law is useful only as a hypothesis. Generate the target samples
// from the supplied model, then check every resulting candidate on that model.
fn transfer(v: &Value) -> Check<Value> {
    let target = Orbit::parse(&v["target"])?;
    let terms = samples(
        &target.matrix,
        &target.output,
        &target.initial,
        number(&v["count"])?,
    )?;
    let known = vector(&v["taps"])?;
    let mut out = json!({"status":"open","scope":"given_initial_state"});
    let candidate = match v["method"].as_str() {
        Some("support") => {
            let powers = support(&known)?;
            out["powers"] = json!(powers);
            conjecture_on_support(&terms, &powers)?
        }
        Some("filter") => {
            let residual = filter(&terms, &known)?;
            out["residual"] = json!(wire(&residual));
            match conjecture(&residual, number(&v["max_order"])?)? {
                Some(factor) => {
                    out["factor"] = json!(wire(&factor));
                    if factor == [1] {
                        Some(known)
                    } else {
                        Some(convolve(&known, &factor)?)
                    }
                }
                None => None,
            }
        }
        _ => return Err("unknown transfer method".into()),
    };
    if let Some(taps) = candidate {
        let mut result = target.decision(&taps, false)?;
        for k in ["powers", "residual", "factor"] {
            if let Some(val) = out.get(k) {
                result[k] = val.clone();
            }
        }
        return Ok(result);
    }
    Ok(out)
}

fn decode_snapshot(hex: &Value) -> Check<Vec<u8>> {
    let hex = hex.as_str().ok_or("expected a hex snapshot")?;
    if hex.len() % 2 != 0 || !hex.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')) {
        return Err("invalid snapshot length or encoding".into());
    }
    Ok((0..hex.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&hex[i..i + 2], 16))
        .collect::<Result<_, _>>()?)
}

// First decode untrusted candidates by source ID. Re-prove each law on its
// caller-supplied model before admitting, replaying or exposing any of them.
fn bank(v: &Value, audit: bool) -> Check<Value> {
    let models = v["models"].as_object().ok_or("expected source models")?;
    let snapshot = v
        .get("snapshot")
        .filter(|h| !h.is_null())
        .map(decode_snapshot)
        .transpose()?;
    let laws: BTreeMap<_, _> = if v["laws"].is_null() {
        let bytes = snapshot.as_ref().ok_or("provide laws or snapshot")?;
        Memory::from_bytes(bytes, |id, _| models.contains_key(id))?
            .iter()
            .map(|(id, taps)| (id.to_owned(), taps.to_vec()))
            .collect()
    } else {
        v["laws"]
            .as_object()
            .ok_or("expected source laws")?
            .iter()
            .map(|(id, taps)| Ok((id.clone(), vector(taps)?)))
            .collect::<Check<_>>()?
    };
    if models.is_empty() || models.len() != laws.len() {
        return Err("provide one law per source model".into());
    }
    for (id, model) in models {
        let orbit = Orbit::parse(model)?;
        let taps = laws.get(id).ok_or("missing source law")?;
        if !orbit.minimal(taps)? {
            return Ok(json!({"status":"rejected","source":id}));
        }
        if audit {
            let mut changed = taps.clone();
            changed[0] = changed[0].checked_add(1).ok_or("alteration overflow")?;
            if orbit.minimal(&changed)? {
                return Err("altered reference law unexpectedly accepted".into());
            }
        }
    }
    let check = |id: &str, taps: &[i128]| laws.get(id).map(Vec::as_slice) == Some(taps);
    let mut memory = Memory::new();
    for (id, taps) in &laws {
        memory.admit(id, taps, check)?;
    }
    let bytes = memory.to_bytes();
    if snapshot.as_ref().is_some_and(|s| *s != bytes) {
        return Err("snapshot differs from the verified laws".into());
    }
    let restored = Memory::from_bytes(snapshot.as_ref().unwrap_or(&bytes), check)?;
    if restored != memory {
        return Err("snapshot round trip failed".into());
    }
    let mut encoded = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        write!(&mut encoded, "{b:02x}")?;
    }
    let saved = restored
        .iter()
        .map(|(id, taps)| (id, wire(taps)))
        .collect::<BTreeMap<_, _>>();
    let mut out = json!({
        "status":"verified","scope":"given_initial_states","snapshot":encoded,
        "count":restored.len(), "sources":saved.keys().collect::<Vec<_>>(), "laws":saved
    });
    if audit {
        out["alterations_rejected"] = json!(restored.len());
    }
    Ok(out)
}

fn scalar(name: &str, xs: &[&str]) -> Result<Value, enc_analytic::Error> {
    use enc_analytic::Error::InvalidInput;
    let int = Rational::parse_integer;
    Ok(match (name, xs) {
        ("trace-rank", [a, b, f, p, w]) => {
            let lower = trace_rank(a.parse()?, b.parse()?, f.parse()?, int(p)?, w.parse()?)?;
            json!({"status":"conditional","rank_lower":lower.to_string()})
        }
        ("psd-budget", [e, h, g]) => {
            let ok = psd_budget(e.parse()?, h.parse()?, g.parse()?)?;
            let status = if ok { "conditional" } else { "inconclusive" };
            json!({"status":status,"sufficient":ok})
        }
        ("signed-comb", [m, gap]) => {
            json!({"status":"decided","feasible":signed_comb_feasible(int(m)?,int(gap)?)?})
        }
        ("hidden-rank", [n, p, a, t, f]) => {
            let rank = minimum_rank(int(n)?, int(p)?, a.parse()?, t.parse()?, f.parse()?)?;
            json!({"status":if rank.is_some() {"decided"} else {"infeasible"},
                   "minimum_rank":rank.map(|r| r.to_string())})
        }
        _ => return Err(InvalidInput),
    })
}

fn analytic(v: &Value) -> Check<Value> {
    let requests = array(&v["queries"])?;
    if !(1..=128).contains(&requests.len()) {
        return Err("expected 1 to 128 analytical requests".into());
    }
    let mut results = Vec::new();
    for request in requests {
        let name = request["operation"].as_str().ok_or("missing operation")?;
        let xs = array(&request["values"])?
            .iter()
            .map(|x| x.as_str().ok_or("expected string values"))
            .collect::<Result<Vec<_>, _>>()?;
        let mut row = match scalar(name, &xs) {
            Ok(row) => row,
            Err(enc_analytic::Error::InvalidInput) => json!({"status":"invalid-input"}),
            Err(enc_analytic::Error::ArithmeticLimit) => json!({"status":"arithmetic-limit"}),
        };
        row["operation"] = json!(name);
        results.push(row);
    }
    Ok(json!({"results":results}))
}

pub(super) fn run(op: &str, args: &Value) -> Result<Value, super::Failure> {
    let result: Check<Value> = match op {
        "observable" => observable(args),
        "orbit" => {
            let detail = args["detail"].as_bool().unwrap_or(false);
            Orbit::parse(&args["model"])
                .and_then(|orbit| orbit.decision(&vector(&args["taps"])?, detail))
        }
        "fit" => fit(args),
        "filter" => transform(args),
        "bank" => bank(args, false),
        "audit" => bank(args, true),
        "transfer" => transfer(args),
        "analytic" => analytic(args),
        _ => return Err("unknown native law operation".into()),
    };
    result.map_err(|e| {
        let kind = if matches!(
            e.downcast_ref::<DiscoveryError>(),
            Some(DiscoveryError::Overflow)
        ) || matches!(
            e.downcast_ref::<enc_theorems::Error>(),
            Some(enc_theorems::Error::Overflow)
        ) || matches!(
            e.downcast_ref::<enc_accumulation::Error>(),
            Some(enc_accumulation::Error::Overflow)
        ) {
            Some("capacity_arithmetic")
        } else {
            super::core_ops::classify(e.as_ref())
        };
        super::Failure {
            message: e.to_string(),
            kind,
        }
    })
}
