#![no_std]
#![forbid(unsafe_code)]
//! Checked finite mathematical operations over bounded exact integer and rational data.
//!
//! The core evaluates finite expressions and constructs and checks certificates
//! for exact data. Each operation documents its mathematical domain, arithmetic
//! capacity, output size and workspace requirements.
//!
//! # Representation and resource model
//!
//! [`rational::Rational`] stores a reduced signed 64-bit numerator and a
//! positive signed 64-bit denominator. Checked arithmetic reduces wide
//! intermediates before narrowing, but a representable final expression can
//! still fail if a required intermediate is not representable. The integer
//! scalar functions in [`numeric`] use checked signed 128-bit arithmetic.
//! [`wide::Rational128`] stores bounded fractions with signed 128-bit
//! components. Selected determinant and elimination paths use
//! [`integer2048::Integer2048`] for fixed-capacity integer work. Callers
//! select the representation explicitly.
//!
//! Matrices borrow caller slices. Operations that write matrices or polynomial
//! coefficients require exact-size caller-owned outputs; interpolation and
//! finite tree calculations also require the documented scratch arrays. Shape
//! validation precedes writes. Where a checked arithmetic failure can leave
//! partially written output, discard the entire output as the operation's
//! documentation directs. No heap allocation is required by the core.
//!
//! # Example
//!
//! ```
//! use riemann_encabulator::{rational::Rational, Error};
//!
//! fn example() -> Result<(), Error> {
//!     let a = Rational::new(1, 2)?;
//!     let b = Rational::new(1, 3)?;
//!     assert_eq!(a.checked_add(b)?, Rational::new(5, 6)?);
//!     assert_eq!(a.checked_div(Rational::ZERO), Err(Error::InvalidDomain));
//!     Ok(())
//! }
//! example().unwrap();
//! ```
//!
//! # Construct and check witnesses
//!
//! [`elimination`] checks determinants and rank witnesses. [`solve`] constructs
//! solutions or obstructions in the original coordinates of a linear system.
//! [`gram_witness`] constructs and checks finite signed Gram witnesses.
//! The mathematical conclusion of each successful check applies to its supplied
//! data and premises. An inconclusive result leaves the question open. A shape,
//! domain or capacity error indicates that the operation could not complete.
//! The public API is a pre-release candidate.

pub mod abel;
pub mod accumulate;
pub mod atomic_spectral;
pub mod basis;
pub mod block;
pub mod calibration;
pub mod canonical_response;
pub mod certificate;
pub mod chain_map;
pub mod charges;
pub mod charpoly;
pub mod completion;
pub mod contact;
pub mod core_certificate;
pub mod dirichlet;
pub mod divisor_defect;
pub mod elimination;
pub mod energy;
pub mod energy_bounds;
pub mod energy_exchange;
pub mod filtered_half;
pub mod filtered_map;
pub mod graded;
pub mod gram;
pub mod gram_witness;
pub mod ground;
pub mod hankel;
pub mod hermite;
pub mod inertia;
pub mod integer2048;
pub mod interval;
pub mod jets;
pub mod kernel_projection;
pub mod laplace_gram;
pub mod laurent;
pub mod least_squares;
pub mod matrix;
pub mod metric;
pub mod mobius;
pub mod moment_filtration;
pub mod moment_jets;
pub mod moment_kernel;
pub mod moment_space;
pub mod moments;
pub mod numeric;
pub mod observations;
pub mod orthogonal_poly;
pub mod pencil;
pub mod periodic;
pub mod piecewise;
pub mod polynomial;
pub mod population;
pub mod prime_hyperbola;
pub mod prime_log;
pub mod projection;
pub mod rational;
pub mod recovery;
pub mod residual_bounds;
pub mod residual_iteration;
pub mod scaled_certificate;
pub mod schur;
pub mod schur_classify;
pub mod schur_construct;
pub mod schur_jets;
pub mod selector;
pub mod signed_action;
pub mod signed_atoms;
pub mod signed_spectral;
pub mod solve;
pub mod sparse_frequency;
pub mod spectral_bounds;
pub mod spectral_source;
pub mod spectral_transport;
pub mod structured_minors;
pub mod survivor;
pub mod sylvester;
pub mod translate2;
pub mod transport_budget;
pub mod tree;
pub mod tree_construct;
pub mod wide;

mod atom_group;
mod error;
pub use error::Error;
