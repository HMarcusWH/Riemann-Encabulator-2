#![forbid(unsafe_code)]

use encabulator_proof_verifier::{canonical_bytes, default_policy, verify, MAX_WIRE_BYTES};
use serde_json::{json, Value};
use std::error::Error;
use std::ffi::OsString;
use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::path::Path;
use std::process::ExitCode;

fn read_bounded(path: &Path) -> io::Result<Vec<u8>> {
    let metadata = fs::metadata(path)?;
    if !metadata.is_file() || metadata.len() > MAX_WIRE_BYTES as u64 {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "expected a bounded regular file",
        ));
    }
    let handle = File::open(path)?;
    if !handle.metadata()?.is_file() {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "expected a regular file",
        ));
    }
    let mut contents = Vec::new();
    handle
        .take((MAX_WIRE_BYTES + 1) as u64)
        .read_to_end(&mut contents)?;
    if contents.len() > MAX_WIRE_BYTES {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "file exceeds the wire limit",
        ));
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
        [command, proof, goal, policy] if command == "verify" => {
            let proof = read_bounded(Path::new(proof))?;
            let goal = read_bounded(Path::new(goal))?;
            let policy = read_bounded(Path::new(policy))?;
            match verify(&proof, &goal, &policy) {
                Ok(receipt) => {
                    emit(&receipt)?;
                    Ok(ExitCode::SUCCESS)
                }
                Err(error) => {
                    emit(&error.as_json())?;
                    Ok(ExitCode::from(1))
                }
            }
        }
        _ => {
            eprintln!("Usage: encabulator-proof-verifier policy\n       encabulator-proof-verifier verify <proof.json> <goal.json> <policy.json>");
            Ok(ExitCode::from(2))
        }
    }
}

fn main() -> ExitCode {
    match run(&std::env::args_os().skip(1).collect::<Vec<_>>()) {
        Ok(code) => code,
        Err(error) => {
            let _ = emit(
                &json!({"status": "input_error", "phase": "cli", "message": error.to_string()}),
            );
            ExitCode::from(2)
        }
    }
}
