//! JSON forms of sparse matrices and linear certificates, shared by the
//! native MCP module and the `encabulator-linear` command-line tool.
//!
//! Matrices use `encabulator/sparse-matrix-v1`. Certificates use
//! `encabulator/linear-certificate-v1`. Digests are SHA-256 of the canonical
//! bytes: compact JSON with sorted keys, values as reduced decimal strings.
use enc_arbitrary::linear::{
    self, certify_gap, certify_rank, certify_reduction, certify_reduction_shared, check_gap,
    check_lll, check_rank, check_rank_mod_prime, check_reduction, check_smith, check_solve,
    lll_reduce, rank_mod_prime, smith_form, solve, Budget, GapCertificate, KernelBasis,
    LinearError, LllCertificate, ModularRank, RankCertificate, ReductionCertificate,
    SmithCertificate, SolveCertificate, SparseMatrix,
};
use num_bigint::BigInt;
use num_rational::BigRational;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};

pub const CERTIFICATE_FORMAT: &str = "encabulator/linear-certificate-v1";
/// Bits allowed in any input numerator or denominator.
pub const INPUT_BITS: u64 = 4096;

/// A typed failure; `kind` matches the bridge's error kinds.
#[derive(Debug)]
pub struct Problem {
    pub message: String,
    pub kind: &'static str,
}

impl Problem {
    pub fn invalid(message: impl Into<String>) -> Self {
        Self {
            message: message.into(),
            kind: "invalid_input",
        }
    }
}

impl From<LinearError> for Problem {
    fn from(e: LinearError) -> Self {
        let kind = match e {
            LinearError::InvalidMatrix(_) | LinearError::NotPrime => "invalid_input",
            LinearError::Capacity => "capacity_input",
            LinearError::WorkLimit => "resource_limit",
            LinearError::Rejected(_) => "certificate_rejected",
        };
        Self {
            message: e.to_string(),
            kind,
        }
    }
}

type Result<T> = core::result::Result<T, Problem>;

pub fn sha256(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

/// Canonical bytes of a JSON value: compact, keys sorted (serde_json's map is ordered).
pub fn canonical(value: &Value) -> String {
    serde_json::to_string(value).expect("JSON values serialize")
}

fn text(v: &BigRational) -> Value {
    Value::String(linear::rational_text(v))
}

fn integer_text(v: &BigInt) -> Value {
    Value::String(v.to_string())
}

/// A rational from a JSON integer or a reduced decimal string.
pub fn scalar(value: &Value) -> Result<BigRational> {
    let owned;
    let s = match value {
        Value::String(s) => s.as_str(),
        Value::Number(n) if n.is_i64() || n.is_u64() => {
            owned = n.to_string();
            owned.as_str()
        }
        _ => {
            return Err(Problem::invalid(
                "values must be integers or reduced fraction strings",
            ))
        }
    };
    Ok(linear::parse_rational(s, INPUT_BITS)?)
}

fn index(value: &Value, what: &str) -> Result<usize> {
    value
        .as_u64()
        .and_then(|v| usize::try_from(v).ok())
        .ok_or_else(|| Problem::invalid(format!("{what} must be a nonnegative integer")))
}

fn field<'a>(object: &'a Value, key: &str) -> Result<&'a Value> {
    object
        .get(key)
        .ok_or_else(|| Problem::invalid(format!("missing field {key}")))
}

/// Parse `encabulator/sparse-matrix-v1`. The format field is optional.
pub fn parse_matrix(value: &Value) -> Result<SparseMatrix> {
    if !value.is_object() {
        return Err(Problem::invalid(
            "a matrix is an object with rows, columns and entries",
        ));
    }
    if let Some(format) = value.get("format") {
        if format != linear::SPARSE_MATRIX_FORMAT {
            return Err(Problem::invalid("unsupported matrix format"));
        }
    }
    let rows = index(field(value, "rows")?, "rows")?;
    let columns = index(field(value, "columns")?, "columns")?;
    let entries = field(value, "entries")?
        .as_array()
        .ok_or_else(|| Problem::invalid("entries must be a list"))?;
    let mut triples = Vec::with_capacity(entries.len());
    for e in entries {
        let [i, j, v] = e.as_array().map(Vec::as_slice).unwrap_or_default() else {
            return Err(Problem::invalid("each entry is [row, column, value]"));
        };
        triples.push((index(i, "row")?, index(j, "column")?, scalar(v)?));
    }
    Ok(SparseMatrix::new(rows, columns, triples)?)
}

