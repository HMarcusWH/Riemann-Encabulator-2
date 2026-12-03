//! Verified finite symmetric generalized eigenvalue pairs.

use core::fmt;

use crate::elimination::RankWorkspace;
use crate::inertia::{symmetric_congruence_into, CongruenceOutput, InertiaError};
use crate::wide::Rational128Matrix;

/// A symmetric form and exactly verified positive definite physical metric.
#[derive(Clone, Copy, Debug)]
pub struct GeneralizedPair<'a> {
    form: Rational128Matrix<'a>,
    metric: Rational128Matrix<'a>,
}

impl<'a> GeneralizedPair<'a> {
    /// Dimension of the shared coordinate space.
    pub fn dimension(self) -> usize {
        self.form.rows()
    }

    /// The symmetric form in its original physical coordinates.
    pub const fn form(self) -> Rational128Matrix<'a> {
        self.form
    }

    /// The positive definite metric in the same coordinates.
    pub const fn metric(self) -> Rational128Matrix<'a> {
        self.metric
    }
}

/// Why a generalized pair could not be established.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PencilError {
    DimensionMismatch,
    AsymmetricForm,
    AsymmetricMetric,
    MetricNotPositiveDefinite,
    MetricVerification(InertiaError),
}

impl fmt::Display for PencilError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DimensionMismatch => {
                out.write_str("form and metric must be square with the same order")
            }
            Self::AsymmetricForm => out.write_str("form must be exactly symmetric"),
            Self::AsymmetricMetric => out.write_str("metric must be exactly symmetric"),
            Self::MetricNotPositiveDefinite => out.write_str("metric must be positive definite"),
            Self::MetricVerification(error) => write!(out, "metric verification failed: {error}"),
        }
    }
}

impl core::error::Error for PencilError {}

/// Verify original form and metric shape, symmetry, and positive definiteness.
/// The order-zero pair is valid. The successful view borrows original data
/// and lets the caller reuse both factor storage and scratch immediately.
pub fn check_generalized_pair<'a>(
    form: Rational128Matrix<'a>,
    metric: Rational128Matrix<'a>,
    metric_factors: CongruenceOutput<'_>,
    workspace: RankWorkspace<'_>,
) -> Result<GeneralizedPair<'a>, PencilError> {
    let n = form.rows();
    if form.cols() != n || metric.rows() != n || metric.cols() != n {
        return Err(PencilError::DimensionMismatch);
    }
    if !form.is_symmetric() {
        return Err(PencilError::AsymmetricForm);
    }
    let congruence =
        symmetric_congruence_into(metric, metric_factors, workspace).map_err(|error| {
            if error == InertiaError::NotSymmetric {
                PencilError::AsymmetricMetric
            } else {
                PencilError::MetricVerification(error)
            }
        })?;
    if congruence.inertia().positive != n {
        return Err(PencilError::MetricNotPositiveDefinite);
    }
    Ok(GeneralizedPair { form, metric })
}
