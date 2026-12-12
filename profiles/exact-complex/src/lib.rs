#![no_std]
#![forbid(unsafe_code)]

//! Exact Gaussian rational matrices, witnesses and finite forms using the
//! bounded rational core. Variable-size storage is supplied by the caller.

pub mod certificates;
pub mod inertia;
pub mod laplace;
pub mod linear;
pub mod matrix;
pub mod poles;
pub mod signed_pick;

pub use riemann_encabulator::wide::{Rational128, Rational128Matrix, WideError};

/// A Gaussian rational with reduced, bounded rational components.
///
/// Checked operations can fail when an intermediate exceeds the rational
/// capacity, even if the final mathematical result would fit.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GaussianRational {
    real: Rational128,
    imaginary: Rational128,
}

impl GaussianRational {
    /// The additive identity.
    pub const ZERO: Self = Self::new(Rational128::ZERO, Rational128::ZERO);

    /// The multiplicative identity.
    pub const ONE: Self = Self::new(Rational128::ONE, Rational128::ZERO);

    /// The imaginary unit.
    pub const I: Self = Self::new(Rational128::ZERO, Rational128::ONE);

    /// Construct a Gaussian rational from its Cartesian components.
    pub const fn new(real: Rational128, imaginary: Rational128) -> Self {
        Self { real, imaginary }
    }

    /// Return the real component.
    pub const fn real(self) -> Rational128 {
        self.real
    }

    /// Return the imaginary component.
    pub const fn imaginary(self) -> Rational128 {
        self.imaginary
    }

    /// Return the exact complex conjugate.
    pub fn checked_conj(self) -> Result<Self, WideError> {
        Ok(Self::new(self.real, self.imaginary.checked_neg()?))
    }

    /// Return the additive inverse.
    pub fn checked_neg(self) -> Result<Self, WideError> {
        Ok(Self::new(
            self.real.checked_neg()?,
            self.imaginary.checked_neg()?,
        ))
    }

    /// Add two Gaussian rationals componentwise.
    pub fn checked_add(self, other: Self) -> Result<Self, WideError> {
        Ok(Self::new(
            self.real.checked_add(other.real)?,
            self.imaginary.checked_add(other.imaginary)?,
        ))
    }

    /// Subtract two Gaussian rationals componentwise.
    pub fn checked_sub(self, other: Self) -> Result<Self, WideError> {
        Ok(Self::new(
            self.real.checked_sub(other.real)?,
            self.imaginary.checked_sub(other.imaginary)?,
        ))
    }

    /// Multiply using the Cartesian product rule.
    pub fn checked_mul(self, other: Self) -> Result<Self, WideError> {
        let ac = self.real.checked_mul(other.real)?;
        if self.imaginary == Rational128::ZERO {
            return Ok(Self::new(ac, self.real.checked_mul(other.imaginary)?));
        }
        if other.imaginary == Rational128::ZERO {
            return Ok(Self::new(ac, self.imaginary.checked_mul(other.real)?));
        }
        let bd = self.imaginary.checked_mul(other.imaginary)?;
        let ad = self.real.checked_mul(other.imaginary)?;
        let bc = self.imaginary.checked_mul(other.real)?;
        Ok(Self::new(ac.checked_sub(bd)?, ad.checked_add(bc)?))
    }

    /// Return the exact squared modulus, `a² + b²`.
    pub fn checked_norm_squared(self) -> Result<Rational128, WideError> {
        self.real
            .checked_mul(self.real)?
            .checked_add(self.imaginary.checked_mul(self.imaginary)?)
    }

    /// Return the multiplicative inverse. Zero fails with division by zero.
    pub fn checked_recip(self) -> Result<Self, WideError> {
        Self::ONE.checked_div(self)
    }

