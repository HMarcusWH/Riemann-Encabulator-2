//! Sorted, exact sparse polynomials in a fixed variable order.

use crate::{PolynomialError, Work};
use riemann_encabulator::wide::{Rational128, WideError};

type Result<T> = core::result::Result<T, PolynomialError>;

impl From<WideError> for PolynomialError {
    fn from(_: WideError) -> Self {
        Self::Arithmetic
    }
}

/// A monomial with a nonzero exact coefficient in a canonical table.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Term<const N: usize> {
    pub exponents: [u32; N],
    pub coefficient: Rational128,
}

impl<const N: usize> Term<N> {
    /// A convenient initializer for unused output and scratch slots.
    pub const ZERO: Self = Self {
        exponents: [0; N],
        coefficient: Rational128::ZERO,
    };
}

/// Independent bounds on total degree, live terms and work per operation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Limits {
    pub degree: u32,
    pub terms: usize,
    pub work: usize,
}

/// A borrowed, canonical exact polynomial. The empty table represents zero.
#[derive(Clone, Copy, Debug)]
pub struct Polynomial<'a, const N: usize> {
    terms: &'a [Term<N>],
    degree: u32,
}

impl<'a, const N: usize> Polynomial<'a, N> {
    /// Require ascending lexicographic keys and nonzero coefficients.
    pub fn new(terms: &'a [Term<N>], limits: Limits) -> Result<Self> {
        if terms.len() > limits.terms {
            return Err(PolynomialError::Capacity);
        }
        let mut work = Work(limits.work);
        let mut previous = None;
        let mut degree = 0;
        for term in terms {
            work.take(N.saturating_add(1))?;
            if term.coefficient == Rational128::ZERO
                || previous.is_some_and(|key| key >= &term.exponents)
            {
                return Err(PolynomialError::NonCanonicalTerms);
            }
            degree = degree.max(total_degree(&term.exponents)?);
            previous = Some(&term.exponents);
        }
        let polynomial = Self { terms, degree };
        polynomial.check_limits(limits)?;
        Ok(polynomial)
    }

    /// The complete sparse table, in ascending lexicographic order.
    pub fn terms(self) -> &'a [Term<N>] {
        self.terms
    }

    /// Total degree, or no degree for the zero polynomial.
    pub fn degree(self) -> Option<u32> {
        (!self.terms.is_empty()).then_some(self.degree)
    }

    /// Extract the exact coefficient of a particular monomial.
    pub fn coefficient(self, exponents: [u32; N]) -> Rational128 {
        self.terms
            .binary_search_by_key(&exponents, |term| term.exponents)
            .map_or(Rational128::ZERO, |index| self.terms[index].coefficient)
    }

    fn check_limits(self, limits: Limits) -> Result<()> {
        if self.degree > limits.degree || self.terms.len() > limits.terms {
            return Err(PolynomialError::Capacity);
        }
        Ok(())
    }
}

fn total_degree(exponents: &[u32]) -> Result<u32> {
    exponents.iter().try_fold(0u32, |degree, &power| {
        degree.checked_add(power).ok_or(PolynomialError::Capacity)
    })
}

/// Add two exact polynomials by merging their canonical tables.
pub fn add_into<const N: usize>(
    left: Polynomial<'_, N>,
    right: Polynomial<'_, N>,
    out: &mut [Term<N>],
    limits: Limits,
) -> Result<usize> {
    left.check_limits(limits)?;
    right.check_limits(limits)?;
    let mut work = Work(limits.work);
    let mut left = left.terms.iter().peekable();
    let mut right = right.terms.iter().peekable();
    let mut len = 0;
    while let (Some(a), Some(b)) = (left.peek(), right.peek()) {
        work.take(N.saturating_add(1))?;
        let term = match a.exponents.cmp(&b.exponents) {
            core::cmp::Ordering::Less => *left.next().unwrap(),
            core::cmp::Ordering::Greater => *right.next().unwrap(),
            core::cmp::Ordering::Equal => {
                let a = left.next().unwrap();
                let b = right.next().unwrap();
                Term {
                    exponents: a.exponents,
                    coefficient: a.coefficient.checked_add(b.coefficient)?,
                }
            }
        };
        push(out, &mut len, term, limits.terms)?;
    }
    for &term in left.chain(right) {
        work.take(1)?;
        push(out, &mut len, term, limits.terms)?;
    }
    Ok(len)
}

