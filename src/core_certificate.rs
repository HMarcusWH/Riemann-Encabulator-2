//! Finite physical core, whole-complement leakage, and shifted positivity.

use core::fmt;

use crate::elimination::RankWorkspace;
use crate::inertia::{
    congruence_workspace_size, symmetric_congruence_into, CongruenceOutput,
    CongruenceWorkspaceSize, Inertia, InertiaError,
};
use crate::wide::{Rational128, Rational128Matrix, WideError};

/// The supplied physical form and coordinates of its proposed core projection.
#[derive(Clone, Copy, Debug)]
pub struct CoreShiftInput<'a> {
    /// A symmetric form in Euclidean ambient physical coordinates.
    pub form: Rational128Matrix<'a>,
    /// Columns spanning the selected core, in ambient coordinates.
    pub basis: Rational128Matrix<'a>,
    /// The proposed ambient-to-core map `C` such that `P = B C`.
    pub coordinates: Rational128Matrix<'a>,
    /// A nonnegative whole-complement leakage bound `Î·`.
    pub leakage_bound: Rational128,
    /// The nonnegative ambient shift `Îµ` in `H + Îµ I`.
    pub shift: Rational128,
}

/// Sufficient entry counts for the core-shift checker.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CoreShiftWorkspaceSize {
    /// `r*r` rationals for the Gram and shifted core matrices, used in turn.
    pub core: usize,
    /// `r*n` rationals for separate physical products, used in turn.
    pub products: usize,
    /// Factor output and scratch for the two verified inertia computations.
    pub congruence: CongruenceWorkspaceSize,
}

/// Caller-owned arrays for the checker. A late error can modify these arrays.
pub struct CoreShiftWorkspace<'a> {
    pub core: &'a mut [Rational128],
    pub products: &'a mut [Rational128],
    pub factors: CongruenceOutput<'a>,
    pub rank: RankWorkspace<'a>,
}

/// A passed whole-complement check and shifted physical-core inertia.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CoreShiftEvidence {
    leakage_squared: Rational128,
    core_inertia: Inertia,
}

impl CoreShiftEvidence {
    /// The squared Frobenius norm of the actual full residual `(I-P)H`.
    pub const fn leakage_squared(self) -> Rational128 {
        self.leakage_squared
    }

    /// Inertia of the verified positive semidefinite shifted core form.
    pub const fn core_inertia(self) -> Inertia {
        self.core_inertia
    }
}

/// The mathematical reason a proposed certificate did not qualify.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CoreShiftRejection {
    NegativeBound,
    LeakageBudget,
    DependentBasis,
    ProjectionIdentity { row: usize, column: usize },
    LeakageExceeded { squared: Rational128 },
    NegativeCore(Inertia),
}

/// A verified positive semidefinite shift or a failed certificate premise.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CoreShiftVerdict {
    Verified(CoreShiftEvidence),
    Rejected(CoreShiftRejection),
}

/// Caller-owned scratch areas, counted in elements of their declared type.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CoreShiftScratch {
    Core,
    Products,
    FactorPermutation,
    FactorLower,
    FactorPivots,
    RankIntegers,
    RankIndices,
    RankRationals,
}

/// A shape, bounded resource, or exact arithmetic failure.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CoreShiftError {
    DimensionMismatch,
    FormNotSymmetric,
    SizeOverflow,
    InsufficientWorkspace {
        scratch: CoreShiftScratch,
        required: usize,
        available: usize,
    },
    Arithmetic(WideError),
    Inertia(InertiaError),
}

impl From<WideError> for CoreShiftError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

impl From<InertiaError> for CoreShiftError {
    fn from(error: InertiaError) -> Self {
        Self::Inertia(error)
    }
}

impl fmt::Display for CoreShiftError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("core-shift input shapes differ"),
            Self::FormNotSymmetric => out.write_str("ambient form must be symmetric"),
            Self::SizeOverflow => out.write_str("core-shift workspace size overflow"),
            Self::InsufficientWorkspace {
                scratch,
                required,
                available,
            } => {
                write!(
                    out,
                    "{scratch:?} requires {required} entries, got {available}"
                )
            }
            Self::Arithmetic(error) => write!(out, "core-shift arithmetic failed: {error}"),
            Self::Inertia(error) => write!(out, "core-shift inertia failed: {error}"),
        }
    }
}

impl core::error::Error for CoreShiftError {}

