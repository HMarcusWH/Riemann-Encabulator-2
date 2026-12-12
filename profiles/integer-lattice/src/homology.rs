//! Exact homology at one degree of a finite chain complex.

use core::fmt;

use crate::{
    construct_smith, verify_smith, IntegerMatrix, LatticeConstructionError, LatticeError,
    SmithCertificate, SmithOutput, TransformOutput, VerifiedSmith,
};

/// Smith certificates for the two original boundary matrices meeting at one degree.
#[derive(Clone, Copy, Debug)]
pub struct HomologyCertificate<'a> {
    /// Certificate for the boundary leaving the degree under consideration.
    pub outgoing: SmithCertificate<'a>,
    /// Certificate for the boundary entering the degree under consideration.
    pub incoming: SmithCertificate<'a>,
}

/// Caller-owned Smith outputs for both boundary matrices.
pub struct HomologyOutput<'a> {
    /// Buffers for the Smith form of the outgoing boundary.
    pub outgoing: SmithOutput<'a>,
    /// Buffers for the Smith form of the incoming boundary.
    pub incoming: SmithOutput<'a>,
}

/// Why bounded construction could not return a verified homology result.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum HomologyConstructionError {
    /// A lattice dimension, arithmetic capacity or transformation limit failed.
    Lattice(LatticeConstructionError),
    /// The two boundary matrices have a nonzero composition.
    NotChainComplex,
    /// The separately checked Smith certificates rejected a construction result.
    VerificationFailed,
}

impl From<LatticeError> for HomologyConstructionError {
    fn from(error: LatticeError) -> Self {
        Self::Lattice(error.into())
    }
}

impl From<LatticeConstructionError> for HomologyConstructionError {
    fn from(error: LatticeConstructionError) -> Self {
        Self::Lattice(error)
    }
}

impl fmt::Display for HomologyConstructionError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Lattice(error) => fmt::Display::fmt(error, out),
            Self::NotChainComplex => out.write_str("integer boundary composition is nonzero"),
            Self::VerificationFailed => out.write_str("constructed homology certificate rejected"),
        }
    }
}

impl core::error::Error for HomologyConstructionError {}

/// The verified free rank and finite cyclic invariant factors at one degree.
#[derive(Clone, Copy, Debug)]
pub struct VerifiedHomology<'a> {
    certificate: HomologyCertificate<'a>,
    outgoing: VerifiedSmith<'a>,
    boundary_rank: usize,
    torsion: &'a [i128],
}

impl<'a> VerifiedHomology<'a> {
    /// Return the original-coordinate Smith certificates for independent replay.
    pub const fn certificate(self) -> HomologyCertificate<'a> {
        self.certificate
    }

    /// The rank of the saturated integral kernel of the outgoing boundary.
    pub const fn cycle_rank(self) -> usize {
        self.certificate.outgoing.right.cols - self.outgoing.rank()
    }

    /// The rank of the image of the incoming boundary.
    pub const fn boundary_rank(self) -> usize {
        self.boundary_rank
    }

    /// The number of infinite cyclic summands of the integral homology group.
    pub const fn free_rank(self) -> usize {
        self.cycle_rank() - self.boundary_rank
    }

    /// The positive nonunit invariant factors of the finite cyclic summands.
    ///
    /// Each value divides the next. An empty slice means the group is torsion-free.
    pub const fn torsion_invariants(self) -> &'a [i128] {
        self.torsion
    }

    /// Write a saturated integer cycle basis in original chain coordinates.
    ///
    /// The output has one row per middle-chain generator and one column per
    /// cycle basis vector. Its length must equal their checked product.
    pub fn cycle_basis_into(self, output: &mut [i128]) -> Result<(), LatticeError> {
        self.outgoing.kernel_basis_into(output)
    }
}

/// Return the integer scratch length sufficient for either homology operation.
///
/// If the outgoing and incoming shapes are `m × n` and `n × p`, this is
/// `max(m*n, n*p)`. Smith certificate outputs are supplied separately.
pub fn homology_scratch_len(
    outgoing: IntegerMatrix<'_>,
    incoming: IntegerMatrix<'_>,
) -> Result<usize, LatticeError> {
    if outgoing.cols != incoming.rows {
        return Err(LatticeError::DimensionMismatch);
    }
    Ok(outgoing.entries.len().max(incoming.entries.len()))
}

