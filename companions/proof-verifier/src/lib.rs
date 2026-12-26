#![forbid(unsafe_code)]

mod arithmetic;
#[cfg(test)]
mod arithmetic_tests;
mod bernstein;
mod conditional;
#[cfg(test)]
mod conditional_tests;
mod extensions;
mod filter;
#[cfg(test)]
mod filter_tests;
mod gram_energy;
#[cfg(test)]
mod gram_energy_tests;
#[cfg(test)]
mod linear_policy_tests;
mod rules;
mod sparse;
mod wire;

use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::fmt;
use std::sync::LazyLock;

pub use conditional::{default_conditional_policy, verify_conditional};
pub use sparse::{sparse_policy, verify_sparse};
pub use wire::{canonical_bytes, MAX_WIRE_BYTES};

/// Wire format shared with the Encabulator proof planner.
pub const PROOF_FORMAT: &str = "riemann-encabulator/proof-v1";

type Result<T> = std::result::Result<T, VerificationError>;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Status {
    InvalidInput,
    Rejected,
    Unsupported,
    ResourceLimit,
}

impl Status {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::InvalidInput => "invalid_input",
            Self::Rejected => "rejected",
            Self::Unsupported => "unsupported",
            Self::ResourceLimit => "resource_limit",
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct VerificationError {
    pub status: Status,
    pub phase: &'static str,
    pub message: &'static str,
}

impl VerificationError {
    fn new(status: Status, message: &'static str) -> Self {
        Self {
            status,
            phase: "replay",
            message,
        }
    }

    fn in_phase(mut self, phase: &'static str) -> Self {
        self.phase = phase;
        self
    }

    pub fn as_json(self) -> Value {
        json!({"status": self.status.as_str(), "phase": self.phase, "message": self.message})
    }
}

impl fmt::Display for VerificationError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            out,
            "{} ({}): {}",
            self.status.as_str(),
            self.phase,
            self.message
        )
    }
}

impl std::error::Error for VerificationError {}

fn require(condition: bool, status: Status, message: &'static str) -> Result<()> {
    condition
        .then_some(())
        .ok_or_else(|| VerificationError::new(status, message))
}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

// Only the embedded sources and static rule tables are shared across replays.
// Each request must still hash its own proof, independent target and policy.
fn verifier_digest() -> &'static str {
    static SOURCE: LazyLock<String> = LazyLock::new(hash_verifier_sources);
    &SOURCE
}

fn hash_verifier_sources() -> String {
    let sources: &[(&str, &[u8])] = &[
        ("Cargo.lock", include_bytes!("../Cargo.lock")),
        ("src/lib.rs", include_bytes!("lib.rs")),
        ("src/arithmetic.rs", include_bytes!("arithmetic.rs")),
        ("src/bernstein.rs", include_bytes!("bernstein.rs")),
        ("src/conditional.rs", include_bytes!("conditional.rs")),
        ("src/extensions.rs", include_bytes!("extensions.rs")),
        ("src/filter.rs", include_bytes!("filter.rs")),
        ("src/gram_energy.rs", include_bytes!("gram_energy.rs")),
        ("src/rules.rs", include_bytes!("rules.rs")),
        ("src/sparse.rs", include_bytes!("sparse.rs")),
        ("src/wire.rs", include_bytes!("wire.rs")),
    ];
    let mut hash = Sha256::new();
    hash.update(b"encabulator-proof-verifier/source-v1\0");
    for (name, bytes) in sources {
        hash.update(name.as_bytes());
        hash.update([0]);
        hash.update((bytes.len() as u64).to_be_bytes());
        hash.update(bytes);
    }
    format!("{:x}", hash.finalize())
}

/// Obtain a canonical policy to save and pass explicitly to `verify`.
pub fn default_policy() -> Value {
    wire::default_policy()
}

/// Opt into only the filter problem and exact optimum rules.
/// This does not authorize interval or conditional proofs.
/// Policy version 2: only the linear rules, which may use up to 1,024
/// variables. Version 1 policies verify exactly as before.
pub fn linear_policy() -> Value {
    wire::linear_policy()
}

pub fn optimum_policy() -> Value {
    let mut policy = default_policy();
    policy["allowedRules"] = json!([filter::OPTIMUM, filter::PROBLEM]);
    policy
}

/// Opt into only the problem and the exact rational bounds rule.
pub fn bounds_policy() -> Value {
    let mut policy = default_policy();
    policy["allowedRules"] = json!([filter::BOUNDS, filter::PROBLEM]);
    policy
}

/// Inspect a canonical proof's dependency graph and declared target under a caller policy.
/// Inspection does not evaluate witnesses or issue a verification receipt.
pub fn inspect(proof: &[u8], policy: &[u8]) -> Result<Value> {
    let settings = wire::Policy::parse(policy).map_err(|error| error.in_phase("policy"))?;
    let parsed = wire::parse(proof, settings.limits).map_err(|error| error.in_phase("proof"))?;
    let mut work = arithmetic::Arithmetic::new(settings.limits);
    let graph =
        rules::inspect(&parsed, &settings, &mut work).map_err(|error| error.in_phase("inspect"))?;
    Ok(json!({
        "format": "riemann-encabulator/proof-inspection-v1",
        "status": "inspected",
        "proofSha256": digest(proof),
        "policySha256": digest(policy),
        "graph": graph,
    }))
}

/// Replay a closed proof DAG using the supplied canonical goal and policy.
///
/// The returned receipt binds the exact three input byte sequences and the
/// executable rule registry. Only an independently matched result is established.
pub fn verify(proof: &[u8], goal: &[u8], policy: &[u8]) -> Result<Value> {
    let settings = wire::Policy::parse(policy).map_err(|error| error.in_phase("policy"))?;
    let expected = wire::parse(goal, settings.limits).map_err(|error| error.in_phase("goal"))?;
    let mut work = arithmetic::Arithmetic::new(settings.limits.for_goal(&expected));
    rules::check_goal(&expected, &mut work).map_err(|error| error.in_phase("goal"))?;
    let parsed = wire::parse(proof, settings.limits).map_err(|error| error.in_phase("proof"))?;
    let statement = rules::replay(&parsed, &settings, &mut work)?;
    require(
        statement == expected,
        Status::Rejected,
        "independent target mismatch",
    )?;
    static REGISTRY: LazyLock<Result<String>> =
        LazyLock::new(|| Ok(digest(&canonical_bytes(&rules::registry())?)));
    let registry_digest = REGISTRY.as_deref().map_err(|&error| error)?;
    let receipt = json!({
        "format": "riemann-encabulator/verification-receipt-v1",
        "status": "established",
        "statement": statement,
        "usedAssumptions": [],
        "work": work.used(),
        "proofSha256": digest(proof),
        "goalSha256": digest(goal),
        "policySha256": digest(policy),
        "registrySha256": registry_digest,
        "verifierSourceSha256": verifier_digest(),
    });
    Ok(receipt)
}
