//! One JSON operation per process. Only these statically linked engines can run.
#![forbid(unsafe_code)]
use serde_json::Value;
use std::io::{self, Cursor, Read, Write};

mod core_ops;
mod laws;
mod profiles;

// These are byte limits on the complete native envelopes, as in bridge.py.
const REQUEST_LIMIT: usize = 256 * 1024;
const RESPONSE_LIMIT: usize = 512 * 1024;

fn request() -> Result<Value, String> {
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
    match module.as_str() {
        "profiles" => profiles::run(&op, &args),
        "core_ops" => core_ops::run(&op, &args),
        "laws" => laws::run(&op, &args),
        _ => Err("Unknown native module".into()),
    }
}

fn encode_reply(answer: Result<Value, String>) -> Vec<u8> {
    // Move the result into its envelope. Buffer one complete bounded reply
    // before writing anything so a rejected result cannot leave partial JSON.
    let (key, value) = match answer {
        Ok(value) => ("ok", value),
        Err(message) => ("error", Value::String(message)),
    };
    let body = Value::Object([(key.to_owned(), value)].into_iter().collect());
    let mut buffer = vec![0; RESPONSE_LIMIT];
    let mut writer = Cursor::new(buffer.as_mut_slice());
    if serde_json::to_writer(&mut writer, &body).is_err() || writer.write_all(b"\n").is_err() {
        return b"{\"error\":\"Native result exceeds 512 KiB\"}\n".to_vec();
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
            assert!(parsed.get("ok").is_none());
        }
    }
}
