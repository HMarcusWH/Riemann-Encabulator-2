//! Bounded modular-LU and p-adic-lift comparison for nonsingular D1 systems.

use crate::bareiss::{verify_solution, Metrics, Rational, VerificationError};
use crate::integer::Error as IntegerError;
use crate::Int;
use std::fmt;

pub const PRIMES: &[u32] = &[2_147_483_647, 2_147_483_629, 2_147_483_587, 2_147_483_579];

#[derive(Debug)]
pub enum DixonError {
    InvalidShape,
    InvalidBounds,
    InvalidPrime(u32),
    NoGoodPrime,
    LiftBudget {
        prime: u32,
        lifts: usize,
        last_verifier_capacity: Option<(usize, VerificationError)>,
    },
    Integer(String),
    Verifier(VerificationError),
}

impl fmt::Display for DixonError {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidShape => write!(
                out,
                "expected a nonempty square matrix and aligned RHS rows"
            ),
            Self::InvalidBounds => write!(
                out,
                "expected a nonempty prime schedule and positive lift budget"
            ),
            Self::InvalidPrime(prime) => write!(out, "invalid scheduled prime {prime}"),
            Self::NoGoodPrime => {
                write!(out, "no scheduled prime gave an invertible modular matrix")
            }
            Self::LiftBudget {
                prime,
                lifts,
                last_verifier_capacity,
            } => {
                write!(
                    out,
                    "no verified reconstruction within {lifts} lifts at prime {prime}"
                )?;
                if let Some((lift, error)) = last_verifier_capacity {
                    write!(out, "; verifier at lift {lift} exceeded capacity: {error}")?;
                }
                Ok(())
            }
            Self::Integer(detail) => write!(out, "bounded integer arithmetic failed: {detail}"),
            Self::Verifier(detail) => {
                write!(out, "original-coordinate verification failed: {detail}")
            }
        }
    }
}

#[derive(Debug)]
pub struct DixonResult {
    pub solution: Vec<Vec<Rational>>,
    pub metrics: Metrics,
    pub prime: u32,
    pub skipped_bad_primes: usize,
    pub lift_steps: usize,
    pub reconstruction_attempts: usize,
    pub modulus_bits: usize,
}

fn exact<T, E: fmt::Debug>(result: Result<T, E>) -> Result<T, DixonError> {
    result.map_err(|error| DixonError::Integer(format!("{error:?}")))
}

fn integer(value: u32) -> Result<Int, DixonError> {
    #[cfg(not(d1_u32_limbs))]
    let value = u64::from(value);
    exact(Int::from_magnitude(&[value], false))
}

fn prime(value: u32) -> bool {
    if value % 2 == 0 {
        return value == 2;
    }
    let mut divisor = 3;
    while u64::from(divisor) * u64::from(divisor) <= u64::from(value) {
        if value % divisor == 0 {
            return false;
        }
        divisor += 2;
    }
    value > 1
}

fn multiply_mod(left: u32, right: u32, modulus: u32) -> u32 {
    (u64::from(left) * u64::from(right) % u64::from(modulus)) as u32
}

fn subtract_mod(left: u32, right: u32, modulus: u32) -> u32 {
    ((u64::from(left) + u64::from(modulus) - u64::from(right)) % u64::from(modulus)) as u32
}

fn inverse_mod(mut value: u32, modulus: u32) -> u32 {
    let mut exponent = modulus - 2;
    let mut power = 1;
    while exponent > 0 {
        if exponent & 1 == 1 {
            power = multiply_mod(power, value, modulus);
        }
        exponent >>= 1;
        value = multiply_mod(value, value, modulus);
    }
    power
}

struct ModularLu {
    prime: u32,
    entries: Vec<Vec<u32>>,
    permutation: Vec<usize>,
    inverse_diagonal: Vec<u32>,
}

impl ModularLu {
    fn factor(matrix: &[Vec<Int>], prime: u32) -> Option<Self> {
        let mut entries: Vec<Vec<u32>> = matrix
            .iter()
            .map(|row| row.iter().map(|value| value.rem_small(prime)).collect())
            .collect();
        let order = entries.len();
        let mut permutation: Vec<_> = (0..order).collect();
        let mut inverse_diagonal = Vec::with_capacity(order);
        for column in 0..order {
            let pivot = (column..order).find(|&row| entries[row][column] != 0)?;
            entries.swap(column, pivot);
            permutation.swap(column, pivot);
            let inverse = inverse_mod(entries[column][column], prime);
            inverse_diagonal.push(inverse);
            let (top, below) = entries.split_at_mut(column + 1);
            let pivot_row = &top[column];
            for row in below {
                let factor = multiply_mod(row[column], inverse, prime);
                row[column] = factor;
                for (value, &pivot_value) in
                    row[column + 1..].iter_mut().zip(&pivot_row[column + 1..])
                {
                    *value = subtract_mod(*value, multiply_mod(factor, pivot_value, prime), prime);
                }
            }
        }
        Some(Self {
            prime,
            entries,
            permutation,
            inverse_diagonal,
        })
    }

