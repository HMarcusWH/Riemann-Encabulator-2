//! One JSON operation per process. Only these statically linked engines can run.
#![forbid(unsafe_code)]
use serde_json::Value;
use std::io::{self, Cursor, Read, Write};

mod core_ops;
mod laws;
mod linear;
mod linear_ops;
mod profiles;

// These are byte limits on the complete native envelopes, as in bridge.py.
const REQUEST_LIMIT: usize = 256 * 1024;
const RESPONSE_LIMIT: usize = 512 * 1024;

// Keep the legacy error string. Only typed failures carry an extra discriminator.
#[derive(Debug)]
struct Failure {
    message: String,
    kind: Option<&'static str>,
}

impl From<String> for Failure {
    fn from(message: String) -> Self {
        Self {
            message,
            kind: None,
        }
    }
}

impl From<&str> for Failure {
    fn from(message: &str) -> Self {
        message.to_owned().into()
    }
}

fn request() -> Result<Value, Failure> {
    let mut bytes = Vec::new();
    io::stdin()
        .take((REQUEST_LIMIT + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    if bytes.len() > REQUEST_LIMIT {
        return Err("Request exceeds 256 KiB".into());
    }
    let (module, op, args): (String, String, Value) =
        serde_json::from_slice(&bytes).map_err(|_| "Invalid native request")?;
    if !args.is_object() {
        return Err("Expected named arguments".into());
    }
    // Validate the original bytes before relying on the normalized argument map.
    if matches!(
        module.as_str(),
        "solver/2" | "composition/2" | "shtuka" | "linear"
    ) {
        enc_solver::wire::validate_bytes(&bytes).map_err(|message| Failure {
            message,
            kind: Some("invalid_input"),
        })?;
    }
    match module.as_str() {
        "runtime" if op == "capabilities" && args == serde_json::json!({}) => {
            Ok(serde_json::json!({
                "version":2,"native":env!("CARGO_PKG_VERSION"),
                "solver":enc_solver::run("capabilities",&args)?,
                "modules":["core_ops","laws","linear","profiles","solver","composition","shtuka"]
            }))
        }
        "solver/2" | "composition/2" | "shtuka" => {
            let call = if module == "shtuka" {
                enc_solver::shtuka::run
            } else if module == "composition/2" {
                enc_solver::composition::run
            } else {
                enc_solver::run
            };
            call(&op, &args).map_err(|message| Failure {
                kind: Some(if message == "budget" {
                    "resource_limit"
                } else if message == "capacity" {
                    "capacity_arithmetic"
                } else if op == "check" {
                    "certificate_rejected"
                } else {
                    "invalid_input"
                }),
                message,
            })
        }
        "profiles" => profiles::run(&op, &args),
        "core_ops" => core_ops::run(&op, &args),
        "laws" => laws::run(&op, &args),
        "linear" => linear_ops::run(&op, &args),
        _ => Err("Unknown native module".into()),
    }
}

fn encode_reply(answer: Result<Value, Failure>) -> Vec<u8> {
    // Move the result into its envelope. Buffer one complete bounded reply
    // before writing anything so a rejected result cannot leave partial JSON.
    let mut fields = serde_json::Map::new();
    match answer {
        Ok(value) => {
            fields.insert("ok".into(), value);
        }
        Err(failure) => {
            fields.insert("error".into(), Value::String(failure.message));
            if let Some(kind) = failure.kind {
                fields.insert("kind".into(), Value::String(kind.into()));
            }
        }
    }
    let body = Value::Object(fields);
    let mut buffer = vec![0; RESPONSE_LIMIT];
    let mut writer = Cursor::new(buffer.as_mut_slice());
    if serde_json::to_writer(&mut writer, &body).is_err() || writer.write_all(b"\n").is_err() {
        return b"{\"error\":\"Native result exceeds 512 KiB\",\"kind\":\"resource_limit\"}\n"
            .to_vec();
    }
    let len = writer.position() as usize;
    buffer.truncate(len);
    buffer
}

fn main() -> io::Result<()> {
    // Large caller-owned workspaces are common in the finite core.
    let answer = std::thread::Builder::new()
        .stack_size(32 * 1024 * 1024)
        .spawn(request)
        .ok()
        .and_then(|task| task.join().ok())
        .unwrap_or_else(|| Err("Native calculation failed".into()));
    io::stdout().write_all(&encode_reply(answer))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn typed_errors_cross_all_native_adapters() {
        let big = "100000000000000000000";
        let outside = "170141183460469231731687303715884105728";
        let scalar =
            |x: &str| serde_json::json!({"values":[x],"point":1,"order":1,"operation":"evaluate"});
        for (result, kind) in [
            (core_ops::run("polynomial", &scalar(big)), "capacity_input"),
            (core_ops::run("polynomial", &scalar("1/2")), "ok"),
            (
                profiles::run("complex_gram", &serde_json::json!({"matrix":[[[big,0]]]})),
                "capacity_arithmetic",
            ),
            (
                profiles::run(
                    "arbitrary_arithmetic",
                    &serde_json::json!({
                "left":1,"right":0,"bits":32,"operation":"divide"}),
                ),
                "invalid_input",
            ),
            (
                laws::run(
                    "observable",
                    &serde_json::json!({"matrix":[[outside]],"output":["1"]}),
                ),
                "capacity_input",
            ),
            (
                laws::run(
                    "filter",
                    &serde_json::json!({"taps":[big,"1"],"factor":[big,"1"]}),
                ),
                "capacity_arithmetic",
            ),
        ] {
            let reply: Value = serde_json::from_slice(&encode_reply(result)).unwrap();
            if kind == "ok" {
                assert_eq!(reply["ok"]["value"], "1/2");
            } else {
                assert_eq!(reply["kind"], kind, "{reply}");
                assert!(reply.get("ok").is_none());
            }
        }
    }

    #[test]
    fn response_budget_counts_json_escaping_and_terminator() {
        let overhead = encode_reply(Ok(Value::String(String::new()))).len();
        let payload = "x".repeat(RESPONSE_LIMIT - overhead);
        let at_limit = encode_reply(Ok(Value::String(payload.clone())));
        assert_eq!(at_limit.len(), RESPONSE_LIMIT);
        assert_eq!(at_limit.last(), Some(&b'\n'));
        let parsed: Value = serde_json::from_slice(&at_limit).unwrap();
        assert_eq!(parsed["ok"], payload);
        for data in [payload + "x", "\n".repeat(RESPONSE_LIMIT / 2)] {
            let reply = encode_reply(Ok(Value::String(data)));
            let parsed: Value = serde_json::from_slice(&reply).unwrap();
            assert_eq!(parsed["error"], "Native result exceeds 512 KiB");
            assert_eq!(parsed["kind"], "resource_limit");
            assert!(parsed.get("ok").is_none());
        }
    }
}
