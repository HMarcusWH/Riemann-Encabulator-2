#![no_std]
#![forbid(unsafe_code)]

//! Verification of bounded exact integer Smith certificates.

use core::fmt;

/// A checked verifier domain, shape or arithmetic failure.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LatticeError {
    /// The matrix, input or workspace shape disagrees with the contract.
    DimensionMismatch,
    /// The modulus must be at least two.
    InvalidModulus,
    /// A dimension or arithmetic intermediate exceeded the bounded profile.
    Capacity,
}

impl fmt::Display for LatticeError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        out.write_str(match self {
            Self::DimensionMismatch => "integer matrix or workspace dimension mismatch",
            Self::InvalidModulus => "the residue ring modulus must be at least two",
            Self::Capacity => "integer lattice arithmetic capacity exceeded",
        })
    }
}

impl core::error::Error for LatticeError {}

/// Checked immutable row-major signed integer matrix.
#[derive(Clone, Copy, Debug)]
pub struct IntegerMatrix<'a> {
    rows: usize,
    cols: usize,
    entries: &'a [i128],
}

impl<'a> IntegerMatrix<'a> {
    /// Validate the shape, including zero dimensions.
    pub fn new(rows: usize, cols: usize, entries: &'a [i128]) -> Result<Self, LatticeError> {
        if rows.checked_mul(cols).ok_or(LatticeError::Capacity)? != entries.len() {
            return Err(LatticeError::DimensionMismatch);
        }
        Ok(Self {
            rows,
            cols,
            entries,
        })
    }

    fn entry(self, row: usize, col: usize) -> i128 {
        self.entries[row * self.cols + col]
    }

    fn row(self, row: usize) -> &'a [i128] {
        let start = row * self.cols;
        &self.entries[start..start + self.cols]
    }

    fn product_entry(self, rhs: Self, row: usize, col: usize) -> Result<i128, LatticeError> {
        checked_dot(
            self.row(row)
                .iter()
                .copied()
                .zip((0..self.cols).map(|k| rhs.entry(k, col))),
        )
    }

    fn is_square_of_order(self, order: usize) -> bool {
        self.rows == order && self.cols == order
    }

    fn check_right_inverse(self, inverse: Self) -> Result<bool, LatticeError> {
        for row in 0..self.rows {
            for col in 0..self.cols {
                if self.product_entry(inverse, row, col)? != i128::from(row == col) {
                    return Ok(false);
                }
            }
        }
        Ok(true)
    }
}

fn checked_dot(products: impl Iterator<Item = (i128, i128)>) -> Result<i128, LatticeError> {
    let mut total = 0i128;
    for (a, b) in products {
        let product = a.checked_mul(b).ok_or(LatticeError::Capacity)?;
        total = total.checked_add(product).ok_or(LatticeError::Capacity)?;
    }
    Ok(total)
}

/// A submitted Smith form `U A V = D` with integer inverses of `U` and `V`.
#[derive(Clone, Copy, Debug)]
pub struct SmithCertificate<'a> {
    pub left: IntegerMatrix<'a>,
    pub left_inverse: IntegerMatrix<'a>,
    pub right: IntegerMatrix<'a>,
    pub right_inverse: IntegerMatrix<'a>,
    /// All `min(rows, columns)` diagonal positions, including trailing zeros.
    pub diagonal: &'a [i128],
}

/// An exact rectangular Smith form verified against the original matrix.
#[derive(Clone, Copy, Debug)]
pub struct VerifiedSmith<'a> {
    left: IntegerMatrix<'a>,
    columns: usize,
    diagonal: &'a [i128],
    rank: usize,
}

