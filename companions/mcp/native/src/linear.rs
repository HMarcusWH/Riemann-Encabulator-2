//! JSON forms of sparse matrices and linear certificates, shared by the
//! native MCP module and the `encabulator-linear` command-line tool.
//!
//! Matrices use `encabulator/sparse-matrix-v1`. Certificates use
//! `encabulator/linear-certificate-v1`. Digests are SHA-256 of the canonical
//! bytes: compact JSON with sorted keys, values as reduced decimal strings.
use enc_arbitrary::linear::{
    self, certify_block_quotient, certify_gap, certify_rank, certify_reduction,
    certify_reduction_shared, check_block_quotient, check_gap, check_lll, check_rank,
    check_rank_mod_prime, check_reduction, check_smith, check_solve, compressed_boundary,
    lll_reduce, rank_mod_prime, smith_form, solve, BlockPartition, BlockQuotientCertificate,
    BlockQuotientOutcome, Budget, ClassMinimum, FixedClass, GapCertificate, KernelBasis,
    LinearError, LllCertificate, ModularRank, NonzeroClass, RankCertificate, ReductionCertificate,
    SmithCertificate, SolveCertificate, SpanProof, SparseMatrix,
};
use num_bigint::BigInt;
use num_rational::BigRational;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};

pub const CERTIFICATE_FORMAT: &str = "encabulator/linear-certificate-v1";
pub const PARTITION_FORMAT: &str = "encabulator/block-partition-v1";
/// The scope of every block-quotient answer.
pub const BLOCK_SCOPE: &str = "original_slots_mod_supplied_moves";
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

/// The shared residue grammar (issue #52, U4): a canonical decimal string,
/// with no sign, padding or leading zero. The range check against p is the
/// checker's; zero is excluded here.
fn residue(value: &Value) -> Result<u64> {
    let text = value
        .as_str()
        .filter(|s| !s.is_empty() && !s.starts_with('0') && s.bytes().all(|b| b.is_ascii_digit()))
        .ok_or_else(|| Problem::invalid("residues are canonical decimal strings"))?;
    text.parse()
        .map_err(|_| Problem::invalid("residues are canonical decimal strings"))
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
        let mut last = None;
        for e in v
            .as_array()
            .ok_or_else(|| Problem::invalid("kernel vectors are lists"))?
        {
            let [i, x] = e.as_array().map(Vec::as_slice).unwrap_or_default() else {
                return Err(Problem::invalid("each entry is [index, residue]"));
            };
            let i = index(i, "index")?;
            let x = residue(x)?;
            if i >= columns || last.is_some_and(|l| i <= l) {
                return Err(Problem::invalid(
                    "residue entries must have strictly increasing indices in range",
                ));
            }
            dense[i] = x;
            last = Some(i);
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
#[derive(Default)]
pub struct Inputs {
    pub matrix: Option<SparseMatrix>,
    pub second: Option<SparseMatrix>,
    pub rhs: Option<Vec<BigRational>>,
    pub old_columns: Option<Vec<usize>>,
    pub basis: Option<Vec<Vec<BigInt>>>,
    /// Block partition, representative cycle and charged slots of a block quotient.
    pub partition: Option<BlockPartition>,
    pub representative: Option<Vec<BigRational>>,
    pub charged: Option<Vec<usize>>,
}

/// An object with exactly these keys.
fn exact<'a>(value: &'a Value, keys: &[&str], what: &str) -> Result<&'a Map<String, Value>> {
    let object = value
        .as_object()
        .ok_or_else(|| Problem::invalid(format!("{what} must be an object")))?;
    if object.len() != keys.len() || keys.iter().any(|k| !object.contains_key(*k)) {
        return Err(Problem::invalid(format!(
            "{what} needs exactly the fields {}",
            keys.join(", ")
        )));
    }
    Ok(object)
}

/// Parse `encabulator/block-partition-v1`: block ids in [0, count) with no
/// empty block and canonical nonzero rational weight strings.
pub fn parse_partition(value: &Value) -> Result<BlockPartition> {
    let o = exact(
        value,
        &["format", "count", "block_of", "weights"],
        "a block partition",
    )?;
    if o["format"] != PARTITION_FORMAT {
        return Err(Problem::invalid("unsupported block partition format"));
    }
    let count = index(&o["count"], "count")?;
    let block_of = o["block_of"]
        .as_array()
        .ok_or_else(|| Problem::invalid("block_of must be a list"))?;
    let weights = o["weights"]
        .as_array()
        .ok_or_else(|| Problem::invalid("weights must be a list"))?;
    if count > block_of.len() {
        return Err(Problem::invalid("every block needs a slot"));
    }
    let block_of = block_of
        .iter()
        .map(|b| index(b, "block id"))
        .collect::<Result<Vec<_>>>()?;
    let weights = weights
        .iter()
        .map(|w| {
            let text = w
                .as_str()
                .ok_or_else(|| Problem::invalid("weights are rational strings"))?;
            let v = linear::parse_rational(text, INPUT_BITS)?;
            if linear::rational_text(&v) != text {
                return Err(Problem::invalid(
                    "weights must be canonical reduced rationals",
                ));
            }
            Ok(v)
        })
        .collect::<Result<Vec<_>>>()?;
    Ok(BlockPartition::new(count, block_of, weights)?)
}