    fn solve_column(&self, residual: &[Vec<Int>], column: usize) -> Vec<u32> {
        let prime = self.prime;
        let mut digits: Vec<_> = self
            .permutation
            .iter()
            .map(|&row| residual[row][column].rem_small(prime))
            .collect();
        for (row, entries) in self.entries.iter().enumerate() {
            let (known, rest) = digits.split_at_mut(row);
            let value = &mut rest[0];
            for (&factor, &digit) in entries.iter().zip(known.iter()) {
                *value = subtract_mod(*value, multiply_mod(factor, digit, prime), prime);
            }
        }
        for row in (0..digits.len()).rev() {
            let (known, rest) = digits.split_at_mut(row + 1);
            let value = &mut known[row];
            for (&factor, &digit) in self.entries[row][row + 1..].iter().zip(rest.iter()) {
                *value = subtract_mod(*value, multiply_mod(factor, digit, prime), prime);
            }
            *value = multiply_mod(*value, self.inverse_diagonal[row], prime);
        }
        digits
    }
}

fn reconstruction_bound(modulus: &Int, two: &Int) -> Result<Int, DixonError> {
    // Choose B such that 2 B^2 < modulus, without materializing either square.
    let limit = exact(exact(modulus.sub(&Int::one()))?.div_rem(two))?.0;
    if limit.is_zero() {
        return Ok(limit);
    }
    let mut estimate = Int::one();
    for _ in 0..limit.bits().div_ceil(2) {
        estimate = exact(estimate.mul(two))?;
    }
    loop {
        let quotient = exact(limit.div_rem(&estimate))?.0;
        let next = exact(exact(estimate.add(&quotient))?.div_rem(two))?.0;
        if next >= estimate {
            return Ok(estimate);
        }
        estimate = next;
    }
}

fn reconstruct(
    residue: &Int,
    modulus: &Int,
    bound: &Int,
    work: &mut Metrics,
) -> Result<Option<Rational>, DixonError> {
    if residue.is_zero() {
        return Ok(Some(Rational {
            numerator: Int::zero(),
            denominator: Int::one(),
        }));
    }
    let (mut previous, mut remainder) = (modulus.clone(), residue.clone());
    let (mut previous_coefficient, mut coefficient) = (Int::zero(), Int::one());
    while &remainder > bound {
        let (quotient, next_remainder) = exact(previous.div_rem(&remainder))?;
        let product = exact(quotient.mul(&coefficient))?;
        let next_coefficient = exact(previous_coefficient.sub(&product))?;
        work.quotient_bits = work.quotient_bits.max(quotient.bits());
        work.product_bits = work.product_bits.max(product.bits());
        work.update_bits = work.update_bits.max(next_coefficient.bits());
        previous = remainder;
        remainder = next_remainder;
        previous_coefficient = coefficient;
        coefficient = next_coefficient;
    }
    let (numerator, denominator) = if coefficient.is_negative() {
        (remainder.neg(), coefficient.neg())
    } else {
        (remainder, coefficient)
    };
    if denominator.is_zero()
        || &denominator > bound
        || exact(numerator.gcd(&denominator))? != Int::one()
    {
        return Ok(None);
    }
    Ok(Some(Rational {
        numerator,
        denominator,
    }))
}

fn reconstruct_all(
    residues: &[Vec<Int>],
    modulus: &Int,
    two: &Int,
    work: &mut Metrics,
) -> Result<Option<Vec<Vec<Rational>>>, DixonError> {
    let bound = reconstruction_bound(modulus, two)?;
    let mut solution = Vec::with_capacity(residues.len());
    for row in residues {
        let mut reconstructed = Vec::with_capacity(row.len());
        for value in row {
            let Some(rational) = reconstruct(value, modulus, &bound, work)? else {
                return Ok(None);
            };
            reconstructed.push(rational);
        }
        solution.push(reconstructed);
    }
    Ok(Some(solution))
}