/// Compute sufficient work sizes for an ambient dimension and core order.
pub fn core_shift_workspace_size(
    ambient: usize,
    core: usize,
) -> Result<CoreShiftWorkspaceSize, CoreShiftError> {
    if core > ambient {
        return Err(CoreShiftError::DimensionMismatch);
    }
    Ok(CoreShiftWorkspaceSize {
        core: core.checked_mul(core).ok_or(CoreShiftError::SizeOverflow)?,
        products: core
            .checked_mul(ambient)
            .ok_or(CoreShiftError::SizeOverflow)?,
        congruence: congruence_workspace_size(core)?,
    })
}

fn check_space(
    size: CoreShiftWorkspaceSize,
    workspace: &CoreShiftWorkspace<'_>,
) -> Result<(), CoreShiftError> {
    use CoreShiftScratch as Area;
    let inertia = size.congruence;
    let areas = [
        (Area::Core, size.core, workspace.core.len()),
        (Area::Products, size.products, workspace.products.len()),
        (
            Area::FactorPermutation,
            inertia.permutation,
            workspace.factors.permutation.len(),
        ),
        (
            Area::FactorLower,
            inertia.lower,
            workspace.factors.lower.len(),
        ),
        (
            Area::FactorPivots,
            inertia.pivots,
            workspace.factors.pivots.len(),
        ),
        (
            Area::RankIntegers,
            inertia.scratch.integers,
            workspace.rank.integers.len(),
        ),
        (
            Area::RankIndices,
            inertia.scratch.indices,
            workspace.rank.indices.len(),
        ),
        (
            Area::RankRationals,
            inertia.scratch.rationals,
            workspace.rank.rationals.len(),
        ),
    ];
    for (scratch, required, available) in areas {
        if required > available {
            return Err(CoreShiftError::InsufficientWorkspace {
                scratch,
                required,
                available,
            });
        }
    }
    Ok(())
}

fn value(matrix: Rational128Matrix<'_>, row: usize, col: usize) -> Rational128 {
    matrix
        .get(row, col)
        .expect("index inside the logical matrix")
}

fn product_entry(
    a: Rational128Matrix<'_>,
    b: Rational128Matrix<'_>,
    row: usize,
    col: usize,
) -> Result<Rational128, WideError> {
    let mut sum = Rational128::ZERO;
    for k in 0..a.cols() {
        sum = sum.checked_add(value(a, row, k).checked_mul(value(b, k, col))?)?;
    }
    Ok(sum)
}

fn row_major_product(
    a: Rational128Matrix<'_>,
    b: Rational128Matrix<'_>,
    output: &mut [Rational128],
) -> Result<(), WideError> {
    let width = b.cols();
    if width == 0 {
        return Ok(());
    }
    for (row, entries) in output.chunks_exact_mut(width).enumerate() {
        for (col, entry) in entries.iter_mut().enumerate() {
            *entry = product_entry(a, b, row, col)?;
        }
    }
    Ok(())
}

fn verified_inertia(
    matrix: Rational128Matrix<'_>,
    factors: &mut CongruenceOutput<'_>,
    rank: &mut RankWorkspace<'_>,
) -> Result<Inertia, InertiaError> {
    let result = symmetric_congruence_into(
        matrix,
        CongruenceOutput {
            permutation: factors.permutation,
            lower: factors.lower,
            pivots: factors.pivots,
        },
        RankWorkspace {
            integers: rank.integers,
            indices: rank.indices,
            rationals: rank.rationals,
        },
    )?;
    Ok(result.inertia())
}

fn total_leakage_squared(
    form: Rational128Matrix<'_>,
    basis: Rational128Matrix<'_>,
    coordinates: Rational128Matrix<'_>,
    products: &mut [Rational128],
) -> Result<Rational128, WideError> {
    row_major_product(coordinates, form, products)?;
    let projected_coordinates = Rational128Matrix::new(basis.cols(), form.cols(), products)?;
    let mut squared = Rational128::ZERO;
    for row in 0..form.rows() {
        for col in 0..form.cols() {
            let residual = value(form, row, col).checked_sub(product_entry(
                basis,
                projected_coordinates,
                row,
                col,
            )?)?;
            squared = squared.checked_add(residual.checked_mul(residual)?)?;
        }
    }
    Ok(squared)
}

