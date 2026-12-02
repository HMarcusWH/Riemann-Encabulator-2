//! Logical rational matrix and prototype error model.

use crate::bareiss::Rational;
use crate::fraction;
use crate::integer::Error;

#[derive(Debug, Eq, PartialEq)]
pub enum Failure {
    Shape,
    SizeOverflow,
    NoncanonicalInput(usize),
    NotSquare,
    VerificationScratch { required: usize, available: usize },
    Arithmetic(Error),
    Elimination(String),
    Invariant,
}

impl From<Error> for Failure {
    fn from(error: Error) -> Self {
        Self::Arithmetic(error)
    }
}

#[derive(Clone, Copy)]
pub struct Matrix<'a> {
    rows: usize,
    columns: usize,
    entries: &'a [Rational],
}

impl<'a> Matrix<'a> {
    pub fn new(rows: usize, columns: usize, entries: &'a [Rational]) -> Result<Self, Failure> {
        if rows.checked_mul(columns).ok_or(Failure::SizeOverflow)? != entries.len() {
            return Err(Failure::Shape);
        }
        for (index, entry) in entries.iter().enumerate() {
            if !fraction::is_canonical(entry)? {
                return Err(Failure::NoncanonicalInput(index));
            }
        }
        Ok(Self {
            rows,
            columns,
            entries,
        })
    }

    pub fn rows(self) -> usize {
        self.rows
    }

    pub fn columns(self) -> usize {
        self.columns
    }

    pub fn entries(self) -> &'a [Rational] {
        self.entries
    }

    pub(crate) fn entry(self, row: usize, column: usize) -> &'a Rational {
        &self.entries[row * self.columns + column]
    }

    pub(crate) fn row(self, row: usize) -> &'a [Rational] {
        let start = row * self.columns;
        &self.entries[start..start + self.columns]
    }
}