/// Solve a square system for one or more row-aligned RHS columns.
///
/// The first prime with a nonsingular reduction gives a reusable modular LU.
/// A singular reduction only excludes that prime. Each accepted rational
/// reconstruction must pass the separate exact verifier on the supplied
/// row-cleared original equations.
pub fn solve(
    matrix: &[Vec<Int>],
    rhs: &[Vec<Int>],
    primes: &[u32],
    max_lifts: usize,
) -> Result<DixonResult, DixonError> {
    let order = matrix.len();
    let width = rhs.first().map_or(0, Vec::len);
    if order == 0
        || matrix.iter().any(|row| row.len() != order)
        || rhs.len() != order
        || width == 0
        || rhs.iter().any(|row| row.len() != width)
    {
        return Err(DixonError::InvalidShape);
    }
    if primes.is_empty() || max_lifts == 0 {
        return Err(DixonError::InvalidBounds);
    }
    let mut selected = None;
    for (bad_primes, &candidate) in primes.iter().enumerate() {
        if !PRIMES.contains(&candidate) && !prime(candidate) {
            return Err(DixonError::InvalidPrime(candidate));
        }
        if let Some(lu) = ModularLu::factor(matrix, candidate) {
            selected = Some((lu, bad_primes));
            break;
        }
    }
    let (lu, bad_primes) = selected.ok_or(DixonError::NoGoodPrime)?;
    let prime = integer(lu.prime)?;
    let two = integer(2)?;
    let mut work = Metrics::default();
    work.input_bits = matrix
        .iter()
        .chain(rhs)
        .flatten()
        .map(Int::bits)
        .max()
        .unwrap_or(0);
    work.stored_bits = work.input_bits;
    let mut residual = rhs.to_vec();
    let mut residues = vec![vec![Int::zero(); width]; order];
    let mut modulus = Int::one();
    let mut last_verifier_capacity = None;
    for lift in 1..=max_lifts {
        let mut digits = Vec::with_capacity(width);
        for column in 0..width {
            let lifted = lu.solve_column(&residual, column);
            let lifted: Vec<_> = lifted.into_iter().map(integer).collect::<Result<_, _>>()?;
            for (row, digit) in residues.iter_mut().zip(&lifted) {
                let product = exact(modulus.mul(digit))?;
                row[column] = exact(row[column].add(&product))?;
                work.product_bits = work.product_bits.max(product.bits());
                work.update_bits = work.update_bits.max(row[column].bits());
                work.stored_bits = work.stored_bits.max(row[column].bits());
            }
            digits.push(lifted);
        }
        modulus = exact(modulus.mul(&prime))?;
        work.stored_bits = work.stored_bits.max(modulus.bits());
        work.product_bits = work.product_bits.max(modulus.bits());
        if let Some(solution) = reconstruct_all(&residues, &modulus, &two, &mut work)? {
            let verified = match verify_solution(matrix, rhs, &solution, &mut work) {
                Ok(verified) => verified,
                Err(
                    error @ VerificationError::Arithmetic {
                        cause: IntegerError::Overflow,
                        ..
                    },
                ) => {
                    // A provisional set of rational denominators can exhaust
                    // the verifier before later lifts recover the exact solution.
                    last_verifier_capacity = Some((lift, error));
                    false
                }
                Err(error) => return Err(DixonError::Verifier(error)),
            };
            if verified {
                work.output_bits = solution
                    .iter()
                    .flatten()
                    .map(|r| r.numerator.bits().max(r.denominator.bits()))
                    .max()
                    .unwrap_or(0);
                return Ok(DixonResult {
                    solution,
                    metrics: work,
                    prime: lu.prime,
                    skipped_bad_primes: bad_primes,
                    lift_steps: lift,
                    reconstruction_attempts: lift,
                    modulus_bits: modulus.bits(),
                });
            }
        }
        if lift == max_lifts {
            break;
        }
        // Keep A * residues + modulus * residual equal to the original RHS.
        for (coefficients, row) in matrix.iter().zip(&mut residual) {
            for (entry, digit_column) in row.iter_mut().zip(&digits) {
                let mut difference = entry.clone();
                for (coefficient, digit) in coefficients.iter().zip(digit_column) {
                    let product = exact(coefficient.mul(digit))?;
                    difference = exact(difference.sub(&product))?;
                    work.product_bits = work.product_bits.max(product.bits());
                    work.update_bits = work.update_bits.max(difference.bits());
                }
                *entry = exact(difference.div_exact(&prime))?;
                work.quotient_bits = work.quotient_bits.max(entry.bits());
                work.stored_bits = work.stored_bits.max(entry.bits());
            }
        }
    }
    Err(DixonError::LiftBudget {
        prime: lu.prime,
        lifts: max_lifts,
        last_verifier_capacity,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn values(rows: &[&[&str]]) -> Vec<Vec<Int>> {
        rows.iter()
            .map(|row| row.iter().map(|value| Int::parse(value).unwrap()).collect())
            .collect()
    }

    #[test]
    fn pivoted_multi_rhs_reconstruction_skips_bad_primes() {
        let coefficients = values(&[&["0", "2"], &["3", "-1"]]);
        let rhs = values(&[&["1", "0"], &["1", "-1"]]);
        let result = solve(&coefficients, &rhs, &[2, 3, 5], 5).unwrap();
        let ratios: Vec<_> = result
            .solution
            .iter()
            .flatten()
            .map(|r| format!("{}/{}", r.numerator, r.denominator))
            .collect();
        assert_eq!(ratios, ["1/2", "-1/3", "1/2", "0/1"]);
        assert_eq!(result.skipped_bad_primes, 2);
        assert_eq!(result.prime, 5);
        assert!(result.lift_steps > 1);
        assert!(matches!(
            solve(&coefficients, &rhs, &[2, 3], 5),
            Err(DixonError::NoGoodPrime)
        ));
        assert!(matches!(
            solve(&coefficients, &rhs, &[5], 1),
            Err(DixonError::LiftBudget { .. })
        ));
    }

    #[test]
    fn unscaled_rhs_does_not_verify_in_original_coordinates() {
        let coefficients = values(&[&["2", "0"], &["0", "3"]]);
        let original_rhs = values(&[&["2"], &["3"]]);
        let unscaled_rhs = values(&[&["1"], &["1"]]);
        let correct = solve(&coefficients, &original_rhs, PRIMES, 5).unwrap();
        let distorted = solve(&coefficients, &unscaled_rhs, PRIMES, 5).unwrap();
        let mut work = Metrics::default();
        assert!(
            verify_solution(&coefficients, &original_rhs, &correct.solution, &mut work).unwrap()
        );
        assert!(
            !verify_solution(&coefficients, &original_rhs, &distorted.solution, &mut work).unwrap()
        );
    }

    #[test]
    fn retries_capacity_error_from_provisional_denominators() {
        let primes = [
            2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83,
        ];
        let p = integer(PRIMES[0]).unwrap();
        let mut modulus = Int::one();
        for _ in 0..13 {
            modulus = modulus.mul(&p).unwrap();
        }
        let mut matrix = vec![vec![Int::zero(); primes.len()]; primes.len()];
        let mut rhs = Vec::new();
        for (row, prime) in matrix.iter_mut().zip(primes) {
            row[rhs.len()] = Int::one();
            let prime = integer(prime).unwrap();
            let mut denominator = Int::one();
            while denominator.bits() < 185 {
                denominator = denominator.mul(&prime).unwrap();
            }

            // Choose the actual integer solution as the residue of 1/denominator
            // at lift 13. The unrelated prime powers make those provisional
            // denominators jointly unrepresentable in the verifier.
            let (mut old, mut current) = (modulus.clone(), denominator);
            let (mut old_coefficient, mut coefficient) = (Int::zero(), Int::one());
            while !current.is_zero() {
                let (quotient, remainder) = old.div_rem(&current).unwrap();
                let updated = old_coefficient
                    .sub(&quotient.mul(&coefficient).unwrap())
                    .unwrap();
                (old, current) = (current, remainder);
                (old_coefficient, coefficient) = (coefficient, updated);
            }
            assert_eq!(old, Int::one());
            if old_coefficient.is_negative() {
                old_coefficient = old_coefficient.add(&modulus).unwrap();
            }
            rhs.push(vec![old_coefficient]);
        }
        let limited = solve(&matrix, &rhs, &PRIMES[..1], 13).unwrap_err();
        assert!(matches!(
            limited,
            DixonError::LiftBudget {
                last_verifier_capacity: Some((
                    13,
                    VerificationError::Arithmetic {
                        cause: IntegerError::Overflow,
                        ..
                    }
                )),
                ..
            }
        ));
        let solved = solve(&matrix, &rhs, &PRIMES[..1], 32).unwrap();
        assert!(solved.lift_steps > 13);
        for (solution, actual) in solved.solution.iter().zip(&rhs) {
            assert_eq!(solution[0].numerator, actual[0]);
            assert_eq!(solution[0].denominator, Int::one());
        }
    }
}
