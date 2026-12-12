//! Polynomial operations in an explicit finite residue ring.

use crate::{PolynomialError, Work};
use riemann_encabulator_integer_lattice::is_residue_unit;

type Result<T> = core::result::Result<T, PolynomialError>;

fn add(a: u64, b: u64, modulus: u64) -> u64 {
    // Both residues are canonical. Compare before adding so even the
    // largest modulus requires neither a wide sum nor a division.
    debug_assert!(a < modulus && b < modulus);
    let gap = modulus - b;
    if a >= gap {
        a - gap
    } else {
        a + b
    }
}

fn subtract(a: u64, b: u64, modulus: u64) -> u64 {
    if a >= b {
        a - b
    } else {
        modulus - (b - a)
    }
}

fn multiply(a: u64, b: u64, modulus: u64) -> u64 {
    ((u128::from(a) * u128::from(b)) % u128::from(modulus)) as u64
}

fn require_modulus(modulus: u64) -> Result<()> {
    if modulus < 2 {
        return Err(PolynomialError::InvalidDomain);
    }
    Ok(())
}

fn checked_length(coefficients: &[u64], modulus: u64, work: &mut Work) -> Result<usize> {
    work.take(coefficients.len())?;
    if coefficients.iter().any(|&value| value >= modulus) {
        return Err(PolynomialError::InvalidDomain);
    }
    Ok(trimmed_length(coefficients))
}

fn trimmed_length(coefficients: &[u64]) -> usize {
    coefficients
        .iter()
        .rposition(|&value| value != 0)
        .map_or(0, |position| position + 1)
}

/// Add ordinary residue polynomials in ascending coefficient order.
/// All input residues must be canonical. The output capacity must be at
/// least the larger effective input length, even when cancellation is possible.
pub fn add_into(
    left: &[u64],
    right: &[u64],
    modulus: u64,
    out: &mut [u64],
    max_degree: usize,
    work_budget: usize,
) -> Result<usize> {
    require_modulus(modulus)?;
    let mut work = Work(work_budget);
    let len =
        checked_length(left, modulus, &mut work)?.max(checked_length(right, modulus, &mut work)?);
    if len > out.len() || len.saturating_sub(1) > max_degree {
        return Err(PolynomialError::Capacity);
    }
    work.take(len)?;
    for (index, slot) in out[..len].iter_mut().enumerate() {
        *slot = add(
            left.get(index).copied().unwrap_or(0),
            right.get(index).copied().unwrap_or(0),
            modulus,
        );
    }
    Ok(trimmed_length(&out[..len]))
}

/// Multiply ordinary residue polynomials, including over composite moduli.
/// The output capacity and degree bound cover the convolution before
/// zero-divisor or coefficient cancellation. Only the returned prefix is valid.
pub fn multiply_into(
    left: &[u64],
    right: &[u64],
    modulus: u64,
    out: &mut [u64],
    max_degree: usize,
    work_budget: usize,
) -> Result<usize> {
    require_modulus(modulus)?;
    let mut work = Work(work_budget);
    let left_len = checked_length(left, modulus, &mut work)?;
    let right_len = checked_length(right, modulus, &mut work)?;
    if left_len == 0 || right_len == 0 {
        return Ok(0);
    }
    let len = left_len
        .checked_add(right_len - 1)
        .ok_or(PolynomialError::Capacity)?;
    if len > out.len() || len - 1 > max_degree {
        return Err(PolynomialError::Capacity);
    }
    work.take(
        left_len
            .checked_mul(right_len)
            .ok_or(PolynomialError::Capacity)?,
    )?;
    work.take(len)?;
    out[..len].fill(0);
    for (i, &a) in left[..left_len].iter().enumerate() {
        // The entire convolution was charged before skipping zero rows.
        if a == 0 {
            continue;
        }
        for (j, &b) in right[..right_len].iter().enumerate() {
            out[i + j] = add(out[i + j], multiply(a, b, modulus), modulus);
        }
    }
    Ok(trimmed_length(&out[..len]))
}

