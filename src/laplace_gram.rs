//! Confluent Laplace Gram forms for positive rational nodes.

use crate::{
    solve::check_solution,
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

/// Distinct positive rational nodes and their positive multiplicities.
pub struct LaplaceNodes<'a> {
    nodes: &'a [Rational128],
    multiplicities: &'a [usize],
    order: usize,
}

impl<'a> LaplaceNodes<'a> {
    /// Validate the complete grouped family. The empty family has order zero.
    pub fn new(nodes: &'a [Rational128], multiplicities: &'a [usize]) -> Result<Self, WideError> {
        if nodes.len() != multiplicities.len() {
            return Err(WideError::DimensionMismatch);
        }
        let mut order = 0usize;
        for (i, (&node, &count)) in nodes.iter().zip(multiplicities).enumerate() {
            if node <= Q::ZERO || count == 0 || nodes[..i].contains(&node) {
                return Err(WideError::InvalidDomain);
            }
            order = order.checked_add(count).ok_or(WideError::Overflow)?;
        }
        Ok(Self {
            nodes,
            multiplicities,
            order,
        })
    }

    /// The number of grouped jet slots, including all multiplicities.
    pub const fn order(&self) -> usize {
        self.order
    }
}

/// Coordinate sign convention for real grouped Laplace jets.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Convention {
    /// Use the real basis `t^k exp(-node*t)`.
    PowerBasis,
    /// Use ordinary derivatives and the sign `(-1)^k` in jet slot k.
    OrdinaryDerivatives,
}

fn signed(value: Q, i: usize, j: usize, convention: Convention) -> Result<Q, WideError> {
    if convention == Convention::OrdinaryDerivatives && i % 2 != j % 2 {
        value.checked_neg()
    } else {
        Ok(value)
    }
}

/// Build the complete row-major Gram matrix. Consecutive moments share
/// the recurrence `M_(k+1)=M_k*(k+1)/(node_i+node_j)`.
/// Discard the buffer after a late failure.
pub fn laplace_gram_into(
    family: &LaplaceNodes<'_>,
    convention: Convention,
    out: &mut [Rational128],
) -> Result<(), WideError> {
    let n = family.order();
    if out.len() != n.checked_mul(n).ok_or(WideError::Overflow)? {
        return Err(WideError::DimensionMismatch);
    }
    let mut left = 0;
    for (i, (&x, &m)) in family.nodes.iter().zip(family.multiplicities).enumerate() {
        let mut right = left;
        for (&y, &l) in family.nodes[i..].iter().zip(&family.multiplicities[i..]) {
            let denominator = x.checked_add(y)?;
            let mut first = Q::ONE.checked_div(denominator)?;
            for k in 0..m {
                let mut value = first;
                for j in 0..l {
                    let entry = signed(value, k, j, convention)?;
                    out[(left + k) * n + right + j] = entry;
                    out[(right + j) * n + left + k] = entry;
                    if j + 1 < l {
                        value = value.checked_mul(
                            Q::from_i128((k + j + 1) as i128).checked_div(denominator)?,
                        )?;
                    }
                }
                if k + 1 < m {
                    first = first
                        .checked_mul(Q::from_i128((k + 1) as i128).checked_div(denominator)?)?;
                }
            }
            right += l;
        }
        left += m;
    }
    Ok(())
}

fn power(mut base: Q, mut exponent: usize) -> Result<Q, WideError> {
    let mut result = Q::ONE;
    while exponent > 0 {
        if exponent % 2 == 1 {
            result = result.checked_mul(base)?;
        }
        exponent /= 2;
        if exponent > 0 {
            base = base.checked_mul(base)?;
        }
    }
    Ok(result)
}

