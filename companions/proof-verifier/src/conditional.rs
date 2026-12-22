//! Conditional derivations over the typed propositions of the closed registry.

use crate::arithmetic::{write_matrix, Arithmetic, Scalar};
use crate::wire::{self, array, fields, index, string, Limits, Policy};
use crate::{
    canonical_bytes, digest, filter, require, rules, verifier_digest, Result, Status,
    VerificationError,
};
use num_traits::Signed;
use serde_json::{json, Value};
use std::collections::BTreeSet;
use std::sync::LazyLock;

const POLICY: &str = "riemann-encabulator/conditional-policy-v1";
const GOAL: &str = "riemann-encabulator/conditional-goal-v1";
const PROOF: &str = "riemann-encabulator/conditional-proof-v1";
const MAX_HYPOTHESES: usize = u64::BITS as usize;
const RULES: &[(&str, &str)] = &[
    (
        "addLowerBounds",
        "lower(A,a),lower(B,b) -> lower(A+B,a+b); equal dimensions",
    ),
    ("assume", "external authorized antecedent i -> antecedent i"),
    (
        "closedReplay",
        "checked closed proof-v1 -> reconstructed atom",
    ),
    (
        "positiveFromLowerBound",
        "lower(A,a) -> positiveDefinite(A); 0<a",
    ),
    ("weakenLowerBound", "lower(A,a) -> lower(A,b); b<=a"),
];

/// Default conditional policy with no authorized hypotheses and the default closed rules.
pub fn default_conditional_policy() -> Value {
    let names: Vec<_> = RULES.iter().map(|(name, _)| name).collect();
    json!({"format": POLICY, "allowedAssumptions": [], "allowedRules": names,
           "closedPolicy": crate::default_policy()})
}

fn format(value: &Value, expected: &str) -> Result<()> {
    require(
        string(value)? == expected,
        Status::Unsupported,
        "unknown conditional wire format",
    )
}

fn known(name: &str) -> Result<()> {
    require(
        RULES.iter().any(|(rule, _)| *rule == name),
        Status::Unsupported,
        "unknown conditional rule",
    )
}

fn check_atom(atom: &Value, work: &mut Arithmetic) -> Result<()> {
    require(
        !matches!(
            atom["type"].as_str(),
            Some(filter::OPTIMUM | filter::BOUNDS)
        ),
        Status::Unsupported,
        "filter goals are not conditional atoms",
    )?;
    rules::check_goal(atom, work)
}

fn atom_set(values: &[Value], work: &mut Arithmetic) -> Result<BTreeSet<Vec<u8>>> {
    require(
        values.len() <= MAX_HYPOTHESES,
        Status::ResourceLimit,
        "hypothesis count exceeds limit",
    )?;
    let mut identities = BTreeSet::new();
    for atom in values {
        check_atom(atom, work)?;
        require(
            identities.insert(canonical_bytes(atom)?),
            Status::InvalidInput,
            "duplicate typed hypothesis",
        )?;
    }
    Ok(identities)
}

struct Settings<'a> {
    closed: Policy,
    allowed: BTreeSet<&'a str>,
    assumptions: &'a [Value],
}

impl<'a> Settings<'a> {
    fn parse(value: &'a Value) -> Result<Self> {
        let [tag, hypotheses, names, base] = fields(
            value,
            [
                "format",
                "allowedAssumptions",
                "allowedRules",
                "closedPolicy",
            ],
        )?;
        format(tag, POLICY)?;
        require(
            base.get("format").and_then(Value::as_str) == Some(wire::POLICY_FORMAT),
            Status::Unsupported,
            "a conditional policy embeds a version 1 closed policy",
        )?;
        let closed = Policy::parse(&canonical_bytes(base)?)?;
        require(
            !closed.rules.iter().any(|name| filter::is_rule(name)),
            Status::Unsupported,
            "filter rules require standalone closed replay",
        )?;
        let mut allowed = BTreeSet::new();
        for value in array(names)? {
            let name = string(value)?;
            known(name)?;
            require(
                allowed.insert(name),
                Status::InvalidInput,
                "duplicate conditional rule in policy",
            )?;
        }
        Ok(Self {
            closed,
            allowed,
            assumptions: array(hypotheses)?,
        })
    }
}