pub fn partition_json(p: &BlockPartition) -> Value {
    json!({
        "format": PARTITION_FORMAT, "count": p.count(), "block_of": p.block_of(),
        "weights": p.weights().iter().map(text).collect::<Vec<_>>(),
    })
}

/// Strictly increasing slot indices below `n`; an omitted list charges every slot.
pub fn parse_charges(value: &Value) -> Result<Vec<usize>> {
    let list = value
        .as_array()
        .ok_or_else(|| Problem::invalid("charged columns are a list of indices"))?;
    let c = list
        .iter()
        .map(|v| index(v, "charged column"))
        .collect::<Result<Vec<_>>>()?;
    if c.windows(2).any(|w| w[0] >= w[1]) {
        return Err(Problem::invalid(
            "charged columns must be strictly increasing",
        ));
    }
    Ok(c)
}

/// The normalized objective of AF1: {"field","length","charged_columns"}.
fn charged_digest(charged: &[usize], n: usize) -> String {
    sha256(canonical(&json!({"field": "Q", "length": n, "charged_columns": charged})).as_bytes())
}

type BlockOperands<'a> = (
    &'a SparseMatrix,
    &'a SparseMatrix,
    &'a BlockPartition,
    Option<&'a [BigRational]>,
    Vec<usize>,
);

/// J, S, the partition, the optional representative and the normalized charges.
fn block_inputs(inputs: &Inputs) -> Result<BlockOperands<'_>> {
    if inputs.rhs.is_some() || inputs.old_columns.is_some() || inputs.basis.is_some() {
        return Err(Problem::invalid(
            "a block quotient takes J, S, blocks, an optional representative and charged columns",
        ));
    }
    let j = inputs
        .matrix
        .as_ref()
        .ok_or_else(|| Problem::invalid("J is required"))?;
    let s = inputs
        .second
        .as_ref()
        .ok_or_else(|| Problem::invalid("S is required"))?;
    let p = inputs
        .partition
        .as_ref()
        .ok_or_else(|| Problem::invalid("blocks are required"))?;
    let n = j.columns();
    let charged = match &inputs.charged {
        None => (0..n).collect(),
        Some(c) => {
            if c.last().is_some_and(|&x| x >= n) {
                return Err(Problem::invalid("a charged column is outside the slots"));
            }
            c.clone()
        }
    };
    if let Some(v) = &inputs.representative {
        if v.len() != n {
            return Err(Problem::invalid(
                "the representative needs one entry per column of J",
            ));
        }
    }
    Ok((j, s, p, inputs.representative.as_deref(), charged))
}

fn minimum_json(m: &ClassMinimum, totals_key: &str) -> Map<String, Value> {
    let mut o = Map::new();
    o.insert(totals_key.into(), sparse(&m.totals));
    o.insert("active_blocks".into(), json!(m.active_blocks));
    o.insert(
        "forced_charged_blocks".into(),
        json!(m.forced_charged_blocks),
    );
    o.insert("solution".into(), sparse(&m.solution));
    o.insert("support".into(), m.support.into());
    o.insert("charged_support".into(), m.charged_support.into());
    o.insert("objective".into(), m.objective.into());
    o.insert("lower_bound".into(), m.lower_bound.into());
    o
}

fn read_minimum(
    o: &Map<String, Value>,
    totals_key: &str,
    b: usize,
    n: usize,
) -> Result<ClassMinimum> {
    let count = |k: &str| index(&o[k], k);
    Ok(ClassMinimum {
        totals: read_sparse(&o[totals_key], b)?,
        active_blocks: indices(&o["active_blocks"])?,
        forced_charged_blocks: indices(&o["forced_charged_blocks"])?,
        solution: read_sparse(&o["solution"], n)?,
        support: count("support")?,
        charged_support: count("charged_support")?,
        objective: count("objective")?,
        lower_bound: count("lower_bound")?,
    })
}

const MINIMUM_KEYS: [&str; 7] = [
    "active_blocks",
    "forced_charged_blocks",
    "solution",
    "support",
    "charged_support",
    "objective",
    "lower_bound",
];