    /// Divide by a nonzero Gaussian rational. Pure axis divisors do not
    /// require forming a squared modulus.
    pub fn checked_div(self, other: Self) -> Result<Self, WideError> {
        if other.imaginary == Rational128::ZERO {
            return Ok(Self::new(
                self.real.checked_div(other.real)?,
                self.imaginary.checked_div(other.real)?,
            ));
        }
        if other.real == Rational128::ZERO {
            return Ok(Self::new(
                self.imaginary.checked_div(other.imaginary)?,
                self.real.checked_div(other.imaginary)?.checked_neg()?,
            ));
        }

        let squared = other.checked_norm_squared()?;
        let ac = self.real.checked_mul(other.real)?;
        let bd = self.imaginary.checked_mul(other.imaginary)?;
        let ad = self.real.checked_mul(other.imaginary)?;
        let bc = self.imaginary.checked_mul(other.real)?;
        Ok(Self::new(
            ac.checked_add(bd)?.checked_div(squared)?,
            bc.checked_sub(ad)?.checked_div(squared)?,
        ))
    }
}

/// A borrowed square Gaussian rational matrix with verified Hermitian symmetry.
#[derive(Clone, Copy, Debug)]
pub struct HermitianMatrix<'a> {
    order: usize,
    entries: &'a [GaussianRational],
}

impl<'a> HermitianMatrix<'a> {
    /// Check the exact row-major shape, real diagonal and conjugate symmetry.
    pub fn new(order: usize, entries: &'a [GaussianRational]) -> Result<Self, WideError> {
        if order.checked_mul(order).ok_or(WideError::Overflow)? != entries.len() {
            return Err(WideError::DimensionMismatch);
        }

        for row in 0..order {
            if entries[row * order + row].imaginary != Rational128::ZERO {
                return Err(WideError::InvalidDomain);
            }
            for col in 0..row {
                let lower = entries[row * order + col];
                let upper = entries[col * order + row];
                if lower.real != upper.real
                    || lower.imaginary.denominator() != upper.imaginary.denominator()
                    || lower.imaginary.numerator().checked_neg()
                        != Some(upper.imaginary.numerator())
                {
                    return Err(WideError::InvalidDomain);
                }
            }
        }

        Ok(Self { order, entries })
    }

    /// Borrow the verified entries as a general complex matrix.
    pub const fn as_matrix(self) -> matrix::ComplexMatrix<'a> {
        matrix::ComplexMatrix::from_hermitian(self)
    }

    /// Return the complex matrix order.
    pub const fn order(self) -> usize {
        self.order
    }

    /// Return `(real_order, output_entries)` for the dense realification.
    pub fn realification_size(self) -> Result<(usize, usize), WideError> {
        let order = self.order.checked_mul(2).ok_or(WideError::Overflow)?;
        let entries = order.checked_mul(order).ok_or(WideError::Overflow)?;
        Ok((order, entries))
    }

    /// Write `[[A, -B], [B, A]]` for `H = A + iB` into exact-size row-major
    /// storage, in the coordinate order `[Re(z), Im(z)]`. Any error leaves
    /// the output untouched.
    pub fn realification_into(
        self,
        output: &mut [Rational128],
    ) -> Result<Rational128Matrix<'_>, WideError> {
        let (order, entries) = self.realification_size()?;
        if output.len() != entries {
            return Err(WideError::DimensionMismatch);
        }

        let n = self.order;
        for row in 0..n {
            let top = row * order;
            let bottom = (row + n) * order;
            for col in 0..n {
                let entry = self.entries[row * n + col];
                output[top + col] = entry.real;
                output[top + col + n] = self.entries[col * n + row].imaginary;
                output[bottom + col] = entry.imaginary;
                output[bottom + col + n] = entry.real;
            }
        }
        Rational128Matrix::new(order, order, output)
    }

    /// Check all four blocks of a supplied realification against this matrix.
    pub fn is_realification(self, candidate: Rational128Matrix<'_>) -> Result<bool, WideError> {
        let (order, _) = self.realification_size()?;
        if candidate.rows() != order || candidate.cols() != order {
            return Ok(false);
        }

        let n = self.order;
        for row in 0..n {
            for col in 0..n {
                let entry = self.entries[row * n + col];
                if candidate.get(row, col) != Some(entry.real)
                    || candidate.get(row + n, col + n) != Some(entry.real)
                    || candidate.get(row + n, col) != Some(entry.imaginary)
                    || candidate.get(row, col + n) != Some(entry.imaginary.checked_neg()?)
                {
                    return Ok(false);
                }
            }
        }
        Ok(true)
    }
}