struct Node {
    atom: Value,
    used: u64,
}

fn parent<'a>(ref_id: &Value, nodes: &'a [Node], referenced: &mut [bool]) -> Result<&'a Node> {
    let i = index(ref_id)?;
    let fact = nodes.get(i).ok_or_else(|| {
        VerificationError::new(Status::InvalidInput, "premise is missing or forward")
    })?;
    referenced[i] = true;
    Ok(fact)
}

fn bound(atom: &Value, work: &mut Arithmetic) -> Result<Scalar> {
    require(
        atom["type"] == "matrixLowerBound",
        Status::Rejected,
        "inference requires a matrix lower bound",
    )?;
    work.parse_scalar(&atom["lowerBound"])
}

fn add_lower_bounds(left: &Value, right: &Value, work: &mut Arithmetic) -> Result<Value> {
    let a = bound(left, work)?;
    let b = bound(right, work)?;
    let mut matrix = work.symmetric(&left["matrix"])?;
    let other = work.symmetric(&right["matrix"])?;
    require(
        matrix.len() == other.len(),
        Status::Rejected,
        "lower bounds have different dimensions",
    )?;
    for (row, other_row) in matrix.iter_mut().zip(other) {
        for (x, y) in row.iter_mut().zip(other_row) {
            *x = work.add(x, &y)?;
        }
    }
    let sum = work.add(&a, &b)?;
    Ok(
        json!({"type": "matrixLowerBound", "matrix": write_matrix(&matrix),
              "lowerBound": sum.to_string()}),
    )
}

fn replay(
    proof: &Value,
    antecedents: &[Value],
    settings: &Settings<'_>,
    work: &mut Arithmetic,
) -> Result<Node> {
    let [tag, steps] = fields(proof, ["format", "steps"])?;
    format(tag, PROOF)?;
    let steps = array(steps)?;
    let limits = settings.closed.limits;
    let mut step_count = steps.len();
    require(
        !steps.is_empty(),
        Status::InvalidInput,
        "empty conditional proof",
    )?;
    require(
        step_count <= limits.steps,
        Status::ResourceLimit,
        "conditional step budget exceeded",
    )?;
    let mut nodes = Vec::with_capacity(step_count);
    let mut referenced = vec![false; step_count];
    let mut retained_bytes = 0;
    for step in steps {
        work.tick()?;
        let rule = string(&step["rule"])?;
        known(rule)?;
        require(
            settings.allowed.contains(rule),
            Status::Rejected,
            "conditional rule disabled by policy",
        )?;
        let (atom, used) = match rule {
            "assume" => {
                let [_, hypothesis] = fields(step, ["rule", "hypothesis"])?;
                let i = index(hypothesis)?;
                let atom = antecedents.get(i).ok_or_else(|| {
                    VerificationError::new(
                        Status::Rejected,
                        "hypothesis is absent from external sequent",
                    )
                })?;
                (atom.clone(), 1u64 << i)
            }
            "closedReplay" => {
                let [_, proof] = fields(step, ["rule", "proof"])?;
                let inner = wire::parse(string(proof)?.as_bytes(), limits)?;
                step_count += array(&inner["steps"])?.len();
                require(
                    step_count <= limits.steps,
                    Status::ResourceLimit,
                    "conditional step budget exceeded",
                )?;
                (rules::replay(&inner, &settings.closed, work)?, 0)
            }
            "addLowerBounds" => {
                let [_, a, b] = fields(step, ["rule", "left", "right"])?;
                let a = parent(a, &nodes, &mut referenced)?;
                let b = parent(b, &nodes, &mut referenced)?;
                (add_lower_bounds(&a.atom, &b.atom, work)?, a.used | b.used)
            }
            "weakenLowerBound" => {
                let [_, p, new] = fields(step, ["rule", "premise", "lowerBound"])?;
                let p = parent(p, &nodes, &mut referenced)?;
                let old = bound(&p.atom, work)?;
                require(
                    work.parse_scalar(new)? <= old,
                    Status::Rejected,
                    "cannot strengthen a lower bound",
                )?;
                (
                    json!({"type": "matrixLowerBound", "matrix": p.atom["matrix"], "lowerBound": new}),
                    p.used,
                )
            }
            "positiveFromLowerBound" => {
                let [_, p] = fields(step, ["rule", "premise"])?;
                let p = parent(p, &nodes, &mut referenced)?;
                require(
                    bound(&p.atom, work)?.is_positive(),
                    Status::Rejected,
                    "strictly positive lower bound required",
                )?;
                (
                    json!({"type": "positiveDefinite", "matrix": p.atom["matrix"]}),
                    p.used,
                )
            }
            _ => unreachable!("checked against the conditional registry"),
        };
        check_atom(&atom, work)?;
        retained_bytes += canonical_bytes(&atom)?.len();
        require(
            retained_bytes <= limits.bytes,
            Status::ResourceLimit,
            "conditional fact storage budget exceeded",
        )?;
        nodes.push(Node { atom, used });
    }
    // Every non-root node must feed a later node. With strictly backward references,
    // this is equivalent to reachability from the final node.
    require(
        referenced[..steps.len() - 1].iter().all(|used| *used),
        Status::Rejected,
        "conditional proof contains unreachable steps",
    )?;
    Ok(nodes.pop().expect("nonempty proof"))
}

