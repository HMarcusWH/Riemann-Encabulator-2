#![forbid(unsafe_code)]

use encabulator_proof_verifier::{
    bounds_policy, canonical_bytes, default_conditional_policy, default_policy, inspect,
    linear_policy, optimum_policy, sparse_policy, verify, verify_conditional, verify_sparse,
    Status, VerificationError, MAX_WIRE_BYTES,
};
use serde_json::{json, Value};
use std::error::Error;
use std::ffi::OsString;
use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::path::Path;
use std::process::ExitCode;

#[cfg(not(target_os = "wasi"))]
const MAX_BATCH_ITEMS: usize = 100;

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

// Request: command byte (0 closed, 1 conditional, 2 sparse), then three framed inputs.
// Response: one-shot exit code byte, then one framed canonical JSON result.
// Every frame begins with a 32-bit big-endian byte length.
#[cfg(not(target_os = "wasi"))]
fn serve_batch(mut input: impl Read, mut output: impl Write) -> Result<(), Box<dyn Error>> {
    fn document(input: &mut impl Read) -> std::io::Result<Vec<u8>> {
        let mut length = [0; 4];
        input.read_exact(&mut length)?;
        let length = u32::from_be_bytes(length) as usize;
        if length > MAX_WIRE_BYTES {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "batch frame exceeds the wire limit",
            ));
        }
        let mut bytes = vec![0; length];
        input.read_exact(&mut bytes)?;
        Ok(bytes)
    }

    for _ in 0..MAX_BATCH_ITEMS {
        let mut command = [0];
        if input.read(&mut command)? == 0 {
            return Ok(());
        }
        let replay = match command[0] {
            0 => verify,
            1 => verify_conditional,
            2 => verify_sparse,
            _ => {
                return Err(
                    io::Error::new(io::ErrorKind::InvalidData, "unknown batch command").into(),
                )
            }
        };
        let proof = document(&mut input)?;
        let goal = document(&mut input)?;
        let policy = document(&mut input)?;
        let result = replay(&proof, &goal, &policy).and_then(|value| canonical_bytes(&value));
        let (code, response) = match result {
            Ok(bytes) => (0, bytes),
            Err(error) => (1, canonical_bytes(&error.as_json())?),
        };
        output.write_all(&[code])?;
        output.write_all(&(response.len() as u32).to_be_bytes())?;
        output.write_all(&response)?;
        output.flush()?;
    }
    Ok(())
}

fn run(args: &[OsString]) -> Result<ExitCode, Box<dyn Error>> {
    match args {
        #[cfg(not(target_os = "wasi"))]
        [command] if command == "batch" => {
            serve_batch(io::stdin().lock(), io::stdout().lock())?;
            Ok(ExitCode::SUCCESS)
        }
        [command] if command == "policy" => {
            emit(&default_policy())?;
            Ok(ExitCode::SUCCESS)
        }
        [command] if command == "sparse-policy" => {
            emit(&sparse_policy())?;
            Ok(ExitCode::SUCCESS)
        }
        [command] if command == "linear-policy" => {
            emit(&linear_policy())?;
            Ok(ExitCode::SUCCESS)
        }
        [command] if command == "optimum-policy" => {
            emit(&optimum_policy())?;
            Ok(ExitCode::SUCCESS)
        }
        [command] if command == "bounds-policy" => {
            emit(&bounds_policy())?;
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
        [command, proof, goal, policy] if command == "verify-sparse" => {
            let proof = read_bounded(Path::new(proof), "proof")?;
            let goal = read_bounded(Path::new(goal), "goal")?;
            let policy = read_bounded(Path::new(policy), "policy")?;
            emit(&verify_sparse(&proof, &goal, &policy)?)?;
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
            #[cfg(not(target_os = "wasi"))]
            eprintln!(
                "       encabulator-proof-verifier batch (0 closed, 1 conditional, 2 sparse)"
            );
            eprintln!("Usage: encabulator-proof-verifier policy | sparse-policy | linear-policy | optimum-policy | bounds-policy | conditional-policy\n       encabulator-proof-verifier inspect <proof.json> <policy.json>\n       encabulator-proof-verifier verify|verify-sparse <proof.json> <goal.json> <policy.json>\n       encabulator-proof-verifier verify-conditional <proof.json> <sequent.json> <policy.json>");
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