/// Check shapes, the positive divisibility chain, both unimodularity
/// witnesses and the full original-coordinate identity `U A V = D`.
///
/// Workspace has exactly `rows * columns` entries and holds `U A`. Shape
/// errors leave it untouched. Later errors or rejection can leave scratch
/// modified. Invalid claims return `Ok(None)` and bounded arithmetic errors
/// return `Err`.
pub fn verify_smith<'a>(
    matrix: IntegerMatrix<'_>,
    certificate: SmithCertificate<'a>,
    scratch: &mut [i128],
) -> Result<Option<VerifiedSmith<'a>>, LatticeError> {
    let SmithCertificate {
        left,
        left_inverse,
        right,
        right_inverse,
        diagonal,
    } = certificate;
    let (rows, cols) = (matrix.rows, matrix.cols);
    if !left.is_square_of_order(rows)
        || !left_inverse.is_square_of_order(rows)
        || !right.is_square_of_order(cols)
        || !right_inverse.is_square_of_order(cols)
        || diagonal.len() != rows.min(cols)
        || scratch.len() != matrix.entries.len()
    {
        return Err(LatticeError::DimensionMismatch);
    }

    let rank = diagonal.iter().take_while(|&&d| d > 0).count();
    if diagonal[rank..].iter().any(|&d| d != 0)
        || diagonal[..rank]
            .windows(2)
            .any(|pair| pair[1] % pair[0] != 0)
    {
        return Ok(None);
    }
    // A square integer matrix with an integer right inverse has determinant ±1.
    if !left.check_right_inverse(left_inverse)? || !right.check_right_inverse(right_inverse)? {
        return Ok(None);
    }

    for row in 0..rows {
        for col in 0..cols {
            scratch[row * cols + col] = left.product_entry(matrix, row, col)?;
        }
    }
    let transformed = IntegerMatrix::new(rows, cols, scratch)?;
    let diagonal_by_row = diagonal
        .iter()
        .copied()
        .chain(core::iter::repeat(0))
        .take(rows);
    for (row, diagonal_entry) in diagonal_by_row.enumerate() {
        for col in 0..cols {
            let expected = if row == col { diagonal_entry } else { 0 };
            if transformed.product_entry(right, row, col)? != expected {
                return Ok(None);
            }
        }
    }

    Ok(Some(VerifiedSmith {
        left,
        columns: cols,
        diagonal,
        rank,
    }))
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn require_modulus(modulus: u128) -> Result<(), LatticeError> {
    if modulus < 2 {
        Err(LatticeError::InvalidModulus)
    } else {
        Ok(())
    }
}

/// Test whether an integer represents a unit in `Z/modulus`, including
/// composite moduli and the signed minimum input.
pub fn is_residue_unit(value: i128, modulus: u128) -> Result<bool, LatticeError> {
    require_modulus(modulus)?;
    Ok(gcd(value.unsigned_abs(), modulus) == 1)
}

impl VerifiedSmith<'_> {
    /// Return the number of positive invariant factors.
    pub const fn rank(self) -> usize {
        self.rank
    }

    /// Decide whether `Ax = rhs` has an integer solution by testing the
    /// transformed right-hand side `U rhs` against the verified diagonal.
    pub fn integral_rhs_compatible(self, rhs: &[i128]) -> Result<bool, LatticeError> {
        if rhs.len() != self.left.rows {
            return Err(LatticeError::DimensionMismatch);
        }
        for row in 0..rhs.len() {
            let value = checked_dot(self.left.row(row).iter().copied().zip(rhs.iter().copied()))?;
            if (row < self.rank && value % self.diagonal[row] != 0)
                || (row >= self.rank && value != 0)
            {
                return Ok(false);
            }
        }
        Ok(true)
    }

    /// Return the integer image index. `None` represents infinite index.
    pub fn image_index(self) -> Result<Option<u128>, LatticeError> {
        if self.rank < self.left.rows {
            return Ok(None);
        }
        let product = self.diagonal[..self.rank]
            .iter()
            .try_fold(1u128, |acc, &d| {
                acc.checked_mul(d as u128).ok_or(LatticeError::Capacity)
            })?;
        Ok(Some(product))
    }

    /// Count all kernel elements modulo `modulus`, including composite
    /// moduli. Report a capacity error if the exact count exceeds `u128`.
    pub fn modular_kernel_cardinality(self, modulus: u128) -> Result<u128, LatticeError> {
        require_modulus(modulus)?;
        let mut count = 1u128;
        for _ in self.rank..self.columns {
            count = count.checked_mul(modulus).ok_or(LatticeError::Capacity)?;
        }
        for &d in &self.diagonal[..self.rank] {
            count = count
                .checked_mul(gcd(d as u128, modulus))
                .ok_or(LatticeError::Capacity)?;
        }
        Ok(count)
    }
}
