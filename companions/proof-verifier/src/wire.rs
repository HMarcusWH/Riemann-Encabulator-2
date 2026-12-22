use crate::{filter, require, rules, Result, Status, VerificationError};
use serde::de::{self, DeserializeSeed, MapAccess, SeqAccess, Visitor};
use serde::ser::{Serialize, SerializeMap, SerializeSeq, Serializer};
use serde_json::{json, Value};
use std::collections::BTreeSet;
use std::fmt;
use std::io::{self, Write};

pub const MAX_WIRE_BYTES: usize = 1_048_576;
pub const MAX_STEPS: usize = 64;
pub const MAX_DIMENSION: usize = 24;
/// Opt-in ceiling for the linear rules under policy version 2.
pub const MAX_LINEAR_DIMENSION: usize = 1024;
pub const MAX_INPUT_DIGITS: usize = 256;
pub const MAX_BITS: usize = 16_384;
const MAX_DEPTH: usize = 12;
const MAX_NODES: usize = 131_072;
const MAX_WORK: usize = 1_000_000;
pub(crate) const POLICY_FORMAT: &str = "riemann-encabulator/rust-proof-policy-v1";
const POLICY_FORMAT_V2: &str = "riemann-encabulator/rust-proof-policy-v2";
/// Rules whose sizes follow `maxLinearDimension` under policy version 2.
/// Every other rule, including all nonlinear ones, keeps `maxDimension`.
pub(crate) const LINEAR_RULES: [&str; 4] = [
    "linearInconsistency",
    "linearProgramCertificate",
    "linearProgramProblem",
    "rationalLinearSystem",
];

#[derive(Clone, Copy)]
pub(crate) struct Limits {
    pub bytes: usize,
    pub depth: usize,
    pub nodes: usize,
    pub steps: usize,
    pub dimension: usize,
    pub linear_dimension: usize,
    pub digits: usize,
    pub bits: usize,
    pub work: usize,
}

