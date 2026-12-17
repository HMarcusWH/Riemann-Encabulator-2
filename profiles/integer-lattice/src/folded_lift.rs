//! The structured lift of a geometric evaluation matrix (preprint section 20.3).
//!
//! Section 20.1 measures with a matrix whose entries are `V[i][j] = θ^(i·j)`
//! over the working modulus, with `2hJ ≤ 10c` rows and `c` columns. That is the
//! Vandermonde matrix at the geometric progression `θ^0, θ^1, …`, and storing
//! it outright costs `rows · cols` residues.
//!
//! Section 20.3 avoids storing it. The combinatorial identity
//!
//! ```text
//! i·j = C(i+j, 2) - C(i, 2) - C(j, 2)
//! ```
//!
//! holds over the integers, so
//!
//! ```text
//! θ^(i·j) = θ^(-C(i,2)) · θ^(C(i+j,2)) · θ^(-C(j,2)),
//! ```
//!
//! which is a diagonal, then a Hankel matrix — its entry depends only on
//! `i + j` — then another diagonal. The stored data is `rows + cols` scalings
//! and a band of `rows + cols - 1` entries, and any entry of `V` is recovered
//! with two multiplications. The paper's reason for wanting this shape is that
//! a Hankel product is a convolution, which multiplies in quasi-linear time
//! over an auxiliary residue ring; this module provides the factorization and
//! the check, not that multiplication.
//!
//! The two minus signs need `θ⁻¹`, so **`θ` must be a unit modulo the working
//! modulus**. The preprint's remark that no order condition and no
//! invertibility are needed applies to the lifted integer coefficients once
//! reduced into the *auxiliary* convolution moduli, which this module does not
//! constrain. A non-unit `θ` is reported as `Ok(false)`: the lift does not
//! exist, which is an answer about the input rather than a failure.
//!
//! Nothing here is anchored in the Lean development. `Adaptive.Condenser.folded_det`
//! is a different statement — the nonsingularity of a matrix of *polynomials*
//! `(f j).comp (C (θ^i) * X)` over a field, proved by factoring out the orders
//! at zero to reach a Vandermonde determinant. The identity above is elementary
//! and is checked directly, against a reference that reaches `θ^(i·j)` without
//! using it.

use crate::residue_arithmetic::{canonical, extended_cofactors, multiply_mod, power_mod};
use crate::LatticeError;

/// Each dimension is bounded so that every exponent this module forms stays
/// inside a `u32`. The binomial of the largest index sum is
/// `C(2 · 4096 - 2, 2) = 33_533_955` and the largest product of indices is
/// `4095² = 16_769_025`, both well inside the range.
pub const MAX_LIFT_DIMENSION: usize = 4096;

/// The checker touches every position of the matrix the lift stands for, so
/// its work is bounded independently of the dimension ceiling.
pub const MAX_LIFT_WORK: u64 = 1 << 24;

/// The scratch length for a lift of this shape: one scaling per row, one per
/// column, and a band entry per index sum. A shape with no rows or no columns
/// stores nothing.
pub fn folded_lift_workspace_size(rows: usize, cols: usize) -> Result<usize, LatticeError> {
    if rows > MAX_LIFT_DIMENSION || cols > MAX_LIFT_DIMENSION {
        return Err(LatticeError::Capacity);
    }
    if rows == 0 || cols == 0 {
        return Ok(0);
    }
    Ok(rows + cols + (rows + cols - 1))
}

