//! Policy 2 ranks admissible routes by the resources left for a complete
//! proof. A reservation is a planning estimate, never a proof of feasibility
//! or permission to disregard a premise or a verifier limit.
use super::*;

const PIN: &str = "0000000000000000000000000000000000000000000000000000000000000000";

fn proof_bytes(candidate: &V) -> Res<usize> {
    // All five pins have fixed width. The candidate itself can be very large,
    // so count it once and replace the four bytes of the null placeholder.
    let wrapper = json!({"format":"encabulator/composition-proof-v1","candidate":null,
        "request_sha256":PIN,"registry_sha256":PIN,"subject_sha256":PIN,
        "checker_sha256":PIN,"plan_sha256":PIN,"formal_receipt":null});
    Ok(size(&wrapper)? + size(candidate)? - 5)
}

pub(super) fn panel_cost(g: &V) -> Res<(usize, usize)> {
    // Each block contributes exactly one row. An identically zero panel
    // uses two cancelling target terms so its row identifier survives.
    let blocks = array(&g["blocks"])?;
    let (mut entries, mut targets) = (0, 0);
    for block in blocks {
        targets += array(&block["target"])?.len();
        for column in array(&block["columns"])? {
            entries += array(column)?.len();
        }
    }
    let build = 1 + array(&g["variables"])?.len() + 2 * blocks.len() + entries + targets;
    Ok((build, build + entries + blocks.len()))
}

fn minimum_evidence() -> V {
    json!({"format":"encabulator/relation-member-v1","goal_sha256":PIN,"row_keys_sha256":PIN,
        "leaf":{"format":"encabulator/linear-certificate-v1","kind":"solve",
            "matrix_sha256":PIN,"rhs_sha256":PIN,"certificate":{"solution":[],"witness":null}}})
}

fn tier(req: &CompositionRequest, a: &Choice, prior: Option<&V>) -> Res<u8> {
    if !a.missing.is_empty() || a.engine != "rust" {
        return Ok(3);
    }
    // Search::new has already checked the budget and bound the checkpoint.
    // The portable proof must still replay every node, including cached ones.
    let spent = |key: &str| prior.and_then(|p| p["work"][key].as_u64()).unwrap_or(0) as usize;
    let mut keys = BTreeSet::new();
    let mut attempts = spent("attempts");
    let mut construct = spent("construct");
    let mut review = 0;
    let mut nodes = Vec::new();
    let mut hashes = BTreeMap::new();
    for slot in &a.slots {
        let g = req.goal(a, slot)?;
        let key = digest(&g);
        let fresh = prior.is_none_or(|p| p["leaves"].get(&key).is_none()) && keys.insert(key);
        if fresh {
            attempts += 1;
            construct += 1;
        }
        let evidence = if req.kind == "rational_panels" {
            let (build, replay) = panel_cost(&g)?;
            if fresh {
                construct += build;
            }
            review += replay;
            minimum_evidence()
        } else {
            V::Null
        };
        nodes.push(node(slot, &g, evidence, &hashes)?);
        hashes.insert(slot.id.clone(), PIN.to_owned());
    }
    let proof = proof_bytes(&json!({"rule":a.rule,"strategy":a.strategy,"nodes":nodes}))?;
    let replay = a.estimate["min_replay_work"].as_u64().unwrap() as usize;
    let structural = a.slots.len() + proof / 64;
    if attempts > req.attempts
        || construct > req.construct
        || proof > req.bytes
        || spent("replay") + replay > req.replay
        || structural + review.max(replay) > req.replay
    {
        return Ok(2);
    }
    // Before solving the root, any local witness might need rebinding.
    // A forced joint rule is still allowed to try and checkpoint its leaves.
    let rechecks = if a.strategy == "joint" {
        a.slots.len() - 1
    } else {
        0
    };
    Ok(u8::from(
        attempts + rechecks > req.attempts || construct + rechecks > req.construct,
    ))
}

pub(super) fn prioritize(
    req: &CompositionRequest,
    choices: &mut [Choice],
    prior: Option<&V>,
) -> Res<()> {
    // Stable sort preserves policy 1 and explicit hints within each tier.
    let mut tiers = BTreeMap::new();
    for a in choices.iter() {
        tiers.insert(a.strategy.clone(), tier(req, a, prior)?);
    }
    choices.sort_by_key(|a| tiers[&a.strategy]);
    Ok(())
}

/// Price the actual shared solution, which may dwarf the empty-vector floor.
/// The independent verifier counts structural work separately from each
/// native pass. Leave room for the coordinator's receipt, trace and counters.
pub(super) fn exportable(
    req: &CompositionRequest,
    joint: &Choice,
    candidate: &V,
    trace: &[V],
) -> Res<bool> {
    let proof = proof_bytes(candidate)?;
    let mut replay = joint.slots.len() + proof / 64;
    for slot in &joint.slots {
        replay += panel_cost(&req.goal(joint, slot)?)?.1;
    }
    let trace_bytes = size(&json!(trace))?;
    Ok(proof + trace_bytes + 1024 <= req.bytes && replay <= req.replay)
}
