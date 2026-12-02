//! Compile-only standalone target for the P16b.2 scalar proposal.

#![no_std]
#![forbid(unsafe_code)]

#[path = "../../src/arithmetic/rational128.rs"]
mod rational128;

pub use rational128::{Checked, Failure, Operation, Rational128, Widths};