fn push<const N: usize>(
    out: &mut [Term<N>],
    len: &mut usize,
    term: Term<N>,
    cap: usize,
) -> Result<()> {
    if term.coefficient == Rational128::ZERO {
        return Ok(());
    }
    if *len >= out.len().min(cap) {
        return Err(PolynomialError::Capacity);
    }
    out[*len] = term;
    *len += 1;
    Ok(())
}

fn accumulate<const N: usize>(
    out: &mut [Term<N>],
    len: &mut usize,
    term: Term<N>,
    cap: usize,
    work: &mut Work,
) -> Result<()> {
    if term.coefficient == Rational128::ZERO {
        return Ok(());
    }
    // Charge a conservative full scan for lookup and possible movement.
    work.take(accumulation_charge::<N>(*len))?;
    if out[..*len]
        .last()
        .is_none_or(|last| last.exponents < term.exponents)
    {
        return push(out, len, term, cap);
    }
    match out[..*len].binary_search_by_key(&term.exponents, |old| old.exponents) {
        Ok(index) => {
            let coefficient = out[index].coefficient.checked_add(term.coefficient)?;
            if coefficient == Rational128::ZERO {
                out.copy_within(index + 1..*len, index);
                *len -= 1;
            } else {
                out[index].coefficient = coefficient;
            }
        }
        Err(index) => {
            if *len >= out.len().min(cap) {
                return Err(PolynomialError::Capacity);
            }
            out.copy_within(index..*len, index + 1);
            out[index] = term;
            *len += 1;
        }
    }
    Ok(())
}

fn accumulation_charge<const N: usize>(len: usize) -> usize {
    len.saturating_add(1).saturating_mul(N.saturating_add(1))
}

// Short or duplicate-only windows are cheaper to handle by direct insertion.
// Stage a substantial suffix only when a sampled key will actually move it.
const MERGE_ROW_MIN: usize = 16;
const MERGE_TAIL_MIN: usize = 32;
// Substitution already builds each expansion in order. Skip merge setup for
// small supports, including dense degree-five expansions in four variables.
const SUBSTITUTION_MERGE_MIN: usize = 64;

fn merge_start<const N: usize>(
    old: &[Term<N>],
    first: [u32; N],
    middle: [u32; N],
    scratch_len: usize,
) -> Option<usize> {
    let start = old.partition_point(|term| term.exponents < first);
    let tail = &old[start..];
    if tail.len() < MERGE_TAIL_MIN || tail.len() > scratch_len {
        return None;
    }
    let moves_tail = tail[0].exponents != first
        || (middle < tail[tail.len() - 1].exponents
            && tail
                .binary_search_by_key(&middle, |term| term.exponents)
                .is_err());
    moves_tail.then_some(start)
}

fn merge_ordered_tail<const N: usize>(
    out: &mut [Term<N>],
    len: &mut usize,
    scratch: &mut [Term<N>],
    start: usize,
    cap: usize,
    work: &mut Work,
    mut next: impl FnMut(&mut Work) -> Result<Option<Term<N>>>,
) -> Result<()> {
    let old = &mut scratch[..*len - start];
    old.copy_from_slice(&out[start..*len]);
    let capacity = out.len().min(cap);
    let mut read = 0;
    let mut written = start;
    let mut live = *len;
    while let Some(mut term) = next(work)? {
        // The unconsumed old suffix still counts toward the logical support.
        work.take(accumulation_charge::<N>(live))?;
        while read < old.len() && old[read].exponents < term.exponents {
            out[written] = old[read];
            written += 1;
            read += 1;
        }
        if read < old.len() && old[read].exponents == term.exponents {
            term.coefficient = old[read].coefficient.checked_add(term.coefficient)?;
            read += 1;
            if term.coefficient == Rational128::ZERO {
                live -= 1;
            }
        } else {
            if live == capacity {
                return Err(PolynomialError::Capacity);
            }
            live += 1;
        }
        if term.coefficient != Rational128::ZERO {
            out[written] = term;
            written += 1;
        }
    }
    debug_assert_eq!(written + old.len() - read, live);
    out[written..live].copy_from_slice(&old[read..]);
    *len = live;
    Ok(())
}

