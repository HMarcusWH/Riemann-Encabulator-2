//! Integral composition providers with a fixed, bounded reserve per replay.
//! Local data and the reduced object are distinct, source-bound obligations.
use super::*;
use crate::{ic, Meter};

const UNITS: usize = 32768;

fn package(req: &CompositionRequest, choice: &Choice, cert: &V) -> Res<V> {
    let mut lower = cert["witness"].clone();
    let mut local = json!({});
    let keys: &[&str] = match req.kind {
        "causal_complex" => &["selected", "det", "adj"],
        "k_calculation" => &["route", "scope"],
        "graded_adapter" => &["radius", "source_pin"],
        "integral_tower" => &["product", "image_divisors"],
        "presented_map" => &["source", "target", "augmented", "descent", "response"],
        _ => return Err("unknown IC method".into()),
    };
    for key in keys {
        if let Some(value) = lower.as_object_mut().ok_or("missing witness")?.remove(*key) {
            local[*key] = value;
        }
    }
    let mut ids = BTreeMap::new();
    let mut nodes = vec![];
    need(choice.slots.len() == 3, "integral obligations")?;
    for (slot, evidence) in choice
        .slots
        .iter()
        .zip([local, lower, cert["conclusion"].clone()])
    {
        let n = node(slot, &req.goal(choice, slot)?, evidence, &ids)?;
        ids.insert(slot.id.clone(), digest(&n));
        nodes.push(n);
    }
    Ok(json!({"rule":choice.rule,"strategy":choice.strategy,"nodes":nodes}))
}

pub(super) fn reserve(s: &V) -> usize {
    if s["kind"] != "causal_complex" {
        return UNITS;
    }
    // Small blocks retain their historical reserve. Larger supplied blocks
    // are charged for the full iteration even when many products are zero.
    let p: usize = s["cells"]
        .as_array()
        .expect("validated cells")
        .iter()
        .map(|r| r[0].as_u64().unwrap() as usize)
        .sum();
    let bands = s["bands"].as_array().unwrap().len();
    UNITS
        + if p > 6 {
            (p.pow(4) * bands.pow(2)).div_ceil(64)
        } else {
            0
        }
}

pub(super) fn build(req: &mut CompositionRequest, choice: &Choice, meter: &mut Meter) -> Res<V> {
    let bits = if req.kind == "presented_map" {
        65536
    } else {
        4096
    };
    need(meter.max_bits >= bits, "budget")?;
    meter.charge(reserve(req.subject))?;
    // Validation normalizes the source once. Consume that input and its
    // remaining arithmetic budget. A second phase prepares its own copy.
    let cert = match req.integral.take() {
        Some(prepared) => prepared.solve()?,
        None => ic::solve(req.subject)?,
    };
    package(req, choice, &cert)
}

// The native check compares the entire canonical derivation, including
// source and parent identifiers. The independent Python checker instead
// verifies identities and allows alternative valid presentation witnesses.
pub(super) fn verify(
    req: &mut CompositionRequest,
    choice: &Choice,
    candidate: &V,
    meter: &mut Meter,
) -> Res<V> {
    let canonical = build(req, choice, meter)?;
    need(canonical == *candidate, "changed integral derivation")?;
    Ok(canonical["nodes"][2]["evidence"].clone())
}