pub fn matrix_digest(a: &SparseMatrix) -> String {
    sha256(a.canonical().as_bytes())
}

/// A vector given densely as a list of values, or sparsely as
/// {"length": n, "entries": [[index, value], ...]}.
pub fn parse_vector(value: &Value, length: usize) -> Result<Vec<BigRational>> {
    if let Some(list) = value.as_array() {
        if list.len() != length {
            return Err(Problem::invalid(format!(
                "expected a vector of length {length}"
            )));
        }
        return list.iter().map(scalar).collect();
    }
    let n = index(field(value, "length")?, "length")?;
    if n != length {
        return Err(Problem::invalid(format!(
            "expected a vector of length {length}"
        )));
    }
    let mut pairs = Vec::new();
    for e in field(value, "entries")?
        .as_array()
        .ok_or_else(|| Problem::invalid("entries must be a list"))?
    {
        let [i, v] = e.as_array().map(Vec::as_slice).unwrap_or_default() else {
            return Err(Problem::invalid("each vector entry is [index, value]"));
        };
        pairs.push((index(i, "index")?, scalar(v)?));
    }
    Ok(linear::matrix::dense_vector(length, &pairs)?)
}

fn sparse(v: &[BigRational]) -> Value {
    Value::Array(
        linear::matrix::sparse_vector(v)
            .into_iter()
            .map(|(i, x)| json!([i, text(&x)]))
            .collect(),
    )
}

fn vector_list(vs: &[Vec<BigRational>]) -> Value {
    Value::Array(vs.iter().map(|v| sparse(v)).collect())
}

fn read_sparse(value: &Value, length: usize) -> Result<Vec<BigRational>> {
    parse_vector(&json!({"length": length, "entries": value}), length)
}

fn read_list(value: &Value, length: usize) -> Result<Vec<Vec<BigRational>>> {
    value
        .as_array()
        .ok_or_else(|| Problem::invalid("expected a list of vectors"))?
        .iter()
        .map(|v| read_sparse(v, length))
        .collect()
}

fn indices(value: &Value) -> Result<Vec<usize>> {
    value
        .as_array()
        .ok_or_else(|| Problem::invalid("expected a list of indices"))?
        .iter()
        .map(|v| index(v, "index"))
        .collect()
}

fn rank_json(c: &RankCertificate) -> Value {
    json!({
        "rank": c.rank,
        "prime": c.prime,
        "minor": {"rows": c.minor_rows, "columns": c.minor_columns},
        "kernel": c.kernel.as_ref().map(|k| json!({
            "free_columns": k.free_columns, "vectors": vector_list(&k.vectors),
        })),
    })
}

fn read_rank(value: &Value, columns: usize) -> Result<RankCertificate> {
    let minor = field(value, "minor")?;
    let kernel = match value.get("kernel") {
        None | Some(Value::Null) => None,
        Some(k) => Some(KernelBasis {
            free_columns: indices(field(k, "free_columns")?)?,
            vectors: read_list(field(k, "vectors")?, columns)?,
        }),
    };
    Ok(RankCertificate {
        rank: index(field(value, "rank")?, "rank")?,
        prime: field(value, "prime")?
            .as_u64()
            .ok_or_else(|| Problem::invalid("prime must be an integer"))?,
        minor_rows: indices(field(minor, "rows")?)?,
        minor_columns: indices(field(minor, "columns")?)?,
        kernel,
    })
}

fn modular_json(c: &ModularRank) -> Value {
    let kernel: Vec<Value> = c
        .kernel
        .iter()
        .map(|v| {
            Value::Array(
                v.iter()
                    .enumerate()
                    .filter(|(_, x)| **x != 0)
                    .map(|(i, x)| json!([i, x.to_string()]))
                    .collect(),
            )
        })
        .collect();
    json!({
        "rank": c.rank, "prime": c.prime,
        "minor": {"rows": c.minor_rows, "columns": c.minor_columns},
        "free_columns": c.free_columns, "kernel": kernel,
    })
}

