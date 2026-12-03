//! Hermitian inertia via independently checked real congruence evidence.

use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{check_congruence, CongruenceCertificate, CongruenceVerdict, InertiaError},
};

pub use riemann_encabulator::inertia::Inertia;

use crate::{HermitianMatrix, Rational128Matrix};

/// Check that the supplied real matrix is the actual realification of the
/// Hermitian form, then verify its congruence and halve all three counts.
///
/// Malformed evidence returns `Ok(None)`; a failed bounded computation
/// returns the underlying inertia or rational arithmetic error.
pub fn check_hermitian_inertia(
    form: HermitianMatrix<'_>,
    realification: Rational128Matrix<'_>,
    certificate: CongruenceCertificate<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<Option<Inertia>, InertiaError> {
    if !form
        .is_realification(realification)
        .map_err(InertiaError::Arithmetic)?
    {
        return Ok(None);
    }
    let CongruenceVerdict::Verified(real) =
        check_congruence(realification, certificate, workspace)?
    else {
        return Ok(None);
    };
    if real.positive % 2 != 0 || real.negative % 2 != 0 || real.zero % 2 != 0 {
        return Ok(None);
    }
    Ok(Some(Inertia {
        positive: real.positive / 2,
        negative: real.negative / 2,
        zero: real.zero / 2,
    }))
}
