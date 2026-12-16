//! Solution modules of homogeneous congruence systems over `Z/mZ`.
//!
//! The basis is built one row at a time by unimodular column operations. No
//! normal form is computed and the modulus is never factored, so this path
//! does not require the Smith certificate that [`crate::VerifiedSmith`] and
//! the congruence solver in `modular` depend on.
//!
//! # Method
//!
//! Maintain a `cols`-by-`cols` matrix `B` whose columns span the solution
//! module of every row seen so far, starting from the identity. For an
//! incoming row `a`, form `w = a * B`. If `w` vanishes the module is
//! unchanged. Otherwise reduce `w` to a single nonzero entry `r` at a pivot
//! column by integer Bezout column operations of determinant one, then
//! multiply that column by `modulus / gcd(r, modulus)`, which is exactly the
//! constraint the new parameter must satisfy. The argument needs no
//! independence of the columns of `B`.
//!
//! The unit-pivot case is not special: when `r` is a unit the scaling factor
//! is `modulus` itself, so the pivot column becomes zero and contributes
//! nothing further to the span. A zero column is retained rather than
//! compacted, which keeps the storage rectangular and the update uniform.
//!
//! # Scope of verification
//!
//! [`SolutionModule::check_row_soundness`] witnesses that the stored columns
//! lie in the kernel of a supplied row. It does **not** witness that they span
//! that kernel: the zero matrix satisfies it for every row. Completeness rests
//! on the construction, not on an independent check.

use crate::{
    gcd, require_modulus,
    residue_arithmetic::{add_mod, canonical, extended_cofactors, multiply_mod, sub_mod},
    LatticeError,
};

/// Largest column count accepted by [`module_elimination_workspace_size`].
///
/// This is a bound chosen for this operation, not an inherited profile policy:
/// the repository documents no general capacity ceiling. At this value the
/// square basis needs `4096 * 4096` residues of sixteen bytes, so a caller
/// must supply 256 MiB before the workspace preflight succeeds. The intent is
/// that `module_elimination_workspace_size` refuse an implausible request
/// rather than return a figure no caller can satisfy.
pub const MAX_ELIMINATION_COLUMNS: usize = 4096;

/// Residue entries required for a `cols`-column solution module.
///
/// The basis occupies `cols * cols` entries and the transformed row a further
/// `cols`. Returns [`LatticeError::Capacity`] when `cols` exceeds
/// [`MAX_ELIMINATION_COLUMNS`] or the total overflows `usize`.
pub fn module_elimination_workspace_size(cols: usize) -> Result<usize, LatticeError> {
    if cols > MAX_ELIMINATION_COLUMNS {
        return Err(LatticeError::Capacity);
    }
    cols.checked_mul(cols)
        .and_then(|square| square.checked_add(cols))
        .ok_or(LatticeError::Capacity)
}

/// A solution module over `Z/mZ` held in caller-owned storage.
///
/// Columns are stored consecutively: entry `(row, col)` is at
/// `col * cols + row`. Supplied row entries may be any `u128` and are reduced
/// on read.
#[derive(Debug)]
pub struct SolutionModule<'a> {
    cols: usize,
    modulus: u128,
    basis: &'a mut [u128],
    transformed: &'a mut [u128],
}

impl<'a> SolutionModule<'a> {
    /// Initialise the identity basis in `scratch`.
    ///
    /// `scratch` needs at least [`module_elimination_workspace_size`] entries.
    /// Shape and modulus are validated before any write.
    pub fn new(
        scratch: &'a mut [u128],
        cols: usize,
        modulus: u128,
    ) -> Result<Self, LatticeError> {
        require_modulus(modulus)?;
        let required = module_elimination_workspace_size(cols)?;
        if scratch.len() < required {
            return Err(LatticeError::DimensionMismatch);
        }
        let square = cols * cols;
        let (basis, rest) = scratch[..required].split_at_mut(square);
        let transformed = &mut rest[..cols];
        basis.fill(0);
        let unit = canonical(1, modulus);
        for index in 0..cols {
            basis[index * cols + index] = unit;
        }
        transformed.fill(0);
        Ok(Self {
            cols,
            modulus,
            basis,
            transformed,
        })
    }

    /// The number of coordinates, equal to the number of stored columns.
    pub fn cols(&self) -> usize {
        self.cols
    }

    /// The modulus of the residue ring.
    pub fn modulus(&self) -> u128 {
        self.modulus
    }

