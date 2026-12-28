//! The antecedents here are private facts derived from a single presentation.
//! In particular the caller never supplies a zero flag or an external theorem.
use crate::{couples, digest, fields, Result};
use serde_json::{json, Value};

#[derive(Clone, Copy, PartialEq)]
enum Target {
    Limit,
    Colimit,
}
impl Target {
    fn parse(value: &Value) -> Result<Self> {
        match value.as_str() {
            Some("limit") => Ok(Self::Limit),
            Some("colimit") => Ok(Self::Colimit),
            _ => Err("expected limit or colimit".into()),
        }
    }

    fn conditions(self, a: &Value) -> Vec<&'static str> {
        let mut missing = Vec::new();
        if self == Self::Limit {
            if a["colimit_zero"] != true {
                missing.push("A_minus_infty_zero")
            }
        } else {
            if a["limit_zero"] != true {
                missing.push("A_infty_zero")
            }
            if a["derived_limit_zero"] != true {
                missing.push("RA_infty_zero")
            }
        }
        missing
    }
}

fn projection(bars: &Value, only_survivors: bool) -> Result<Vec<(String, usize)>> {
    let mut ids = Vec::new();
    for (i, b) in bars.as_array().ok_or("bars")?.iter().enumerate() {
        if !only_survivors
            || b["left"].is_null()
            || b["right"].is_null()
            || b.get("model").is_some()
        {
            ids.push((digest(b), i));
        }
    }
    ids.sort();
    Ok(ids)
}

pub(crate) fn compare(data: &Value) -> Result<(Value, Value)> {
    fields(data, &["source", "target", "destination", "map"])?;
    let way = Target::parse(&data["target"])?;
    let a = &data["source"];
    let b = &data["destination"];
    if a["grading"] != b["grading"] {
        return Err("comparison grading mismatch".into());
    }
    let left = couples::certify(a)?;
    let right = couples::certify(b)?;
    let mut missing = vec![];
    for (key, facts) in [("source", &left), ("destination", &right)] {
        for p in way.conditions(facts) {
            missing.push(format!("{key}.{p}"))
        }
    }
    let project = match data["map"].as_str() {
        Some("permute") => false,
        Some("common_survivors") => true,
        _ => return Err("unknown comparison map".into()),
    };
    let x = projection(&a["bars"], project)?;
    let y = projection(&b["bars"], project)?;
    if x.len() != y.len() {
        return Err("map must match every required summand".into());
    }
    let mut pairs = Vec::new();
    for ((_, i), (_, j)) in x.into_iter().zip(y) {
        if a["bars"][i] != b["bars"][j] {
            return Err("comparison summand differs".into());
        }
        pairs.push([i, j]);
    }
    // A projection may kill E1 classes. Every discarded interval has two
    // endpoints and dies at a finite (possibly nonuniform) page. Derived
    // terms need their own checks. Even equal dimensions would not suffice.
    if project {
        for name in ["RE_zero", "W_zero"] {
            if left[name] != true || right[name] != true {
                missing.push(format!("induced_iso.{name}"))
            }
        }
    }
    let yes = missing.is_empty();
    Ok((
        json!({"target":data["target"],"theorem":"8.3","boardman_applied":yes,
         "status":if yes{"proved"}else{"inconclusive"},"filtered_isomorphism":yes.then_some(true),
         "missing":missing}),
        json!({"source":left,"destination":right,"pairs":pairs,
         "map":data["map"],"off_map":"zero","source_sha256":digest(a),"destination_sha256":digest(b)}),
    ))
}

