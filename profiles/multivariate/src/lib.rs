#![no_std]
#![forbid(unsafe_code)]

//! Bounded exact sparse rational polynomials and residue-ring certificates.

pub mod residue;
pub mod sparse;

/// A checked failure in a polynomial operation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PolynomialError {
    /// An input is outside the operation's mathematical domain.
    InvalidDomain,
    /// A sparse table is unsorted, has duplicate keys, or stores a zero coefficient.
    NonCanonicalTerms,
    /// A degree, term, work, or workspace limit was exceeded.
    Capacity,
    /// A checked exact arithmetic value could not be represented.
    Arithmetic,
}

impl core::fmt::Display for PolynomialError {
    fn fmt(&self, out: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        out.write_str(match self {
            Self::InvalidDomain => "invalid polynomial domain",
            Self::NonCanonicalTerms => "sparse polynomial terms are not canonical",
            Self::Capacity => "polynomial resource capacity exceeded",
            Self::Arithmetic => "exact polynomial arithmetic capacity exceeded",
        })
    }
}

impl core::error::Error for PolynomialError {}

struct Work(usize);

impl Work {
    fn take(&mut self, amount: usize) -> Result<(), PolynomialError> {
        self.0 = self
            .0
            .checked_sub(amount)
            .ok_or(PolynomialError::Capacity)?;
        Ok(())
    }
}
