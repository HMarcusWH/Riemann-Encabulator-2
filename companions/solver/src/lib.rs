#![forbid(unsafe_code)]
pub mod calculus;
pub mod client;
pub mod elliptic;
pub mod flags;
pub mod homological;
pub mod ic;
pub mod ic_causal;
pub mod ic_presented;
pub mod schur;
pub mod shtuka;
pub mod zeta;
#[derive(Clone, Debug)]
pub struct Meter {
    pub max_bits: usize,
    pub remaining: usize,
    // A failed charge leaves the last successful balance intact.
    work_refused: bool,
    boardman: enc_boardman::Phase,
}
impl Meter {
    pub fn remaining(&self) -> usize {
        self.remaining
    }
    pub fn new(work: usize, max_bits: usize) -> Self {
        Self {
            remaining: work,
            work_refused: false,
            boardman: enc_boardman::Phase::default(),
            max_bits,
        }
    }
    pub fn charge(&mut self, n: usize) -> Result<(), String> {
        let Some(left) = self.remaining.checked_sub(n) else {
            self.work_refused = true;
            return Err("budget".into());
        };
        self.remaining = left;
        Ok(())
    }
}
mod api;
mod boardman;
mod lifts;
mod relation;
pub use api::*;
pub mod composition;
pub mod conditions;
pub mod wire;
pub use composition::Composer;
