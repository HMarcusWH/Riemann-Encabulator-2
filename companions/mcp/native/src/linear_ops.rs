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
        ..Inputs::default()
    })
}

/// A reduction names its operands S (relations) and T (targets) and nothing else.
/// This mapping runs before the generic one, which reads S as a second matrix.
fn reduction_inputs(args: &Value) -> Result<Inputs, Problem> {
    for key in [
        "matrix",
        "J",
        "rhs",
        "old_columns",
        "basis",
        "modulus",
        "delta",
    ] {
        if args.get(key).is_some_and(|v| !v.is_null()) {
            return Err(Problem::invalid(format!("a reduction does not take {key}")));
        }
    }
    let s = matrix(args, "S")?.ok_or_else(|| Problem::invalid("S is required"))?;
    let t = matrix(args, "T")?.ok_or_else(|| Problem::invalid("T is required"))?;
    Ok(Inputs {
        matrix: Some(s),
        second: Some(t),
        ..Inputs::default()
    })
}

/// A block quotient names J, S and blocks, with an optional representative sized
/// by the columns of J and optional charged columns. Nothing else.
pub fn block_inputs(args: &Value) -> Result<Inputs, Problem> {
    for key in [
        "matrix",
        "T",
        "rhs",
        "old_columns",
        "basis",
        "modulus",
        "delta",
        "target",
        "objective",
    ] {
        if args.get(key).is_some_and(|v| !v.is_null()) {
            return Err(Problem::invalid(format!(
                "a block quotient does not take {key}"
            )));
        }
    }
    let j = matrix(args, "J")?.ok_or_else(|| Problem::invalid("J is required"))?;
    let s = matrix(args, "S")?.ok_or_else(|| Problem::invalid("S is required"))?;
    let partition = match args.get("blocks") {
        None | Some(Value::Null) => return Err(Problem::invalid("blocks are required")),
        Some(b) => linear::parse_partition(b)?,
    };
    let representative = match args.get("representative") {
        None | Some(Value::Null) => None,
        Some(v) => Some(linear::parse_vector(v, j.columns())?),
    };
    let charged = match args.get("charged_columns") {
        None | Some(Value::Null) => None,
        Some(c) => Some(linear::parse_charges(c)?),
    };
    Ok(Inputs {
        matrix: Some(j),
        second: Some(s),
        partition: Some(partition),
        representative,
        charged,
        ..Inputs::default()
    })
}

fn names_kind(op: &str, args: &Value, own: &str, kind: &str) -> bool {
    op == own
        || (op == "check"
            && args
                .get("certificate")
                .and_then(|c| c.get("kind"))
                .is_some_and(|k| k == kind))
}