fn read_modular(value: &Value, columns: usize) -> Result<ModularRank> {
    let minor = field(value, "minor")?;
    let prime = field(value, "prime")?
        .as_u64()
        .ok_or_else(|| Problem::invalid("prime must be an integer"))?;
    let mut kernel = Vec::new();
    for v in field(value, "kernel")?
        .as_array()
        .ok_or_else(|| Problem::invalid("kernel must be a list"))?
    {
        let mut dense = vec![0u64; columns];
        for e in v
            .as_array()
            .ok_or_else(|| Problem::invalid("kernel vectors are lists"))?
        {
            let [i, x] = e.as_array().map(Vec::as_slice).unwrap_or_default() else {
                return Err(Problem::invalid("each entry is [index, residue]"));
            };
            let i = index(i, "index")?;
            let x: u64 = x
                .as_str()
                .and_then(|s| s.parse().ok())
                .ok_or_else(|| Problem::invalid("residues are decimal strings"))?;
            if i >= columns || x == 0 {
                return Err(Problem::invalid(
                    "residue entries must be nonzero and in range",
                ));
            }
            dense[i] = x;
        }
        kernel.push(dense);
    }
    Ok(ModularRank {
        prime,
        rank: index(field(value, "rank")?, "rank")?,
        minor_rows: indices(field(minor, "rows")?)?,
        minor_columns: indices(field(minor, "columns")?)?,
        free_columns: indices(field(value, "free_columns")?)?,
        kernel,
    })
}

fn part_json(p: &linear::GapPart) -> Value {
    json!({"representatives": vector_list(&p.representatives), "functionals": vector_list(&p.functionals)})
}

fn read_part(value: &Value, n: usize) -> Result<linear::GapPart> {
    Ok(linear::GapPart {
        representatives: read_list(field(value, "representatives")?, n)?,
        functionals: read_list(field(value, "functionals")?, n)?,
    })
}

fn gap_json(c: &GapCertificate) -> Value {
    json!({
        "J": rank_json(&c.j_rank), "S": rank_json(&c.s_rank), "gap": c.gap,
        "total": part_json(&c.total),
        "split": c.split.as_ref().map(|s| json!({
            "old_columns": s.old_columns, "old": rank_json(&s.old_rank),
            "inherited": part_json(&s.inherited), "new": part_json(&s.new),
        })),
    })
}

fn read_gap(value: &Value, j: &SparseMatrix, s: &SparseMatrix) -> Result<GapCertificate> {
    let n = j.columns();
    let split = match value.get("split") {
        None | Some(Value::Null) => None,
        Some(sp) => {
            let old = indices(field(sp, "old_columns")?)?;
            Some(linear::GapSplit {
                old_rank: read_rank(field(sp, "old")?, old.len())?,
                old_columns: old,
                inherited: read_part(field(sp, "inherited")?, n)?,
                new: read_part(field(sp, "new")?, n)?,
            })
        }
    };
    Ok(GapCertificate {
        j_rank: read_rank(field(value, "J")?, n)?,
        s_rank: read_rank(field(value, "S")?, s.columns())?,
        gap: index(field(value, "gap")?, "gap")?,
        total: read_part(field(value, "total")?, n)?,
        split,
    })
}

fn integer_rows(rows: &[Vec<BigInt>]) -> Value {
    Value::Array(
        rows.iter()
            .map(|r| Value::Array(r.iter().map(integer_text).collect()))
            .collect(),
    )
}

fn read_integer_rows(value: &Value) -> Result<Vec<Vec<BigInt>>> {
    value
        .as_array()
        .ok_or_else(|| Problem::invalid("expected a list of integer rows"))?
        .iter()
        .map(|row| {
            row.as_array()
                .ok_or_else(|| Problem::invalid("rows are lists"))?
                .iter()
                .map(|x| {
                    let q = scalar(x)?;
                    if !q.is_integer() {
                        return Err(Problem::invalid("expected integers"));
                    }
                    Ok(q.to_integer())
                })
                .collect()
        })
        .collect()
}

fn smith_json(c: &SmithCertificate) -> Value {
    json!({
        "invariants": c.invariants.iter().map(integer_text).collect::<Vec<_>>(),
        "u": integer_rows(&c.u), "u_inverse": integer_rows(&c.u_inverse),
        "v": integer_rows(&c.v), "v_inverse": integer_rows(&c.v_inverse),
    })
}

