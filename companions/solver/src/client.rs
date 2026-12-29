//! Typed access to Rust composition and the installed Lean reviewer.
//! Arithmetic acceptance alone never yields a formal receipt.
use crate::{composition::CompositionRequest, digest, wire, Composer};
use serde_json::{json, Value};
use std::io::{Read, Write};
use std::path::Path;
use std::process::{Command, Stdio};

type Result<T> = std::result::Result<T, String>;
const MAX: u64 = 64 << 20;

/// The exact retained question including policy and resource limits.
pub struct Question(Value);
/// A plan carries no mathematical verdict.
pub struct Plan(Value);
/// A proposed derivation, including its accounting ledger.
pub struct Candidate(Value);
/// A checked derivation that may still require Lean.
pub struct ArithmeticReview(Value);
/// Evidence returned only after the external verifier succeeds.
pub struct FormalReview(Value);

pub enum Search {
    Open { report: Value },
    Constructed(Candidate),
}

impl Question {
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        if bytes.len() as u64 > MAX {
            return Err("request byte limit".into());
        }
        wire::validate_bytes(bytes)?;
        let q = serde_json::from_slice(bytes).map_err(|e| e.to_string())?;
        CompositionRequest::parse(&q)?;
        Ok(Self(q))
    }
    pub fn plan(&self) -> Result<Plan> {
        Composer::plan(&self.0).map(Plan)
    }
    pub fn solve(&self) -> Result<Search> {
        let r = Composer::solve(&self.0)?;
        match r["status"].as_str() {
            Some("constructed") => Ok(Search::Constructed(Candidate(r))),
            Some("open") => Ok(Search::Open { report: r }),
            _ => Err("unexpected producer status".into()),
        }
    }
    pub fn check(&self, evidence: &Value) -> Result<ArithmeticReview> {
        Composer::check(&self.0, evidence).map(ArithmeticReview)
    }
}
impl Plan {
    pub fn alternatives(&self) -> &[Value] {
        self.0["alternatives"]
            .as_array()
            .expect("planner alternatives")
    }
}
impl Candidate {
    pub fn evidence(&self) -> &Value {
        &self.0["candidate"]
    }
}
impl ArithmeticReview {
    pub fn requires_lean(&self) -> bool {
        self.0["requires_lean"] == true
    }
    pub fn receipt(&self) -> &Value {
        &self.0
    }
}
impl FormalReview {
    pub fn objective_met(&self) -> bool {
        self.0["verification"]["objective_met"] == true
    }
    pub fn proof(&self) -> &Value {
        &self.0["proof"]
    }
    pub fn receipt(&self) -> &Value {
        &self.0["verification"]
    }
}

/// Use absolute paths configured by the application, never by a request.
/// Python must be from the matching installed wheel. Only the isolated reviewer
/// runs in the child process. No native solver path is passed to it.
pub struct Reviewer<'a> {
    pub python: &'a Path,
    pub lean: &'a Path,
}
impl Reviewer<'_> {
    pub fn certify(&self, q: &Question, c: &Candidate) -> Result<FormalReview> {
        if c.0["request_sha256"] != digest(&q.0) || !q.check(c.evidence())?.requires_lean() {
            return Err("mismatched or nonformal candidate".into());
        }
        self.review(q, json!({"plan":q.plan()?.0,"answer":c.0}))
    }
    pub fn replay(&self, q: &Question, proof: &Value) -> Result<FormalReview> {
        self.review(q, json!({"proof":proof}))
    }
    fn review(&self, q: &Question, mut input: Value) -> Result<FormalReview> {
        if !self.python.is_absolute()
            || !self.lean.is_absolute()
            || q.0["objective"]["formal"] != true
        {
            return Err("absolute runtime paths and a formal question are required".into());
        }
        input["request"] = q.0.clone();
        let data = serde_json::to_vec(&input).map_err(|e| e.to_string())?;
        if data.len() as u64 > MAX {
            return Err("review input byte limit".into());
        }
        let mut child = Command::new(self.python)
            .args(["-IB", "-m", "encabulator_mcp.formal_driver"])
            .arg(self.lean)
            .env_remove("ENCABULATOR_NATIVE")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .map_err(|e| e.to_string())?;
        let mut bytes = Vec::new();
        let written = child.stdin.take().expect("piped input").write_all(&data);
        // Drop stdin before waiting for a reviewer reading to EOF.
        let pipe = written.and_then(|_| {
            child
                .stdout
                .take()
                .expect("piped output")
                .take(MAX + 1)
                .read_to_end(&mut bytes)
        });
        if pipe.is_err() || bytes.len() as u64 > MAX {
            let _ = child.kill();
            let _ = child.wait();
            return Err("review I/O or result limit".into());
        }
        if !child.wait().map_err(|e| e.to_string())?.success() {
            return Err("installed review did not verify a formal proof".into());
        }
        wire::validate_bytes(&bytes)?;
        let out: Value = serde_json::from_slice(&bytes).map_err(|e| e.to_string())?;
        if out["verification"]["formal"] != true
            || !out["verification"]["objective_met"].is_boolean()
            || out["proof"]["request_sha256"] != digest(&q.0)
            || out["proof"]["formal_receipt"].is_null()
            || input.get("proof").is_some_and(|p| p != &out["proof"])
            || input
                .get("answer")
                .is_some_and(|a| a["candidate"] != out["proof"]["candidate"])
        {
            return Err("unbound external review".into());
        }
        Ok(FormalReview(out))
    }
}