/// The number of residue multiplications a complete `check_folded_lift`
/// performs, before any work is done.
///
/// One exponentiation per row sets the stride, then every position costs the
/// two multiplications that rebuild the entry and the one that advances the
/// reference power. The count is exact for a check that runs to completion: the
/// stride of row `r` is `θ^r`, so the exponent is the row index itself and
/// [`stride_cost`] reads the real cost of [`power_mod`] off it. A check that
/// refuses stops at the first position that disagrees and performs fewer.
///
/// A shape with no rows or no columns is charged nothing, because it has no
/// position to verify and the check agrees the shape and returns. Charging a flat 32 per row instead refused shapes
/// whose work fits — at `(4096, 1355)` the strides cost 65,538 and a flat
/// charge made it 131,072, taking a 16,715,778 check over the ceiling.
pub fn folded_lift_cost(rows: usize, cols: usize) -> Result<u64, LatticeError> {
    if rows > MAX_LIFT_DIMENSION || cols > MAX_LIFT_DIMENSION {
        return Err(LatticeError::Capacity);
    }
    if rows == 0 || cols == 0 {
        // There are no positions to verify, so the check returns as soon as it
        // has agreed the shape. Charging the strides of a shape with no columns
        // charged work the check no longer performs: 65,538 multiplications at
        // the row ceiling, which it used to spend walking rows it never read.
        return Ok(0);
    }
    let strides = stride_cost(rows);
    let (rows, cols) = (rows as u64, cols as u64);
    let total = rows
        .checked_mul(cols)
        .and_then(|value| value.checked_mul(3))
        .and_then(|value| value.checked_add(strides))
        .ok_or(LatticeError::Capacity)?;
    if total > MAX_LIFT_WORK {
        return Err(LatticeError::Capacity);
    }
    Ok(total)
}

/// Multiplications the row strides of a `rows`-row check cost in total.
///
/// `power_mod` multiplies once per set bit of the exponent and squares once
/// per bit after the leading one, so `θ^r` costs `r.count_ones() + r.ilog2()`
/// and `θ^0` costs nothing. Summed over the rows rather than approximated,
/// because the dimension ceiling keeps the loop at most
/// [`MAX_LIFT_DIMENSION`] long and the figure is published as exact.
fn stride_cost(rows: usize) -> u64 {
    (1..rows)
        .map(|row| u64::from(row.count_ones() + row.ilog2()))
        .sum()
}

/// `C(index, 2)` as an exponent. The dimension ceiling keeps this inside a
/// `u32`; the multiplication cannot overflow a `usize` on any supported target
/// because `index` is at most `2 · MAX_LIFT_DIMENSION - 2`.
fn binomial_two(index: usize) -> u32 {
    debug_assert!(index <= 2 * MAX_LIFT_DIMENSION);
    (index * index.saturating_sub(1) / 2) as u32
}

fn shapes_agree(rows: usize, cols: usize, row_scale: usize, col_scale: usize, band: usize) -> bool {
    if rows == 0 || cols == 0 {
        // The lift of a matrix with no entries stores nothing, which is what
        // `folded_lift_workspace_size` accounts for on these shapes.
        return row_scale == 0 && col_scale == 0 && band == 0;
    }
    row_scale == rows && col_scale == cols && band == rows + cols - 1
}

/// Write the two scalings and the Hankel band of the structured lift.
///
/// Returns `Ok(false)` without writing when `θ` is not a unit modulo the
/// working modulus **and the shape needs the inverse**, in which case the lift
/// does not exist. The three slices must have exactly the lengths
/// `folded_lift_workspace_size` accounts for: one scaling per row, one per
/// column, and `rows + cols - 1` band entries.
///
/// The scalings are `θ` raised to the negated binomial coefficients, and
/// `binomial_two` is zero at both of its first two arguments, so at two rows
/// and two columns every negative exponent vanishes and no inverse is needed:
/// the lift is then `θ`-independent except for its last band entry, and
/// `check_folded_lift` accepts it for any base. An empty shape writes nothing
/// and needs no inverse for the same reason. Refusing either here contradicted
/// the checker, which is the one asymmetry the pair must not have.
pub fn construct_folded_lift(
    rows: usize,
    cols: usize,
    modulus: u128,
    theta: u128,
    row_scale: &mut [u128],
    col_scale: &mut [u128],
    band: &mut [u128],
) -> Result<bool, LatticeError> {
    if modulus < 2 {
        return Err(LatticeError::InvalidModulus);
    }
    if rows > MAX_LIFT_DIMENSION || cols > MAX_LIFT_DIMENSION {
        return Err(LatticeError::Capacity);
    }
    if !shapes_agree(rows, cols, row_scale.len(), col_scale.len(), band.len()) {
        return Err(LatticeError::DimensionMismatch);
    }

    let base = canonical(theta, modulus);
    // Only a scaling exponent can be negative, and all of them are zero while
    // both dimensions stay within the first two binomial coefficients. An
    // empty shape writes no scaling at all, so it needs no inverse either:
    // `shapes_agree` has already required all three slices to be empty.
    let needs_inverse =
        rows != 0 && cols != 0 && (binomial_two(rows - 1) > 0 || binomial_two(cols - 1) > 0);
    let (divisor, cofactor, _) = extended_cofactors(base, modulus, modulus);
    if divisor != 1 && needs_inverse {
        return Ok(false);
    }
    // When no inverse is needed the cofactor is not one, but every exponent it
    // is raised to is zero, so the scalings come out as the unit either way.
    let inverse = canonical(cofactor, modulus);

    for (index, slot) in row_scale.iter_mut().enumerate() {
        *slot = power_mod(inverse, binomial_two(index), modulus);
    }
    for (index, slot) in col_scale.iter_mut().enumerate() {
        *slot = power_mod(inverse, binomial_two(index), modulus);
    }
    for (index, slot) in band.iter_mut().enumerate() {
        *slot = power_mod(base, binomial_two(index), modulus);
    }
    Ok(true)
}