fn read_smith(value: &Value) -> Result<SmithCertificate> {
    let invariants = read_integer_rows(&json!([field(value, "invariants")?]))?
        .pop()
        .unwrap_or_default();
    Ok(SmithCertificate {
        invariants,
        u: read_integer_rows(field(value, "u")?)?,
        u_inverse: read_integer_rows(field(value, "u_inverse")?)?,
        v: read_integer_rows(field(value, "v")?)?,
        v_inverse: read_integer_rows(field(value, "v_inverse")?)?,
    })
}

fn lll_json(c: &LllCertificate) -> Value {
    json!({"delta": text(&c.delta), "reduced": integer_rows(&c.reduced), "transform": integer_rows(&c.transform)})
}

fn read_lll(value: &Value) -> Result<LllCertificate> {
    Ok(LllCertificate {
        delta: scalar(field(value, "delta")?)?,
        reduced: read_integer_rows(field(value, "reduced")?)?,
        transform: read_integer_rows(field(value, "transform")?)?,
    })
}

/// A sparse matrix as `{"rows", "columns", "entries"}` with reduced string values.
pub fn matrix_json(a: &SparseMatrix) -> Value {
    json!({
        "rows": a.rows(), "columns": a.columns(),
        "entries": a.entries().iter().map(|(i, j, v)| json!([i, j, text(v)])).collect::<Vec<_>>(),
    })
}

fn reduction_json(c: &ReductionCertificate) -> Value {
    json!({
        "field": "Q", "I": c.selected,
        "X": matrix_json(&c.coefficients), "C": matrix_json(&c.coordinates),
        "Y": matrix_json(&c.duals),
    })
}

/// Read a reduction body. Only `field` ("Q"), `I`, `X`, `C` and `Y` are allowed.
fn read_reduction(value: &Value) -> Result<ReductionCertificate> {
    let object = value
        .as_object()
        .ok_or_else(|| Problem::invalid("a reduction certificate is an object"))?;
    if let Some(extra) = object
        .keys()
        .find(|k| !matches!(k.as_str(), "field" | "I" | "X" | "C" | "Y"))
    {
        return Err(Problem::invalid(format!(
            "unexpected field {extra} in a reduction"
        )));
    }
    if object.get("field").is_some_and(|f| f != "Q") {
        return Err(Problem::invalid(
            "reductions are certified over the rationals, field \"Q\"",
        ));
    }
    Ok(ReductionCertificate {
        selected: indices(field(value, "I")?)?,
        coefficients: parse_matrix(field(value, "X")?)?,
        coordinates: parse_matrix(field(value, "C")?)?,
        duals: parse_matrix(field(value, "Y")?)?,
    })
}

/// The inputs a certificate refers to.
pub struct Inputs {
    pub matrix: Option<SparseMatrix>,
    pub second: Option<SparseMatrix>,
    pub rhs: Option<Vec<BigRational>>,
    pub old_columns: Option<Vec<usize>>,
    pub basis: Option<Vec<Vec<BigInt>>>,
}

fn envelope(kind: &str, digests: Map<String, Value>, body: Value) -> Value {
    let mut out = Map::new();
    out.insert("format".into(), CERTIFICATE_FORMAT.into());
    out.insert("kind".into(), kind.into());
    out.extend(digests);
    out.insert("certificate".into(), body);
    Value::Object(out)
}

fn digests_for(kind: &str, inputs: &Inputs) -> Result<Map<String, Value>> {
    let mut m = Map::new();
    let need = |x: &Option<SparseMatrix>, what: &str| {
        x.as_ref()
            .map(matrix_digest)
            .ok_or_else(|| Problem::invalid(format!("{what} is required")))
    };
    match kind {
        "gap" => {
            m.insert("J_sha256".into(), need(&inputs.matrix, "J")?.into());
            m.insert("S_sha256".into(), need(&inputs.second, "S")?.into());
            if let Some(old) = &inputs.old_columns {
                m.insert("old_columns".into(), json!(old));
            }
        }
        "reduce" => {
            m.insert("S_sha256".into(), need(&inputs.matrix, "S")?.into());
            m.insert("T_sha256".into(), need(&inputs.second, "T")?.into());
        }
        "lll" => {
            let basis = inputs
                .basis
                .as_ref()
                .ok_or_else(|| Problem::invalid("basis is required"))?;
            m.insert(
                "basis_sha256".into(),
                sha256(canonical(&integer_rows(basis)).as_bytes()).into(),
            );
        }
        _ => {
            m.insert(
                "matrix_sha256".into(),
                need(&inputs.matrix, "matrix")?.into(),
            );
            if let Some(b) = &inputs.rhs {
                m.insert(
                    "rhs_sha256".into(),
                    sha256(canonical(&sparse(b)).as_bytes()).into(),
                );
            }
        }
    }
    Ok(m)
}