fn is_reduction(op: &str, args: &Value) -> bool {
    op == "reduce"
        || (op == "check"
            && args
                .get("certificate")
                .and_then(|c| c.get("kind"))
                .is_some_and(|k| k == "reduce"))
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
    let block = names_kind(op, args, "block_quotient", "block_quotient");
    let affine = names_kind(op, args, "affine_support", "affine_support");
    let exact = names_kind(op, args, "exactness", "exactness");
    if !exact && args.get("M").is_some_and(|v| !v.is_null()) {
        return Err(Problem::invalid("M belongs to exactness certificates"));
    }
    let inputs = if exact {
        for (key, value) in args
            .as_object()
            .ok_or_else(|| Problem::invalid("expected operands"))?
        {
            if !value.is_null()
                && !matches!(key.as_str(), "M" | "S" | "work" | "detail")
                && !(op == "check" && key == "certificate")
            {
                return Err(Problem::invalid(format!("exactness does not take {key}")));
            }
        }
        Inputs {
            matrix: Some(matrix(args, "M")?.ok_or_else(|| Problem::invalid("M is required"))?),
            second: Some(matrix(args, "S")?.ok_or_else(|| Problem::invalid("S is required"))?),
            ..Inputs::default()
        }
    } else if affine {
        for key in [
            "J",
            "S",
            "T",
            "delta",
            "modulus",
            "representative",
            "blocks",
            "basis",
            "objective",
            "target",
            "old_columns",
        ] {
            if args.get(key).is_some_and(|v| !v.is_null()) {
                return Err(Problem::invalid(format!(
                    "affine_support does not take {key}"
                )));
            }
        }
        let mut input = inputs(args)?;
        input.charged = args
            .get("charged_columns")
            .filter(|c| !c.is_null())
            .map(linear::parse_charges)
            .transpose()?;
        input
    } else if is_reduction(op, args) {
        reduction_inputs(args)?
    } else if block {
        block_inputs(args)?
    } else {
        if args.get("T").is_some_and(|v| !v.is_null()) {
            return Err(Problem::invalid("T belongs to reduce certificates"));
        }
        for key in ["blocks", "representative", "charged_columns"] {
            if args.get(key).is_some_and(|v| !v.is_null()) {
                return Err(Problem::invalid(format!(
                    "{key} belongs to block-quotient certificates"
                )));
            }
        }
        inputs(args)?
    };
    let budget = work(args)?;
    if op == "check" {
        for key in ["modulus", "delta", "out", "route"] {
            if args.get(key).is_some_and(|v| !v.is_null()) {
                return Err(Problem::invalid(format!("check does not take {key}")));
            }
        }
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
    let outcome = linear::compute(op, &inputs, modulus(args)?, delta, None, budget)?;
    let mut reply = Value::Object(outcome.summary);
    let mut delivery = "summary";
    if args.get("detail") == Some(&Value::Bool(true)) {
        let size = linear::canonical(&outcome.certificate).len();
        if outcome.certificate.is_null() {
            delivery = "none";
        } else if size <= DETAIL_LIMIT {
            reply["certificate"] = outcome.certificate;
            delivery = "inline";
        } else {
            reply["certificate_omitted"] = json!(format!(
                "{size} bytes; run encabulator-linear with --out for the full certificate"
            ));
            delivery = "omitted";
        }
    }
    if block || affine {
        reply["delivery"] = delivery.into();
    }
    Ok(reply)
}

pub fn run(op: &str, args: &Value) -> Result<Value, Failure> {
    match op {
        "rank" | "kernel" | "solve" | "gap" | "smith" | "lll" | "reduce" | "block_quotient"
        | "affine_support" | "exactness" | "check" => run_inner(op, args).map_err(failure),
        _ => Err("Unknown linear operation".into()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exactness_binds_both_maps() {
        let m = json!({"rows":1,"columns":2,"entries":[[0,0,1]]});
        let s = json!({"rows":2,"columns":1,"entries":[[1,0,1]]});
        let result = run("exactness", &json!({"M":m,"S":s,"detail":true})).unwrap();
        assert_eq!(result["gap"], 0);
        let mut args = json!({"certificate":result["certificate"], "M":m, "S":s});
        assert_eq!(run("check", &args).unwrap()["replay"]["rank_M"], 1);
        args["old_columns"] = json!([]);
        assert!(run("check", &args).is_err());
        args["old_columns"] = Value::Null;
        args["M"]["entries"][0][2] = json!(2);
        assert!(run("check", &args).is_err());
        assert!(run("reduce", &json!({"S":s,"T":s,"M":m})).is_err());
        assert!(run("exactness", &json!({"J":m,"S":s})).is_err());
    }

    #[test]
    fn reduce_reads_s_and_t_in_order() {
        let identity = json!({"rows": 2, "columns": 2, "entries": [[0, 0, 1], [1, 1, 1]]});
        let diagonal = json!({"rows": 2, "columns": 1, "entries": [[0, 0, 1], [1, 0, 1]]});
        let forward = run(
            "reduce",
            &json!({"S": identity, "T": diagonal, "detail": true}),
        )
        .unwrap();
        assert_eq!(forward["residual_dimension"], 0);
        let reverse = run("reduce", &json!({"S": diagonal, "T": identity})).unwrap();
        assert_eq!(reverse["residual_dimension"], 1);
        let replay = run(
            "check",
            &json!({"certificate": forward["certificate"], "S": identity, "T": diagonal}),
        )
        .unwrap();
        assert_eq!(replay["replay"]["residual_dimension"], 0);
        let swapped = run(
            "check",
            &json!({"certificate": forward["certificate"], "S": diagonal, "T": identity}),
        )
        .unwrap_err();
        assert_eq!(swapped.kind, Some("certificate_rejected"));
        for (key, value) in [
            ("matrix", identity.clone()),
            ("J", identity.clone()),
            ("modulus", json!(5)),
        ] {
            let mut args = json!({"S": identity, "T": diagonal});
            args[key] = value;
            assert_eq!(
                run("reduce", &args).unwrap_err().kind,
                Some("invalid_input"),
                "{key}"
            );
        }
        let gap_with_t =
            run("gap", &json!({"J": identity, "S": diagonal, "T": diagonal})).unwrap_err();
        assert_eq!(gap_with_t.kind, Some("invalid_input"));
        assert_eq!(
            run("reduce", &json!({"S": identity})).unwrap_err().kind,
            Some("invalid_input")
        );
    }
}