fn check_product<const N: usize>(
    left: Polynomial<'_, N>,
    right: Polynomial<'_, N>,
    limits: Limits,
) -> Result<bool> {
    left.check_limits(limits)?;
    right.check_limits(limits)?;
    if left.terms.is_empty() || right.terms.is_empty() {
        return Ok(false);
    }
    if left
        .degree
        .checked_add(right.degree)
        .is_none_or(|d| d > limits.degree)
    {
        return Err(PolynomialError::Capacity);
    }
    Ok(true)
}

fn shifted_exponents<const N: usize>(a: &Term<N>, b: &Term<N>) -> [u32; N] {
    // The preflight bounds the sum of input total degrees by u32::MAX.
    core::array::from_fn(|index| a.exponents[index] + b.exponents[index])
}

fn product_term<const N: usize>(a: &Term<N>, b: &Term<N>, work: &mut Work) -> Result<Term<N>> {
    work.take(N.saturating_add(1))?;
    Ok(Term {
        exponents: shifted_exponents(a, b),
        coefficient: a.coefficient.checked_mul(b.coefficient)?,
    })
}

fn accumulate_product_row<const N: usize>(
    a: &Term<N>,
    row: &[Term<N>],
    out: &mut [Term<N>],
    len: &mut usize,
    cap: usize,
    work: &mut Work,
) -> Result<()> {
    for b in row {
        let term = product_term(a, b, work)?;
        accumulate(out, len, term, cap, work)?;
    }
    Ok(())
}

/// Multiply exactly. Degree and live-term bounds also apply before cancellation.
pub fn multiply_into<const N: usize>(
    left: Polynomial<'_, N>,
    right: Polynomial<'_, N>,
    out: &mut [Term<N>],
    limits: Limits,
) -> Result<usize> {
    if !check_product(left, right, limits)? {
        return Ok(0);
    }
    let mut len = 0;
    let mut work = Work(limits.work);
    for a in left.terms {
        accumulate_product_row(a, right.terms, out, &mut len, limits.terms, &mut work)?;
    }
    Ok(len)
}

/// Multiply exactly using caller scratch to merge overlapping product rows.
/// Use up to `limits.terms.min(out.len())` scratch entries to make every
/// overlapping window eligible. Small windows or rows without enough scratch
/// use ordered insertion. The contribution order, live-term bounds and work
/// charges are identical to [`multiply_into`].
/// The returned length selects the canonical output prefix. Discard output and
/// scratch after errors.
pub fn multiply_with_scratch_into<const N: usize>(
    left: Polynomial<'_, N>,
    right: Polynomial<'_, N>,
    out: &mut [Term<N>],
    scratch: &mut [Term<N>],
    limits: Limits,
) -> Result<usize> {
    let row = right.terms;
    if row.len() < MERGE_ROW_MIN || scratch.len() < MERGE_TAIL_MIN {
        return multiply_into(left, right, out, limits);
    }
    if !check_product(left, right, limits)? {
        return Ok(0);
    }
    let mut len = 0;
    let mut work = Work(limits.work);
    for a in left.terms {
        let start = if len >= MERGE_TAIL_MIN {
            merge_start(
                &out[..len],
                shifted_exponents(a, &row[0]),
                shifted_exponents(a, &row[row.len() / 2]),
                scratch.len(),
            )
        } else {
            None
        };
        if let Some(start) = start {
            let mut row = row.iter();
            merge_ordered_tail(
                out,
                &mut len,
                scratch,
                start,
                limits.terms,
                &mut work,
                |work| row.next().map(|b| product_term(a, b, work)).transpose(),
            )?;
        } else {
            accumulate_product_row(a, row, out, &mut len, limits.terms, &mut work)?;
        }
    }
    Ok(len)
}