/// A computed result: the certificate document and a short summary.
pub struct Outcome {
    pub certificate: Value,
    pub summary: Map<String, Value>,
}

fn summary_of(pairs: &[(&str, Value)]) -> Map<String, Value> {
    pairs
        .iter()
        .map(|(k, v)| ((*k).to_owned(), v.clone()))
        .collect()
}

/// Compute a certificate, replay it with a fresh budget, and summarize it.
/// For `reduce`, `route` chooses the proposer: `shared` (default), one
/// elimination of `[S T]` and one for all dual rows, or `repeated`, the
/// reference that solves once per target. Both produce the same format.
pub fn compute(
    kind: &str,
    inputs: &Inputs,
    modulus: Option<u64>,
    delta: Option<BigRational>,
    route: Option<&str>,
    budget: u64,
) -> Result<Outcome> {
    if route.is_some() && kind != "reduce" {
        return Err(Problem::invalid("only reduce takes a route"));
    }
    let mut work = Budget::new(budget);
    let digests = digests_for(kind, inputs)?;
    let matrix = || {
        inputs
            .matrix
            .as_ref()
            .ok_or_else(|| Problem::invalid("matrix is required"))
    };
    let (body, mut summary) = match (kind, modulus) {
        ("rank" | "kernel", Some(p)) => {
            let a = matrix()?;
            let c = rank_mod_prime(a, p, &mut work)?;
            let summary = summary_of(&[
                ("field", format!("F_{p}").into()),
                ("rank", c.rank.into()),
                ("kernel_dimension", c.kernel.len().into()),
            ]);
            (modular_json(&c), summary)
        }
        ("rank" | "kernel", None) => {
            let a = matrix()?;
            let c = certify_rank(a, kind == "kernel", &mut work)?;
            let summary = summary_of(&[
                ("field", "Q".into()),
                ("rank", c.rank.into()),
                ("kernel_dimension", (a.columns() - c.rank).into()),
                ("minor_prime", c.prime.into()),
            ]);
            (rank_json(&c), summary)
        }
        ("solve", _) => {
            let a = matrix()?;
            let b = inputs
                .rhs
                .as_ref()
                .ok_or_else(|| Problem::invalid("rhs is required"))?;
            let c = solve(a, b, &mut work)?;
            let (body, verdict) = match &c {
                SolveCertificate::Solution(x) => {
                    (json!({"solution": sparse(x), "witness": null}), "solution")
                }
                SolveCertificate::Inconsistent(y) => (
                    json!({"solution": null, "witness": sparse(y)}),
                    "inconsistent",
                ),
            };
            (body, summary_of(&[("verdict", verdict.into())]))
        }
        ("gap", _) => {
            let (j, s) = (
                matrix()?,
                inputs
                    .second
                    .as_ref()
                    .ok_or_else(|| Problem::invalid("S is required"))?,
            );
            let c = certify_gap(j, s, inputs.old_columns.as_deref(), &mut work)?;
            let mut summary = summary_of(&[
                ("rank_J", c.j_rank.rank.into()),
                ("kernel_J", (j.columns() - c.j_rank.rank).into()),
                ("rank_S", c.s_rank.rank.into()),
                ("gap", c.gap.into()),
            ]);
            if let Some(split) = &c.split {
                summary.insert(
                    "inherited".into(),
                    split.inherited.representatives.len().into(),
                );
                summary.insert("new".into(), split.new.representatives.len().into());
            }
            (gap_json(&c), summary)
        }
        ("reduce", _) => {
            let (s, t) = reduction_inputs(inputs)?;
            let (c, factorizations) = match route.unwrap_or("shared") {
                "shared" => {
                    let c = certify_reduction_shared(s, t, &mut work)?;
                    let f = 1 + usize::from(c.residual_dimension() > 0);
                    (c, f)
                }
                "repeated" => {
                    let c = certify_reduction(s, t, &mut work)?;
                    let f = t.columns() + c.residual_dimension();
                    (c, f)
                }
                _ => return Err(Problem::invalid("route must be shared or repeated")),
            };
            let g = c.residual_dimension();
            let reducible: Vec<usize> = (0..t.columns())
                .filter(|j| !c.coordinates.entries().iter().any(|e| e.1 == *j))
                .collect();
            let summary = summary_of(&[
                ("field", "Q".into()),
                ("rows", s.rows().into()),
                ("relations", s.columns().into()),
                ("targets", t.columns().into()),
                ("residual_dimension", g.into()),
                ("representatives", json!(c.selected)),
                ("reducible_targets", json!(reducible)),
                (
                    "individually_obstructed",
                    (t.columns() - reducible.len()).into(),
                ),
                ("route", route.unwrap_or("shared").into()),
                ("factorizations", factorizations.into()),
            ]);
            (reduction_json(&c), summary)
        }
        ("smith", _) => {
            let a = matrix()?;
            let c = smith_form(a, &mut work)?;
            let mut counts = std::collections::BTreeMap::<String, usize>::new();
            for d in &c.invariants {
                *counts.entry(d.to_string()).or_default() += 1;
            }
            let torsion: Vec<Value> = c
                .invariants
                .iter()
                .filter(|d| **d > BigInt::from(1))
                .map(integer_text)
                .collect();
            let summary = summary_of(&[
                ("rank", c.invariants.len().into()),
                ("invariant_counts", json!(counts)),
                ("torsion", Value::Array(torsion)),
            ]);
            (smith_json(&c), summary)
        }
        ("lll", _) => {
            let basis = inputs
                .basis
                .as_ref()
                .ok_or_else(|| Problem::invalid("basis is required"))?;
            let delta = delta.unwrap_or_else(|| BigRational::new(3.into(), 4.into()));
            let c = lll_reduce(basis, &delta, &mut work)?;
            let summary = summary_of(&[
                ("vectors", c.reduced.len().into()),
                ("delta", text(&c.delta)),
                (
                    "first",
                    Value::Array(
                        c.reduced
                            .first()
                            .map(|r| r.iter().map(integer_text).collect())
                            .unwrap_or_default(),
                    ),
                ),
            ]);
            (lll_json(&c), summary)
        }
        _ => return Err(Problem::invalid("unknown certificate kind")),
    };
    let used = work.used();
    let certificate = envelope(kind, digests, body);
    let replay = check(&certificate, inputs, budget)?;
    summary.insert("work".into(), used.into());
    summary.insert("checked".into(), true.into());
    summary.insert("replay".into(), replay);
    summary.insert(
        "certificate_sha256".into(),
        sha256(canonical(&certificate).as_bytes()).into(),
    );
    for (k, v) in certificate.as_object().expect("object") {
        if k.ends_with("_sha256") {
            summary.insert(k.clone(), v.clone());
        }
    }
    let mut ordered = Map::new();
    ordered.insert("kind".into(), kind.into());
    ordered.extend(summary);
    Ok(Outcome {
        certificate,
        summary: ordered,
    })
}

