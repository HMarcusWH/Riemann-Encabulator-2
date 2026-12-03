use crate::{require, rules, Result, Status, VerificationError};
use serde_json::{json, Value};
use std::collections::BTreeSet;

pub const MAX_WIRE_BYTES: usize = 1_048_576;
pub const MAX_STEPS: usize = 64;
pub const MAX_DIMENSION: usize = 24;
pub const MAX_INPUT_DIGITS: usize = 256;
pub const MAX_BITS: usize = 16_384;
const MAX_DEPTH: usize = 12;
const MAX_NODES: usize = 131_072;
const MAX_WORK: usize = 1_000_000;
const POLICY_FORMAT: &str = "riemann-encabulator/rust-proof-policy-v1";

#[derive(Clone, Copy)]
pub(crate) struct Limits {
    pub bytes: usize,
    pub depth: usize,
    pub nodes: usize,
    pub steps: usize,
    pub dimension: usize,
    pub digits: usize,
    pub bits: usize,
    pub work: usize,
}

impl Limits {
    const DEFAULT: Self = Self {
        bytes: MAX_WIRE_BYTES,
        depth: MAX_DEPTH,
        nodes: MAX_NODES,
        steps: MAX_STEPS,
        dimension: MAX_DIMENSION,
        digits: MAX_INPUT_DIGITS,
        bits: MAX_BITS,
        work: MAX_WORK,
    };
}

pub(crate) struct Policy {
    pub limits: Limits,
    pub rules: BTreeSet<String>,
}

pub(crate) fn default_policy() -> Value {
    let mut names: Vec<_> = rules::RULES.iter().map(|(name, _)| *name).collect();
    names.sort_unstable();
    json!({
        "format": POLICY_FORMAT,
        "allowedAssumptions": [],
        "allowedRules": names,
        "limits": {
            "maxWireBytes": MAX_WIRE_BYTES, "maxDepth": MAX_DEPTH, "maxNodes": MAX_NODES,
            "maxSteps": MAX_STEPS, "maxDimension": MAX_DIMENSION, "maxInputDigits": MAX_INPUT_DIGITS,
            "maxComponentBits": MAX_BITS, "maxWork": MAX_WORK,
        }
    })
}

impl Policy {
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        let value = parse(bytes, Limits::DEFAULT)?;
        let [format, assumptions, allowed, limits] = fields(
            &value,
            ["format", "allowedAssumptions", "allowedRules", "limits"],
        )?;
        require(
            format.as_str() == Some(POLICY_FORMAT),
            Status::Unsupported,
            "unknown policy format",
        )?;
        require(
            array(assumptions)?.is_empty(),
            Status::Unsupported,
            "this registry admits closed proofs only",
        )?;
        let mut rules = BTreeSet::new();
        for value in array(allowed)? {
            let name = string(value)?;
            require(
                crate::rules::rule(name).is_some(),
                Status::Unsupported,
                "unknown policy rule",
            )?;
            require(
                rules.insert(name.to_owned()),
                Status::InvalidInput,
                "duplicate policy rule",
            )?;
        }
        let [wire, depth, nodes, steps, dimension, digits, bits, work] = fields(
            limits,
            [
                "maxWireBytes",
                "maxDepth",
                "maxNodes",
                "maxSteps",
                "maxDimension",
                "maxInputDigits",
                "maxComponentBits",
                "maxWork",
            ],
        )?;
        let limit = |value: &Value, ceiling| {
            let value = index(value)?;
            require(
                (1..=ceiling).contains(&value),
                Status::InvalidInput,
                "policy limit outside the supported range",
            )?;
            Ok(value)
        };
        let limits = Limits {
            bytes: limit(wire, MAX_WIRE_BYTES)?,
            depth: limit(depth, MAX_DEPTH)?,
            nodes: limit(nodes, MAX_NODES)?,
            steps: limit(steps, MAX_STEPS)?,
            dimension: limit(dimension, MAX_DIMENSION)?,
            digits: limit(digits, MAX_INPUT_DIGITS)?,
            bits: limit(bits, MAX_BITS)?,
            work: limit(work, MAX_WORK)?,
        };
        Ok(Self { limits, rules })
    }
}