/// Differentiate with respect to the variable at the given zero-based index.
pub fn differentiate_into<const N: usize>(
    polynomial: Polynomial<'_, N>,
    variable: usize,
    out: &mut [Term<N>],
    limits: Limits,
) -> Result<usize> {
    if variable >= N {
        return Err(PolynomialError::InvalidDomain);
    }
    polynomial.check_limits(limits)?;
    let mut work = Work(limits.work);
    let mut len = 0;
    for &term in polynomial.terms {
        work.take(N.saturating_add(1))?;
        let power = term.exponents[variable];
        if power != 0 {
            let mut exponents = term.exponents;
            exponents[variable] -= 1;
            let coefficient = term
                .coefficient
                .checked_mul(Rational128::from_i128(power.into()))?;
            push(
                out,
                &mut len,
                Term {
                    exponents,
                    coefficient,
                },
                limits.terms,
            )?;
        }
    }
    Ok(len)
}

/// Caller-owned scratch for the two alternating buffers used in substitution.
pub struct SubstitutionScratch<'a, const N: usize> {
    pub first: &'a mut [Term<N>],
    pub second: &'a mut [Term<N>],
}

/// Write the exact image of a polynomial under `X_i -> sum_j A[i][j] X_j`.
/// The returned length selects the canonical prefix. The output and scratch
/// can contain partial data on error and must be discarded in that case.
pub fn linear_substitute_into<const N: usize>(
    polynomial: Polynomial<'_, N>,
    matrix: &[[Rational128; N]; N],
    out: &mut [Term<N>],
    scratch: SubstitutionScratch<'_, N>,
    limits: Limits,
) -> Result<usize> {
    linear_substitute(polynomial, matrix, out, scratch, limits, None)
}

/// Compute only the requested coefficient of the substituted polynomial.
/// A partial monomial is discarded as soon as any of its exponents exceeds
/// the target. Its remaining powers can only increase those exponents.
/// Capacity and work limits apply to the retained partial sums.
pub fn linear_substitution_coefficient<const N: usize>(
    polynomial: Polynomial<'_, N>,
    matrix: &[[Rational128; N]; N],
    target: [u32; N],
    out: &mut [Term<N>],
    scratch: SubstitutionScratch<'_, N>,
    limits: Limits,
) -> Result<Rational128> {
    let target_degree = total_degree(&target)?;
    if target_degree > limits.degree {
        return Err(PolynomialError::Capacity);
    }
    let len = linear_substitute(
        polynomial,
        matrix,
        out,
        scratch,
        limits,
        Some((target, target_degree)),
    )?;
    Ok(Polynomial::new(&out[..len], limits)?.coefficient(target))
}