/// One entry of the matrix the lift stands for, without materializing it.
///
/// This is the operation the factorization exists to make cheap: two
/// multiplications against stored data of length `rows + cols`, in place of a
/// stored matrix of `rows · cols` residues. The lift is taken on trust here;
/// `check_folded_lift` is what establishes it.
pub fn folded_lift_entry(
    modulus: u128,
    row_scale: &[u128],
    col_scale: &[u128],
    band: &[u128],
    row: usize,
    column: usize,
) -> Result<u128, LatticeError> {
    if modulus < 2 {
        return Err(LatticeError::InvalidModulus);
    }
    if row >= row_scale.len() || column >= col_scale.len() {
        return Err(LatticeError::DimensionMismatch);
    }
    let Some(&folded) = band.get(row + column) else {
        return Err(LatticeError::DimensionMismatch);
    };
    let scaled = multiply_mod(
        canonical(row_scale[row], modulus),
        canonical(folded, modulus),
        modulus,
    );
    Ok(multiply_mod(
        scaled,
        canonical(col_scale[column], modulus),
        modulus,
    ))
}

/// Decide whether a supplied lift reproduces `θ^(i·j)` at every position.
///
/// The supplied data is accepted without running the constructor, so a second
/// party can check a lift it did not build. The reference power is advanced by
/// repeated multiplication rather than re-derived from the identity, so the
/// check does not assume the identity it is testing.
pub fn check_folded_lift(
    rows: usize,
    cols: usize,
    modulus: u128,
    theta: u128,
    row_scale: &[u128],
    col_scale: &[u128],
    band: &[u128],
) -> Result<bool, LatticeError> {
    if modulus < 2 {
        return Err(LatticeError::InvalidModulus);
    }
    folded_lift_cost(rows, cols)?;
    if !shapes_agree(rows, cols, row_scale.len(), col_scale.len(), band.len()) {
        return Err(LatticeError::DimensionMismatch);
    }

    if rows == 0 || cols == 0 {
        // No position to verify. `shapes_agree` has already required all three
        // slices to be empty, so there is nothing left to establish. Walking
        // the rows to set a stride each one spent an exponentiation per row
        // with no column to spend it on.
        return Ok(true);
    }

    let base = canonical(theta, modulus);
    let unit = canonical(1, modulus);
    for row in 0..rows {
        // `stride` is θ^row, so walking the columns multiplies the reference
        // by it and reaches θ^(row·column) without any binomial coefficient.
        let stride = power_mod(base, row as u32, modulus);
        let mut reference = unit;
        for column in 0..cols {
            let rebuilt = folded_lift_entry(modulus, row_scale, col_scale, band, row, column)?;
            if rebuilt != reference {
                return Ok(false);
            }
            reference = multiply_mod(reference, stride, modulus);
        }
    }
    Ok(true)
}