fn block_json(c: &BlockQuotientCertificate, w_digest: String) -> Value {
    let span = match &c.span_proof {
        SpanProof::Rank(r) => json!({"kind": "rank", "rank": rank_json(r)}),
        SpanProof::AllDifferences(z) => {
            json!({"kind": "all_differences", "coefficients": vector_list(z)})
        }
    };
    let fixed = c.fixed_class.as_ref().map(|f| {
        let mut o = minimum_json(&f.minimum, "totals");
        o.insert("move_coefficients".into(), sparse(&f.move_coefficients));
        o.insert("is_zero_class".into(), f.is_zero_class.into());
        Value::Object(o)
    });
    let nonzero = match &c.nonzero_class {
        NonzeroClass::NoNonzeroClass => json!({"status": "no_nonzero_class"}),
        NonzeroClass::Open(reason) => json!({"status": "open", "reason": reason}),
        NonzeroClass::Optimal(m) => {
            let mut o = minimum_json(m, "kernel_vector");
            o.insert("status".into(), "optimal".into());
            Value::Object(o)
        }
    };
    json!({
        "version": 1,
        "section_indices": c.section_indices,
        "W_sha256": w_digest,
        "span_proof": span,
        "W_rank_proof": rank_json(&c.w_rank),
        "quotient": {
            "gap": c.quotient.representatives.len(),
            "representatives": vector_list(&c.quotient.representatives),
            "functionals": vector_list(&c.quotient.functionals),
        },
        "fixed_class": fixed,
        "nonzero_class": nonzero,
    })
}

fn read_block(
    value: &Value,
    j: &SparseMatrix,
    s: &SparseMatrix,
    p: &BlockPartition,
) -> Result<(BlockQuotientCertificate, String)> {
    let reject = |why: &str| Problem {
        message: format!("certificate rejected: {why}"),
        kind: "certificate_rejected",
    };
    let o = exact(
        value,
        &[
            "version",
            "section_indices",
            "W_sha256",
            "span_proof",
            "W_rank_proof",
            "quotient",
            "fixed_class",
            "nonzero_class",
        ],
        "a block-quotient certificate",
    )?;
    if o["version"] != 1 {
        return Err(Problem::invalid("unsupported block-quotient version"));
    }
    let (n, b) = (j.columns(), p.count());
    let span = match o["span_proof"].get("kind").and_then(Value::as_str) {
        Some("rank") => {
            let sp = exact(&o["span_proof"], &["kind", "rank"], "a rank span proof")?;
            SpanProof::Rank(read_rank(&sp["rank"], s.columns())?)
        }
        Some("all_differences") => {
            let sp = exact(
                &o["span_proof"],
                &["kind", "coefficients"],
                "a difference span proof",
            )?;
            SpanProof::AllDifferences(read_list(&sp["coefficients"], s.columns())?)
        }
        _ => return Err(reject("the span proof is rank or all_differences")),
    };
    let q = exact(
        &o["quotient"],
        &["gap", "representatives", "functionals"],
        "the quotient",
    )?;
    let quotient = linear::GapPart {
        representatives: read_list(&q["representatives"], n)?,
        functionals: read_list(&q["functionals"], n)?,
    };
    if index(&q["gap"], "gap")? != quotient.representatives.len() {
        return Err(reject("the gap differs from the number of representatives"));
    }
    let fixed_class = match &o["fixed_class"] {
        Value::Null => None,
        f => {
            let mut keys = MINIMUM_KEYS.to_vec();
            keys.extend(["totals", "move_coefficients", "is_zero_class"]);
            let f = exact(f, &keys, "the fixed class")?;
            Some(FixedClass {
                minimum: read_minimum(f, "totals", b, n)?,
                move_coefficients: read_sparse(&f["move_coefficients"], s.columns())?,
                is_zero_class: f["is_zero_class"]
                    .as_bool()
                    .ok_or_else(|| Problem::invalid("is_zero_class is a Boolean"))?,
            })
        }
    };
    let nonzero_class = match o["nonzero_class"].get("status").and_then(Value::as_str) {
        Some("no_nonzero_class") => {
            exact(&o["nonzero_class"], &["status"], "the nonzero class")?;
            NonzeroClass::NoNonzeroClass
        }
        Some("open") => {
            let x = exact(
                &o["nonzero_class"],
                &["status", "reason"],
                "the nonzero class",
            )?;
            NonzeroClass::Open(
                x["reason"]
                    .as_str()
                    .ok_or_else(|| Problem::invalid("the reason is text"))?
                    .to_owned(),
            )
        }
        Some("optimal") => {
            let mut keys = MINIMUM_KEYS.to_vec();
            keys.extend(["status", "kernel_vector"]);
            let x = exact(&o["nonzero_class"], &keys, "the nonzero class")?;
            NonzeroClass::Optimal(read_minimum(x, "kernel_vector", b, n)?)
        }
        _ => {
            return Err(reject(
                "the nonzero class is no_nonzero_class, optimal or open",
            ))
        }
    };
    let w_digest = o["W_sha256"]
        .as_str()
        .ok_or_else(|| Problem::invalid("W_sha256 is text"))?
        .to_owned();
    Ok((
        BlockQuotientCertificate {
            section_indices: indices(&o["section_indices"])?,
            span_proof: span,
            w_rank: read_rank(&o["W_rank_proof"], b)?,
            quotient,
            fixed_class,
            nonzero_class,
        },
        w_digest,
    ))
}