fn linear_substitute<const N: usize>(
    polynomial: Polynomial<'_, N>,
    matrix: &[[Rational128; N]; N],
    out: &mut [Term<N>],
    scratch: SubstitutionScratch<'_, N>,
    limits: Limits,
    target: Option<([u32; N], u32)>,
) -> Result<usize> {
    polynomial.check_limits(limits)?;
    let mut work = Work(limits.work);
    let mut out_len = 0;
    let (mut current, mut next) = (scratch.first, scratch.second);
    for term in polynomial.terms {
        work.take(N.saturating_add(1))?;
        if let Some((_, target_degree)) = target {
            // The checked maximum is the exact degree for a monomial.
            let degree = if polynomial.terms.len() == 1 {
                polynomial.degree
            } else {
                work.take(N)?;
                total_degree(&term.exponents)?
            };
            if degree != target_degree {
                continue;
            }
        }
        let mut len = 0;
        push(
            current,
            &mut len,
            Term {
                exponents: [0; N],
                coefficient: term.coefficient,
            },
            limits.terms,
        )?;
        for (row, &power) in matrix.iter().zip(&term.exponents) {
            for _ in 0..power {
                work.take(1)?;
                let mut next_len = 0;
                for a in &current[..len] {
                    for (variable, &weight) in row.iter().enumerate() {
                        work.take(N.saturating_add(1))?;
                        if weight != Rational128::ZERO
                            && target
                                .as_ref()
                                .is_none_or(|(target, _)| a.exponents[variable] < target[variable])
                        {
                            let mut exponents = a.exponents;
                            exponents[variable] = exponents[variable]
                                .checked_add(1)
                                .ok_or(PolynomialError::Capacity)?;
                            accumulate(
                                next,
                                &mut next_len,
                                Term {
                                    exponents,
                                    coefficient: a.coefficient.checked_mul(weight)?,
                                },
                                limits.terms,
                                &mut work,
                            )?;
                        }
                    }
                }
                (current, next) = (next, current);
                len = next_len;
                if len == 0 {
                    break;
                }
            }
        }
        let expanded = &current[..len];
        let start = if expanded.len() >= SUBSTITUTION_MERGE_MIN
            && out_len >= SUBSTITUTION_MERGE_MIN
            && next.len() >= SUBSTITUTION_MERGE_MIN
        {
            merge_start(
                &out[..out_len],
                expanded[0].exponents,
                expanded[expanded.len() / 2].exponents,
                next.len(),
            )
        } else {
            None
        };
        if let Some(start) = start {
            let mut expanded = expanded.iter().copied();
            merge_ordered_tail(
                out,
                &mut out_len,
                next,
                start,
                limits.terms,
                &mut work,
                |_| Ok(expanded.next()),
            )?;
        } else {
            for &term in expanded {
                accumulate(out, &mut out_len, term, limits.terms, &mut work)?;
            }
        }
    }
    Ok(out_len)
}

fn power(mut value: Rational128, mut exponent: u32, work: &mut Work) -> Result<Rational128> {
    let mut result = Rational128::ONE;
    while exponent > 0 {
        work.take(1)?;
        if exponent % 2 == 1 {
            result = result.checked_mul(value)?;
        }
        exponent /= 2;
        if exponent != 0 {
            value = value.checked_mul(value)?;
        }
    }
    Ok(result)
}

/// Evaluate at an exact rational point using the supplied limits.
pub fn evaluate_at<const N: usize>(
    polynomial: Polynomial<'_, N>,
    point: &[Rational128; N],
    limits: Limits,
) -> Result<Rational128> {
    polynomial.check_limits(limits)?;
    evaluate(polynomial, point, &mut Work(limits.work))
}

fn evaluate<const N: usize>(
    polynomial: Polynomial<'_, N>,
    point: &[Rational128; N],
    work: &mut Work,
) -> Result<Rational128> {
    let mut result = Rational128::ZERO;
    for term in polynomial.terms {
        work.take(N.saturating_add(1))?;
        let mut value = term.coefficient;
        for (&value_at, &exponent) in point.iter().zip(&term.exponents) {
            value = value.checked_mul(power(value_at, exponent, work)?)?;
        }
        result = result.checked_add(value)?;
    }
    Ok(result)
}

/// Check a submitted linear-substitution result independently of expansion.
/// For total-degree bound d, the integer points with coordinate sum at most
/// d are unisolvent over the rationals. The product binomial basis gives a
/// unit triangular evaluation matrix when ordered by total degree.
/// The complete simplex and evaluations consume the explicit work budget.
pub fn verify_linear_substitution<const N: usize>(
    original: Polynomial<'_, N>,
    matrix: &[[Rational128; N]; N],
    candidate: Polynomial<'_, N>,
    limits: Limits,
) -> Result<bool> {
    original.check_limits(limits)?;
    candidate.check_limits(limits)?;
    let degree = original.degree.max(candidate.degree);
    let mut points = 1usize;
    for k in 1..=N {
        let factor = (k as u128) + u128::from(degree);
        let next = (points as u128)
            .checked_mul(factor)
            .ok_or(PolynomialError::Capacity)?
            / (k as u128);
        points = usize::try_from(next).map_err(|_| PolynomialError::Capacity)?;
    }
    let mut work = Work(limits.work);
    work.take(points)?;
    let mut grid = [0u32; N];
    let mut available = degree;
    for _ in 0..points {
        let point = grid.map(|coordinate| Rational128::from_i128(coordinate.into()));
        let mut image = [Rational128::ZERO; N];
        for (value, row) in image.iter_mut().zip(matrix) {
            work.take(N.saturating_add(1))?;
            for (&weight, &coordinate) in row.iter().zip(&point) {
                *value = value.checked_add(weight.checked_mul(coordinate)?)?;
            }
        }
        if evaluate(original, &image, &mut work)? != evaluate(candidate, &point, &mut work)? {
            return Ok(false);
        }
        for coordinate in &mut grid {
            if available > 0 {
                *coordinate += 1;
                available -= 1;
                break;
            }
            available += *coordinate;
            *coordinate = 0;
        }
    }
    Ok(true)
}