/// Prime power ring whose modulus and primality have been checked.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PrimePower {
    prime: u64,
    modulus: u64,
}

impl PrimePower {
    /// Verify primality by bounded trial division and form `prime^exponent`.
    pub fn new(prime: u64, exponent: u32, work_budget: usize) -> Result<Self> {
        if prime < 2 || exponent == 0 || (prime != 2 && prime % 2 == 0) {
            return Err(PolynomialError::InvalidDomain);
        }
        let modulus = prime
            .checked_pow(exponent)
            .ok_or(PolynomialError::Capacity)?;
        let mut work = Work(work_budget);
        let mut divisor = 3;
        while divisor <= prime / divisor {
            work.take(1)?;
            if prime % divisor == 0 {
                return Err(PolynomialError::InvalidDomain);
            }
            divisor += 2;
        }
        Ok(Self { prime, modulus })
    }

    /// The verified prime-power modulus.
    pub const fn modulus(self) -> u64 {
        self.modulus
    }

    /// Legendre's formula for the valuation of `n!`.
    pub fn factorial_valuation(self, mut n: u64) -> u64 {
        let mut result = 0;
        while n > 0 {
            n /= self.prime;
            // Each partial sum is at most the initial n.
            result += n;
        }
        result
    }
}

fn power(mut value: u64, mut exponent: u64, modulus: u64, work: &mut Work) -> Result<u64> {
    let mut result = 1;
    while exponent > 0 {
        work.take(1)?;
        if exponent % 2 == 1 {
            result = multiply(result, value, modulus);
        }
        exponent /= 2;
        if exponent != 0 {
            value = multiply(value, value, modulus);
        }
    }
    Ok(result)
}

fn factorial_unit(n: u64, ring: PrimePower, work: &mut Work) -> Result<u64> {
    let mut unit = 1;
    for mut factor in 2..=n {
        work.take(1)?;
        while factor % ring.prime == 0 {
            work.take(1)?;
            factor /= ring.prime;
        }
        unit = multiply(unit, factor % ring.modulus, ring.modulus);
    }
    Ok(unit)
}

/// Metered prefix products for repeated factorial-unit queries in one ring.
#[derive(Clone, Copy, Debug)]
pub struct FactorialUnits<'a> {
    ring: PrimePower,
    prefix: &'a [u64],
}

impl<'a> FactorialUnits<'a> {
    /// Prepare products of integers coprime to p, with one entry for each
    /// index from 0 to the modulus inclusive. The caller budgets each entry.
    pub fn prepare(ring: PrimePower, out: &'a mut [u64], work_budget: usize) -> Result<Self> {
        let modulus = usize::try_from(ring.modulus).map_err(|_| PolynomialError::Capacity)?;
        let extent = modulus.checked_add(1).ok_or(PolynomialError::Capacity)?;
        let prefix = out.get_mut(..extent).ok_or(PolynomialError::Capacity)?;
        Work(work_budget).take(extent)?;
        prefix[0] = 1;
        for index in 1..=modulus {
            let factor = index as u64;
            prefix[index] = if factor % ring.prime == 0 {
                prefix[index - 1]
            } else {
                multiply(prefix[index - 1], factor, ring.modulus)
            };
        }
        Ok(Self { ring, prefix })
    }

    fn unit(self, mut n: u64, work: &mut Work) -> Result<u64> {
        let modulus = self.ring.modulus;
        let period = self.prefix[self.prefix.len() - 1];
        let mut unit = 1;
        while n > 0 {
            work.take(1)?;
            let blocks = power(period, n / modulus, modulus, work)?;
            unit = multiply(unit, blocks, modulus);
            unit = multiply(unit, self.prefix[(n % modulus) as usize], modulus);
            n /= self.ring.prime;
        }
        Ok(unit)
    }

    /// Reduce the normalized monomial weight using this ring's prepared
    /// factorial units. The entire query consumes the supplied work budget.
    pub fn normalized_monomial_weight(
        self,
        exponents: &[u32],
        f: u32,
        work_budget: usize,
    ) -> Result<u64> {
        monomial_weight(exponents, f, self.ring, work_budget, |n, work| {
            self.unit(n, work)
        })
    }
}

