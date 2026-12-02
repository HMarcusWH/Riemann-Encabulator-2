//! Compile-only bare-metal check for the D1 integer prototype.

#![no_std]
#![forbid(unsafe_code)]

mod integer;

pub use integer::{Error, Int, Word, MAX_BITS, MAX_WORDS, WORD_BITS};
