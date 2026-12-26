//! Certified exact linear algebra on sparse-matrix-v1 files.
//!
//! Every command builds a certificate, replays it with the independent
//! checker, optionally writes it to a file, and prints one JSON summary line.
//! `check` replays a stored certificate against the input files.
#![forbid(unsafe_code)]
#[path = "../linear.rs"]
mod linear;

use linear::{Inputs, Problem};
use serde_json::{json, Value};
use std::process::ExitCode;

const USAGE: &str = "usage:
  encabulator-linear rank MATRIX [--modulus P]
  encabulator-linear kernel MATRIX [--modulus P]
  encabulator-linear solve MATRIX RHS
  encabulator-linear affine-support MATRIX RHS [--charged-columns C]
  encabulator-linear gap J S [--old-columns COLUMNS]
  encabulator-linear smith MATRIX
  encabulator-linear lll BASIS [--delta 3/4]
  encabulator-linear exactness M S
  encabulator-linear reduce S T [--route shared|repeated]
  encabulator-linear block-quotient J S BLOCKS [--representative V] [--charged-columns C]
  encabulator-linear check CERTIFICATE INPUT... [--old-columns COLUMNS]
                     [--representative V] [--charged-columns C]
options for every command: --out CERTIFICATE  --budget WORK
MATRIX, J, S and T are encabulator/sparse-matrix-v1 JSON files. For reduce,
the columns of S are relations and the columns of T are targets in the same
row space; check takes S then T for a reduce certificate. The shared route
eliminates [S T] once; repeated solves once per target. BLOCKS is an
encabulator/block-partition-v1 file; V is a vector over the columns of J and
C a JSON list of charged slots, every slot when omitted. RHS is a JSON
vector, dense or {\"length\":n,\"entries\":[[i,v],...]}. BASIS is a JSON list
of integer rows. COLUMNS is a JSON list of column indices.";

/// Inputs above this size are refused rather than read.
const FILE_LIMIT: u64 = 1 << 30;
const DEFAULT_BUDGET: u64 = 1 << 44;

fn read_json(path: &str) -> Result<Value, Problem> {
    let meta = std::fs::metadata(path).map_err(|e| Problem::invalid(format!("{path}: {e}")))?;
    if meta.len() > FILE_LIMIT {
        return Err(Problem {
            message: format!("{path} exceeds 1 GiB"),
            kind: "capacity_input",
        });
    }
    let bytes = std::fs::read(path).map_err(|e| Problem::invalid(format!("{path}: {e}")))?;
    serde_json::from_slice(&bytes).map_err(|e| Problem::invalid(format!("{path}: {e}")))
}

struct Args {
    command: String,
    positional: Vec<String>,
    modulus: Option<u64>,
    delta: Option<String>,
    old_columns: Option<String>,
    representative: Option<String>,
    charged: Option<String>,
    out: Option<String>,
    route: Option<String>,
    budget: u64,
}

fn parse(mut raw: std::env::Args) -> Result<Args, String> {
    raw.next();
    let command = raw.next().ok_or("missing command")?;
    let mut a = Args {
        command,
        positional: Vec::new(),
        modulus: None,
        delta: None,
        old_columns: None,
        representative: None,
        charged: None,
        out: None,
        route: None,
        budget: DEFAULT_BUDGET,
    };
    while let Some(word) = raw.next() {
        let mut value = |name: &str| raw.next().ok_or(format!("{name} needs a value"));
        match word.as_str() {
            "--modulus" => {
                a.modulus = Some(
                    value("--modulus")?
                        .parse()
                        .map_err(|_| "--modulus must be an integer")?,
                )
            }
            "--delta" => a.delta = Some(value("--delta")?),
            "--old-columns" => a.old_columns = Some(value("--old-columns")?),
            "--out" => a.out = Some(value("--out")?),
            "--route" => a.route = Some(value("--route")?),
            "--representative" => a.representative = Some(value("--representative")?),
            "--charged-columns" => a.charged = Some(value("--charged-columns")?),
            "--budget" => {
                a.budget = value("--budget")?
                    .parse()
                    .map_err(|_| "--budget must be an integer")?
            }
            "-h" | "--help" => return Err(String::new()),
            flag if flag.starts_with("--") => return Err(format!("unknown option {flag}")),
            _ => a.positional.push(word),
        }
    }
    Ok(a)
}

fn inputs_for(kind: &str, files: &[String], a: &Args) -> Result<Inputs, Problem> {
    let old = a.old_columns.as_deref();
    if kind != "block_quotient"
        && (a.representative.is_some() || (a.charged.is_some() && kind != "affine_support"))
    {
        return Err(Problem::invalid(
            "--representative and --charged-columns belong to block-quotient",
        ));
    }
    let count = |n: usize| {
        if files.len() == n {
            Ok(())
        } else {
            Err(Problem::invalid(format!("{kind} takes {n} input file(s)")))
        }
    };
    let mut inputs = Inputs::default();
    match kind {
        "rank" | "kernel" | "smith" => {
            count(1)?;
            inputs.matrix = Some(linear::parse_matrix(&read_json(&files[0])?)?);
        }
        "solve" | "affine_support" => {
            if kind == "affine_support" {
                if old.is_some() {
                    return Err(Problem::invalid("affine-support takes no --old-columns"));
                }
                if let Some(path) = &a.charged {
                    inputs.charged = Some(linear::parse_charges(&read_json(path)?)?);
                }
            }
            count(2)?;
            let a = linear::parse_matrix(&read_json(&files[0])?)?;
            inputs.rhs = Some(linear::parse_vector(&read_json(&files[1])?, a.rows())?);
            inputs.matrix = Some(a);
        }
        "gap" => {
            count(2)?;
            inputs.matrix = Some(linear::parse_matrix(&read_json(&files[0])?)?);
            inputs.second = Some(linear::parse_matrix(&read_json(&files[1])?)?);
            if let Some(path) = old {
                let list = read_json(path)?;
                let columns = list
                    .as_array()
                    .ok_or_else(|| Problem::invalid("--old-columns must hold a JSON list"))?
                    .iter()
                    .map(|v| v.as_u64().and_then(|x| usize::try_from(x).ok()))
                    .collect::<Option<Vec<_>>>()
                    .ok_or_else(|| Problem::invalid("old columns are nonnegative integers"))?;
                inputs.old_columns = Some(columns);
            }
        }
        "lll" => {
            count(1)?;
            inputs.basis = Some(linear::read_basis(&read_json(&files[0])?)?);
        }
        "reduce" | "exactness" => {
            count(2)?;
            if old.is_some() {
                return Err(Problem::invalid(
                    "reduce and exactness do not take --old-columns",
                ));
            }
            inputs.matrix = Some(linear::parse_matrix(&read_json(&files[0])?)?);
            inputs.second = Some(linear::parse_matrix(&read_json(&files[1])?)?);
        }
        "block_quotient" => {
            count(3)?;
            if old.is_some() {
                return Err(Problem::invalid(
                    "block-quotient does not take --old-columns",
                ));
            }
            let j = linear::parse_matrix(&read_json(&files[0])?)?;
            inputs.second = Some(linear::parse_matrix(&read_json(&files[1])?)?);
            inputs.partition = Some(linear::parse_partition(&read_json(&files[2])?)?);
            if let Some(path) = &a.representative {
                inputs.representative = Some(linear::parse_vector(&read_json(path)?, j.columns())?);
            }
            if let Some(path) = &a.charged {
                inputs.charged = Some(linear::parse_charges(&read_json(path)?)?);
            }
            inputs.matrix = Some(j);
        }
        _ => return Err(Problem::invalid(format!("unknown command {kind}"))),
    }
    Ok(inputs)
}

/// Replace `path` with the canonical certificate, or leave the old file untouched.
///
/// The text goes to a fresh file in the destination's directory, created exclusively,
/// synced and read back before one rename over `path`. A crash or a failed check
/// leaves either the old file or the new one, never a truncated certificate.
fn write(path: &str, value: &Value) -> Result<(), Problem> {
    use std::io::{Read, Write};
    let fail = |e: std::io::Error| Problem::invalid(format!("{path}: {e}"));
    let mut text = linear::canonical(value);
    text.push('\n');
    let target = std::path::Path::new(path);
    if target.is_dir() || target.is_symlink() {
        return Err(Problem::invalid(format!(
            "{path}: the output must be a regular file"
        )));
    }
    let parent = match target.parent() {
        Some(p) if !p.as_os_str().is_empty() => p.to_path_buf(),
        _ => std::path::PathBuf::from("."),
    };
    let name = target
        .file_name()
        .ok_or_else(|| Problem::invalid(format!("{path}: no file name")))?
        .to_string_lossy()
        .into_owned();
    let mut attempt = 0u32;
    let (temp, mut file) = loop {
        let candidate = parent.join(format!(".{name}.{}.{attempt}.tmp", std::process::id()));
        match std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&candidate)
        {
            Ok(f) => break (candidate, f),
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists && attempt < 64 => attempt += 1,
            Err(e) => return Err(fail(e)),
        }
    };
    let staged = (|| {
        file.write_all(text.as_bytes())?;
        file.sync_all()?;
        drop(file);
        let mut back = String::new();
        std::fs::File::open(&temp)?.read_to_string(&mut back)?;
        if back != text {
            return Err(std::io::Error::other(
                "the staged certificate differs on read-back",
            ));
        }
        std::fs::rename(&temp, target)
    })();
    if let Err(e) = staged {
        let _ = std::fs::remove_file(&temp);
        return Err(fail(e));
    }
    if let Ok(dir) = std::fs::File::open(&parent) {
        let _ = dir.sync_all();
    }
    Ok(())
}

