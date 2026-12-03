use crate::{gcd, require_modulus, IntegerMatrix, LatticeError, VerifiedSmith};

/// Canonical residues forming one coordinate of a modular solution family.
///
/// Every representative is of the form residue + step * index for
/// 0 <= index < count. In a verified family, step * count is the modulus.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct ModularCoordinate {
    /// Smallest nonnegative representative.
    pub residue: u128,
    /// Difference between consecutive representatives.
    pub step: u128,
    /// Number of representatives in this coordinate.
    pub count: u128,
}

/// Outcome of solving congruences in the verified Smith coordinates.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ModularSolve {
    /// The coordinate family was written.
    Solved,
    /// A row of the verified left transformation obstructs the congruence.
    Incompatible {
        /// Row of the verified left transformation.
        row: usize,
        /// Canonical transformed right-hand-side residue modulo the input modulus.
        transformed_rhs: u128,
        /// Factor of the input modulus dividing every matrix-column pairing.
        divisor: u128,
    },
}

/// Verify a modular inconsistency witness against the original system.
///
/// The divisor must be a nonunit factor of the specified modulus. Every
/// pairing of the witness with a matrix column must vanish modulo the
/// divisor, and the pairing with the RHS must be nonzero.
pub fn verify_modular_obstruction(
    matrix: IntegerMatrix<'_>,
    rhs: &[i128],
    modulus: u128,
    witness: &[i128],
    divisor: u128,
) -> Result<bool, LatticeError> {
    require_modulus(modulus)?;
    if rhs.len() != matrix.rows || witness.len() != matrix.rows {
        return Err(LatticeError::DimensionMismatch);
    }
    if divisor < 2 || modulus % divisor != 0 || modular_dot(witness, rhs, divisor) == 0 {
        return Ok(false);
    }
    for col in 0..matrix.cols {
        let value = witness.iter().enumerate().fold(0, |sum, (row, &weight)| {
            add_product(sum, weight, matrix.entry(row, col), divisor)
        });
        if value != 0 {
            return Ok(false);
        }
    }
    Ok(true)
}