impl Limits {
    pub(crate) const DEFAULT: Self = Self {
        bytes: MAX_WIRE_BYTES,
        depth: MAX_DEPTH,
        nodes: MAX_NODES,
        steps: MAX_STEPS,
        dimension: MAX_DIMENSION,
        linear_dimension: MAX_DIMENSION,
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
    let mut names: Vec<_> = rules::RULES
        .iter()
        .map(|(name, _)| *name)
        .filter(|name| *name != rules::COMPLEMENT_BUDGET && !filter::is_rule(name))
        .collect();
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

/// Version 2: the linear rules only, with their dimension ceiling raised.
pub(crate) fn linear_policy() -> Value {
    let mut policy = default_policy();
    policy["format"] = json!(POLICY_FORMAT_V2);
    policy["allowedRules"] = json!(LINEAR_RULES);
    policy["limits"]["maxLinearDimension"] = json!(MAX_LINEAR_DIMENSION);
    policy
}

impl Limits {
    /// The dimension ceiling that applies while checking one rule.
    pub(crate) fn for_rule(self, rule: &str) -> Self {
        if LINEAR_RULES.contains(&rule) {
            Self {
                dimension: self.linear_dimension,
                ..self
            }
        } else {
            self
        }
    }
}

impl Limits {
    /// The ceiling for a goal statement: linear conclusions follow their rule.
    pub(crate) fn for_goal(self, goal: &Value) -> Self {
        match goal.get("type").and_then(Value::as_str) {
            Some("linearSystemInconsistent") => self.for_rule("linearInconsistency"),
            Some("linearProgramOptimal" | "linearProgramInfeasible" | "linearProgramUnbounded") => {
                self.for_rule("linearProgramCertificate")
            }
            _ => self,
        }
    }
}

impl Policy {
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        let value = parse(bytes, Limits::DEFAULT)?;
        let [format, assumptions, allowed, limits] = fields(
            &value,
            ["format", "allowedAssumptions", "allowedRules", "limits"],
        )?;
        let version = match format.as_str() {
            Some(POLICY_FORMAT) => 1,
            Some(POLICY_FORMAT_V2) => 2,
            _ => {
                return Err(VerificationError::new(
                    Status::Unsupported,
                    "unknown policy format",
                ))
            }
        };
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
        const NAMES: [&str; 8] = [
            "maxWireBytes",
            "maxDepth",
            "maxNodes",
            "maxSteps",
            "maxDimension",
            "maxInputDigits",
            "maxComponentBits",
            "maxWork",
        ];
        let ([wire, depth, nodes, steps, dimension, digits, bits, work], linear) = if version == 1 {
            (fields(limits, NAMES)?, None)
        } else {
            let [wire, depth, nodes, steps, dimension, digits, bits, work, linear] = fields(
                limits,
                [
                    NAMES[0],
                    NAMES[1],
                    NAMES[2],
                    NAMES[3],
                    NAMES[4],
                    NAMES[5],
                    NAMES[6],
                    NAMES[7],
                    "maxLinearDimension",
                ],
            )?;
            (
                [wire, depth, nodes, steps, dimension, digits, bits, work],
                Some(linear),
            )
        };
        let limit = |value: &Value, ceiling| {
            let value = index(value)?;
            require(
                (1..=ceiling).contains(&value),
                Status::InvalidInput,
                "policy limit outside the supported range",
            )?;
            Ok(value)
        };
        let dimension = limit(dimension, MAX_DIMENSION)?;
        let linear_dimension = match linear {
            None => dimension,
            Some(value) => {
                let value = limit(value, MAX_LINEAR_DIMENSION)?;
                require(
                    value >= dimension,
                    Status::InvalidInput,
                    "the linear dimension ceiling is below the general one",
                )?;
                require(
                    rules
                        .iter()
                        .all(|name| LINEAR_RULES.contains(&name.as_str())),
                    Status::Unsupported,
                    "policy version 2 admits only the linear rules",
                )?;
                value
            }
        };
        let limits = Limits {
            bytes: limit(wire, MAX_WIRE_BYTES)?,
            depth: limit(depth, MAX_DEPTH)?,
            nodes: limit(nodes, MAX_NODES)?,
            steps: limit(steps, MAX_STEPS)?,
            dimension,
            linear_dimension,
            digits: limit(digits, MAX_INPUT_DIGITS)?,
            bits: limit(bits, MAX_BITS)?,
            work: limit(work, MAX_WORK)?,
        };
        Ok(Self { limits, rules })
    }
}

pub fn canonical_bytes(value: &Value) -> Result<Vec<u8>> {
    inspect(value, Limits::DEFAULT)?;
    let mut bytes = Vec::new();
    write_canonical(&mut bytes, value)?;
    require(
        bytes.len() <= MAX_WIRE_BYTES,
        Status::ResourceLimit,
        "encoded bytes exceed the hard wire limit",
    )?;
    Ok(bytes)
}

struct SortedRef<'a>(&'a Value);

impl Serialize for SortedRef<'_> {
    fn serialize<S: Serializer>(&self, serializer: S) -> std::result::Result<S::Ok, S::Error> {
        match self.0 {
            Value::Array(values) => {
                let mut sequence = serializer.serialize_seq(Some(values.len()))?;
                for value in values {
                    sequence.serialize_element(&Self(value))?;
                }
                sequence.end()
            }
            Value::Object(map) => {
                let mut entries: Vec<_> = map.iter().collect();
                entries.sort_unstable_by_key(|(key, _)| *key);
                let mut object = serializer.serialize_map(Some(entries.len()))?;
                for (key, value) in entries {
                    object.serialize_entry(key, &Self(value))?;
                }
                object.end()
            }
            other => other.serialize(serializer),
        }
    }
}

fn write_canonical(mut out: impl Write, value: &Value) -> Result<()> {
    let failed = || VerificationError::new(Status::InvalidInput, "JSON encoding failed");
    serde_json::to_writer_pretty(&mut out, &SortedRef(value)).map_err(|_| failed())?;
    out.write_all(b"\n").map_err(|_| failed())
}

struct Comparison<'a> {
    expected: &'a [u8],
    length: usize,
    equal: bool,
}