fn envelope(kind: &str, digests: Map<String, Value>, body: Value) -> Value {
    let mut out = Map::new();
    out.insert("format".into(), CERTIFICATE_FORMAT.into());
    out.insert("kind".into(), kind.into());
    out.extend(digests);
    out.insert("certificate".into(), body);
    Value::Object(out)
}

fn affine_charges(inputs: &Inputs) -> Result<Vec<usize>> {
    let a = inputs
        .matrix
        .as_ref()
        .ok_or_else(|| Problem::invalid("matrix required"))?;
    if inputs.rhs.is_none()
        || inputs.basis.is_some()
        || inputs.old_columns.is_some()
        || inputs.second.is_some()
        || inputs.partition.is_some()
        || inputs.representative.is_some()
    {
        return Err(Problem::invalid(
            "affine support takes a matrix, rhs and optional charges",
        ));
    }
    if a.columns() > 1 << 20 || a.rows() > 1 << 20 {
        return Err(LinearError::Capacity.into());
    }
    let c = inputs
        .charged
        .clone()
        .unwrap_or_else(|| (0..a.columns()).collect());
    if c.last().is_some_and(|&j| j >= a.columns()) || c.windows(2).any(|p| p[0] >= p[1]) {
        return Err(Problem::invalid("invalid charged columns"));
    }
    Ok(c)
}

fn affine_json(c: &linear::AffineSupportCertificate, charged: &[usize]) -> Result<Value> {
    use linear::AffineSupportCertificate::*;
    let x = match c {
        Inconsistent(y) => return Ok(json!({"status":"inconsistent","witness":sparse(y)})),
        Minimum(x, _) | ZeroCost(x) | Feasible(x) => x,
    };
    let support: Vec<_> = x
        .iter()
        .enumerate()
        .filter(|(_, v)| v.numer() != &BigInt::from(0))
        .map(|(i, _)| i)
        .collect();
    let counted: Vec<_> = support
        .iter()
        .copied()
        .filter(|j| charged.binary_search(j).is_ok())
        .collect();
    let mut body = json!({"status":"optimal","solution":sparse(x),"support":support,"charged_support":counted,"objective":counted.len()});
    match c {
        Feasible(_) => {
            body["status"] = "feasible".into();
            body["reason"] = "dimension_or_work_limit".into();
        }
        ZeroCost(_) => {
            body["method"] = "zero_cost".into();
            body["lower_bound"] = 0.into();
        }
        Minimum(_, p) => {
            body["lower_bound"] = counted.len().into();
            body["method"] = p.method.clone().into();
            body["particular"] = sparse(&p.particular);
            body["parameters"] = sparse(&p.parameters);
            body["kernel_certificate"] = rank_json(&p.rank);
            let k = &p
                .rank
                .kernel
                .as_ref()
                .ok_or_else(|| Problem::invalid("missing kernel"))?
                .vectors;
            body["directions"] = matrix_json(&SparseMatrix::from_columns(charged.len(), k)?);
            body["reduction"] = p
                .reduction
                .as_ref()
                .map(reduction_json)
                .unwrap_or(Value::Null);
        }
        Inconsistent(_) => unreachable!(),
    }
    Ok(body)
}

fn affine_summary(body: &Value) -> Map<String, Value> {
    let mut out = summary_of(&[("field", "Q".into()), ("status", body["status"].clone())]);
    for key in ["method", "objective", "lower_bound", "reason"] {
        if let Some(value) = body.get(key) {
            out.insert(key.to_owned(), value.clone());
        }
    }
    if let Some(s) = body["support"].as_array() {
        out.insert("support_size".into(), s.len().into());
    }
    out
}

