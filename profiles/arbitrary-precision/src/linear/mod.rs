//! Exact linear algebra for large sparse rational matrices, with certificates.
//!
//! An untrusted computation proposes each answer and a separate replay checks
//! its certificate against the original matrix:
//!
//! * rank over ℚ: a minor that is nonzero modulo a prime (rank ≥ r) and a
//!   kernel basis with an identity block on its free columns (rank ≤ r);
//! * solutions of Ax = b, or a witness y with yᵀA = 0 and yᵀb ≠ 0;
//! * the relative kernel gap of a pair J, S with JS = 0, with obstruction
//!   functionals and an optional split into inherited and new directions;
//! * batch reductions of target columns T by relation columns S: the
//!   residual dimension rank [S T] − rank S, coefficients for every target
//!   and dual rows that separate the residual directions;
//! * rank and kernel over a prime field 𝔽ₚ;
//! * the Smith normal form over ℤ with unimodular transforms and inverses;
//! * LLL-reduced lattice bases with a unimodular transform.
//!
//! Rational work runs modulo 31-bit primes and is lifted by Chinese
//! remaindering and rational reconstruction. Each call takes a [`Budget`]
//! and refuses early with [`LinearError::WorkLimit`] when the estimated
//! elimination work exceeds it.
//!
//! # Example
//!
//! Certify a rank and a relative kernel gap, then replay both certificates.
//! [`parse_rational`] reads exact entries, so callers need no other crate.
//!
//! ```
//! use riemann_encabulator_arbitrary_precision::linear::{
//!     certify_gap, certify_rank, check_gap, check_rank, parse_rational, Budget, SparseMatrix,
//! };
//!
//! let q = |text: &str| parse_rational(text, 64).unwrap();
//! // J = [1 -1 0] and S = [1 1 0]ᵀ, so JS = 0.
//! let j = SparseMatrix::new(1, 3, vec![(0, 0, q("1")), (0, 1, q("-1"))]).unwrap();
//! let s = SparseMatrix::new(3, 1, vec![(0, 0, q("1")), (1, 0, q("1"))]).unwrap();
//!
//! let mut budget = Budget::new(1_000_000);
//! let rank = certify_rank(&j, true, &mut budget).unwrap();
//! assert_eq!(check_rank(&j, &rank, &mut budget), Ok(1));
//!
//! // The kernel of J has dimension 2 and S spans one direction of it.
//! let gap = certify_gap(&j, &s, None, &mut budget).unwrap();
//! assert_eq!(check_gap(&j, &s, None, &gap, &mut budget), Ok((1, None)));
//! assert_eq!(gap.total.functionals.len(), 1);
//! ```

mod affine_support;
pub use affine_support::{
    certify_affine_support, check_affine_support, AffineMinimum, AffineSupportCertificate,
};
mod block_quotient;
mod echelon;
pub mod exactness;
pub mod field;
mod gap;
mod lll;
pub mod matrix;
mod rank;
mod reduce;
mod smith;
pub mod support_trace;

pub use block_quotient::{
    certify_block_quotient, check_block_quotient, compressed_boundary, BlockPartition,
    BlockQuotientCertificate, BlockQuotientOutcome, BlockQuotientReplay, ClassMinimum, FixedClass,
    NonzeroClass, SpanProof,
};
pub use gap::{
    certify_gap, check_gap, product_work, GapCertificate, GapPart, GapSplit, ProductWork,
};
pub use lll::{check_lll, lll_reduce, LllCertificate};
pub use matrix::{parse_rational, rational_text, SparseMatrix, SPARSE_MATRIX_FORMAT};
pub use rank::{
    certify_kernel, certify_rank, check_rank, check_rank_mod_prime, check_solve, rank_mod_prime,
    solve, KernelBasis, ModularRank, RankCertificate, SolveCertificate,
};
pub use reduce::{
    certify_reduction, certify_reduction_shared, check_reduction, join_lower_terms,
    split_coefficients, ReductionCertificate, ReductionReplay,
};
pub use smith::{check_smith, smith_form, SmithCertificate};

/// Typed failures. Capacity and work refusals leave the question unresolved.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum LinearError {
    /// The input is malformed.
    InvalidMatrix(&'static str),
    /// A number exceeds the configured bit budget.
    Capacity,
    /// The estimated or actual work exceeds the budget.
    WorkLimit,
    /// The modulus is not a supported prime.
    NotPrime,
    /// A certificate failed its replay.
    Rejected(String),
}

impl core::fmt::Display for LinearError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Self::InvalidMatrix(why) => write!(f, "invalid input: {why}"),
            Self::Capacity => write!(f, "a number exceeds the bit budget"),
            Self::WorkLimit => write!(f, "the work budget is exhausted"),
            Self::NotPrime => write!(f, "the modulus must be a prime below 2^63"),
            Self::Rejected(why) => write!(f, "certificate rejected: {why}"),
        }
    }
}

impl std::error::Error for LinearError {}

/// Optional M2 counters accumulated across a batch, including unlucky primes.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct EliminationStats {
    /// Modular eliminations, as distinct from the number of rational systems.
    pub modular_passes: u64,
    /// Modular passes discarded for an inferior rank or pivot pattern.
    /// Extra matching primes used to reconstruct larger coefficients are excluded.
    pub unlucky_primes: u64,
    /// Peak live nonzero entries in one modular matrix after row updates.
    pub peak_nonzeros: usize,
    /// Largest dense modular workspace (excluding allocator overhead).
    pub peak_matrix_bytes: usize,
    /// Maximum numerator or denominator bits across reconstructed values.
    pub peak_reconstructed_bits: u64,
}

/// A work budget in elementary operations: one modular multiply-add, or
/// one machine word of a big-integer operation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Budget {
    limit: u64,
    used: u64,
    stats: Option<EliminationStats>,
}

impl Budget {
    pub const fn new(limit: u64) -> Self {
        Self {
            limit,
            used: 0,
            stats: None,
        }
    }

    /// Opt in to measuring live fill. The additional scans affect timings.
    pub fn profiled(limit: u64) -> Self {
        Self {
            stats: Some(EliminationStats::default()),
            ..Self::new(limit)
        }
    }

    /// Arithmetic work is available separately through self.used().
    pub fn elimination_stats(&self) -> Option<EliminationStats> {
        self.stats
    }

    pub const fn used(&self) -> u64 {
        self.used
    }

    pub const fn limit(&self) -> u64 {
        self.limit
    }

    /// Consume work, failing once the limit is passed.
    pub fn charge(&mut self, work: u64) -> Result<(), LinearError> {
        self.used = self.used.saturating_add(work);
        if self.used > self.limit {
            Err(LinearError::WorkLimit)
        } else {
            Ok(())
        }
    }

    /// Refuse before starting when an estimate cannot fit.
    pub fn reserve(&self, estimate: u64) -> Result<(), LinearError> {
        if self.used.saturating_add(estimate) > self.limit {
            Err(LinearError::WorkLimit)
        } else {
            Ok(())
        }
    }
}
