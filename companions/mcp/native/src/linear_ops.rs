//! Native entry points for the stateless `linear_*` MCP tools.
//!
//! Every reply leads with a short summary. The certificate itself is
//! included only on request and only when it fits the reply budget; larger
//! certificates come from the `encabulator-linear` command-line tool.
use crate::linear::{self, Inputs, Problem};
use crate::Failure;
use serde_json::{json, Value};

/// Work units for one call: about 30 to 60 seconds of elimination on one core,
/// inside the 80 second bridge timeout.
const WORK: u64 = 30_000_000_000;
/// Certificates above this many bytes are summarized, not returned.
const DETAIL_LIMIT: usize = 384 * 1024;

fn failure(p: Problem) -> Failure {
    Failure {
        message: p.message,
        kind: Some(p.kind),
    }
}

fn matrix(args: &Value, key: &str) -> Result<Option<enc_arbitrary::linear::SparseMatrix>, Problem> {
    match args.get(key) {
        None | Some(Value::Null) => Ok(None),
        Some(m) => linear::parse_matrix(m).map(Some),
    }
}

fn inputs(args: &Value) -> Result<Inputs, Problem> {
    let primary = match matrix(args, "matrix")? {
        Some(m) => Some(m),
        None => matrix(args, "J")?,
    };
    let rhs = match (args.get("rhs"), &primary) {
        (None | Some(Value::Null), _) => None,
        (Some(b), Some(a)) => Some(linear::parse_vector(b, a.rows())?),
        (Some(_), None) => return Err(Problem::invalid("rhs needs a matrix")),
    };
    let old_columns = match args.get("old_columns") {
        None | Some(Value::Null) => None,
        Some(v) => Some(
            v.as_array()
                .ok_or_else(|| Problem::invalid("old_columns must be a list"))?
                .iter()
                .map(|x| x.as_u64().and_then(|x| usize::try_from(x).ok()))
                .collect::<Option<Vec<_>>>()
                .ok_or_else(|| Problem::invalid("old columns are nonnegative integers"))?,
        ),
    };
    let basis = match args.get("basis") {
        None | Some(Value::Null) => None,
        Some(b) => Some(linear::read_basis(b)?),
    };
    Ok(Inputs {
        matrix: primary,
        second: matrix(args, "S")?,
        rhs,
        old_columns,
        basis,
    })
}

fn modulus(args: &Value) -> Result<Option<u64>, Problem> {
    match args.get("modulus") {
        None | Some(Value::Null) => Ok(None),
        Some(Value::Number(n)) if n.is_u64() => Ok(n.as_u64()),
        Some(Value::String(s)) => s
            .parse()
            .map(Some)
            .map_err(|_| Problem::invalid("modulus must be below 2^63")),
        _ => Err(Problem::invalid("modulus must be a positive integer")),
    }
}

/// A caller may lower the work bound, never raise it.
fn work(args: &Value) -> Result<u64, Problem> {
    match args.get("work") {
        None | Some(Value::Null) => Ok(WORK),
        Some(Value::Number(n)) if n.is_u64() => Ok(n.as_u64().unwrap_or(WORK).min(WORK)),
        _ => Err(Problem::invalid("work must be a nonnegative integer")),
    }
}

fn run_inner(op: &str, args: &Value) -> Result<Value, Problem> {
    let inputs = inputs(args)?;
    let budget = work(args)?;
    if op == "check" {
        let certificate = args
            .get("certificate")
            .ok_or_else(|| Problem::invalid("missing certificate"))?;
        let replay = linear::check(certificate, &inputs, budget)?;
        return Ok(json!({
            "kind": certificate["kind"], "checked": true, "replay": replay,
            "certificate_sha256": linear::sha256(linear::canonical(certificate).as_bytes()),
        }));
    }
    let delta = match args.get("delta") {
        None | Some(Value::Null) => None,
        Some(d) => Some(linear::scalar(d)?),
    };
    let outcome = linear::compute(op, &inputs, modulus(args)?, delta, budget)?;
    let mut reply = Value::Object(outcome.summary);
    if args.get("detail") == Some(&Value::Bool(true)) {
        let size = linear::canonical(&outcome.certificate).len();
        if size <= DETAIL_LIMIT {
            reply["certificate"] = outcome.certificate;
        } else {
            reply["certificate_omitted"] = json!(format!(
                "{size} bytes; run encabulator-linear with --out for the full certificate"
            ));
        }
    }
    Ok(reply)
}

pub fn run(op: &str, args: &Value) -> Result<Value, Failure> {
    match op {
        "rank" | "kernel" | "solve" | "gap" | "smith" | "lll" | "check" => {
            run_inner(op, args).map_err(failure)
        }
        _ => Err("Unknown linear operation".into()),
    }
}
