use super::*;
use crate::{lifts, schur, Meter};

pub(super) fn derive(
    req: &CompositionRequest,
    choice: &Choice,
    prior: Option<&V>,
    meter: &mut Meter,
) -> Res<V> {
    let s = req.subject;
    let system = lifts::compile(s)?;
    let width = array(&system["basis"])?.len();
    meter.charge(1 + array(&system["matrix"])?.len() * width)?;
    let answer = schur::simultaneous(
        &system,
        s["ring"] == "Q",
        prior.map(|x| &x["nodes"][1]["evidence"]),
        meter,
    )?;
    let response = &answer["response"];
    let result = if let Some(z) = response.get("solution") {
        json!({"status":"certified","numerators":&array(z)?[..width],"denominator":answer["scale"]})
    } else {
        json!({"status":"obstructed","separator":response})
    };
    let mut root = json!({"source_sha256":digest(s),"system_sha256":digest(&system),"ring":s["ring"],
        "predicate":req.input["objective"]["predicate"],"basis":system["basis"],"decision":result});
    if s["kind"] == "finite_field_prediction" {
        root["comparison_proved"] = json!(false);
        root["requires"] = json!("finite_field_K_group_comparison");
        root["predicted_order"] = system["rhs"][0].clone();
    } else if s["kind"] == "variable_lag" && s["model"] == "growing_cyclic_v1" {
        root["model"] = s["model"].clone();
        root["presentation"] = json!({"rank":"n+1","relation":"2","assembly":"product"});
        if response.get("solution").is_some() {
            root["consequence"] = json!("three_term_elimination");
        } else {
            root["consequence"] = json!("no_right_inverse_at_zero");
        }
    } else if s["kind"] == "strict_augmentation" {
        root["scalars"] = s["scalars"].clone();
        root["scope"] = json!("strict_rank_one_positive_arity");
    }
    let mut ids = BTreeMap::new();
    let mut nodes = vec![];
    need(choice.slots.len() == 3, "wrong lift graph")?;
    for (slot, evidence) in choice.slots.iter().zip([system, answer, root]) {
        let n = node(slot, &req.goal(choice, slot)?, evidence, &ids)?;
        ids.insert(slot.id.clone(), digest(&n));
        nodes.push(n);
    }
    let candidate = json!({"rule":choice.rule,"strategy":choice.strategy,"nodes":nodes});
    need(
        prior.is_none_or(|x| x == &candidate),
        "changed lift evidence",
    )?;
    Ok(candidate)
}