/// Replay a certificate document against its inputs. Digests must match.
pub fn check(certificate: &Value, inputs: &Inputs, budget: u64) -> Result<Value> {
    let reject = |why: &str| Problem {
        message: format!("certificate rejected: {why}"),
        kind: "certificate_rejected",
    };
    if certificate.get("format") != Some(&Value::from(CERTIFICATE_FORMAT)) {
        return Err(Problem::invalid("unsupported certificate format"));
    }
    let kind = certificate
        .get("kind")
        .and_then(Value::as_str)
        .ok_or_else(|| Problem::invalid("missing kind"))?;
    let expected = digests_for(kind, inputs)?;
    for (k, v) in &expected {
        if certificate.get(k) != Some(v) {
            return Err(reject(&format!("{k} does not match the supplied input")));
        }
    }
    let body = field(certificate, "certificate")?;
    let mut work = Budget::new(budget);
    let matrix = || {
        inputs
            .matrix
            .as_ref()
            .ok_or_else(|| Problem::invalid("matrix is required"))
    };
    let result = match kind {
        "rank" | "kernel" if body.get("free_columns").is_some() => {
            let a = matrix()?;
            let c = read_modular(body, a.columns())?;
            json!({"rank": check_rank_mod_prime(a, &c, &mut work)?, "field": format!("F_{}", c.prime)})
        }
        "rank" | "kernel" => {
            let a = matrix()?;
            let c = read_rank(body, a.columns())?;
            if kind == "kernel" && c.kernel.is_none() {
                return Err(reject("a kernel certificate needs the kernel basis"));
            }
            json!({"rank": check_rank(a, &c, &mut work)?, "field": "Q"})
        }
        "solve" => {
            let a = matrix()?;
            let b = inputs
                .rhs
                .as_ref()
                .ok_or_else(|| Problem::invalid("rhs is required"))?;
            let c = match (body.get("solution"), body.get("witness")) {
                (Some(x), Some(Value::Null)) if !x.is_null() => {
                    SolveCertificate::Solution(read_sparse(x, a.columns())?)
                }
                (Some(Value::Null), Some(y)) if !y.is_null() => {
                    SolveCertificate::Inconsistent(read_sparse(y, a.rows())?)
                }
                _ => return Err(reject("give exactly one of solution and witness")),
            };
            check_solve(a, b, &c, &mut work)?;
            json!({"verdict": if matches!(c, SolveCertificate::Solution(_)) { "solution" } else { "inconsistent" }})
        }
        "gap" => {
            let (j, s) = (
                matrix()?,
                inputs
                    .second
                    .as_ref()
                    .ok_or_else(|| Problem::invalid("S is required"))?,
            );
            let c = read_gap(body, j, s)?;
            let (gap, split) = check_gap(j, s, inputs.old_columns.as_deref(), &c, &mut work)?;
            match split {
                Some((inherited, new)) => json!({"gap": gap, "inherited": inherited, "new": new}),
                None => json!({"gap": gap}),
            }
        }
        "smith" => {
            let a = matrix()?;
            json!({"rank": check_smith(a, &read_smith(body)?, &mut work)?})
        }
        "reduce" => {
            let (s, t) = reduction_inputs(inputs)?;
            let c = read_reduction(body)?;
            let replay = check_reduction(s, t, &c, &mut work)?;
            json!({
                "field": "Q",
                "residual_dimension": replay.residual_dimension,
                "representatives": c.selected,
                "reducible_targets": replay.reducible_targets,
            })
        }
        "lll" => {
            let basis = inputs
                .basis
                .as_ref()
                .ok_or_else(|| Problem::invalid("basis is required"))?;
            check_lll(basis, &read_lll(body)?, &mut work)?;
            json!({"reduced": true})
        }
        _ => return Err(Problem::invalid("unknown certificate kind")),
    };
    Ok(result)
}

