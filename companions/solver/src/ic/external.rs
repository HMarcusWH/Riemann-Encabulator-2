//! Build-time allowlist for a separately compiled graded exact couple.
//! No expressions, theorem names, paths or executable inputs cross the wire.
use super::*;

pub(crate) enum Radius {
    Diagonal,
    Exponential(u64),
}

pub(super) fn parse(s: &V) -> Res<Radius> {
    exact(
        s,
        &[
            "kind",
            "adapter",
            "coefficients",
            "assembly",
            "grading",
            "target",
            "radius",
        ],
    )?;
    check(
        s["adapter"] == "external_symmetric_v1"
            && s["coefficients"] == "Z"
            && s["assembly"] == "direct_sum"
            && s["grading"] == "total"
            && s["target"] == "limit",
        "unregistered adapter or comparison",
    )?;
    let r = &s["radius"];
    match r["law"].as_str() {
        Some("diagonal") => {
            exact(r, &["law"])?;
            Ok(Radius::Diagonal)
        }
        Some("exponential") => {
            exact(r, &["law", "base"])?;
            let n = r["base"].as_u64().ok_or("integer base")?;
            check((2..=64).contains(&n), "radius base")?;
            Ok(Radius::Exponential(n))
        }
        _ => Err("unsupported radius law".into()),
    }
}

pub(super) fn derive(r: Radius) -> V {
    let (radius, w) = match r {
        Radius::Diagonal => (json!({"law":"diagonal"}), json!(false)),
        Radius::Exponential(n) => (json!({"law":"exponential","base":n}), V::Null),
    };
    json!({"witness":{"source_pin":"8174542848d5ba6266b53605d5042e759840778dafdafb7cadfe1f15b53c9005","radius":radius,
        "alive":"-radius(n)<=s<=radius(n)","cycles":"2*abs(s)+2","threads":"zero",
        "colimit":"zero","comparison":"whole_limit"},
        "conclusion":{"status":"certified","target":"limit","strong_convergence":true,
            "W_zero":w,"coefficients":"Z","grading":"total"}})
}
