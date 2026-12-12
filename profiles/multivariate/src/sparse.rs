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
    work.take(len.saturating_add(1).saturating_mul(N.saturating_add(1)))?;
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

/// Multiply exactly. Degree and live-term bounds also apply before cancellation.
pub fn multiply_into<const N: usize>(
    left: Polynomial<'_, N>,
    right: Polynomial<'_, N>,
    out: &mut [Term<N>],
    limits: Limits,
) -> Result<usize> {
    left.check_limits(limits)?;
    right.check_limits(limits)?;
    if left.terms.is_empty() || right.terms.is_empty() {
        return Ok(0);
    }
    if left
        .degree
        .checked_add(right.degree)
        .is_none_or(|d| d > limits.degree)
    {
        return Err(PolynomialError::Capacity);
    }
    let mut len = 0;
    let mut work = Work(limits.work);
    for a in left.terms {
        for b in right.terms {
            work.take(N.saturating_add(1))?;
            let mut exponents = [0; N];
            for (slot, (left, right)) in exponents
                .iter_mut()
                .zip(a.exponents.iter().zip(b.exponents))
            {
                *slot = left.checked_add(right).ok_or(PolynomialError::Capacity)?;
            }
            accumulate(
                out,
                &mut len,
                Term {
                    exponents,
                    coefficient: a.coefficient.checked_mul(b.coefficient)?,
                },
                limits.terms,
                &mut work,
            )?;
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
    if total_degree(&target)? > limits.degree {
        return Err(PolynomialError::Capacity);
    }
    let len = linear_substitute(polynomial, matrix, out, scratch, limits, Some(target))?;
    Ok(Polynomial::new(&out[..len], limits)?.coefficient(target))
}

fn linear_substitute<const N: usize>(
    polynomial: Polynomial<'_, N>,
    matrix: &[[Rational128; N]; N],
    out: &mut [Term<N>],
    scratch: SubstitutionScratch<'_, N>,
    limits: Limits,
    target: Option<[u32; N]>,
) -> Result<usize> {
    polynomial.check_limits(limits)?;
    let mut work = Work(limits.work);
    let mut out_len = 0;
    let (mut current, mut next) = (scratch.first, scratch.second);
    for term in polynomial.terms {
        work.take(N.saturating_add(1))?;
        if let Some(target) = target {
            work.take(N)?;
            if total_degree(&term.exponents)? != total_degree(&target)? {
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
                                .is_none_or(|target| a.exponents[variable] < target[variable])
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
        for &a in &current[..len] {
            accumulate(out, &mut out_len, a, limits.terms, &mut work)?;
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
/// Each substitution and weight is separately subject to the supplied limits.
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
    let len = linear_substitute_into(
        beta_polynomial,
        matrix,
        out,
        SubstitutionScratch {
            first: &mut *scratch.first,
            second: &mut *scratch.second,
        },
        limits,
    )?;
    let left = Polynomial::new(&out[..len], limits)?
        .coefficient(alpha)
        .checked_mul(normalized_monomial_weight(alpha, limits)?)?;
    // Precharge building the dense transpose before copying coefficients.
    Work(limits.work).take(N.checked_mul(N).ok_or(PolynomialError::Capacity)?)?;
    let transpose = core::array::from_fn(|i| core::array::from_fn(|j| matrix[j][i]));
    let alpha_term = [Term {
        exponents: alpha,
        coefficient: Rational128::ONE,
    }];
    let alpha_polynomial = Polynomial::new(&alpha_term, limits)?;
    let len = linear_substitute_into(alpha_polynomial, &transpose, out, scratch, limits)?;
    let right = Polynomial::new(&out[..len], limits)?
        .coefficient(beta)
        .checked_mul(normalized_monomial_weight(beta, limits)?)?;
    Ok(left == right)
}
