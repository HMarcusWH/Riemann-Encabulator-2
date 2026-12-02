#![no_std]
#![forbid(unsafe_code)]
//! Checked finite mathematical operations over bounded exact integer and rational data.
//!
//! Fallible arithmetic returns errors on invalid inputs or intermediate
//! overflow. This is not a floating-point interval library or a formally
//! verified Rust implementation.
//!
//! # Representation and resource model
//!
//! [`rational::Rational`] stores a reduced signed 64-bit numerator and a
//! positive signed 64-bit denominator. Checked arithmetic reduces wide
//! intermediates before narrowing, but a representable final expression can
//! still fail if a required intermediate is not representable. The integer
//! operations use checked signed 128-bit arithmetic. No floating conversion
//! is implicit.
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
//! The certificate checkers concern supplied exact data. An inconclusive
//! verdict is not a refutation, and an error is not a numerical result. The
//! library does not implement general solvers or analytic approximation or
//! convergence guarantees. The public API is a pre-release candidate.

pub mod abel;
pub mod accumulate;
pub mod atomic_spectral;
pub mod basis;
pub mod block;
pub mod calibration;
pub mod canonical_response;
pub mod certificate;
pub mod charges;
pub mod charpoly;
pub mod completion;
pub mod core_certificate;
pub mod dirichlet;
pub mod divisor_defect;
pub mod elimination;
pub mod energy;
pub mod gram;
pub mod gram_witness;
pub mod hankel;
pub mod hermite;
pub mod inertia;
pub mod integer2048;
pub mod interval;
pub mod jets;
pub mod matrix;
pub mod metric;
pub mod mobius;
pub mod moment_jets;
pub mod moment_kernel;
pub mod moment_space;
pub mod moments;
pub mod numeric;
pub mod orthogonal_poly;
pub mod pencil;
pub mod periodic;
pub mod polynomial;
pub mod rational;
pub mod scaled_certificate;
pub mod schur;
pub mod schur_classify;
pub mod schur_construct;
pub mod schur_jets;
pub mod selector;
pub mod signed_atoms;
pub mod signed_spectral;
pub mod solve;
pub mod survivor;
pub mod sylvester;
pub mod tree;
pub mod tree_construct;
pub mod wide;

mod atom_group;
mod error;
pub use error::Error;