    /// The stored columns, consecutively, as canonical residues.
    pub fn columns(&self) -> &[u128] {
        self.basis
    }

    /// One stored column, or `None` when the index is out of range.
    pub fn column(&self, index: usize) -> Option<&[u128]> {
        if index < self.cols {
            Some(&self.basis[index * self.cols..(index + 1) * self.cols])
        } else {
            None
        }
    }

    /// One entry of the stored basis, by coordinate and column.
    pub(crate) fn entry(&self, coordinate: usize, column: usize) -> u128 {
        self.basis[column * self.cols + coordinate]
    }

    /// Pair a row with one stored column.
    fn pair(&self, row: &[u128], column: usize) -> u128 {
        let entries = &self.basis[column * self.cols..(column + 1) * self.cols];
        let mut total = 0;
        for (&coefficient, &entry) in row.iter().zip(entries) {
            let scaled = multiply_mod(canonical(coefficient, self.modulus), entry, self.modulus);
            total = add_mod(total, scaled, self.modulus);
        }
        total
    }

    /// Witness that every stored column lies in the kernel of `row`.
    ///
    /// This is a soundness witness only; see the module documentation. It
    /// requires no workspace. `row` must have one entry per coordinate.
    pub fn check_row_soundness(&self, row: &[u128]) -> Result<bool, LatticeError> {
        if row.len() != self.cols {
            return Err(LatticeError::DimensionMismatch);
        }
        Ok((0..self.cols).all(|column| self.pair(row, column) == 0))
    }

    /// Replace the module by its intersection with the kernel of `row`.
    ///
    /// Returns the index by which the module dropped: `1` when `row` already
    /// annihilated every stored column, otherwise `modulus / gcd(r, modulus)`
    /// for the reduced pivot value `r`. A returned `modulus` means the pivot
    /// column was eliminated outright.
    pub fn push_row(&mut self, row: &[u128]) -> Result<u128, LatticeError> {
        if row.len() != self.cols {
            return Err(LatticeError::DimensionMismatch);
        }
        for column in 0..self.cols {
            self.transformed[column] = self.pair(row, column);
        }
        let Some(pivot) = (0..self.cols).find(|&index| self.transformed[index] != 0) else {
            return Ok(1);
        };

        let mut leading = self.transformed[pivot];
        for other in (pivot + 1)..self.cols {
            let entry = self.transformed[other];
            if entry == 0 {
                continue;
            }
            let (divisor, left, right) = extended_cofactors(leading, entry, self.modulus);
            // Both quotients are exact: `divisor` divides each magnitude.
            let pivot_scale = canonical(entry / divisor, self.modulus);
            let negated = sub_mod(0, pivot_scale, self.modulus);
            let other_scale = canonical(leading / divisor, self.modulus);
            self.combine(pivot, other, left, right, negated, other_scale);
            self.transformed[other] = 0;
            // `divisor` divides the current leading residue, which is below
            // the modulus, so the reduction below never reaches zero.
            leading = canonical(divisor, self.modulus);
            self.transformed[pivot] = leading;
        }

        let drop = self.modulus / gcd(leading, self.modulus);
        let factor = canonical(drop, self.modulus);
        let span = pivot * self.cols..(pivot + 1) * self.cols;
        for entry in &mut self.basis[span] {
            *entry = multiply_mod(*entry, factor, self.modulus);
        }
        self.transformed[pivot] = 0;
        Ok(drop)
    }

    /// Apply a determinant-one column operation to a pair of columns.
    ///
    /// The new pivot column is `left * pivot + right * other` and the new
    /// other column is `negated * pivot + other_scale * other`.
    fn combine(
        &mut self,
        pivot: usize,
        other: usize,
        left: u128,
        right: u128,
        negated: u128,
        other_scale: u128,
    ) {
        for index in 0..self.cols {
            let from_pivot = self.basis[pivot * self.cols + index];
            let from_other = self.basis[other * self.cols + index];
            self.basis[pivot * self.cols + index] = add_mod(
                multiply_mod(left, from_pivot, self.modulus),
                multiply_mod(right, from_other, self.modulus),
                self.modulus,
            );
            self.basis[other * self.cols + index] = add_mod(
                multiply_mod(negated, from_pivot, self.modulus),
                multiply_mod(other_scale, from_other, self.modulus),
                self.modulus,
            );
        }
    }
}
