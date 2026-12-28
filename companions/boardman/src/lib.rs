//! Certificates for explicitly presented families. No user theorem or truth flag is an input.
#![forbid(unsafe_code)]
pub mod couples;
mod theorems;
pub mod towers;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
type Result<T> = std::result::Result<T, String>;

fn digest(v: &Value) -> String {
    let mut bytes = serde_json::to_vec(v).expect("JSON value");
    bytes.push(b'\n');
    format!("{:x}", Sha256::digest(bytes))
}
fn fields(v: &Value, keys: &[&str]) -> Result<()> {
    if v.as_object()
        .is_some_and(|o| o.len() == keys.len() && keys.iter().all(|k| o.contains_key(*k)))
    {
        Ok(())
    } else {
        Err(format!("expected {}", keys.join(", ")))
    }
}

/// Return the only accepted goal kind and verified scope for a method.
pub fn descriptor(method: &str) -> Result<(&'static str, &'static str)> {
    match method {
        "tower_limit" => Ok(("tower.limit", "presented_tower")),
        "tower_colimit" => Ok(("tower.colimit", "presented_tower")),
        "tower_lim1" => Ok(("tower.derived", "presented_tower")),
        "tower_mittag_leffler" => Ok(("tower.mittag_leffler", "presented_tower")),
        "exact_couple_verify" => Ok(("couple.unrolled", "unrolled_couple")),
        "spectral_derive" => Ok(("couple.unrolled", "unrolled_couple")),
        "spectral_infinity" => Ok(("spectral.infinity", "unrolled_couple")),
        "filtration_verify" => Ok(("filtration.complete", "couple_obligation")),
        "convergence_conditional" => Ok(("convergence.conditional", "couple_obligation")),
        "convergence_re_infinity" => Ok(("convergence.re_infinity", "couple_obligation")),
        "convergence_whole_obstruction" => {
            Ok(("convergence.whole_obstruction", "couple_obligation"))
        }
        "convergence_crossing" => Ok(("convergence.crossing", "couple_obligation")),
        "convergence_boardman" => Ok(("convergence.strong", "presented_convergence")),
        "convergence_explain" => Ok(("convergence.strong", "presented_convergence")),
        "convergence_compare" => Ok(("convergence.compare", "presented_comparison")),
        _ => Err("unknown Boardman method".into()),
    }
}

fn evaluate(method: &str, data: &Value) -> Result<(Value, Value)> {
    match method {
        "tower_limit" | "tower_colimit" | "tower_lim1" | "tower_mittag_leffler" => {
            let direction = if method == "tower_colimit" {
                "direct"
            } else {
                "inverse"
            };
            if data["direction"] != direction {
                return Err("wrong tower direction".into());
            }
            let analysis = towers::certify(data)?;
            let prop = match method {
                "tower_limit" => "limit_zero",
                "tower_colimit" => "colimit_zero",
                "tower_lim1" => "lim1_zero",
                _ => "ml",
            };
            let answer = analysis.get(prop).ok_or("missing tower result")?;
            Ok((
                json!({"direction":direction,prop:answer,"status":if answer.is_null(){"inconclusive"}
                else if answer==true{"proved"}else{"disproved"}}),
                analysis,
            ))
        }
        "convergence_boardman"
        | "convergence_explain"
        | "filtration_verify"
        | "convergence_conditional" => theorems::apply(method, data),
        "convergence_compare" => theorems::compare(data),
        _ => {
            let a = couples::certify(data)?;
            let c = match method {
                "exact_couple_verify" => {
                    json!({"exact":a["exact"],"entering":a["entering"],"exiting":a["exiting"]})
                }
                "spectral_derive" => {
                    json!({"exact":a["exact"],"derived":true,"probes":data["probes"].as_array().map_or(0, Vec::len)})
                }
                "spectral_infinity" => {
                    json!({"E_infty_zero":a["E_infty_zero"],"bounded":a["bounded"]})
                }
                "convergence_crossing" => {
                    json!({"criterion":a["crossing"],"W_zero_by_crossing":if a["crossing"]==true{Some(true)}else{None}})
                }
                "convergence_re_infinity" => json!({"RE_zero":a["RE_zero"]}),
                "convergence_whole_obstruction" => json!({"W_zero":a["W_zero"]}),
                _ => return Err("unknown Boardman method".into()),
            };
            Ok((c, a))
        }
    }
}

/// Produce the full derivation with subject and rule registry bindings.
/// A negative or inconclusive result is distinct from an invalid presentation.
pub fn certify(method: &str, data: &Value) -> Result<Value> {
    let (_, scope) = descriptor(method)?;
    if serde_json::to_vec(data).map_err(|e| e.to_string())?.len() > 131072 {
        return Err("budget".into());
    }
    let (mut c, facts) = evaluate(method, data)?;
    c["type"] = json!(method);
    let proof = json!({"subject_sha256":digest(data),"facts":facts,"lean_sha256":format!("{:x}",Sha256::digest(include_bytes!("../lean/Boardman.lean"))),
         "rules_sha256":format!("{:x}",Sha256::digest(include_bytes!("../data/boardman-claims.json")))});
    Ok(json!({"route":method,"scope":scope,"conclusion":c,"proof":proof}))
}

/// Verify the supplying object, scope, rule set and conclusion separately.
/// The graph of a comparison map may list pairs in any order. Algebraic
/// invariants use the same Rust arithmetic as construction. Portable replay
/// supplies the independent implementation.
pub fn check(method: &str, data: &Value, receipt: &Value) -> Result<()> {
    fields(receipt, &["scope", "proof", "conclusion", "route"])?;
    let (_, scope) = descriptor(method)?;
    let p = &receipt["proof"];
    fields(
        p,
        &["subject_sha256", "rules_sha256", "lean_sha256", "facts"],
    )?;
    if serde_json::to_vec(data).map_err(|e| e.to_string())?.len() > 131072 {
        return Err("budget".into());
    }
    if receipt["scope"] != scope
        || receipt["route"] != method
        || p["subject_sha256"] != digest(data)
        || p["rules_sha256"]
            != format!(
                "{:x}",
                Sha256::digest(include_bytes!("../data/boardman-claims.json"))
            )
        || p["lean_sha256"]
            != format!(
                "{:x}",
                Sha256::digest(include_bytes!("../lean/Boardman.lean"))
            )
    {
        return Err("unbound proof".into());
    }
    let (mut claim, mut expected) = evaluate(method, data)?;
    claim["type"] = json!(method);
    if receipt["conclusion"] != claim {
        return Err("unsupported conclusion".into());
    }
    let mut supplied = p["facts"].clone();
    if method == "convergence_compare" {
        for facts in [&mut expected, &mut supplied] {
            let pairs = facts
                .get_mut("pairs")
                .and_then(Value::as_array_mut)
                .ok_or("missing pairs")?;
            if pairs.len() > 32 {
                return Err("too many comparison pairs".into());
            }
            pairs.sort_by_key(|x| (x[0].as_u64(), x[1].as_u64()));
        }
    }
    if supplied != expected {
        return Err("changed Boardman evidence".into());
    }
    Ok(())
}