fn read_affine(
    body: &Value,
    a: &SparseMatrix,
    n: usize,
) -> Result<linear::AffineSupportCertificate> {
    use linear::AffineSupportCertificate::*;
    if body["status"] == "inconsistent" {
        return Ok(Inconsistent(read_sparse(&body["witness"], a.rows())?));
    }
    let x = read_sparse(&body["solution"], a.columns())?;
    if body["status"] == "feasible" {
        return Ok(Feasible(x));
    }
    if body["method"] == "zero_cost" {
        return Ok(ZeroCost(x));
    }
    let method = body["method"]
        .as_str()
        .ok_or_else(|| Problem::invalid("missing method"))?;
    let cert = &body["kernel_certificate"];
    let dim = cert["kernel"]["vectors"]
        .as_array()
        .ok_or_else(|| Problem::invalid("missing basis"))?
        .len();
    if dim > 2 {
        return Err(Problem::invalid("expected at most two directions"));
    }
    let reduction = if body["reduction"].is_null() {
        None
    } else {
        Some(read_reduction(&body["reduction"])?)
    };
    Ok(Minimum(
        x,
        Box::new(linear::AffineMinimum {
            reduction,
            particular: read_sparse(&body["particular"], n)?,
            rank: read_rank(cert, n)?,
            parameters: read_sparse(&body["parameters"], dim)?,
            method: method.into(),
        }),
    ))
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
        "exactness" => {
            m.insert("M_sha256".into(), need(&inputs.matrix, "M")?.into());
            m.insert("S_sha256".into(), need(&inputs.second, "S")?.into());
        }
        "reduce" => {
            m.insert("S_sha256".into(), need(&inputs.matrix, "S")?.into());
            m.insert("T_sha256".into(), need(&inputs.second, "T")?.into());
        }
        "block_quotient" => {
            let (j, s, p, v, charged) = block_inputs(inputs)?;
            m.insert("J_sha256".into(), matrix_digest(j).into());
            m.insert("S_sha256".into(), matrix_digest(s).into());
            m.insert(
                "blocks_sha256".into(),
                sha256(canonical(&partition_json(p)).as_bytes()).into(),
            );
            m.insert(
                "charged_columns_sha256".into(),
                charged_digest(&charged, j.columns()).into(),
            );
            m.insert(
                "representative_sha256".into(),
                v.map_or(Value::Null, |v| {
                    sha256(canonical(&sparse(v)).as_bytes()).into()
                }),
            );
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
            if kind == "affine_support" {
                let charges = affine_charges(inputs)?;
                m.insert(
                    "charged_columns_sha256".into(),
                    charged_digest(&charges, inputs.matrix.as_ref().unwrap().columns()).into(),
                );
            }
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
    if modulus.is_some() && !matches!(kind, "rank" | "kernel") {
        return Err(Problem::invalid("only rank and kernel take a modulus"));
    }
    if delta.is_some() && kind != "lll" {
        return Err(Problem::invalid("only lll takes a delta"));
    }
    if route.is_some() && kind != "reduce" {
        return Err(Problem::invalid("only reduce takes a route"));
    }
    if kind == "block_quotient" {
        return compute_block(inputs, budget);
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
        ("affine_support", None) if delta.is_none() => {
            let charged = affine_charges(inputs)?;
            let c = linear::certify_affine_support(
                matrix()?,
                inputs.rhs.as_ref().unwrap(),
                &charged,
                &mut work,
            )?;
            let body = affine_json(&c, &charged)?;
            let summary = affine_summary(&body);
            (body, summary)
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
        ("exactness", None) => {
            let (m, s) = reduction_inputs(inputs)?;
            let c =
                linear::exactness::certify_exactness(m, s, &mut work)?.ok_or_else(|| Problem {
                    kind: "inconclusive",
                    message: "rank lower bounds did not meet".into(),
                })?;
            let minor = |x: &linear::exactness::Minor| json!({"rows":x.rows,"columns":x.columns,"prime":x.prime});
            (
                json!({"r":c.m.rows.len(),"M":minor(&c.m),"S":minor(&c.s)}),
                summary_of(&[
                    ("field", "Q".into()),
                    ("rank_M", c.m.rows.len().into()),
                    ("rank_S", c.s.rows.len().into()),
                    ("gap", 0.into()),
                ]),
            )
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
            work.charge((t.columns() + c.coordinates.nonzeros()) as u64)?;
            let mut obstructed = vec![false; t.columns()];
            for (_, j, _) in c.coordinates.entries() {
                obstructed[*j] = true;
            }
            let reducible: Vec<usize> = (0..t.columns()).filter(|&j| !obstructed[j]).collect();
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
        "affine_support" => {
            let charged = affine_charges(inputs)?;
            let a = matrix()?;
            let proof = read_affine(body, a, charged.len()).map_err(|e| reject(&e.message))?;
            linear::check_affine_support(
                a,
                inputs.rhs.as_ref().unwrap(),
                &charged,
                &proof,
                &mut work,
            )?;
            if *certificate != envelope(kind, expected, affine_json(&proof, &charged)?) {
                return Err(reject("noncanonical affine certificate or incorrect costs"));
            }
            Value::Object(affine_summary(body))
        }
        "solve" => {
            let a = matrix()?;
            let b = inputs
                .rhs
                .as_ref()
                .ok_or_else(|| Problem::invalid("rhs is required"))?;
            if body.as_object().map(|o| o.len()) != Some(2) {
                return Err(reject(
                    "a solve certificate has exactly the keys solution and witness",
                ));
            }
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
        "exactness" => {
            use linear::exactness::{check_exactness, Exactness, Minor};
            let (m, s) = reduction_inputs(inputs)?;
            let read = |v: &Value| -> Result<Minor> {
                if v.as_object().map(Map::len) != Some(3) {
                    return Err(reject("minor fields"));
                }
                Ok(Minor {
                    rows: indices(field(v, "rows")?)?,
                    columns: indices(field(v, "columns")?)?,
                    prime: field(v, "prime")?
                        .as_u64()
                        .ok_or_else(|| reject("minor prime"))?,
                })
            };
            let c = Exactness {
                m: read(field(body, "M")?)?,
                s: read(field(body, "S")?)?,
            };
            if body.as_object().map(Map::len) != Some(3)
                || index(field(body, "r")?, "r")? != c.m.rows.len()
            {
                return Err(reject("exactness rank or fields"));
            }
            check_exactness(m, s, &c, &mut work)?;
            json!({"field":"Q","rank_M":c.m.rows.len(),"rank_S":c.s.rows.len(),"gap":0})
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
        "block_quotient" => {
            let (j, s, p, v, charged) = block_inputs(inputs)?;
            let (c, w_digest) = read_block(body, j, s, p)?;
            let w = compressed_boundary(j, p, &c.section_indices)
                .map_err(|_| reject("each section index must be a slot of its block"))?;
            if matrix_digest(&w) != w_digest {
                return Err(reject("W_sha256 differs from W = J E"));
            }
            let r = check_block_quotient(j, s, p, v, &charged, &c, &mut work)?;
            json!({
                "field": "Q", "scope": BLOCK_SCOPE, "rank_J": r.rank_j, "rank_S": r.rank_s,
                "blocks": r.blocks, "rank_W": r.rank_w, "gap": r.gap,
                "fixed_class": match r.fixed {
                    None => json!({"status": "not_requested"}),
                    Some((objective, support, zero)) => json!({
                        "status": "optimal", "objective": objective, "support": support,
                        "is_zero_class": zero,
                    }),
                },
                "nonzero_class": match r.nonzero {
                    None => json!({"status": r.nonzero_status}),
                    Some((objective, support)) => json!({
                        "status": "optimal", "objective": objective, "support": support,
                    }),
                },
            })
        }
        _ => return Err(Problem::invalid("unknown certificate kind")),
    };
    Ok(result)
}

fn class_summary(m: &ClassMinimum) -> Value {
    json!({
        "status": "optimal", "objective": m.objective, "lower_bound": m.lower_bound,
        "support": m.support, "charged_support": m.charged_support,
        "active_blocks": m.active_blocks.len(),
    })
}

const BLOCK_CHECKS: [&str; 7] = [
    "J = W B on every column",
    "B S = 0 on every move",
    "J S = 0",
    "rank S = slots - blocks",
    "rank W with a complete kernel basis",
    "quotient representatives and dual functionals",
    "class minima attain their lower bounds",
];

/// A declined compression. The ordinary gap of J and S is kept only when its own
/// certificate was produced and replayed; no slot minimum is claimed.
fn not_applicable(
    j: &SparseMatrix,
    s: &SparseMatrix,
    p: &BlockPartition,
    fixed_requested: bool,
    reason: String,
    budget: u64,
) -> Outcome {
    let open = |why: &str| json!({"status": "open", "reason": why});
    let gap_inputs = Inputs {
        matrix: Some(j.clone()),
        second: Some(s.clone()),
        ..Inputs::default()
    };
    let mut summary = Map::new();
    summary.insert("kind".into(), "block_quotient".into());
    summary.insert("status".into(), "not_applicable".into());
    summary.insert("reason".into(), reason.into());
    summary.insert("scope".into(), BLOCK_SCOPE.into());
    summary.insert("field".into(), "Q".into());
    summary.insert("blocks".into(), p.count().into());
    summary.insert("rank_W".into(), Value::Null);
    summary.insert(
        "fixed_class".into(),
        if fixed_requested {
            open("the block compression is not certified")
        } else {
            json!({"status": "not_requested"})
        },
    );
    summary.insert(
        "nonzero_class".into(),
        open("the block compression is not certified"),
    );
    summary.insert("checked".into(), true.into());
    let certificate = match compute("gap", &gap_inputs, None, None, None, budget) {
        Ok(gap) => {
            for key in ["rank_J", "rank_S", "gap"] {
                summary.insert(key.into(), gap.summary[key].clone());
            }
            summary.insert(
                "checks".into(),
                json!(["ordinary gap: rank J, rank S and the dual pairing"]),
            );
            summary.insert("certificate_kind".into(), "gap".into());
            summary.insert(
                "certificate_sha256".into(),
                gap.summary["certificate_sha256"].clone(),
            );
            gap.certificate
        }
        Err(problem) => {
            for key in ["rank_J", "rank_S", "gap"] {
                summary.insert(key.into(), Value::Null);
            }
            summary.insert("checks".into(), json!([]));
            summary.insert(
                "ordinary_gap".into(),
                json!({"status": "unavailable", "reason": problem.message, "kind": problem.kind}),
            );
            summary.insert("certificate_kind".into(), Value::Null);
            Value::Null
        }
    };
    Outcome {
        certificate,
        summary,
    }
}

/// Certify a block quotient, or decline it and keep an independently checked gap.
fn compute_block(inputs: &Inputs, budget: u64) -> Result<Outcome> {
    let digests = digests_for("block_quotient", inputs)?;
    let (j, s, p, v, charged) = block_inputs(inputs)?;
    let mut work = Budget::new(budget);
    let c = match certify_block_quotient(j, s, p, v, &charged, &mut work)? {
        BlockQuotientOutcome::Certified(c) => *c,
        BlockQuotientOutcome::NotApplicable(reason) => {
            return Ok(not_applicable(j, s, p, v.is_some(), reason, budget))
        }
    };
    let w = compressed_boundary(j, p, &c.section_indices)?;
    let used = work.used();
    let certificate = envelope("block_quotient", digests, block_json(&c, matrix_digest(&w)));
    let replay = check(&certificate, inputs, budget)?;
    let fixed = match &c.fixed_class {
        None => json!({"status": "not_requested"}),
        Some(f) => {
            let mut x = class_summary(&f.minimum);
            x["is_zero_class"] = f.is_zero_class.into();
            x
        }
    };
    let nonzero = match &c.nonzero_class {
        NonzeroClass::NoNonzeroClass => json!({"status": "no_nonzero_class"}),
        NonzeroClass::Open(reason) => json!({"status": "open", "reason": reason}),
        NonzeroClass::Optimal(m) => class_summary(m),
    };
    let rank_w = c.w_rank.rank;
    let mut summary = Map::new();
    summary.insert("kind".into(), "block_quotient".into());
    summary.insert("status".into(), "certified".into());
    summary.insert("scope".into(), BLOCK_SCOPE.into());
    summary.insert("field".into(), "Q".into());
    summary.insert("rank_J".into(), rank_w.into());
    summary.insert("rank_S".into(), (j.columns() - p.count()).into());
    summary.insert("slots".into(), j.columns().into());
    summary.insert("blocks".into(), p.count().into());
    summary.insert("rank_W".into(), rank_w.into());
    summary.insert("gap".into(), (p.count() - rank_w).into());
    summary.insert("fixed_class".into(), fixed);
    summary.insert("nonzero_class".into(), nonzero);
    summary.insert("checks".into(), json!(BLOCK_CHECKS));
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
    Ok(Outcome {
        certificate,
        summary,
    })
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
            ..Inputs::default()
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
            ..Inputs::default()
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

    fn block_case(charged: Option<Value>, v: Option<Value>) -> Inputs {
        let j = json!({"rows": 1, "columns": 4, "entries": [[0, 0, "1"], [0, 1, "1"], [0, 2, "-1"], [0, 3, "-1"]]});
        let s = json!({"rows": 4, "columns": 2, "entries": [[0, 0, "1"], [1, 0, "-1"], [2, 1, "1"], [3, 1, "-1"]]});
        let blocks = json!({"format": PARTITION_FORMAT, "count": 2, "block_of": [0, 0, 1, 1], "weights": ["1", "1", "1", "1"]});
        Inputs {
            matrix: Some(parse_matrix(&j).unwrap()),
            second: Some(parse_matrix(&s).unwrap()),
            partition: Some(parse_partition(&blocks).unwrap()),
            representative: v.map(|v| parse_vector(&v, 4).unwrap()),
            charged: charged.map(|c| parse_charges(&c).unwrap()),
            ..Inputs::default()
        }
    }

    #[test]
    fn block_quotient_round_trip_and_binding() {
        let i = block_case(None, Some(json!([2, -1, 0, 1])));
        let out = compute("block_quotient", &i, None, None, None, 1 << 30).unwrap();
        assert_eq!(out.summary["gap"], 1);
        assert_eq!(out.summary["rank_W"], 1);
        assert_eq!(out.summary["fixed_class"]["objective"], 2);
        assert_eq!(out.summary["nonzero_class"]["objective"], 2);
        let body = &out.certificate["certificate"];
        assert_eq!(body["fixed_class"]["totals"], json!([[0, "1"], [1, "1"]]));
        assert_eq!(body["fixed_class"]["solution"], json!([[0, "1"], [2, "1"]]));
        assert_eq!(
            body["fixed_class"]["move_coefficients"],
            json!([[0, "1"], [1, "-1"]])
        );
        assert!(check(&out.certificate, &i, 1 << 30).is_ok());
        // Charges [0, 1, 2]: the free slot 3 serves block 1; x = [1, 0, 0, 1].
        let ci = block_case(Some(json!([0, 1, 2])), Some(json!([2, -1, 0, 1])));
        let c = compute("block_quotient", &ci, None, None, None, 1 << 30).unwrap();
        assert_eq!(c.summary["fixed_class"]["objective"], 1);
        assert_eq!(c.summary["fixed_class"]["support"], 2);
        assert_eq!(
            c.certificate["certificate"]["fixed_class"]["solution"],
            json!([[0, "1"], [3, "1"]])
        );
        // Every recheck with different operands fails, even where the answer agrees.
        let rejected = |cert: &Value, inputs: &Inputs| {
            assert_eq!(
                check(cert, inputs, 1 << 30).unwrap_err().kind,
                "certificate_rejected"
            );
        };
        rejected(&out.certificate, &ci);
        // Omitted charges normalize to every slot, so the explicit full list is the same question.
        assert!(check(
            &out.certificate,
            &block_case(Some(json!([0, 1, 2, 3])), Some(json!([2, -1, 0, 1]))),
            1 << 30
        )
        .is_ok());
        rejected(
            &out.certificate,
            &block_case(Some(json!([0, 1, 3])), Some(json!([2, -1, 0, 1]))),
        );
        rejected(&out.certificate, &block_case(None, None));
        rejected(
            &out.certificate,
            &block_case(None, Some(json!([1, 0, 1, 0]))),
        );
        let mut stale = out.certificate.clone();
        stale["W_sha256"] = json!("0");
        stale["certificate"]["W_sha256"] = json!("0".repeat(64));
        rejected(&stale, &i);
        for (path, value) in [
            ("/certificate/fixed_class/lower_bound", json!(1)),
            ("/certificate/fixed_class/objective", json!(1)),
            (
                "/certificate/fixed_class/move_coefficients",
                json!([[0, "1"]]),
            ),
            (
                "/certificate/nonzero_class/kernel_vector",
                json!([[0, "1"]]),
            ),
            ("/certificate/quotient/functionals", json!([[[0, "2"]]])),
            ("/certificate/section_indices", json!([1, 2])),
            ("/certificate/span_proof/rank/rank", json!(1)),
        ] {
            let mut bad = out.certificate.clone();
            *bad.pointer_mut(path).unwrap() = value;
            assert!(check(&bad, &i, 1 << 30).is_err(), "{path}");
        }
        let mut extra = out.certificate.clone();
        extra["certificate"]["fixed_class"]["note"] = json!(1);
        assert_eq!(
            check(&extra, &i, 1 << 30).unwrap_err().kind,
            "invalid_input"
        );
        let mut open = out.certificate.clone();
        open["certificate"]["nonzero_class"] = json!({"status": "no_nonzero_class"});
        rejected(&open, &i);
    }

    #[test]
    fn block_partitions_and_charges_are_strict() {
        for bad in [
            json!({"format": PARTITION_FORMAT, "count": 2, "block_of": [0, 0, 0, 0], "weights": ["1", "1", "1", "1"]}),
            json!({"format": PARTITION_FORMAT, "count": 1, "block_of": [0, true], "weights": ["1", "1"]}),
            json!({"format": PARTITION_FORMAT, "count": 1, "block_of": [0, 0], "weights": ["1", 1]}),
            json!({"format": PARTITION_FORMAT, "count": 1, "block_of": [0, 0], "weights": ["1", "0"]}),
            json!({"format": PARTITION_FORMAT, "count": 1, "block_of": [0, 0], "weights": ["1", "2/4"]}),
            json!({"format": PARTITION_FORMAT, "count": 1, "block_of": [0], "weights": ["1"], "extra": 1}),
            json!({"format": PARTITION_FORMAT, "count": 99999999999u64, "block_of": [0], "weights": ["1"]}),
            json!({"format": "other", "count": 1, "block_of": [0], "weights": ["1"]}),
        ] {
            assert_eq!(
                parse_partition(&bad).unwrap_err().kind,
                "invalid_input",
                "{bad}"
            );
        }
        for bad in [json!([1, 0]), json!([0, 0]), json!([true]), json!({"0": 1})] {
            assert!(parse_charges(&bad).is_err(), "{bad}");
        }
        let i = block_case(Some(json!([4])), None);
        let refused = compute("block_quotient", &i, None, None, None, 1 << 30);
        assert!(matches!(
            refused,
            Err(Problem {
                kind: "invalid_input",
                ..
            })
        ));
        // A dependent move list is declined with a checked ordinary gap.
        let mut d = block_case(None, None);
        d.second = Some(
            parse_matrix(&json!({"rows": 4, "columns": 1, "entries": [[0, 0, 1], [1, 0, -1]]}))
                .unwrap(),
        );
        let out = compute("block_quotient", &d, None, None, None, 1 << 30).unwrap();
        assert_eq!(out.summary["status"], "not_applicable");
        assert_eq!(out.summary["gap"], 2);
        assert_eq!(out.certificate["kind"], "gap");
        // J S != 0 leaves no ordinary gap at all.
        let mut n = block_case(None, None);
        n.second = Some(
            parse_matrix(&json!({"rows": 4, "columns": 2, "entries": [[0, 0, 1], [1, 1, 1], [2, 0, -1], [3, 1, -1]]})).unwrap(),
        );
        let out = compute("block_quotient", &n, None, None, None, 1 << 30).unwrap();
        assert_eq!(out.summary["status"], "not_applicable");
        assert!(out.certificate.is_null());
        assert_eq!(out.summary["gap"], Value::Null);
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
