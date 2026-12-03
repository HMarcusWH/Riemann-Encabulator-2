//! Finite prime-power logarithm weights in the Möbius half-history.

use crate::{
    mobius::{add_signed, mobius_sieve_into, visit_hyperbola_triples},
    prime_log::{
        push_term, PrimeLog, PrimeLogError, PrimeLogLimits, PrimeLogTerm, PrimeTable, WorkBudget,
    },
    wide::{Rational128, WideError},
};

/// Caller-owned scratch of length `floor(M/2)` for the outer support.
pub struct PrimeHyperbolaWorkspace<'a> {
    /// Generated genuine Möbius values on the outer support.
    pub mobius: &'a mut [i8],
    /// Integer coefficients from the truncated Möbius triple convolution.
    pub triple_coefficients: &'a mut [i128],
}

/// Separate caller-owned buffers for each canonical prime-log form.
pub struct PrimeHyperbolaOutput<'a> {
    /// Direct weighted von Mangoldt sum.
    pub direct: &'a mut [PrimeLogTerm],
    /// Short sum on the outer square-root window.
    pub short: &'a mut [PrimeLogTerm],
    /// Triple sum on the short-window convolution.
    pub triple: &'a mut [PrimeLogTerm],
}

/// Verified identity of finite prime-log weights on supplied support.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PrimeHyperbolaTerms<'a> {
    /// Outer support `floor(M/2)`.
    pub outer_limit: usize,
    /// Inclusive square root of the outer support.
    pub cutoff: usize,
    /// Weighted prime-power sum, equal to the full symbolic Möbius sum.
    pub direct: PrimeLog<'a>,
    /// Short symbolic Möbius sum.
    pub short: PrimeLog<'a>,
    /// Symbolic triple convolution of the short support.
    pub triple: PrimeLog<'a>,
}

/// Verify `direct = 2*short - triple` for rational weights at `1..=M`.
///
/// The complete prime table covers `M`. The two scratch slices have length
/// `floor(M/2)`. For every prime, the direct term visits all its powers.
/// For each such power, the logarithmic inner sum visits all its multiples
/// `c` and every positive outer index `d` satisfying `dc <= M`.
/// These visits count exactly the prime valuation of `c`. Index one has
/// zero symbolic logarithm and the outer index is therefore at most
/// `floor(M/2)`. The short and triple channels use the exact finite
/// Möbius hyperbola identity on that outer support.
///
/// Work caps charge the sieve and pair scans conservatively, then charge
/// actual triple, prime-power, inner multiple and outer updates. Each
/// returned form observes its own nonzero-term cap. A preflight shape or
/// index error leaves buffers untouched. Discard buffers after a later
/// failure. Results concern the given finite rational weights.
pub fn weighted_prime_hyperbola<'out>(
    weights: &[Rational128],
    primes: PrimeTable<'_>,
    limits: PrimeLogLimits,
    workspace: PrimeHyperbolaWorkspace<'_>,
    output: PrimeHyperbolaOutput<'out>,
) -> Result<PrimeHyperbolaTerms<'out>, PrimeLogError> {
    let limit = weights.len();
    let outer_limit = limit / 2;
    let cutoff = outer_limit.isqrt();
    if limit > limits.max_index {
        return Err(PrimeLogError::IndexLimit);
    }
    if limit > primes.horizon
        || workspace.mobius.len() != outer_limit
        || workspace.triple_coefficients.len() != outer_limit
    {
        return Err(WideError::DimensionMismatch.into());
    }

    let mut budget = WorkBudget::new(limits.max_steps);
    let bits = usize::BITS - outer_limit.leading_zeros();
    // Prime and square marking are bounded by the harmonic sum and N.
    // The remaining allowance covers initialization and at most cutoff² pairs.
    let initial_steps = outer_limit
        .checked_mul(bits as usize + 5)
        .ok_or(WideError::Overflow)?;
    budget.charge(initial_steps)?;
    mobius_sieve_into(workspace.mobius);
    workspace.triple_coefficients.fill(0);
    visit_hyperbola_triples(
        workspace.mobius,
        |index, sign| -> Result<(), PrimeLogError> {
            budget.visit()?;
            let coefficient = &mut workspace.triple_coefficients[index];
            *coefficient = coefficient
                .checked_add(i128::from(sign))
                .ok_or(WideError::Overflow)?;
            Ok(())
        },
    )?;

    let mut direct_count = 0;
    let mut short_count = 0;
    let mut triple_count = 0;
    for &prime in primes.primes.iter().take_while(|&&p| p <= limit) {
        budget.visit()?;
        let mut direct = Rational128::ZERO;
        let mut u = Rational128::ZERO;
        let mut e = Rational128::ZERO;
        let mut t = Rational128::ZERO;
        let mut power = 1;
        while power <= limit / prime {
            budget.visit()?;
            power *= prime;
            direct = direct.checked_add(weights[power - 1])?;
            for c in (power..=limit).step_by(power) {
                budget.visit()?;
                for d in 1..=limit / c {
                    budget.visit()?;
                    let value = weights[d * c - 1];
                    let sign = workspace.mobius[d - 1];
                    u = add_signed(u, value, sign)?;
                    if d <= cutoff {
                        e = add_signed(e, value, sign)?;
                    }
                    let coefficient = Rational128::from_i128(workspace.triple_coefficients[d - 1]);
                    t = t.checked_add(value.checked_mul(coefficient)?)?;
                }
            }
        }
        if direct != u || u != e.checked_mul(Rational128::from_i128(2))?.checked_sub(t)? {
            return Err(WideError::InvalidDomain.into());
        }
        push_term(
            output.direct,
            &mut direct_count,
            PrimeLogTerm {
                prime,
                coefficient: direct,
            },
            limits,
        )?;
        push_term(
            output.short,
            &mut short_count,
            PrimeLogTerm {
                prime,
                coefficient: e,
            },
            limits,
        )?;
        push_term(
            output.triple,
            &mut triple_count,
            PrimeLogTerm {
                prime,
                coefficient: t,
            },
            limits,
        )?;
    }

    Ok(PrimeHyperbolaTerms {
        outer_limit,
        cutoff,
        direct: PrimeLog {
            terms: &output.direct[..direct_count],
        },
        short: PrimeLog {
            terms: &output.short[..short_count],
        },
        triple: PrimeLog {
            terms: &output.triple[..triple_count],
        },
    })
}