fn inverse_unit(value: u64, modulus: u64, work: &mut Work) -> Result<u64> {
    if !is_residue_unit(i128::from(value), modulus.into())
        .map_err(|_| PolynomialError::InvalidDomain)?
    {
        return Err(PolynomialError::InvalidDomain);
    }
    let mut a = i128::from(modulus);
    let mut b = i128::from(value);
    let mut left = 0i128;
    let mut right = 1i128;
    while b != 0 {
        work.take(1)?;
        let quotient = a / b;
        (a, b) = (b, a % b);
        let scaled = quotient
            .checked_mul(right)
            .ok_or(PolynomialError::Arithmetic)?;
        (left, right) = (
            right,
            left.checked_sub(scaled)
                .ok_or(PolynomialError::Arithmetic)?,
        );
    }
    Ok(left.rem_euclid(i128::from(modulus)) as u64)
}

/// Reduce `p^(s*f)/multinomial(d; alpha)` modulo the verified `p^k`.
/// The number of variables is `s`, and `d = sum(alpha) < p^f` is checked.
/// Remove every p factor before inverting the unit denominator.
pub fn normalized_monomial_weight(
    exponents: &[u32],
    f: u32,
    ring: PrimePower,
    work_budget: usize,
) -> Result<u64> {
    monomial_weight(exponents, f, ring, work_budget, |n, work| {
        factorial_unit(n, ring, work)
    })
}

fn monomial_weight(
    exponents: &[u32],
    f: u32,
    ring: PrimePower,
    work_budget: usize,
    unit: impl Fn(u64, &mut Work) -> Result<u64>,
) -> Result<u64> {
    if f == 0 {
        return Err(PolynomialError::InvalidDomain);
    }
    let mut work = Work(work_budget);
    work.take(exponents.len())?;
    let degree = exponents.iter().try_fold(0u64, |sum, &part| {
        sum.checked_add(part.into())
            .ok_or(PolynomialError::Capacity)
    })?;
    if ring
        .prime
        .checked_pow(f)
        .is_some_and(|bound| degree >= bound)
    {
        return Err(PolynomialError::InvalidDomain);
    }
    let variables = u64::try_from(exponents.len()).map_err(|_| PolynomialError::Capacity)?;
    let scale = variables
        .checked_mul(f.into())
        .ok_or(PolynomialError::Capacity)?;
    work.take(64)?;
    let mut valuation = ring.factorial_valuation(degree);
    for &part in exponents {
        work.take(64)?;
        valuation = valuation
            .checked_sub(ring.factorial_valuation(part.into()))
            .ok_or(PolynomialError::Arithmetic)?;
    }
    let remaining_scale = scale
        .checked_sub(valuation)
        .ok_or(PolynomialError::InvalidDomain)?;
    let scale_residue = power(
        ring.prime % ring.modulus,
        remaining_scale,
        ring.modulus,
        &mut work,
    )?;
    // These stripped factorial factors are units in the validated ring.
    // Once the scale vanishes they cannot change the residue.
    if scale_residue == 0 {
        return Ok(0);
    }
    let mut unit_numerator = 1;
    for &part in exponents {
        let part_unit = unit(part.into(), &mut work)?;
        unit_numerator = multiply(unit_numerator, part_unit, ring.modulus);
    }
    let unit_denominator = unit(degree, &mut work)?;
    let inverse = inverse_unit(unit_denominator, ring.modulus, &mut work)?;
    Ok(multiply(
        multiply(scale_residue, unit_numerator, ring.modulus),
        inverse,
        ring.modulus,
    ))
}

/// The exact degree and total certified multiplicity, plus the quotient extent.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct MultiplicityBound {
    pub polynomial_degree: usize,
    pub total_multiplicity: usize,
    pub quotient_len: usize,
}

