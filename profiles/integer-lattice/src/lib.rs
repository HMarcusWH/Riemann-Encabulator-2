#![no_std]
#![forbid(unsafe_code)]

//! Construction and verification of bounded exact integer lattice certificates.

mod construct;
mod folded_lift;
mod homology;
mod modular;
mod module_elimination;
mod rank_floor;
mod primitive;
mod ratio_search;
mod rank_one;
mod residue_arithmetic;
mod transform_log;
mod valuation_shift;

pub use construct::{
    construct_hermite, construct_hermite_log, construct_smith, construct_smith_log, verify_hermite,
    HermiteCertificate, LatticeConstructionError, SmithOutput, TransformOutput,
};
pub use folded_lift::{
    check_folded_lift, construct_folded_lift, folded_lift_cost, folded_lift_entry,
    folded_lift_workspace_size, MAX_LIFT_DIMENSION, MAX_LIFT_WORK,
};
pub use homology::{
    check_chain_boundary, construct_homology, homology_scratch_len, verify_homology,
    HomologyCertificate, HomologyConstructionError, HomologyOutput, VerifiedHomology,
};
pub use modular::{verify_modular_obstruction, ModularCoordinate, ModularSolve};
pub use module_elimination::{
    module_elimination_workspace_size, SolutionModule, MAX_ELIMINATION_COLUMNS,
};
pub use rank_floor::{
    check_rank_floor, check_two_sided, frobenius_floor, rank_floor_cost, FloorShape,
    RankFloorPremise, RankFloorVerdict, MAX_FLOOR_RANK, MAX_MEASUREMENTS,
};
pub use primitive::{check_primitive_certificate, obstruction_divisor, unitary_split};
pub use ratio_search::{
    check_uniform_order, combine_orders, coprime_assignment, least_unit_exponent,
    order_growth, order_prime_divisors, ratio_search_cost, split_moduli, OrderVerdict,
    MAX_ORDER_PRIMES, MAX_RATIO_ORDER, MAX_RATIO_WORK,
};
pub use rank_one::{
    rank_one_pinning_cost, PinningShape, RankOnePinning, RankOnePremise, RankOneVerdict,
    MAX_PINNING_DIMENSION, MAX_PINNING_WORK,
};
pub use valuation_shift::{
    add_end_around, apply_centre_shift, check_approximate, check_central, check_digit_shape,
    centre_shift, digit_box, digit_shift_cost, multiplicity_margin, pack_digits,
    recover_digits, subtract_end_around, unpack_digits, DigitShape, ShiftVerdict,
    MAX_DIGIT_POSITIONS, MAX_DIGIT_SPLIT,
};
pub use transform_log::{
    verify_hermite_log, verify_smith_log, ElementaryTransform, TransformAxis, TransformLogSummary,
    TransformStep,
};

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

    fn product_row(
        self,
        rhs: Self,
        row: usize,
    ) -> impl Fn(usize) -> Result<i128, LatticeError> + 'a {
        let left = self.row(row);
        // Classify once per row, only when enough columns share the scan.
        // Keep the branch-free dot product for short or dense rows.
        let sparse = rhs.cols >= 8
            && left.len() >= 8
            && left
                .iter()
                .filter(|&&a| a != 0)
                .nth(left.len() / 4)
                .is_none();
        move |col| {
            if sparse {
                checked_dot(
                    left.iter()
                        .copied()
                        .enumerate()
                        .filter(|&(_, a)| a != 0)
                        .map(|(k, a)| (a, rhs.entry(k, col))),
                )
            } else {
                checked_dot(
                    left.iter()
                        .copied()
                        .zip((0..left.len()).map(|k| rhs.entry(k, col))),
                )
            }
        }
    }

    fn is_square_of_order(self, order: usize) -> bool {
        self.rows == order && self.cols == order
    }

    fn check_right_inverse(self, inverse: Self) -> Result<bool, LatticeError> {
        for row in 0..self.rows {
            let entry = self.product_row(inverse, row);
            for col in 0..self.cols {
                if entry(col)? != i128::from(row == col) {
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
    right: IntegerMatrix<'a>,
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

    let Some(rank) = smith_rank(diagonal) else {
        return Ok(None);
    };
    // A square integer matrix with an integer right inverse has determinant ±1.
    if !left.check_right_inverse(left_inverse)? || !right.check_right_inverse(right_inverse)? {
        return Ok(None);
    }

    for row in 0..rows {
        let entry = left.product_row(matrix, row);
        for col in 0..cols {
            scratch[row * cols + col] = entry(col)?;
        }
    }
    let transformed = IntegerMatrix::new(rows, cols, scratch)?;
    let diagonal_by_row = diagonal
        .iter()
        .copied()
        .chain(core::iter::repeat(0))
        .take(rows);
    for (row, diagonal_entry) in diagonal_by_row.enumerate() {
        let entry = transformed.product_row(right, row);
        for col in 0..cols {
            let expected = if row == col { diagonal_entry } else { 0 };
            if entry(col)? != expected {
                return Ok(None);
            }
        }
    }

    Ok(Some(VerifiedSmith {
        left,
        right,
        diagonal,
        rank,
    }))
}

fn smith_rank(diagonal: &[i128]) -> Option<usize> {
    let rank = diagonal.iter().take_while(|&&d| d > 0).count();
    if diagonal[rank..].iter().any(|&d| d != 0)
        || diagonal[..rank]
            .windows(2)
            .any(|pair| pair[1] % pair[0] != 0)
    {
        return None;
    }
    Some(rank)
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

/// Every supplied length must equal the declared position count.
fn require_positions(positions: usize, lengths: &[usize]) -> Result<(), LatticeError> {
    if lengths.iter().any(|length| *length != positions) {
        return Err(LatticeError::DimensionMismatch);
    }
    Ok(())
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

/// Product of two values in `Z/modulus`, each reduced on entry.
///
/// Correct at every modulus width up to `u128::MAX`. When the direct `u128`
/// product would overflow, the reduction falls back to double-and-add over
/// an overflow-free modular addition, so no narrowing, wrapping or saturation
/// occurs. That fallback costs `O(log modulus)` additions.
pub fn multiply_residues(left: u128, right: u128, modulus: u128) -> Result<u128, LatticeError> {
    require_modulus(modulus)?;
    Ok(residue_arithmetic::multiply_mod(
        residue_arithmetic::canonical(left, modulus),
        residue_arithmetic::canonical(right, modulus),
        modulus,
    ))
}

/// Outcome of an integral solve over a verified Smith form.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum IntegralSolve {
    /// A particular integral solution was found.
    Solved,
    /// Row of the left transform obstructing the original system.
    Incompatible {
        /// Row of the verified left transformation.
        row: usize,
        /// That row's exact pairing with the original right-hand side.
        transformed_rhs: i128,
        /// Positive nonunit divisor for a congruence, or zero for an exact zero row.
        divisor: i128,
    },
}

/// Verify a standalone integral inconsistency witness against the original system.
///
/// If `divisor` is zero, every pairing with a matrix column must vanish and
/// the pairing with `rhs` must be nonzero. Otherwise `divisor` must be at
/// least two, divide every matrix-column pairing, and fail to divide the RHS
/// pairing. A malformed arithmetic claim returns `Ok(false)`.
pub fn verify_integral_obstruction(
    matrix: IntegerMatrix<'_>,
    rhs: &[i128],
    witness: &[i128],
    divisor: i128,
) -> Result<bool, LatticeError> {
    if rhs.len() != matrix.rows || witness.len() != matrix.rows {
        return Err(LatticeError::DimensionMismatch);
    }
    if divisor < 0 || divisor == 1 {
        return Ok(false);
    }
    let vanishes = |value| {
        if divisor == 0 {
            value == 0
        } else {
            value % divisor == 0
        }
    };
    let result = checked_dot(witness.iter().copied().zip(rhs.iter().copied()))?;
    if vanishes(result) {
        return Ok(false);
    }
    for col in 0..matrix.cols {
        let value = checked_dot(
            witness
                .iter()
                .copied()
                .enumerate()
                .map(|(row, weight)| (weight, matrix.entry(row, col))),
        )?;
        if !vanishes(value) {
            return Ok(false);
        }
    }
    Ok(true)
}

impl<'a> VerifiedSmith<'a> {
    /// Return the number of positive invariant factors.
    pub const fn rank(self) -> usize {
        self.rank
    }

    /// Decide whether `Ax = rhs` has an integer solution by testing the
    /// transformed right-hand side `U rhs` against the verified diagonal.
    pub fn integral_rhs_compatible(self, rhs: &[i128]) -> Result<bool, LatticeError> {
        Ok(self.scan_rhs(rhs, |_, _| {})? == IntegralSolve::Solved)
    }

    /// Construct a particular integral solution using zero free Smith coordinates.
    ///
    /// The output has one entry per matrix column and the scratch has exactly
    /// `rank()` entries. On incompatibility, the output is untouched. A
    /// late arithmetic error can leave scratch and output partly modified.
    pub fn solve_integral_into(
        self,
        rhs: &[i128],
        output: &mut [i128],
        scratch: &mut [i128],
    ) -> Result<IntegralSolve, LatticeError> {
        if output.len() != self.right.rows || scratch.len() != self.rank {
            return Err(LatticeError::DimensionMismatch);
        }
        let outcome = self.scan_rhs(rhs, |row, quotient| scratch[row] = quotient)?;
        if outcome != IntegralSolve::Solved {
            return Ok(outcome);
        }
        for (row, value) in output.iter_mut().enumerate() {
            *value = checked_dot(
                self.right.row(row)[..self.rank]
                    .iter()
                    .copied()
                    .zip(scratch.iter().copied()),
            )?;
        }
        Ok(IntegralSolve::Solved)
    }

    /// Return the left-transform row at a reported obstruction index.
    ///
    /// Replay the row and its divisor with `verify_integral_obstruction`.
    pub fn left_transform_row(self, row: usize) -> Option<&'a [i128]> {
        (row < self.left.rows).then(|| self.left.row(row))
    }

    /// Write a complete saturated integer kernel basis in row-major order.
    ///
    /// The output shape is `columns × (columns - rank)`. Each free
    /// coordinate in the verified right transform gives one kernel generator.
    pub fn kernel_basis_into(self, output: &mut [i128]) -> Result<(), LatticeError> {
        let columns = self.right.cols;
        let nullity = columns - self.rank;
        if output.len() != columns * nullity {
            return Err(LatticeError::DimensionMismatch);
        }
        if nullity > 0 {
            for (row, basis_row) in output.chunks_exact_mut(nullity).enumerate() {
                basis_row.copy_from_slice(&self.right.row(row)[self.rank..]);
            }
        }
        Ok(())
    }

    fn scan_rhs(
        self,
        rhs: &[i128],
        mut on_quotient: impl FnMut(usize, i128),
    ) -> Result<IntegralSolve, LatticeError> {
        if rhs.len() != self.left.rows {
            return Err(LatticeError::DimensionMismatch);
        }
        for row in 0..self.left.rows {
            let value = checked_dot(self.left.row(row).iter().copied().zip(rhs.iter().copied()))?;
            let divisor = self.diagonal.get(row).copied().unwrap_or(0);
            if divisor > 0 {
                if value % divisor == 0 {
                    on_quotient(row, value / divisor);
                    continue;
                }
            } else if value == 0 {
                continue;
            }
            return Ok(IntegralSolve::Incompatible {
                row,
                transformed_rhs: value,
                divisor,
            });
        }
        Ok(IntegralSolve::Solved)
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
        for _ in self.rank..self.right.cols {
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