/// Check every original Gram entry by the closed factorial formula,
/// including both triangles. The construction recurrence is independent of
/// this checker. Factorial ratios use descending factor order. A fixed-size
/// cache reuses the most common combined orders within each node pair.
pub fn check_laplace_gram(
    family: &LaplaceNodes<'_>,
    convention: Convention,
    gram: Rational128Matrix<'_>,
) -> Result<bool, WideError> {
    let n = family.order();
    if gram.rows() != n || gram.cols() != n || !gram.is_symmetric() {
        return Ok(false);
    }
    let mut left = 0;
    for (i, (&x, &m)) in family.nodes.iter().zip(family.multiplicities).enumerate() {
        let mut right = left;
        for (&y, &l) in family.nodes[i..].iter().zip(&family.multiplicities[i..]) {
            let denominator = x.checked_add(y)?;
            let mut ratios = [None; 31];
            for k in 0..m {
                for j in 0..l {
                    let degree = k + j;
                    let fraction = if let Some(value) = ratios.get(degree).copied().flatten() {
                        value
                    } else {
                        let value = (1..=degree).rev().try_fold(
                            Q::ONE.checked_div(denominator)?,
                            |value, k| {
                                value.checked_mul(Q::from_i128(k as i128).checked_div(denominator)?)
                            },
                        )?;
                        if let Some(slot) = ratios.get_mut(degree) {
                            *slot = Some(value);
                        }
                        value
                    };
                    if gram.get(left + k, right + j) != Some(signed(fraction, k, j, convention)?) {
                        return Ok(false);
                    }
                }
            }
            right += l;
        }
        left += m;
    }
    Ok(true)
}

/// Evaluate the exact grouped confluent Laplace Gram determinant.
/// Both coordinate conventions give the same determinant. Returns one for
/// the empty family and fails if any exact intermediate exceeds capacity.
pub fn confluent_laplace_determinant(family: &LaplaceNodes<'_>) -> Result<Rational128, WideError> {
    let mut determinant = Q::ONE;
    for (i, (&x, &m)) in family.nodes.iter().zip(family.multiplicities).enumerate() {
        let diagonal = x.checked_add(x)?;
        let mut factor = Q::ONE.checked_div(diagonal)?;
        for k in 0..m {
            determinant = determinant.checked_mul(factor)?;
            if k + 1 < m {
                let ratio = Q::from_i128((k + 1) as i128).checked_div(diagonal)?;
                factor = factor.checked_mul(ratio)?.checked_mul(ratio)?;
            }
        }
        for (&y, &l) in family.nodes[..i].iter().zip(family.multiplicities) {
            let ratio = x.checked_sub(y)?.checked_div(x.checked_add(y)?)?;
            let square = ratio.checked_mul(ratio)?;
            determinant = determinant.checked_mul(power(power(square, m)?, l)?)?;
        }
    }
    Ok(determinant)
}

/// Exact projection expense and compatible target innovation, after checking
/// the whole supplied Gram, target border and original response equation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct LaplaceInnovation {
    pub projected_energy: Rational128,
    pub residual_energy: Rational128,
}

/// Verify the bordered target `[G,b;báµ€,q]` and supplied response `Gx=b`.
/// The positive-node Gram is strictly positive by the exact determinant and
/// basis independence. The verified response yields a Schur congruence, so a
/// negative residual rejects the target Gram. Output applies to the actual
/// supplied matrix and the declared coordinate convention.
pub fn check_laplace_innovation(
    family: &LaplaceNodes<'_>,
    convention: Convention,
    gram: Rational128Matrix<'_>,
    bordered: Rational128Matrix<'_>,
    coupling: &[Rational128],
    response: &[Rational128],
) -> Result<Option<LaplaceInnovation>, WideError> {
    let n = family.order();
    let size = n.checked_add(1).ok_or(WideError::Overflow)?;
    if bordered.rows() != size
        || bordered.cols() != size
        || coupling.len() != n
        || response.len() != n
    {
        return Err(WideError::DimensionMismatch);
    }
    if !check_laplace_gram(family, convention, gram)? {
        return Ok(None);
    }
    for (i, &v) in coupling.iter().enumerate() {
        if bordered.get(i, n) != Some(v)
            || bordered.get(n, i) != Some(v)
            || (0..n).any(|j| bordered.get(i, j) != gram.get(i, j))
        {
            return Ok(None);
        }
    }
    // With prechecked dimensions this verifier returns only arithmetic
    // failures or the exact original equality result.
    let compatible = check_solution(gram, coupling, response).map_err(|error| {
        if let crate::solve::SolveError::Arithmetic(reason) = error {
            reason
        } else {
            WideError::InvalidDomain
        }
    })?;
    if !compatible {
        return Ok(None);
    }
    let projected_energy = coupling
        .iter()
        .zip(response)
        .try_fold(Q::ZERO, |sum, (&b, &x)| sum.checked_add(b.checked_mul(x)?))?;
    let residual_energy = bordered
        .get(n, n)
        .ok_or(WideError::DimensionMismatch)?
        .checked_sub(projected_energy)?;
    if residual_energy < Q::ZERO {
        return Ok(None);
    }
    Ok(Some(LaplaceInnovation {
        projected_energy,
        residual_energy,
    }))
}
