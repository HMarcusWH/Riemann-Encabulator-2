//! Closed registry of subjects used by the typed calculus coordinator.
//! We validate the graph even when the native host delegates construction.
use super::*;
use std::sync::OnceLock;
pub(crate) fn role_table() -> &'static V {
    static DATA: OnceLock<V> = OnceLock::new();
    DATA.get_or_init(|| {
        serde_json::from_str(include_str!("../../data/calculus_roles.json"))
            .expect("calculus roles")
    })
}
pub(super) fn schema(kind: &str) -> &'static V {
    &role_table()[kind]
}
#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Binding {
    Identical,
    Derived,
    Calculus,
}
impl Binding {
    pub fn parse(kind: &str, row: &V) -> Res<Self> {
        match row["binding"].as_str() {
            Some("calculus_roles_v1")
                if schema(kind).is_object()
                    && row["engine"] == "python"
                    && row["checker"] == "check_composition_calculus" =>
            {
                Ok(Self::Calculus)
            }
            Some("derived_from_source") if kind == "contracted_convergence" => Ok(Self::Derived),
            Some("identical_subject")
                if kind != "contracted_convergence" && schema(kind).is_null() =>
            {
                Ok(Self::Identical)
            }
            _ => Err("bad rule binding".into()),
        }
    }
}
pub(super) fn validate(s: &V, rule: &V, o: &V) -> Res<()> {
    if s.get("layout").is_some() {
        exact(s, &["kind", "version", "data", "target", "layout"])?;
        need(
            s["kind"] == "common_window" && s["layout"] == "shared_cells_v1",
            "unknown proof layout",
        )?;
    } else {
        exact(s, &["kind", "version", "data", "target"])?;
    }
    need(
        s["version"] == 1 && o["required_rule"] == rule["rule"],
        "explicit calculus rule required",
    )?;
    let spec = schema(s["kind"].as_str().ok_or("subject name")?);
    let inputs = spec["fields"].as_object().ok_or("missing domain")?;
    let data = &s["data"];
    exact(data, &inputs.keys().map(String::as_str).collect::<Vec<_>>())?;
    for (name, ty) in inputs {
        let v = &data[name];
        if v.is_null() && spec["boundary"] == *name {
            continue;
        }
        need(
            match ty.as_str() {
                Some("signed") => v.as_i64().is_some_and(|k| (-16..=16).contains(&k)),
                Some("integer") => v.as_u64().is_some_and(|k| k <= 2_000_000),
                Some("object") => v.is_object(),
                Some("array") => v.as_array().is_some_and(|x| x.len() <= 256),
                Some("string") => v.as_str().is_some_and(|x| !x.is_empty() && x.len() <= 256),
                _ => false,
            },
            "calculus subject field type",
        )?;
    }
    let t = &s["target"];
    exact(t, &["field", "relation", "value"])?;
    need(
        t["field"]
            .as_str()
            .is_some_and(|key| spec["targets"][key].is_string())
            && if spec["targets"][t["field"].as_str().unwrap()] == "boolean" {
                t["relation"] == "eq" && t["value"].is_boolean()
            } else {
                matches!(
                    t["relation"].as_str(),
                    Some("eq" | "lt" | "le" | "gt" | "ge")
                ) && crate::calculus::rational_value(&t["value"])
            },
        "invalid requested comparison",
    )?;
    let mut seen = BTreeSet::new();
    for slot in array(&rule["slots"])? {
        let name = slot[0].as_str().ok_or("role")?;
        let typed = &spec["roles"][name];
        need(
            typed["method"] == slot[1]
                && typed["parents"] == slot[2]
                && array(&slot[2])?
                    .iter()
                    .all(|p| p.as_str().is_some_and(|x| seen.contains(x)))
                && seen.insert(name),
            "unregistered or cyclic calculus role",
        )?;
        if typed["classification"] == "calculus" {
            let entry = &crate::calculus::contracts()["operations"]
                [typed["kind"].as_str().ok_or("kind")?];
            need(
                entry["route"] == slot[1]
                    && entry["variants"][typed["op"].as_str().ok_or("op")?]["id"]
                        == typed["variant"],
                "variant projection",
            )?;
        }
    }
    need(
        seen.len() == spec["roles"].as_object().unwrap().len(),
        "missing calculus role",
    )
}

pub(super) fn estimate(kind: &str, s: &V, n: usize) -> Res<usize> {
    let d = &s["data"];
    // The full independent checker meters actual nested work. This is a
    // floor: instruction dispatch, decoded payloads and mandatory scans.
    let bytes = size(s)?;
    let base = 32 * n + bytes.div_ceil(16);
    let level = d["level"].as_u64().unwrap_or(0).min(400) as usize;
    let x = level.pow(3);
    let scan = match kind {
        "window_energy" => 2 * x,
        "paired_source" => x,
        "green_budget" if d["method"] == "projected_cells" => x * 97,
        "green_budget" => x,
        "lag_tail" => (d["stop"].as_u64().unwrap_or(0).min(256) as usize) * 8,
        "pick_parity" => (2 * d["cutoff"].as_u64().unwrap_or(0).min(31) as usize + 1).pow(3),
        _ => 0,
    };
    Ok(base + scan)
}
