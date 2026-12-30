//! Closed, versioned composition. A plan authorizes no conclusion. The
//! verifier re-instantiates the selected recipe from the original question.
mod budget;
mod check;
mod contracted;
mod indexed;
pub(crate) mod integral;
mod lift;
mod roles;
pub(crate) use roles::role_table;
mod search;
mod types;
mod window;
use crate::{array, digest, exact, Res};
use serde_json::{json, Value as V};
use std::collections::{BTreeMap, BTreeSet};
pub use types::{registry, CompositionRequest};

pub struct Composer;

fn condition_node(req: &CompositionRequest, choice: &Choice, answer: V) -> Res<V> {
    let slot = &choice.slots[0];
    let goal = req.goal(choice, slot)?;
    let evidence = json!({"family_sha256":digest(req.subject),"conditions":answer});
    let record = node(slot, &goal, evidence, &BTreeMap::new())?;
    Ok(json!({"rule":choice.rule,"strategy":choice.strategy,"nodes":[record]}))
}

impl Composer {
    pub fn plan(input: &V) -> Res<V> {
        let q = CompositionRequest::parse(input)?;
        let choices = q.choices()?;
        let missing: BTreeSet<_> = choices
            .iter()
            .filter(|x| !x.missing.iter().any(|m| m == "required_rule"))
            .flat_map(|x| x.missing.iter())
            .collect();
        Ok(
            json!({"format":"encabulator/composition-plan-v1","status":"planned",
          "request_sha256":digest(input),"subject_sha256":digest(q.subject),
          "registry_sha256":digest(registry()),"alternatives":choices.iter().map(|x|x.describe()).collect::<Vec<_>>(),
          "missing":if choices.iter().any(|a|a.missing.is_empty()){json!([])}else{json!(missing)}}),
        )
    }

    /// Produce native candidates only. A source theorem requiring Lean still
    /// needs the independent formal checker. No candidate claims that step.
    pub fn solve(input: &V) -> Res<V> {
        search::solve(input, None)
    }
    /// Opt in to adaptive rational-panel proposals. The rule, certificate
    /// format and replay contract are exactly those of the original request.
    pub fn solve_adaptive(input: &V) -> Res<V> {
        search::adaptive_solve(input)
    }
    pub fn check(input: &V, candidate: &V) -> Res<V> {
        check::check(input, candidate)
    }
}

pub fn run(op: &str, args: &V) -> Res<V> {
    match op {
        "capabilities" => {
            exact(args, &[])?;
            Ok(json!({
                "format":"encabulator/composition-capabilities-v1","version":1,
                "registry_sha256":digest(registry()),
                "causal_evidence":["block_pivot","shears","projection"]
            }))
        }
        "plan" => Composer::plan(args),
        "solve" => Composer::solve(args),
        "adaptive" | "solve_adaptive" => Composer::solve_adaptive(args),
        "check" => {
            exact(args, &["request", "candidate"])?;
            Composer::check(&args["request"], &args["candidate"])
        }
        "continue" => {
            exact(args, &["request", "checkpoint"])?;
            search::solve(&args["request"], Some(&args["checkpoint"]))
        }
        _ => Err("unknown composition operation".into()),
    }
}

fn need(ok: bool, reason: &str) -> Res<()> {
    if ok {
        Ok(())
    } else {
        Err(reason.into())
    }
}
fn size(v: &V) -> Res<usize> {
    Ok(serde_json::to_vec(v).map_err(|e| e.to_string())?.len() + 1)
}

#[derive(Debug, Clone)]
struct Slot {
    id: String,
    method: String,
    parents: Vec<String>,
}
#[derive(Debug, Clone)]
struct Choice {
    rule: String,
    strategy: String,
    slots: Vec<Slot>,
    missing: Vec<String>,
    engine: String,
    depth: usize,
    priority: usize,
    estimate: V,
}
impl Choice {
    fn describe(&self) -> V {
        json!({"rule":self.rule,"strategy":self.strategy,"engine":self.engine,"missing":self.missing,
        "estimate":self.estimate,"depth":self.depth,"nodes":self.slots.len(),
        "slots":self.slots.iter().map(|x|json!({"id":x.id,"method":x.method,"parents":x.parents})).collect::<Vec<_>>()})
    }
}
/// Parent identities cover the complete proof, not just its yes/no answer.
fn node(slot: &Slot, goal: &V, evidence: V, prior: &BTreeMap<String, String>) -> Res<V> {
    let parents = slot
        .parents
        .iter()
        .map(|p| {
            let h = prior.get(p).ok_or("missing or cyclic dependency")?;
            Ok(json!({"id":p,"role":"inference","receipt_sha256":h}))
        })
        .collect::<Res<Vec<_>>>()?;
    Ok(
        json!({"id":slot.id,"method":slot.method,"goal_sha256":digest(goal),
      "parents":parents,"evidence":evidence}),
    )
}