/// Check a product of monic powers `(X - root)^multiplicity` by exact
/// synthetic division. The root differences must all be units. A successful
/// result gives the canonical quotient prefix of scratch and proves the
/// degree bound. Rejected certificates return `None`. A malformed input,
/// zero polynomial, zero multiplicity, or exhausted budget returns an error.
/// Scratch may contain partial data on rejection or error.
pub fn verify_root_multiplicities(
    coefficients: &[u64],
    roots: &[u64],
    multiplicity: usize,
    modulus: u64,
    scratch: &mut [u64],
    work_budget: usize,
) -> Result<Option<MultiplicityBound>> {
    require_modulus(modulus)?;
    let mut work = Work(work_budget);
    let len = checked_length(coefficients, modulus, &mut work)?;
    let Some(total) = check_roots(roots, multiplicity, modulus, len, &mut work)? else {
        return Ok(None);
    };
    let degree = len - 1;
    if scratch.len() < len {
        return Err(PolynomialError::Capacity);
    }
    work.take(len)?;
    scratch[..len].copy_from_slice(&coefficients[..len]);
    let mut quotient_len = len;
    for &root in roots {
        for _ in 0..multiplicity {
            quotient_len -= 1;
            work.take(quotient_len)?;
            let mut remainder = scratch[quotient_len];
            for slot in scratch[..quotient_len].iter_mut().rev() {
                let below = *slot;
                *slot = remainder;
                remainder = add(below, multiply(root, remainder, modulus), modulus);
            }
            if remainder != 0 {
                return Ok(None);
            }
        }
    }
    Ok(Some(MultiplicityBound {
        polynomial_degree: degree,
        total_multiplicity: total,
        quotient_len,
    }))
}

fn check_roots(
    roots: &[u64],
    multiplicity: usize,
    modulus: u64,
    nonzero_polynomial_len: usize,
    work: &mut Work,
) -> Result<Option<usize>> {
    work.take(roots.len())?;
    if nonzero_polynomial_len == 0 || multiplicity == 0 || roots.iter().any(|&root| root >= modulus)
    {
        return Err(PolynomialError::InvalidDomain);
    }
    let total = roots
        .len()
        .checked_mul(multiplicity)
        .ok_or(PolynomialError::Capacity)?;
    if total >= nonzero_polynomial_len {
        return Ok(None);
    }
    for (i, &root) in roots.iter().enumerate() {
        for &earlier in &roots[..i] {
            work.take(1)?;
            let difference = i128::from(root) - i128::from(earlier);
            if !is_residue_unit(difference, modulus.into())
                .map_err(|_| PolynomialError::InvalidDomain)?
            {
                return Ok(None);
            }
        }
    }
    Ok(Some(total))
}

/// Independently check a supplied quotient by multiplying out the monic
/// powers and comparing every coefficient with the original polynomial.
pub fn verify_root_quotient(
    coefficients: &[u64],
    roots: &[u64],
    multiplicity: usize,
    quotient: &[u64],
    modulus: u64,
    scratch: &mut [u64],
    work_budget: usize,
) -> Result<bool> {
    require_modulus(modulus)?;
    let mut work = Work(work_budget);
    let len = checked_length(coefficients, modulus, &mut work)?;
    let quotient_len = checked_length(quotient, modulus, &mut work)?;
    let Some(total) = check_roots(roots, multiplicity, modulus, len, &mut work)? else {
        return Ok(false);
    };
    if quotient_len != len - total {
        return Ok(false);
    }
    if scratch.len() < len {
        return Err(PolynomialError::Capacity);
    }
    work.take(quotient_len)?;
    scratch[..quotient_len].copy_from_slice(&quotient[..quotient_len]);
    let mut product_len = quotient_len;
    for &root in roots {
        for _ in 0..multiplicity {
            work.take(product_len)?;
            scratch[product_len] = scratch[product_len - 1];
            for index in (1..product_len).rev() {
                let contribution = multiply(root, scratch[index], modulus);
                scratch[index] = subtract(scratch[index - 1], contribution, modulus);
            }
            scratch[0] = subtract(0, multiply(root, scratch[0], modulus), modulus);
            product_len += 1;
        }
    }
    work.take(len)?;
    Ok(scratch[..len] == coefficients[..len])
}
