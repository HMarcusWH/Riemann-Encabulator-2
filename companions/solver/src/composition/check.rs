use super::*;
use crate::{api::composition_leaf, Meter};

pub(super) fn missing(slot: &Slot, choice: &Choice, claim: &V) -> Option<String> {
    let key = match slot.id.as_str() {
        "exact" => match choice.strategy.as_str() {
            "entering" => "entering",
            "exiting" => "exiting",
            _ => "exact",
        },
        "target" => "conditional",
        "cycles" => "RE_zero",
        "w" if choice.strategy == "crossing" => "W_zero_by_crossing",
        "w" => "W_zero",
        "root" if slot.method == "convergence_boardman" => "strong_convergence",
        _ if choice.strategy == "joint" => "member",
        _ => return None,
    };
    (claim[key] != true).then(|| {
        claim["missing"]
            .as_array()
            .and_then(|a| a.first())
            .and_then(V::as_str)
            .unwrap_or(key)
            .to_owned()
    })
}

pub(super) fn select<'a>(candidate: &V, choices: &'a [Choice]) -> Res<&'a Choice> {
    exact(candidate, &["rule", "strategy", "nodes"])?;
    choices
        .iter()
        .find(|c| {
            c.rule == candidate["rule"]
                && c.strategy == candidate["strategy"]
                && c.missing.is_empty()
                && c.engine == "rust"
        })
        .ok_or("unsupported or unauthorized composition".into())
}

/// Validate exactly one submitted derivation, in topological order. No
/// solver is invoked to find a replacement for a missing or invalid proof.
pub(super) fn check(input: &V, candidate: &V) -> Res<V> {
    let mut req = CompositionRequest::parse(input)?;
    let choices = req.choices()?;
    let choice = select(candidate, &choices)?;
    let nodes = array(&candidate["nodes"])?;
    need(
        nodes.len() == choice.slots.len() && size(candidate)? <= req.bytes,
        "candidate extent",
    )?;
    let mut meter = Meter::new(req.replay, req.bits);
    if req.kind == "parametric" {
        // Native replay checks the canonical search. The portable verifier
        // proves the identities directly, including integer generator lifts.
        let (answer, work, _) = crate::conditions::measured(
            req.subject,
            req.replay.min(req.construct),
            req.bits,
            req.attempts,
        )?;
        need(
            !answer["formula"].is_null()
                && condition_node(&req, choice, answer.clone())? == *candidate,
            "changed family, assignment, or condition certificate",
        )?;
        return Ok(json!({"status":"checked","request_sha256":digest(input),
            "candidate_sha256":digest(candidate),"conclusion":answer,"rule":choice.rule,
            "strategy":choice.strategy,"replay_work":work,"formal":false,
            "requires_lean":input["objective"]["formal"]==true}));
    }
    if req.kind == "contracted_convergence"
        || crate::lifts::KINDS.contains(&req.kind)
        || req.kind == "integral_schur"
        || crate::ic::KINDS.contains(&req.kind)
    {
        let root = if req.kind == "contracted_convergence" {
            contracted::verify(&req, choice, candidate, &mut meter)?
        } else if crate::lifts::KINDS.contains(&req.kind) {
            lift::derive(&req, choice, Some(candidate), &mut meter)?;
            nodes[2]["evidence"].clone()
        } else if req.kind == "integral_schur" {
            integral::verify(&req, choice, candidate, &mut meter)?
        } else {
            indexed::verify(&mut req, choice, candidate, &mut meter)?
        };
        return Ok(
            json!({"status":"checked","request_sha256":digest(input),"candidate_sha256":digest(candidate),
           "conclusion":root,"rule":choice.rule,"strategy":choice.strategy,"replay_work":req.replay-meter.remaining(),
           "formal":false,"requires_lean":input["objective"]["formal"]==true}),
        );
    }
    let mut ids = BTreeMap::new();
    let mut witness: Option<&V> = None;
    let mut root = None;
    for (s, n) in choice.slots.iter().zip(nodes) {
        let g = req.goal(choice, s)?;
        need(
            &node(s, &g, n["evidence"].clone(), &ids)? == n,
            "changed proof dependency",
        )?;
        let c = composition_leaf(&g, &mut meter, Some(&n["evidence"]))?;
        need(
            missing(s, choice, &c).is_none(),
            "unproved composition premise",
        )?;
        if choice.strategy == "joint" {
            let x = &n["evidence"]["leaf"]["certificate"]["solution"];
            need(
                x.is_array() && witness.is_none_or(|a| a == x),
                "incompatible local coefficients",
            )?;
            witness = Some(x);
        }
        if s.id == "root" {
            root = Some(c);
        }
        ids.insert(s.id.clone(), digest(n));
    }
    let root = root.ok_or("no root")?;
    Ok(
        json!({"status":"checked","request_sha256":digest(input),"candidate_sha256":digest(candidate),
    "conclusion":root,"rule":choice.rule,"strategy":choice.strategy,"replay_work":req.replay-meter.remaining(),
    "formal":false,"requires_lean":input["objective"]["formal"]==true}),
    )
}
