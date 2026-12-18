//! One JSON operation per process. Only these statically linked engines can run.
#![forbid(unsafe_code)]
use serde_json::{json, Value};
use std::io::{self, Read};

mod core_ops;
mod laws;
mod profiles;

fn request() -> Result<Value, String> {
    let mut bytes = Vec::new();
    io::stdin()
        .take(262145)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    if bytes.len() > 262144 {
        return Err("Request exceeds 256 KiB".into());
    }
    let (module, op, args): (String, String, Value) =
        serde_json::from_slice(&bytes).map_err(|_| "Invalid native request")?;
    if !args.is_object() {
        return Err("Expected named arguments".into());
    }
    match module.as_str() {
        "profiles" => profiles::run(&op, &args),
        "core_ops" => core_ops::run(&op, &args),
        "laws" => laws::run(&op, &args),
        _ => Err("Unknown native module".into()),
    }
}

fn main() {
    // Large caller-owned workspaces are common in the finite core.
    let answer = std::thread::Builder::new()
        .stack_size(32 * 1024 * 1024)
        .spawn(request)
        .ok()
        .and_then(|task| task.join().ok());
    let body = match answer {
        Some(Ok(value)) => json!({"ok":value}),
        Some(Err(message)) => json!({"error":message}),
        None => json!({"error":"Native calculation failed"}),
    };
    println!("{body}");
}
