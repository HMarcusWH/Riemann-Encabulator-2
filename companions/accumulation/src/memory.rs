use crate::{check_taps, Error, MAX_ORDER};
use std::collections::BTreeMap;

const MAGIC: &[u8] = b"REAM\x01";

/// Maximum distinct source identifiers held in one memory.
pub const MAX_ENTRIES: usize = 1024;
/// Maximum byte length of a source identifier.
pub const MAX_SOURCE_BYTES: usize = 128;
/// Maximum encoded length. Limit reads to this size plus one byte to detect excess.
pub const MAX_SNAPSHOT_BYTES: usize =
    MAGIC.len() + 2 + MAX_ENTRIES * (2 + MAX_SOURCE_BYTES + MAX_ORDER * 16);

fn valid_source(source: &str) -> bool {
    (1..=MAX_SOURCE_BYTES).contains(&source.len())
        && source
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"._-/".contains(&b))
}

/// An ordered collection of monic laws keyed by immutable source identifiers.
///
/// Verification is caller supplied. Resolve each opaque identifier against a
/// trusted catalog, reject unknown sources and replay the mathematical claim.
/// Never interpret an identifier from a snapshot as a filesystem path.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Memory {
    laws: BTreeMap<String, Vec<i128>>,
}

impl Memory {
    /// Start with no laws.
    pub fn new() -> Self {
        Self::default()
    }

    /// Count distinct sources.
    pub fn len(&self) -> usize {
        self.laws.len()
    }

    /// Return true when no sources have been admitted.
    pub fn is_empty(&self) -> bool {
        self.laws.is_empty()
    }

    /// Fetch one source's taps in ascending powers.
    pub fn get(&self, source: &str) -> Option<&[i128]> {
        self.laws.get(source).map(Vec::as_slice)
    }

    /// Visit each source in ascending identifier order.
    pub fn iter(&self) -> impl Iterator<Item = (&str, &[i128])> {
        self.laws.iter().map(|(id, p)| (id.as_str(), p.as_slice()))
    }

    /// Verify a source law and insert it on success. A verified duplicate
    /// returns `Ok(false)`. Errors leave this memory unchanged.
    ///
    /// Use 1–128 ASCII letters, digits or `._-/` characters as the source
    /// identifier. Distinct sources can independently establish the same law.
    pub fn admit(
        &mut self,
        source: &str,
        taps: &[i128],
        mut verify: impl FnMut(&str, &[i128]) -> bool,
    ) -> Result<bool, Error> {
        if !valid_source(source) {
            return Err(Error::InvalidSource);
        }
        check_taps(taps)?;
        let existing = self.get(source);
        if existing.is_some_and(|old| old != taps) {
            return Err(Error::Conflict);
        }
        if existing.is_none() && self.len() >= MAX_ENTRIES {
            return Err(Error::Capacity);
        }
        if !verify(source, taps) {
            return Err(Error::Rejected);
        }
        if existing.is_some() {
            return Ok(false);
        }
        self.laws.insert(source.to_owned(), taps.to_vec());
        Ok(true)
    }

    /// Encode a deterministic version 1 snapshot for caller-controlled storage.
    /// Source models and proofs stay with the caller.
    pub fn to_bytes(&self) -> Vec<u8> {
        let mut bytes = MAGIC.to_vec();
        bytes.extend_from_slice(&(self.len() as u16).to_le_bytes());
        for (source, taps) in self.iter() {
            let order = taps.len() - 1;
            bytes.push(source.len() as u8);
            bytes.push(order as u8);
            bytes.extend_from_slice(source.as_bytes());
            for tap in &taps[..order] {
                bytes.extend_from_slice(&tap.to_le_bytes());
            }
        }
        bytes
    }

    /// Decode a canonical version 1 snapshot and revalidate every source law.
    /// A rejected entry fails the entire load. No callback runs before the
    /// complete format check. A successful replay says nothing about deleted
    /// records or snapshot freshness. Check those separately when required.
    pub fn from_bytes(
        bytes: &[u8],
        mut verify: impl FnMut(&str, &[i128]) -> bool,
    ) -> Result<Self, Error> {
        use Error::InvalidSnapshot;
        if bytes.len() > MAX_SNAPSHOT_BYTES {
            return Err(InvalidSnapshot);
        }
        let mut input = bytes.strip_prefix(MAGIC).ok_or(InvalidSnapshot)?;
        let count = u16::from_le_bytes(take(&mut input)?) as usize;
        if count > MAX_ENTRIES {
            return Err(InvalidSnapshot);
        }
        let mut laws = BTreeMap::<String, Vec<i128>>::new();
        for _ in 0..count {
            let [len, order] = take(&mut input)?;
            let order = order as usize;
            if !(1..=MAX_ORDER).contains(&order) {
                return Err(InvalidSnapshot);
            }
            let (name, rest) = input
                .split_at_checked(len as usize)
                .ok_or(InvalidSnapshot)?;
            input = rest;
            let source = std::str::from_utf8(name).map_err(|_| InvalidSnapshot)?;
            if !valid_source(source)
                || laws
                    .last_key_value()
                    .is_some_and(|(prev, _)| prev.as_str() >= source)
            {
                return Err(InvalidSnapshot);
            }
            let mut taps = Vec::with_capacity(order + 1);
            for _ in 0..order {
                taps.push(i128::from_le_bytes(take(&mut input)?));
            }
            taps.push(1);
            laws.insert(source.to_owned(), taps);
        }
        if !input.is_empty() {
            return Err(InvalidSnapshot);
        }
        for (id, taps) in &laws {
            if !verify(id, taps) {
                return Err(Error::Rejected);
            }
        }
        Ok(Self { laws })
    }
}

fn take<const N: usize>(input: &mut &[u8]) -> Result<[u8; N], Error> {
    let (head, rest) = input.split_first_chunk().ok_or(Error::InvalidSnapshot)?;
    *input = rest;
    Ok(*head)
}
