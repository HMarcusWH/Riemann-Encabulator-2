//! Signed Möbius sums over open quadratic cells, with caller-owned storage.

use crate::WideError;
use riemann_encabulator::mobius::mobius_sieve_into;

/// A checked memory and work plan for a dyadic height and a ratio p/q.
///
/// Cell k sums μ(n) for k² < n < (p/q)k². Cell zero is always empty.
/// The sieve has one byte per integer through the final inclusive endpoint.
/// Its two increasing endpoint streams need only one running sum.
///
/// ```
/// use riemann_encabulator_finite_combinatorics::mobius::SignedPrefixPlan;
/// let plan = SignedPrefixPlan::new(8, 9, 8).unwrap();
/// let mut cells = [0; 8];
/// let mut sieve = [0; 55];
/// plan.fill(&mut sieve, &mut cells).unwrap();
/// assert_eq!(cells[3], 1); // Only μ(10).
/// ```
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SignedPrefixPlan {
    height: usize,
    p: u32,
    q: u32,
    end: usize,
}

impl SignedPrefixPlan {
    /// Require a power of two in 4..=4096 and 1 < p/q <= 5/4.
    pub fn new(height: usize, p: u32, q: u32) -> Result<Self, WideError> {
        if !(4..=4096).contains(&height)
            || !height.is_power_of_two()
            || p <= q
            || 4 * u64::from(p) > 5 * u64::from(q)
        {
            return Err(WideError::InvalidDomain);
        }
        let mut plan = Self {
            height,
            p,
            q,
            end: 0,
        };
        plan.end = plan.upper(height - 1)?;
        Ok(plan)
    }

    fn upper(self, k: usize) -> Result<usize, WideError> {
        // k is in 1..4096 and p fits u32. Subtract before dividing to
        // exclude an exact upper endpoint, even for an unreduced ratio.
        let k = k as u64;
        usize::try_from((u64::from(self.p) * k * k - 1) / u64::from(self.q))
            .map_err(|_| WideError::Overflow)
    }

    /// Exact length of the i8 sieve buffer.
    pub const fn sieve_len(self) -> usize {
        self.end
    }

    /// Combined bytes of the i8 sieve and i64 output, excluding metadata.
    pub fn payload_bytes(self) -> u64 {
        self.end as u64 + 8 * self.height as u64
    }

    /// Conservative sieve visits, one scan and both endpoint streams.
    pub fn work_bound(self) -> u64 {
        (4 + 2 * u64::from(self.end.ilog2())) * self.end as u64 + 2 * self.height as u64
    }

    /// Generate the sieve and the H signed cells. Reject wrong buffer
    /// lengths before writing. The procedure allocates no heap storage.
    pub fn fill(self, sieve: &mut [i8], cells: &mut [i64]) -> Result<(), WideError> {
        if sieve.len() != self.end || cells.len() != self.height {
            return Err(WideError::DimensionMismatch);
        }
        mobius_sieve_into(sieve);
        cells.fill(0);
        let (mut lo, mut hi, mut sum) = (1, 1, 0i64);
        let mut upper = self.upper(1)?;
        for (index, &mu) in sieve.iter().enumerate() {
            let n = index + 1;
            sum += i64::from(mu);
            if lo < self.height && n == lo * lo {
                cells[lo] -= sum;
                lo += 1;
            }
            if hi < self.height && n == upper {
                cells[hi] += sum;
                hi += 1;
                if hi < self.height {
                    upper = self.upper(hi)?;
                }
            }
        }
        debug_assert_eq!((lo, hi), (self.height, self.height));
        Ok(())
    }
}