/// Check the full original-coordinate chain identity `outgoing * incoming = 0`.
///
/// The check uses constant auxiliary space. Incompatible matrix dimensions
/// or overflowing checked dot products return an error.
pub fn check_chain_boundary(
    outgoing: IntegerMatrix<'_>,
    incoming: IntegerMatrix<'_>,
) -> Result<bool, LatticeError> {
    if outgoing.cols != incoming.rows {
        return Err(LatticeError::DimensionMismatch);
    }
    if outgoing.cols == 0 || incoming.cols == 0 {
        return Ok(true);
    }
    for row in 0..outgoing.rows {
        let entry = outgoing.product_row(incoming, row);
        for col in 0..incoming.cols {
            if entry(col)? != 0 {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

/// Independently verify integral homology from the original boundary matrices.
///
/// Both Smith forms and the chain identity are checked. The outgoing Smith
/// form supplies a saturated cycle basis. In its coordinates the incoming
/// map has zero rows before the cycle rows. Removing those rows preserves all
/// nonzero Smith factors, so the incoming form gives the integral torsion.
///
/// Scratch must have at least the length from [`homology_scratch_len`].
/// A false chain or Smith claim returns `Ok(None)`. Shape and bounded
/// arithmetic failures return errors.
pub fn verify_homology<'a>(
    outgoing: IntegerMatrix<'_>,
    incoming: IntegerMatrix<'_>,
    certificate: HomologyCertificate<'a>,
    scratch: &mut [i128],
) -> Result<Option<VerifiedHomology<'a>>, LatticeError> {
    check_scratch(outgoing, incoming, scratch.len())?;
    if !check_chain_boundary(outgoing, incoming)? {
        return Ok(None);
    }
    verify_boundary_forms(outgoing, incoming, certificate, scratch)
}

/// Construct and independently verify both Smith forms of a finite chain pair.
///
/// The transformation limit applies separately to each boundary. Before
/// writing, the constructor checks both output shapes, scratch length and
/// the chain identity. Discard output and scratch after a late failure.
pub fn construct_homology<'a>(
    outgoing: IntegerMatrix<'_>,
    incoming: IntegerMatrix<'_>,
    output: HomologyOutput<'a>,
    scratch: &mut [i128],
    transformation_limit_per_boundary: usize,
) -> Result<VerifiedHomology<'a>, HomologyConstructionError> {
    check_scratch(outgoing, incoming, scratch.len())?;
    output.outgoing.check_shape(outgoing.rows, outgoing.cols)?;
    output.incoming.check_shape(incoming.rows, incoming.cols)?;
    if !check_chain_boundary(outgoing, incoming)? {
        return Err(HomologyConstructionError::NotChainComplex);
    }

    let outgoing_certificate = construct_boundary_form(
        outgoing,
        output.outgoing,
        &mut scratch[..outgoing.entries.len()],
        transformation_limit_per_boundary,
    )?;
    let incoming_certificate = construct_boundary_form(
        incoming,
        output.incoming,
        &mut scratch[..incoming.entries.len()],
        transformation_limit_per_boundary,
    )?;
    verify_boundary_forms(
        outgoing,
        incoming,
        HomologyCertificate {
            outgoing: outgoing_certificate,
            incoming: incoming_certificate,
        },
        scratch,
    )?
    .ok_or(HomologyConstructionError::VerificationFailed)
}

fn check_scratch(
    outgoing: IntegerMatrix<'_>,
    incoming: IntegerMatrix<'_>,
    length: usize,
) -> Result<(), LatticeError> {
    if length < homology_scratch_len(outgoing, incoming)? {
        return Err(LatticeError::DimensionMismatch);
    }
    Ok(())
}

fn verify_boundary_forms<'a>(
    outgoing: IntegerMatrix<'_>,
    incoming: IntegerMatrix<'_>,
    certificate: HomologyCertificate<'a>,
    scratch: &mut [i128],
) -> Result<Option<VerifiedHomology<'a>>, LatticeError> {
    let Some(cycles) = verify_smith(
        outgoing,
        certificate.outgoing,
        &mut scratch[..outgoing.entries.len()],
    )?
    else {
        return Ok(None);
    };
    let Some(boundaries) = verify_smith(
        incoming,
        certificate.incoming,
        &mut scratch[..incoming.entries.len()],
    )?
    else {
        return Ok(None);
    };
    let boundary_rank = boundaries.rank();
    if boundary_rank > outgoing.cols - cycles.rank() {
        return Ok(None);
    }
    let factors = &certificate.incoming.diagonal[..boundary_rank];
    let unit_count = factors.iter().take_while(|&&value| value == 1).count();
    Ok(Some(VerifiedHomology {
        certificate,
        outgoing: cycles,
        boundary_rank,
        torsion: &factors[unit_count..],
    }))
}

fn construct_boundary_form<'a>(
    matrix: IntegerMatrix<'_>,
    output: SmithOutput<'a>,
    scratch: &mut [i128],
    transformation_limit: usize,
) -> Result<SmithCertificate<'a>, LatticeConstructionError> {
    let SmithOutput {
        left,
        right,
        diagonal,
    } = output;
    construct_smith(
        matrix,
        SmithOutput {
            left: TransformOutput {
                forward: &mut *left.forward,
                inverse: &mut *left.inverse,
            },
            right: TransformOutput {
                forward: &mut *right.forward,
                inverse: &mut *right.inverse,
            },
            diagonal: &mut *diagonal,
        },
        scratch,
        transformation_limit,
    )?;
    let (rows, cols) = (matrix.rows, matrix.cols);
    Ok(SmithCertificate {
        left: IntegerMatrix::new(rows, rows, left.forward)?,
        left_inverse: IntegerMatrix::new(rows, rows, left.inverse)?,
        right: IntegerMatrix::new(cols, cols, right.forward)?,
        right_inverse: IntegerMatrix::new(cols, cols, right.inverse)?,
        diagonal,
    })
}