// Use the checked orthogonal projector identity. Keep the resulting U^T H
// in products so compression does not repeat that multiplication.
fn projected_leakage_squared(
    form: Rational128Matrix<'_>,
    gram: Rational128Matrix<'_>,
    coordinates: Rational128Matrix<'_>,
    products: &mut [Rational128],
    column: &mut [Rational128],
) -> Result<Rational128, WideError> {
    row_major_product(coordinates, form, products)?;
    let mut norm = Rational128::ZERO;
    let mut projection = Rational128::ZERO;
    for row in 0..form.rows() {
        for col in 0..form.cols() {
            let entry = value(form, row, col);
            norm = norm.checked_add(entry.checked_mul(entry)?)?;
        }
    }
    let columns = form.cols();
    for col in 0..columns {
        let y = Rational128Matrix::new(gram.rows(), columns, products)?;
        for (row, slot) in column.iter_mut().enumerate() {
            *slot = product_entry(gram, y, row, col)?;
            projection = projection.checked_add(value(y, row, col).checked_mul(*slot)?)?;
        }
        for (row, &entry) in column.iter().enumerate() {
            products[row * columns + col] = entry;
        }
    }
    norm.checked_sub(projection)
}

/// Verify the physical basis and orthogonal projection, the complete discarded
/// sector leakage bound, and positive semidefiniteness of the shifted core.
/// A verified result establishes `H + Îµ I` positive semidefinite in ambient
/// coordinates. Bounds that fail the Frobenius test reject this certificate.
pub fn core_shift_certificate(
    input: CoreShiftInput<'_>,
    mut workspace: CoreShiftWorkspace<'_>,
) -> Result<CoreShiftVerdict, CoreShiftError> {
    let CoreShiftInput {
        form,
        basis,
        coordinates,
        leakage_bound,
        shift,
    } = input;
    let (n, r) = (form.rows(), basis.cols());
    if form.cols() != n || basis.rows() != n || coordinates.rows() != r || coordinates.cols() != n {
        return Err(CoreShiftError::DimensionMismatch);
    }
    if !form.is_symmetric() {
        return Err(CoreShiftError::FormNotSymmetric);
    }
    let size = core_shift_workspace_size(n, r)?;
    check_space(size, &workspace)?;
    if leakage_bound < Rational128::ZERO || shift < Rational128::ZERO {
        return Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::NegativeBound,
        ));
    }
    if leakage_bound.checked_mul(Rational128::from_i128(4))? > shift {
        return Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::LeakageBudget,
        ));
    }

    let core = &mut workspace.core[..size.core];
    let products = &mut workspace.products[..size.products];
    let transpose = basis.transpose();
    // Use the physical Gram, not the coordinate identity, to check C and shift H_core.
    for row in 0..r {
        for col in row..r {
            let gram_entry = product_entry(transpose, basis, row, col)?;
            core[row * r + col] = gram_entry;
            core[col * r + row] = gram_entry;
        }
    }
    let gram = Rational128Matrix::new(r, r, core)?;
    if verified_inertia(gram, &mut workspace.factors, &mut workspace.rank)?.positive != r {
        return Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::DependentBasis,
        ));
    }
    for row in 0..r {
        for column in 0..n {
            if product_entry(gram, coordinates, row, column)? != value(transpose, row, column) {
                return Ok(CoreShiftVerdict::Rejected(
                    CoreShiftRejection::ProjectionIdentity { row, column },
                ));
            }
        }
    }

    let projected = workspace.rank.rationals.get_mut(..r).and_then(|column| {
        projected_leakage_squared(form, gram, coordinates, products, column).ok()
    });
    let leakage_squared = match projected {
        Some(squared) => squared,
        None => {
            // The individual norm can overflow even when the residual fits.
            total_leakage_squared(form, basis, coordinates, products)?
        }
    };
    if leakage_squared > leakage_bound.checked_mul(leakage_bound)? {
        return Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::LeakageExceeded {
                squared: leakage_squared,
            },
        ));
    }
    if projected.is_none() {
        row_major_product(transpose, form, products)?;
    }
    let compressed_form = Rational128Matrix::new(r, n, products)?;
    let core_shift = if r == 0 {
        Rational128::ZERO
    } else {
        shift.checked_mul(Rational128::new(11, 12)?)?
    };
    for row in 0..r {
        for col in row..r {
            let at = row * r + col;
            let shifted = product_entry(compressed_form, basis, row, col)?
                .checked_add(core_shift.checked_mul(core[at])?)?;
            core[at] = shifted;
            core[col * r + row] = shifted;
        }
    }
    let shifted_core = Rational128Matrix::new(r, r, core)?;
    let core_inertia = verified_inertia(shifted_core, &mut workspace.factors, &mut workspace.rank)?;
    if core_inertia.negative != 0 {
        return Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::NegativeCore(core_inertia),
        ));
    }
    Ok(CoreShiftVerdict::Verified(CoreShiftEvidence {
        leakage_squared,
        core_inertia,
    }))
}
