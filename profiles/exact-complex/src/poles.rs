//! Finite rational-function poles at exact complex coordinates.

pub use riemann_encabulator::atomic_spectral::{
    isolated_pole, rational_isolation_radius, verify_isolation, verify_isolation_radius, Isolation,
    IsolationDisk, IsolationRequest, PoleError, PolePoint,
};

use crate::{GaussianRational as G, Rational128 as Q, WideError};

/// A term `coefficient/(z-pole)^order` in a supplied finite rational sum.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ComplexPoleTerm {
    pub pole: G,
    pub order: u32,
    pub coefficient: G,
}

/// Terms having distinct pairs of location and order, with cancellations
/// removed. Different orders at the same location are permitted.
#[derive(Clone, Copy, Debug)]
pub struct GroupedComplexPoles<'a> {
    terms: &'a [ComplexPoleTerm],
}

impl<'a> GroupedComplexPoles<'a> {
    /// Check that the supplied nonzero terms are already grouped.
    pub fn new(terms: &'a [ComplexPoleTerm]) -> Result<Self, WideError> {
        for (index, term) in terms.iter().enumerate() {
            if term.order == 0
                || term.coefficient == G::ZERO
                || terms[..index].iter().any(|prior| same_key(prior, term))
            {
                return Err(WideError::InvalidDomain);
            }
        }
        Ok(Self { terms })
    }

    /// Return the supplied grouped terms without imposing a complex ordering.
    pub const fn terms(self) -> &'a [ComplexPoleTerm] {
        self.terms
    }
}

fn same_key(left: &ComplexPoleTerm, right: &ComplexPoleTerm) -> bool {
    left.pole == right.pole && left.order == right.order
}

/// Add coefficients for every equal location and order, then discard
/// cancelled terms. The buffer needs at least `terms.len()` entries.
/// Discard the buffer on arithmetic error.
pub fn group_complex_poles_into<'a>(
    terms: &[ComplexPoleTerm],
    out: &'a mut [ComplexPoleTerm],
) -> Result<GroupedComplexPoles<'a>, WideError> {
    if out.len() < terms.len() {
        return Err(WideError::DimensionMismatch);
    }
    if terms.iter().any(|term| term.order == 0) {
        return Err(WideError::InvalidDomain);
    }
    let mut groups = 0;
    for term in terms {
        if let Some(prior) = out[..groups].iter_mut().find(|prior| same_key(prior, term)) {
            prior.coefficient = prior.coefficient.checked_add(term.coefficient)?;
        } else {
            out[groups] = *term;
            groups += 1;
        }
    }
    let mut nonzero = 0;
    for index in 0..groups {
        if out[index].coefficient != G::ZERO {
            out.swap(index, nonzero);
            nonzero += 1;
        }
    }
    Ok(GroupedComplexPoles {
        terms: &out[..nonzero],
    })
}

/// Group a large pole table with one caller-owned index per input term.
/// Equal keys are accumulated in their original order. The output retains
/// first-occurrence order for surviving keys.
pub fn group_complex_poles_indexed_into<'a>(
    terms: &[ComplexPoleTerm],
    out: &'a mut [ComplexPoleTerm],
    indices: &mut [usize],
) -> Result<GroupedComplexPoles<'a>, WideError> {
    let n = terms.len();
    if out.len() < n || indices.len() < n {
        return Err(WideError::DimensionMismatch);
    }
    if terms.iter().any(|term| term.order == 0) {
        return Err(WideError::InvalidDomain);
    }
    let key = |i: usize| {
        let term = terms[i];
        (term.pole.real(), term.pole.imaginary(), term.order)
    };
    let indices = &mut indices[..n];
    for (index, slot) in indices.iter_mut().enumerate() {
        *slot = index;
        out[index].coefficient = G::ZERO;
    }
    indices.sort_unstable_by_key(|&index| (key(index), index));
    for group in indices.chunk_by(|&left, &right| same_key(&terms[left], &terms[right])) {
        let first = group[0];
        let mut term = terms[first];
        for &index in &group[1..] {
            term.coefficient = term.coefficient.checked_add(terms[index].coefficient)?;
        }
        out[first] = term;
    }
    let mut nonzero = 0;
    for index in 0..n {
        if out[index].coefficient != G::ZERO {
            out.swap(index, nonzero);
            nonzero += 1;
        }
    }
    Ok(GroupedComplexPoles {
        terms: &out[..nonzero],
    })
}

pub(crate) fn checked_power(mut base: G, mut power: usize) -> Result<G, WideError> {
    let mut value = G::ONE;
    while power != 0 {
        if power & 1 == 1 {
            value = value.checked_mul(base)?;
        }
        power >>= 1;
        if power != 0 {
            base = base.checked_mul(base)?;
        }
    }
    Ok(value)
}

/// Write normalized Taylor coefficients at `center`. For each term, the
/// initial coefficient is `w/(center-pole)^order`; subsequent coefficients
/// have ratio `-(order+j)/((j+1)*(center-pole))`.
///
/// A surviving pole at the center is a division-by-zero error. A canceled
/// term does not create a pole. Discard output on arithmetic error.
pub fn complex_pole_jets_into(
    terms: GroupedComplexPoles<'_>,
    center: G,
    out: &mut [G],
) -> Result<(), WideError> {
    if terms.terms.iter().any(|term| term.pole == center) {
        return Err(WideError::DivisionByZero);
    }
    let Some(last) = out.len().checked_sub(1) else {
        return Ok(());
    };
    out.fill(G::ZERO);
    for term in terms.terms {
        let inverse = center.checked_sub(term.pole)?.checked_recip()?;
        let order = usize::try_from(term.order).map_err(|_| WideError::Overflow)?;
        let mut coefficient = term
            .coefficient
            .checked_mul(checked_power(inverse, order)?)?;
        for (index, slot) in out.iter_mut().enumerate() {
            *slot = slot.checked_add(coefficient)?;
            if index < last {
                let j = i128::try_from(index).map_err(|_| WideError::Overflow)?;
                let numerator = j
                    .checked_add(i128::from(term.order))
                    .ok_or(WideError::Overflow)?;
                let denominator = j.checked_add(1).ok_or(WideError::Overflow)?;
                let ratio = G::new(Q::new(-numerator, denominator)?, Q::ZERO);
                coefficient = coefficient.checked_mul(ratio)?.checked_mul(inverse)?;
            }
        }
    }
    Ok(())
}

/// Verify supplied Taylor coefficients by recomputation from the finite terms.
pub fn check_complex_pole_jets(
    terms: GroupedComplexPoles<'_>,
    center: G,
    candidate: &[G],
    scratch: &mut [G],
) -> Result<bool, WideError> {
    if scratch.len() < candidate.len() {
        return Err(WideError::DimensionMismatch);
    }
    let scratch = &mut scratch[..candidate.len()];
    complex_pole_jets_into(terms, center, scratch)?;
    Ok(scratch == candidate)
}
