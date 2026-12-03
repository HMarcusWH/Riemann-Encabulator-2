#![forbid(unsafe_code)]

use encabulator_proof_verifier::{
    canonical_bytes, default_conditional_policy, default_policy, inspect, verify,
    verify_conditional, Status, VerificationError, MAX_WIRE_BYTES,
};
use serde_json::{json, Value};
use std::error::Error;
use std::ffi::OsString;
use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::path::Path;
use std::process::ExitCode;

fn read_bounded(path: &Path, phase: &'static str) -> Result<Vec<u8>, Box<dyn Error>> {
    let oversized = VerificationError {
        status: Status::ResourceLimit,
        phase,
        message: "wire byte budget exceeded",
    };
    let metadata = fs::metadata(path)?;
    if metadata.len() > MAX_WIRE_BYTES as u64 && metadata.is_file() {
        return Err(oversized.into());
    }
    if !metadata.is_file() {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "expected a regular file").into());
    }
    let handle = File::open(path)?;
    if !handle.metadata()?.is_file() {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "expected a regular file").into());
    }
    let mut contents = Vec::new();
    handle
        .take((MAX_WIRE_BYTES + 1) as u64)
        .read_to_end(&mut contents)?;
    if contents.len() > MAX_WIRE_BYTES {
        return Err(oversized.into());
    }
    Ok(contents)
}

fn emit(value: &Value) -> Result<(), Box<dyn Error>> {
    io::stdout().lock().write_all(&canonical_bytes(value)?)?;
    Ok(())
}

fn run(args: &[OsString]) -> Result<ExitCode, Box<dyn Error>> {
    match args {
        [command] if command == "policy" => {
            emit(&default_policy())?;
            Ok(ExitCode::SUCCESS)
        }
        [command] if command == "conditional-policy" => {
            emit(&default_conditional_policy())?;
            Ok(ExitCode::SUCCESS)
        }
        [command, proof, policy] if command == "inspect" => {
            let proof = read_bounded(Path::new(proof), "proof")?;
            let policy = read_bounded(Path::new(policy), "policy")?;
            emit(&inspect(&proof, &policy)?)?;
            Ok(ExitCode::SUCCESS)
        }
        [command, proof, goal, policy] if command == "verify" => {
            let proof = read_bounded(Path::new(proof), "proof")?;
            let goal = read_bounded(Path::new(goal), "goal")?;
            let policy = read_bounded(Path::new(policy), "policy")?;
            emit(&verify(&proof, &goal, &policy)?)?;
            Ok(ExitCode::SUCCESS)
        }
        [command, proof, sequent, policy] if command == "verify-conditional" => {
            let proof = read_bounded(Path::new(proof), "proof")?;
            let sequent = read_bounded(Path::new(sequent), "goal")?;
            let policy = read_bounded(Path::new(policy), "policy")?;
            emit(&verify_conditional(&proof, &sequent, &policy)?)?;
            Ok(ExitCode::SUCCESS)
        }
        _ => {
            eprintln!("Usage: encabulator-proof-verifier policy | conditional-policy\n       encabulator-proof-verifier inspect <proof.json> <policy.json>\n       encabulator-proof-verifier verify <proof.json> <goal.json> <policy.json>\n       encabulator-proof-verifier verify-conditional <proof.json> <sequent.json> <policy.json>");
            Ok(ExitCode::from(2))
        }
    }
}

fn main() -> ExitCode {
    match run(&std::env::args_os().skip(1).collect::<Vec<_>>()) {
        Ok(code) => code,
        Err(error) => {
            if let Some(error) = error.downcast_ref::<VerificationError>() {
                let _ = emit(&error.as_json());
                return ExitCode::from(1);
            }
            let _ = emit(
                &json!({"status": "input_error", "phase": "cli", "message": error.to_string()}),
            );
            ExitCode::from(2)
        }
    }
}