fn run(a: &Args) -> Result<Value, Problem> {
    let command = if a.command == "affine-support" {
        "affine_support"
    } else if a.command == "block-quotient" {
        "block_quotient"
    } else if a.command == "block_quotient" {
        return Err(Problem::invalid(
            "unknown command block_quotient; use block-quotient",
        ));
    } else {
        a.command.as_str()
    };
    if matches!(command, "reduce" | "exactness" | "block_quotient")
        && (a.modulus.is_some() || a.delta.is_some())
    {
        return Err(Problem::invalid(
            "this command works over Q and takes neither --modulus nor --delta",
        ));
    }
    if a.command == "check" {
        if a.route.is_some() {
            return Err(Problem::invalid("check takes no --route"));
        }
        let (certificate, files) = a
            .positional
            .split_first()
            .ok_or_else(|| Problem::invalid("check needs a certificate"))?;
        let cert = read_json(certificate)?;
        let kind = cert
            .get("kind")
            .and_then(Value::as_str)
            .unwrap_or_default()
            .to_owned();
        if matches!(kind.as_str(), "reduce" | "exactness" | "block_quotient")
            && (a.modulus.is_some() || a.delta.is_some())
        {
            return Err(Problem::invalid(
                "this certificate takes neither --modulus nor --delta",
            ));
        }
        let inputs = inputs_for(&kind, files, a)?;
        let replay = linear::check(&cert, &inputs, a.budget)?;
        return Ok(json!({
            "kind": kind, "checked": true, "replay": replay,
            "certificate_sha256": linear::sha256(linear::canonical(&cert).as_bytes()),
        }));
    }
    let inputs = inputs_for(command, &a.positional, a)?;
    let delta = a
        .delta
        .as_deref()
        .map(|d| linear::scalar(&Value::String(d.to_owned())))
        .transpose()?;
    let outcome = linear::compute(
        command,
        &inputs,
        a.modulus,
        delta,
        a.route.as_deref(),
        a.budget,
    )?;
    if let Some(path) = &a.out {
        if outcome.certificate.is_null() {
            return Err(Problem::invalid(format!(
                "no certificate to write: {}",
                linear::canonical(&Value::Object(outcome.summary))
            )));
        }
        write(path, &outcome.certificate)?;
    }
    Ok(Value::Object(outcome.summary))
}

fn main() -> ExitCode {
    let args = match parse(std::env::args()) {
        Ok(a) => a,
        Err(why) => {
            if !why.is_empty() {
                eprintln!("encabulator-linear: {why}");
            }
            eprintln!("{USAGE}");
            return ExitCode::from(2);
        }
    };
    let start = std::time::Instant::now();
    match run(&args) {
        Ok(mut summary) => {
            summary["seconds"] = json!(format!("{:.3}", start.elapsed().as_secs_f64()));
            println!("{}", linear::canonical(&summary));
            ExitCode::SUCCESS
        }
        Err(problem) => {
            println!(
                "{}",
                json!({"error": problem.message, "kind": problem.kind})
            );
            ExitCode::from(1)
        }
    }
}