impl Write for Comparison<'_> {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        if self.equal {
            self.equal = self.expected.get(self.length..self.length + bytes.len()) == Some(bytes);
        }
        self.length += bytes.len();
        Ok(bytes.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

pub(crate) fn parse(bytes: &[u8], limits: Limits) -> Result<Value> {
    require(
        bytes.len() <= limits.bytes,
        Status::ResourceLimit,
        "wire byte budget exceeded",
    )?;
    let mut budget = ParseBudget {
        remaining: limits.nodes,
        max_depth: limits.depth,
        exceeded: None,
    };
    let mut decoder = serde_json::Deserializer::from_slice(bytes);
    let root = BoundedValue {
        budget: &mut budget,
        depth: 0,
    };
    let parsed = root.deserialize(&mut decoder).map_err(|_| {
        budget.exceeded.unwrap_or_else(|| {
            VerificationError::new(Status::InvalidInput, "expected a supported JSON value")
        })
    })?;
    decoder
        .end()
        .map_err(|_| VerificationError::new(Status::InvalidInput, "unexpected trailing data"))?;
    inspect(&parsed, Limits::DEFAULT)?;
    // Keep counting after a mismatch to preserve the encoded byte-ceiling result.
    let mut comparison = Comparison {
        expected: bytes,
        length: 0,
        equal: true,
    };
    write_canonical(&mut comparison, &parsed)?;
    require(
        comparison.length <= MAX_WIRE_BYTES,
        Status::ResourceLimit,
        "encoded bytes exceed the hard wire limit",
    )?;
    require(
        comparison.equal && comparison.length == bytes.len(),
        Status::InvalidInput,
        "wire input is not canonical JSON",
    )?;
    Ok(parsed)
}

struct ParseBudget {
    remaining: usize,
    max_depth: usize,
    exceeded: Option<VerificationError>,
}

struct BoundedValue<'a> {
    budget: &'a mut ParseBudget,
    depth: usize,
}

impl<'de> DeserializeSeed<'de> for BoundedValue<'_> {
    type Value = Value;

    fn deserialize<D: de::Deserializer<'de>>(
        self,
        decoder: D,
    ) -> std::result::Result<Value, D::Error> {
        let exhausted = if self.depth > self.budget.max_depth {
            Some("JSON nesting budget exceeded")
        } else if self.budget.remaining == 0 {
            Some("JSON node budget exceeded")
        } else {
            None
        };
        if let Some(message) = exhausted {
            self.budget.exceeded = Some(VerificationError::new(Status::ResourceLimit, message));
            return Err(de::Error::custom(message));
        }
        self.budget.remaining -= 1;
        decoder.deserialize_any(self)
    }
}

impl<'de> Visitor<'de> for BoundedValue<'_> {
    type Value = Value;

    fn expecting(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        out.write_str("a bounded Encabulator wire value")
    }

    fn visit_unit<E: de::Error>(self) -> std::result::Result<Value, E> {
        Ok(Value::Null)
    }

    fn visit_i64<E: de::Error>(self, number: i64) -> std::result::Result<Value, E> {
        Ok(Value::from(number))
    }

    fn visit_u64<E: de::Error>(self, number: u64) -> std::result::Result<Value, E> {
        Ok(Value::from(number))
    }

    fn visit_str<E: de::Error>(self, text: &str) -> std::result::Result<Value, E> {
        Ok(Value::String(text.to_owned()))
    }

    fn visit_seq<A: SeqAccess<'de>>(self, mut seq: A) -> std::result::Result<Value, A::Error> {
        let mut values = Vec::new();
        while let Some(value) = seq.next_element_seed(BoundedValue {
            budget: self.budget,
            depth: self.depth + 1,
        })? {
            values.push(value);
        }
        Ok(Value::Array(values))
    }

    fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> std::result::Result<Value, A::Error> {
        let mut values = serde_json::Map::new();
        while let Some(key) = map.next_key::<String>()? {
            if values.contains_key(&key) {
                return Err(de::Error::custom("duplicate wire key"));
            }
            let value = map.next_value_seed(BoundedValue {
                budget: self.budget,
                depth: self.depth + 1,
            })?;
            values.insert(key, value);
        }
        Ok(Value::Object(values))
    }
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
    // Bound the wire index before converting to the host pointer width. Otherwise
    // an oversized dimension reaches the resource checks only on 64-bit hosts.
    let index = value.as_u64().ok_or_else(|| {
        VerificationError::new(Status::InvalidInput, "expected a nonnegative index")
    })?;
    u32::try_from(index)
        .map(|n| n as usize)
        .map_err(|_| VerificationError::new(Status::InvalidInput, "index exceeds 32 bits"))
}