/// Work policy for `verify_linear_substitution`: a single cumulative
/// budget including each simplex point and both exact evaluations.
pub const LINEAR_SUBSTITUTION_WORK_POLICY: &str = "total-degree-simplex-v1";

/// The exact normalized weight `1 / multinomial(d; alpha)`.
pub fn normalized_monomial_weight<const N: usize>(
    exponents: [u32; N],
    limits: Limits,
) -> Result<Rational128> {
    let degree = total_degree(&exponents)?;
    if degree > limits.degree {
        return Err(PolynomialError::Capacity);
    }
    let mut work = Work(limits.work);
    work.take(N)?;
    let mut weight = Rational128::ONE;
    let mut remaining = degree;
    for part in exponents {
        // The inverse of the next binomial is a short product of ratios.
        let small = part.min(remaining - part);
        for index in 1..=small {
            work.take(1)?;
            let ratio = Rational128::new(index.into(), (remaining - small + index).into())?;
            weight = weight.checked_mul(ratio)?;
        }
        remaining -= part;
    }
    Ok(weight)
}

/// Check the normalized transpose pairing for two monomials under the
/// convention `X_i -> sum_j A[i][j] X_j`. Distinct total degrees pair to zero.
/// Only terms that can reach the requested coefficient are retained.
/// Each coefficient query and weight is separately subject to the supplied limits.
pub fn verify_normalized_transpose_pairing<const N: usize>(
    alpha: [u32; N],
    beta: [u32; N],
    matrix: &[[Rational128; N]; N],
    out: &mut [Term<N>],
    scratch: SubstitutionScratch<'_, N>,
    limits: Limits,
) -> Result<bool> {
    let alpha_degree = total_degree(&alpha)?;
    let beta_degree = total_degree(&beta)?;
    if alpha_degree.max(beta_degree) > limits.degree {
        return Err(PolynomialError::Capacity);
    }
    if alpha_degree != beta_degree {
        return Ok(true);
    }
    let beta_term = [Term {
        exponents: beta,
        coefficient: Rational128::ONE,
    }];
    let beta_polynomial = Polynomial::new(&beta_term, limits)?;
    let left = linear_substitution_coefficient(
        beta_polynomial,
        matrix,
        alpha,
        out,
        SubstitutionScratch {
            first: &mut *scratch.first,
            second: &mut *scratch.second,
        },
        limits,
    )?
    .checked_mul(normalized_monomial_weight(alpha, limits)?)?;
    // Precharge building the dense transpose before copying coefficients.
    Work(limits.work).take(N.checked_mul(N).ok_or(PolynomialError::Capacity)?)?;
    let transpose = core::array::from_fn(|i| core::array::from_fn(|j| matrix[j][i]));
    let alpha_term = [Term {
        exponents: alpha,
        coefficient: Rational128::ONE,
    }];
    let alpha_polynomial = Polynomial::new(&alpha_term, limits)?;
    let right =
        linear_substitution_coefficient(alpha_polynomial, &transpose, beta, out, scratch, limits)?
            .checked_mul(normalized_monomial_weight(beta, limits)?)?;
    Ok(left == right)
}
