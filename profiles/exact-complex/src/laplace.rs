//! Exact Gram entries for finite confluent Laplace nodes.

use crate::{
    matrix::product, poles::checked_power, GaussianRational as G, HermitianMatrix,
    Rational128 as Q, WideError,
};

/// A distinct right-half-plane node and the number of powers at that node.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct LaplaceNode {
    pub frequency: G,
    pub multiplicity: usize,
}

/// The exact basis convention for powers multiplying the exponential.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LaplaceBasis {
    /// Each function is `t^k exp(-z*t)`.
    Monomial,
    /// Each function is `t^k exp(-z*t)/k!`.
    FactorialNormalized,
}

/// A finite list of distinct complex nodes of positive real part, expanded
/// in input order and ascending powers from zero at each node.
#[derive(Clone, Copy, Debug)]
pub struct LaplaceNodes<'a> {
    nodes: &'a [LaplaceNode],
    order: usize,
}

impl<'a> LaplaceNodes<'a> {
    /// Check distinctness, positive real parts, and nonzero multiplicities.
    pub fn new(nodes: &'a [LaplaceNode]) -> Result<Self, WideError> {
        let mut order = 0usize;
        for (index, node) in nodes.iter().enumerate() {
            if node.multiplicity == 0
                || node.frequency.real() <= Q::ZERO
                || nodes[..index]
                    .iter()
                    .any(|prior| prior.frequency == node.frequency)
            {
                return Err(WideError::InvalidDomain);
            }
            order = order
                .checked_add(node.multiplicity)
                .ok_or(WideError::Overflow)?;
        }
        Ok(Self { nodes, order })
    }

    /// Return the expanded Gram order.
    pub const fn order(self) -> usize {
        self.order
    }

    fn expanded(self) -> impl Iterator<Item = (G, usize)> + 'a {
        self.nodes
            .iter()
            .flat_map(|node| (0..node.multiplicity).map(move |power| (node.frequency, power)))
    }

    /// Write every entry of the Hermitian Gram in exact-size row-major storage.
    /// Discard output on arithmetic error.
    pub fn gram_into(
        self,
        convention: LaplaceBasis,
        out: &mut [G],
    ) -> Result<HermitianMatrix<'_>, WideError> {
        if out.len() != product(self.order, self.order)? {
            return Err(WideError::DimensionMismatch);
        }
        for (left, a) in self.expanded().enumerate() {
            for (right, b) in self.expanded().enumerate().skip(left) {
                let value = entry(a, b, convention)?;
                out[left * self.order + right] = value;
                out[right * self.order + left] = value.checked_conj()?;
            }
        }
        HermitianMatrix::new(self.order, out)
    }

    /// Evaluate the grouped confluent Cauchy determinant in exact rationals.
    /// The diagonal denominator factors are `(2 Re(z_i))^(m_i^2)`.
    /// An unordered cross pair contributes the ratio
    /// `(|z_i-z_j|^2 / |z_i+conj(z_j)|^2)^(m_i*m_j)`.
    /// For the monomial basis, multiply by every `(k!)^2`.
    pub fn determinant(self, convention: LaplaceBasis) -> Result<Q, WideError> {
        let mut determinant = Q::ONE;
        for (index, node) in self.nodes.iter().enumerate() {
            let m = node.multiplicity;
            let twice_real = node.frequency.real().checked_add(node.frequency.real())?;
            determinant = determinant
                .checked_mul(power_q(Q::ONE.checked_div(twice_real)?, product(m, m)?)?)?;
            if convention == LaplaceBasis::Monomial {
                let mut factorial = Q::ONE;
                for k in 2..m {
                    factorial = factorial.checked_mul(integer(k)?)?;
                    determinant = determinant.checked_mul(factorial)?.checked_mul(factorial)?;
                }
            }
            for other in &self.nodes[..index] {
                let difference = node.frequency.checked_sub(other.frequency)?;
                let sum = node
                    .frequency
                    .checked_add(other.frequency.checked_conj()?)?;
                let ratio = difference
                    .checked_norm_squared()?
                    .checked_div(sum.checked_norm_squared()?)?;
                determinant =
                    determinant.checked_mul(power_q(ratio, product(m, other.multiplicity)?)?)?;
            }
        }
        Ok(determinant)
    }

    /// Verify the supplied Gram against the complete node inventory and basis.
    pub fn check_gram(
        self,
        convention: LaplaceBasis,
        candidate: HermitianMatrix<'_>,
    ) -> Result<bool, WideError> {
        if candidate.order() != self.order {
            return Ok(false);
        }
        let matrix = candidate.as_matrix();
        for (left, a) in self.expanded().enumerate() {
            for (right, b) in self.expanded().enumerate().skip(left) {
                if matrix.entry(left, right) != entry(a, b, convention)? {
                    return Ok(false);
                }
            }
        }
        Ok(true)
    }
}

fn power_q(value: Q, exponent: usize) -> Result<Q, WideError> {
    Ok(checked_power(G::new(value, Q::ZERO), exponent)?.real())
}

fn integer(value: usize) -> Result<Q, WideError> {
    Ok(Q::from_i128(
        i128::try_from(value).map_err(|_| WideError::Overflow)?,
    ))
}

fn entry(
    (left, k): (G, usize),
    (right, l): (G, usize),
    convention: LaplaceBasis,
) -> Result<G, WideError> {
    let degree = k.checked_add(l).ok_or(WideError::Overflow)?;
    let power = degree.checked_add(1).ok_or(WideError::Overflow)?;
    let inverse = left.checked_conj()?.checked_add(right)?.checked_recip()?;
    let scale = match convention {
        LaplaceBasis::Monomial => {
            (2..=degree).try_fold(Q::ONE, |value, factor| value.checked_mul(integer(factor)?))?
        }
        LaplaceBasis::FactorialNormalized => {
            let terms = k.min(l);
            (1..=terms).try_fold(Q::ONE, |value, factor| {
                value
                    .checked_mul(integer(degree - factor + 1)?)?
                    .checked_div(integer(factor)?)
            })?
        }
    };
    checked_power(inverse, power)?.checked_mul(G::new(scale, Q::ZERO))
}