impl VerifiedSmith<'_> {
    /// Write every factor of the modular kernel cardinality.
    ///
    /// The buffer has one entry per matrix column. The exact product may
    /// exceed the materialized cardinality limit even when every factor fits.
    pub fn modular_kernel_factors_into(
        self,
        modulus: u128,
        output: &mut [u128],
    ) -> Result<(), LatticeError> {
        require_modulus(modulus)?;
        if output.len() != self.right.cols {
            return Err(LatticeError::DimensionMismatch);
        }
        let (pivots, free) = output.split_at_mut(self.rank);
        for (factor, &value) in pivots.iter_mut().zip(self.diagonal) {
            *factor = gcd(value as u128, modulus);
        }
        free.fill(modulus);
        Ok(())
    }

    /// Construct all modular solutions in Smith coordinates.
    ///
    /// The output has one entry per matrix column. On success, the product
    /// of the coordinate families parametrizes every solution. Map a choice
    /// of Smith coordinates back with `lift_modular_coordinates_into`.
    /// On incompatibility, discard the output, which may be partly written.
    pub fn solve_modular_into(
        self,
        rhs: &[i128],
        modulus: u128,
        output: &mut [ModularCoordinate],
    ) -> Result<ModularSolve, LatticeError> {
        require_modulus(modulus)?;
        if rhs.len() != self.left.rows || output.len() != self.right.cols {
            return Err(LatticeError::DimensionMismatch);
        }
        let (pivots, free) = output.split_at_mut(self.rank);
        for (row, (&d, coordinate)) in self.diagonal.iter().zip(pivots).enumerate() {
            let value = modular_dot(self.left.row(row), rhs, modulus);
            let d = d as u128;
            let divisor = gcd(d, modulus);
            if value % divisor != 0 {
                return Ok(ModularSolve::Incompatible {
                    row,
                    transformed_rhs: value,
                    divisor,
                });
            }
            let step = modulus / divisor;
            let residue = if step == 1 {
                0
            } else {
                let unit = (d / divisor) % step;
                multiply_mod(inverse_unit_mod(unit, step), value / divisor, step)
            };
            *coordinate = ModularCoordinate {
                residue,
                step,
                count: divisor,
            };
        }
        for row in self.rank..self.left.rows {
            let value = modular_dot(self.left.row(row), rhs, modulus);
            if value != 0 {
                return Ok(ModularSolve::Incompatible {
                    row,
                    transformed_rhs: value,
                    divisor: modulus,
                });
            }
        }
        free.fill(ModularCoordinate {
            residue: 0,
            step: 1,
            count: modulus,
        });
        Ok(ModularSolve::Solved)
    }

    /// Lift canonical Smith coordinates to canonical original coordinates.
    ///
    /// Both vectors have one entry per matrix column. A noncanonical input
    /// residue returns false and leaves the output untouched. The function
    /// applies the coordinate map. Use the family to choose a solution.
    pub fn lift_modular_coordinates_into(
        self,
        coordinates: &[u128],
        modulus: u128,
        output: &mut [u128],
    ) -> Result<bool, LatticeError> {
        require_modulus(modulus)?;
        if coordinates.len() != self.right.cols || output.len() != self.right.rows {
            return Err(LatticeError::DimensionMismatch);
        }
        if coordinates.iter().any(|&value| value >= modulus) {
            return Ok(false);
        }
        for (row, value) in output.iter_mut().enumerate() {
            *value = self.right.row(row).iter().zip(coordinates).fold(
                0,
                |sum, (&weight, &coordinate)| {
                    add_mod(
                        sum,
                        multiply_mod(signed_residue(weight, modulus), coordinate, modulus),
                        modulus,
                    )
                },
            );
        }
        Ok(true)
    }
}

fn modular_dot(left: &[i128], right: &[i128], modulus: u128) -> u128 {
    left.iter()
        .zip(right)
        .fold(0, |sum, (&a, &b)| add_product(sum, a, b, modulus))
}

fn add_product(sum: u128, a: i128, b: i128, modulus: u128) -> u128 {
    let a = signed_residue(a, modulus);
    let b = signed_residue(b, modulus);
    add_mod(sum, multiply_mod(a, b, modulus), modulus)
}

fn signed_residue(value: i128, modulus: u128) -> u128 {
    let magnitude = value.unsigned_abs() % modulus;
    if value < 0 && magnitude != 0 {
        modulus - magnitude
    } else {
        magnitude
    }
}

fn add_mod(a: u128, b: u128, modulus: u128) -> u128 {
    if a >= modulus - b {
        a - (modulus - b)
    } else {
        a + b
    }
}

fn subtract_mod(a: u128, b: u128, modulus: u128) -> u128 {
    if a >= b {
        a - b
    } else {
        modulus - (b - a)
    }
}

fn multiply_mod(mut a: u128, mut b: u128, modulus: u128) -> u128 {
    if let Some(product) = a.checked_mul(b) {
        return product % modulus;
    }
    let mut product = 0;
    while b != 0 {
        if b & 1 != 0 {
            product = add_mod(product, a, modulus);
        }
        b >>= 1;
        a = add_mod(a, a, modulus);
    }
    product
}

// The caller has proved gcd(unit, modulus) = 1 by the diagonal reduction.
fn inverse_unit_mod(unit: u128, modulus: u128) -> u128 {
    let (mut old, mut current) = (modulus, unit);
    let (mut previous_coeff, mut coeff) = (0, 1);
    while current != 0 {
        let quotient = old / current;
        let term = multiply_mod(quotient % modulus, coeff, modulus);
        let next_coeff = subtract_mod(previous_coeff, term, modulus);
        (old, current) = (current, old % current);
        (previous_coeff, coeff) = (coeff, next_coeff);
    }
    previous_coeff
}