/// S (relations) and T (targets) of a reduction, in that order.
fn reduction_inputs(inputs: &Inputs) -> Result<(&SparseMatrix, &SparseMatrix)> {
    if inputs.rhs.is_some() || inputs.old_columns.is_some() || inputs.basis.is_some() {
        return Err(Problem::invalid("a reduction takes only S and T"));
    }
    let s = inputs
        .matrix
        .as_ref()
        .ok_or_else(|| Problem::invalid("S is required"))?;
    let t = inputs
        .second
        .as_ref()
        .ok_or_else(|| Problem::invalid("T is required"))?;
    Ok((s, t))
}

pub fn read_basis(value: &Value) -> Result<Vec<Vec<BigInt>>> {
    read_integer_rows(value)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn inputs(matrix: Value) -> Inputs {
        Inputs {
            matrix: Some(parse_matrix(&matrix).unwrap()),
            second: None,
            rhs: None,
            old_columns: None,
            basis: None,
        }
    }

    #[test]
    fn rank_certificate_round_trip_and_digest_binding() {
        let m = json!({"rows": 2, "columns": 3, "entries": [[0, 0, 1], [0, 2, "1/2"], [1, 0, 2], [1, 2, 1]]});
        let i = inputs(m);
        let out = compute("kernel", &i, None, None, None, 1 << 30).unwrap();
        assert_eq!(out.summary["rank"], 1);
        assert_eq!(out.summary["kernel_dimension"], 2);
        assert!(check(&out.certificate, &i, 1 << 30).is_ok());
        let other = inputs(json!({"rows": 2, "columns": 3, "entries": [[0, 0, 1]]}));
        let e = check(&out.certificate, &other, 1 << 30).unwrap_err();
        assert_eq!(e.kind, "certificate_rejected");
        let mut bad = out.certificate.clone();
        bad["certificate"]["rank"] = 2.into();
        assert!(check(&bad, &i, 1 << 30).is_err());
        let p = compute("rank", &i, Some(2), None, None, 1 << 30);
        assert!(p.is_err(), "2 divides a denominator");
        let p = compute("rank", &i, Some(3), None, None, 1 << 30).unwrap();
        assert!(check(&p.certificate, &i, 1 << 30).is_ok());
    }

    fn pair(s: Value, t: Value) -> Inputs {
        Inputs {
            matrix: Some(parse_matrix(&s).unwrap()),
            second: Some(parse_matrix(&t).unwrap()),
            rhs: None,
            old_columns: None,
            basis: None,
        }
    }

    #[test]
    fn reduction_round_trip_binding_and_order() {
        let s = json!({"rows": 2, "columns": 1, "entries": [[0, 0, 1], [1, 0, 1]]});
        let t = json!({"rows": 2, "columns": 1, "entries": [[0, 0, 1]]});
        let i = pair(s.clone(), t.clone());
        let out = compute("reduce", &i, None, None, None, 1 << 30).unwrap();
        assert_eq!(out.summary["residual_dimension"], 1);
        assert_eq!(out.summary["reducible_targets"], json!([]));
        assert_eq!(
            out.certificate["certificate"]["Y"],
            json!({"rows": 1, "columns": 2, "entries": [[0, 0, "1"], [0, 1, "-1"]]})
        );
        // The hand-written document from the plan replays.
        let mut hand = out.certificate.clone();
        hand["certificate"] = json!({
            "I": [0], "X": {"rows": 1, "columns": 1, "entries": []},
            "C": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]},
            "Y": {"rows": 1, "columns": 2, "entries": [[0, 0, "1"], [0, 1, "-1"]]},
        });
        assert_eq!(check(&hand, &i, 1 << 30).unwrap()["residual_dimension"], 1);
        // Reversing S and T changes the problem and the digests.
        let reversed = pair(t.clone(), s.clone());
        let e = check(&out.certificate, &reversed, 1 << 30).unwrap_err();
        assert_eq!(e.kind, "certificate_rejected");
        let r = compute("reduce", &reversed, None, None, None, 1 << 30).unwrap();
        assert_eq!(r.summary["residual_dimension"], 1);
        assert_ne!(r.summary["S_sha256"], out.summary["S_sha256"]);
        // A second relation (0,1) makes g = 0; the old separator fails on fresh digests.
        let s2 = json!({"rows": 2, "columns": 2, "entries": [[0, 0, 1], [1, 0, 1], [1, 1, 1]]});
        let i2 = pair(s2, t);
        let mut stale = out.certificate.clone();
        stale["S_sha256"] = digests_for("reduce", &i2).unwrap()["S_sha256"].clone();
        stale["certificate"]["X"] = json!({"rows": 2, "columns": 1, "entries": []});
        assert_eq!(
            check(&stale, &i2, 1 << 30).unwrap_err().kind,
            "certificate_rejected"
        );
        let mut extra = hand.clone();
        extra["certificate"]["note"] = json!(1);
        assert_eq!(
            check(&extra, &i, 1 << 30).unwrap_err().kind,
            "invalid_input"
        );
        let mut field = hand.clone();
        field["certificate"]["field"] = json!("F_2");
        assert_eq!(
            check(&field, &i, 1 << 30).unwrap_err().kind,
            "invalid_input"
        );
        let mut bad_value = hand;
        bad_value["certificate"]["Y"]["entries"][0][2] = json!("2/4");
        assert_eq!(
            check(&bad_value, &i, 1 << 30).unwrap_err().kind,
            "invalid_input"
        );
    }

    #[test]
    fn malformed_matrices_are_typed() {
        for bad in [
            json!({"rows": 1, "columns": 1, "entries": [[0, 0, 0]]}),
            json!({"rows": 1, "columns": 1, "entries": [[0, 1, 1]]}),
            json!({"rows": 1, "columns": 1, "entries": [[0, 0, "2/4"]]}),
            json!({"rows": 1, "columns": 1, "entries": [[0, 0, 1.5]]}),
            json!({"format": "other", "rows": 1, "columns": 1, "entries": []}),
        ] {
            assert_eq!(
                parse_matrix(&bad).unwrap_err().kind,
                "invalid_input",
                "{bad}"
            );
        }
    }
}