/// Verify an independently supplied sequent under an independently supplied policy.
/// A conditional receipt preserves the exact hypotheses required by its root.
pub fn verify_conditional(proof: &[u8], goal: &[u8], policy: &[u8]) -> Result<Value> {
    let policy_value = wire::parse(policy, Limits::DEFAULT).map_err(|e| e.in_phase("policy"))?;
    let settings = Settings::parse(&policy_value).map_err(|e| e.in_phase("policy"))?;
    let limits = settings.closed.limits;
    let mut work = Arithmetic::new(limits);
    let allowed = atom_set(settings.assumptions, &mut work).map_err(|e| e.in_phase("policy"))?;
    let sequent = wire::parse(goal, limits).map_err(|e| e.in_phase("goal"))?;
    let parse_sequent = |work: &mut Arithmetic| -> Result<_> {
        let [tag, hypotheses, consequent] =
            fields(&sequent, ["format", "antecedents", "consequent"])?;
        format(tag, GOAL)?;
        let antecedents = array(hypotheses)?;
        require(
            atom_set(antecedents, work)?.is_subset(&allowed),
            Status::Rejected,
            "sequent contains unauthorized hypotheses",
        )?;
        check_atom(consequent, work)?;
        Ok((antecedents, consequent))
    };
    let (antecedents, consequent) = parse_sequent(&mut work).map_err(|e| e.in_phase("goal"))?;
    let parsed = wire::parse(proof, limits).map_err(|e| e.in_phase("proof"))?;
    let root = replay(&parsed, antecedents, &settings, &mut work)?;
    require(
        root.atom == *consequent,
        Status::Rejected,
        "independent consequent mismatch",
    )?;
    let indices: Vec<_> = (0..antecedents.len())
        .filter(|i| root.used & (1u64 << i) != 0)
        .collect();
    let assumptions: Vec<_> = indices.iter().map(|&i| &antecedents[i]).collect();
    static REGISTRY: LazyLock<Result<String>> = LazyLock::new(|| {
        let registry = json!({"format": "riemann-encabulator/conditional-registry-v1",
                              "rules": RULES, "closed": rules::registry()});
        Ok(digest(&canonical_bytes(&registry)?))
    });
    let registry_digest = REGISTRY.as_deref().map_err(|&error| error)?;
    let receipt = json!({
        "format": "riemann-encabulator/conditional-receipt-v1",
        "status": if assumptions.is_empty() { "established" } else { "conditional" },
        "statement": root.atom, "usedAssumptions": assumptions, "usedAntecedentIndices": indices,
        "work": work.used(), "proofSha256": digest(proof), "goalSha256": digest(goal),
        "policySha256": digest(policy), "registrySha256": registry_digest,
        "verifierSourceSha256": verifier_digest(),
    });
    canonical_bytes(&receipt)?;
    Ok(receipt)
}