pub fn canonical_bytes(value: &Value) -> Result<Vec<u8>> {
    inspect(value, Limits::DEFAULT)?;
    let mut bytes = serde_json::to_vec_pretty(&sorted(value))
        .map_err(|_| VerificationError::new(Status::InvalidInput, "JSON encoding failed"))?;
    bytes.push(b'\n');
    require(
        bytes.len() <= MAX_WIRE_BYTES,
        Status::ResourceLimit,
        "encoded bytes exceed the hard wire limit",
    )?;
    Ok(bytes)
}

fn sorted(value: &Value) -> Value {
    match value {
        Value::Array(values) => Value::Array(values.iter().map(sorted).collect()),
        Value::Object(map) => {
            let mut keys: Vec<_> = map.keys().collect();
            keys.sort_unstable();
            Value::Object(
                keys.into_iter()
                    .map(|key| (key.clone(), sorted(&map[key])))
                    .collect(),
            )
        }
        _ => value.clone(),
    }
}

pub(crate) fn parse(bytes: &[u8], limits: Limits) -> Result<Value> {
    require(
        bytes.len() <= limits.bytes,
        Status::ResourceLimit,
        "wire byte budget exceeded",
    )?;
    let parsed = serde_json::from_slice(bytes)
        .map_err(|_| VerificationError::new(Status::InvalidInput, "expected UTF-8 JSON"))?;
    inspect(&parsed, limits)?;
    require(
        canonical_bytes(&parsed)? == bytes,
        Status::InvalidInput,
        "wire input is not canonical JSON",
    )?;
    Ok(parsed)
}

fn inspect(value: &Value, limits: Limits) -> Result<()> {
    const MAX_SAFE_INTEGER: i64 = 9_007_199_254_740_991;
    let mut pending = vec![(value, 0)];
    let mut visited = 0;
    while let Some((value, depth)) = pending.pop() {
        visited += 1;
        require(
            depth <= limits.depth,
            Status::ResourceLimit,
            "JSON nesting budget exceeded",
        )?;
        match value {
            Value::Array(values) => pending.extend(values.iter().map(|value| (value, depth + 1))),
            Value::Object(values) => {
                pending.extend(values.values().map(|value| (value, depth + 1)))
            }
            Value::String(_) | Value::Null => (),
            Value::Number(number)
                if number
                    .as_i64()
                    .is_some_and(|x| (-MAX_SAFE_INTEGER..=MAX_SAFE_INTEGER).contains(&x)) => {}
            _ => {
                return Err(VerificationError::new(
                    Status::InvalidInput,
                    "unsupported wire value",
                ))
            }
        }
        require(
            visited + pending.len() <= limits.nodes,
            Status::ResourceLimit,
            "JSON node budget exceeded",
        )?;
    }
    Ok(())
}

pub(crate) fn fields<'a, const N: usize>(
    value: &'a Value,
    names: [&str; N],
) -> Result<[&'a Value; N]> {
    require(
        value
            .as_object()
            .is_some_and(|map| map.len() == N && names.iter().all(|key| map.contains_key(*key))),
        Status::InvalidInput,
        "unexpected object fields",
    )?;
    Ok(names.map(|name| &value[name]))
}

pub(crate) fn array(value: &Value) -> Result<&[Value]> {
    value
        .as_array()
        .map(Vec::as_slice)
        .ok_or_else(|| VerificationError::new(Status::InvalidInput, "expected an array"))
}

pub(crate) fn string(value: &Value) -> Result<&str> {
    value
        .as_str()
        .ok_or_else(|| VerificationError::new(Status::InvalidInput, "expected a string"))
}

pub(crate) fn index(value: &Value) -> Result<usize> {
    value
        .as_u64()
        .and_then(|index| usize::try_from(index).ok())
        .ok_or_else(|| VerificationError::new(Status::InvalidInput, "expected a nonnegative index"))
}