pub(crate) fn apply(
    phase: &mut crate::Phase,
    method: &str,
    data: &Value,
) -> Result<(Value, Value)> {
    let diagnostic = matches!(method, "filtration_verify" | "convergence_conditional");
    if diagnostic {
        fields(data, &["couple", "target"])?
    } else {
        fields(data, &["couple", "target", "theorem", "obstruction"])?
    }
    let way = Target::parse(&data["target"])?;
    let a = phase.couple(&data["couple"])?;
    let target = data["target"].as_str().ok_or("target")?;
    let mut missing = way.conditions(&a);
    let conditional = missing.is_empty();
    let mut proof = json!({"couple":a,"couple_sha256":digest(&data["couple"]),"target":target});
    let filt = &a["filtration"][target];
    if diagnostic {
        let c = if method == "filtration_verify" {
            json!({"target":target,"filtration":filt})
        } else {
            json!({"target":target,"conditional":conditional,"missing":missing})
        };
        return Ok((c, proof));
    }
    let requested = data["obstruction"].as_str().ok_or("obstruction route")?;
    let rule = match data["theorem"].as_str() {
        Some("auto") if a["exiting"] == true => "6.1",
        Some("auto") if a["entering"] == true => "7.1",
        // Couple.wholeLimit proves only strong convergence. Never substitute
        // it for an explicit W route or the conjunction in 8.13.
        Some("auto")
            if way == Target::Limit
                && requested == "auto"
                && conditional
                && a["exact"] == true
                && a["RE_zero"] == true
                && a["W_zero"] == false =>
        {
            "whole_limit"
        }
        Some("auto") => "8.2",
        Some(v @ ("6.1" | "7.1" | "7.3" | "7.4" | "8.2" | "8.10" | "8.13" | "whole_limit")) => v,
        _ => return Err("unsupported theorem selection".into()),
    };
    if !matches!(requested, "auto" | "direct" | "crossing" | "omit") {
        return Err("unknown obstruction route".into());
    }
    if matches!(rule, "7.3" | "8.10") && way != Target::Colimit
        || matches!(rule, "7.4" | "8.13" | "whole_limit") && way != Target::Limit
    {
        return Err("target incompatible with theorem".into());
    }
    let half = rule.starts_with('7');
    if half && a["entering"] != true {
        missing.push("entering_support")
    }
    if rule == "6.1" && a["exiting"] != true {
        missing.push("exiting_support")
    }
    if rule != "6.1" && a["RE_zero"] != true {
        missing.push("RE_infty_zero")
    }
    let route = if rule.starts_with('8') {
        match requested {
            "auto" if a["crossing"] == true => "crossing",
            "auto" => "direct",
            r => r,
        }
    } else {
        "not_required"
    };
    match route {
        "omit" => missing.push("W_certificate"),
        "crossing" if a["crossing"] != true => missing.push("crossing_bound"),
        "direct" if a["W_zero"] != true => missing.push("W_zero"),
        _ => (),
    }
    if route == "crossing" && a["crossing"] == true && a["W_zero"] != true {
        return Err("incompatible W computations".into());
    }
    let proved = missing.is_empty();
    if proved && (a["exact"] != true || filt["strong"] != true) {
        return Err("direct target comparison disagrees with theorem".into());
    }
    // 8.10 is a two-out-of-three theorem for the colimit. 8.13 gives
    // a conjunction for the limit. Its contrapositive cannot drop RA.
    let no = conditional
        && way == Target::Colimit
        && (a["RE_zero"] == false || a["W_zero"] == false)
        && !matches!(requested, "omit" | "crossing")
        && rule == "8.10";
    if no && filt["strong"] != false {
        return Err("inconsistent colimit obstruction".into());
    }
    let status = if proved {
        "proved"
    } else if no {
        "disproved"
    } else {
        "inconclusive"
    };
    proof["criterion"] = json!({"reference":rule,"obstruction":route,"support":
        if rule=="6.1"{"exiting"}else if half{"entering"}else{"whole"},
        "direction":if no{"necessity"}else{"sufficiency"}});
    let mut conclusion = json!({"theorem":rule,"target":target,"conditional":conditional,
        "boardman_applied":proved||no,"status":status,"missing":missing,
        "strong_convergence":(proved||no).then_some(proved),"obstruction_route":route,
        "scope":"all_degrees_of_input_family"});
    if proved && matches!(rule, "7.4" | "8.13") {
        if a["derived_limit_zero"] != true {
            return Err("derived limit contradiction".into());
        }
        conclusion["RA_infty_zero"] = json!(true);
    }
    Ok((conclusion, proof))
}
