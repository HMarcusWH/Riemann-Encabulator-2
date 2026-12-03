//! Finite product masks, signed alias decomposition, and corner compensation.

use crate::{
    moment_kernel::{check_kernel_error, polynomial_kernel_energy},
    wide::{Rational128, Rational128Matrix, WideError},
};

/// Disjoint inclusive cutoffs for the low-product and corner regions.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ProductCutoffs {
    low_max: u128,
    corner_min: u128,
}

impl ProductCutoffs {
    /// Products at most `low_max` are low and products at least `corner_min`
    /// are in the corner. The balanced region is strictly between them.
    /// Require `low_max < corner_min`. Any region can be empty.
    pub fn new(low_max: u128, corner_min: u128) -> Result<Self, WideError> {
        if low_max >= corner_min {
            return Err(WideError::InvalidDomain);
        }
        Ok(Self {
            low_max,
            corner_min,
        })
    }

    fn region(self, product: u128) -> usize {
        if product <= self.low_max {
            0
        } else if product >= self.corner_min {
            2
        } else {
            1
        }
    }
}

/// Values of the three signed quadratics over one product region.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ProductRegionTerms {
    /// Number of ordered pairs in the region, including zero-weight pairs.
    pub pair_count: usize,
    /// The complete kernel on the region.
    pub full: Rational128,
    /// The alias on the region.
    pub alias: Rational128,
    /// The contribution of the rank-one term restricted to the region.
    pub rank_one: Rational128,
}

impl ProductRegionTerms {
    const ZERO: Self = Self {
        pair_count: 0,
        full: Rational128::ZERO,
        alias: Rational128::ZERO,
        rank_one: Rational128::ZERO,
    };

    fn add(
        &mut self,
        full: Rational128,
        alias: Rational128,
        rank_one: Rational128,
    ) -> Result<(), WideError> {
        self.pair_count = self.pair_count.checked_add(1).ok_or(WideError::Overflow)?;
        self.full = self.full.checked_add(full)?;
        self.alias = self.alias.checked_add(alias)?;
        self.rank_one = self.rank_one.checked_add(rank_one)?;
        Ok(())
    }
}

/// Complete finite quadratic and signed contributions.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ProductKernelLedger {
    /// The quadratic of the complete supplied kernel.
    pub full_energy: Rational128,
    /// The nonnegative factorized contribution `c * (u^T v)^2`.
    pub rank_one: Rational128,
    /// Sum over diagonal alias entries with their signed weights.
    pub alias_diagonal: Rational128,
    /// Sum over all ordered off-diagonal alias entries.
    pub alias_off_diagonal: Rational128,
    /// Region with included products at most the lower cutoff.
    pub low: ProductRegionTerms,
    /// Region with products strictly between the two cutoffs.
    pub balanced: ProductRegionTerms,
    /// Region with included products at least the corner cutoff.
    pub corner: ProductRegionTerms,
    /// The negative of the corner rank-one contribution. Adding it to
    /// the complete corner gives the signed corner alias.
    pub corner_compensation: Rational128,
}

/// A checked decomposition bound to its exact alias matrix and signed weights.
#[derive(Clone, Copy, Debug)]
pub struct VerifiedProductKernel<'a> {
    ledger: ProductKernelLedger,
    alias: Rational128Matrix<'a>,
    weights: &'a [Rational128],
}

/// Verified approximation of the whole signed quadratic by alias moments.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CompensatedPolynomialEnergy {
    /// The supplied polynomial's compressed alias energy.
    pub polynomial_alias: Rational128,
    /// The exact factorized rank-one term plus the polynomial alias energy.
    pub approximate_full: Rational128,
    /// The finite-grid upper bound on the absolute error of `approximate_full`.
    pub error_bound: Rational128,
}

impl VerifiedProductKernel<'_> {
    /// Return the exact ledger of previously checked energy terms.
    pub const fn ledger(&self) -> ProductKernelLedger {
        self.ledger
    }

    /// Approximate the complete alias with a supplied product polynomial.
    ///
    /// The method checks the uniform error pointwise across the same
    /// alias grid and adds the exact rank-one component to the compressed
    /// polynomial energy. All three alias regions, including the corner,
    /// are covered by the check. A violating point returns `Ok(None)`.
    /// Exactly one scratch slot per ascending-degree coefficient is
    /// required. Node or scratch shape errors leave the scratch untouched.
    /// The underlying moment and grid routines govern arithmetic failures.
    pub fn check_alias_polynomial(
        &self,
        nodes: &[Rational128],
        coefficients: &[Rational128],
        delta: Rational128,
        moments: &mut [Rational128],
    ) -> Result<Option<CompensatedPolynomialEnergy>, WideError> {
        if nodes.len() != self.weights.len() || moments.len() != coefficients.len() {
            return Err(WideError::DimensionMismatch);
        }
        let Some(error_bound) =
            check_kernel_error(nodes, self.weights, coefficients, self.alias, delta)?
        else {
            return Ok(None);
        };
        let polynomial_alias =
            polynomial_kernel_energy(nodes, self.weights, coefficients, moments)?;
        let approximate_full = self.ledger.rank_one.checked_add(polynomial_alias)?;
        Ok(Some(CompensatedPolynomialEnergy {
            polynomial_alias,
            approximate_full,
            error_bound,
        }))
    }
}

/// Check the exact decomposition `K = c * u u^T + R` of a supplied grid.
///
/// The positive integer labels must increase strictly. Both matrices
/// must be square with the common order of labels, signed weights and
/// the rank-one vector. The supplied scalar coefficient is nonnegative.
/// Each integer product of labels must fit `u128`. All ordered grid
/// entries are checked and assigned to exactly one product region.
/// A violating entry returns `Ok(None)`. Empty inputs give a zero ledger.
///
/// The direct full quadratic, signed diagonal/off-diagonal alias totals
/// and full/alias/compensation totals by region are cross-checked before
/// returning the ledger. Work is O(N² + N) exact checked operations
/// with constant auxiliary storage. Arithmetic overflow returns an error.
pub fn check_hankel_decomposition<'a>(
    labels: &[u128],
    weights: &'a [Rational128],
    rank_vector: &[Rational128],
    rank_coefficient: Rational128,
    full: Rational128Matrix<'_>,
    alias: Rational128Matrix<'a>,
    cutoffs: ProductCutoffs,
) -> Result<Option<VerifiedProductKernel<'a>>, WideError> {
    let order = labels.len();
    if weights.len() != order
        || rank_vector.len() != order
        || (full.rows(), full.cols()) != (order, order)
        || (alias.rows(), alias.cols()) != (order, order)
    {
        return Err(WideError::DimensionMismatch);
    }
    if rank_coefficient < Rational128::ZERO
        || labels.first() == Some(&0)
        || labels.windows(2).any(|pair| pair[0] >= pair[1])
    {
        return Err(WideError::InvalidDomain);
    }
    if let Some(&maximum) = labels.last() {
        maximum.checked_mul(maximum).ok_or(WideError::Overflow)?;
    }

    let mut total = Rational128::ZERO;
    let mut alias_diagonal = Rational128::ZERO;
    let mut alias_off_diagonal = Rational128::ZERO;
    let mut regions = [ProductRegionTerms::ZERO; 3];
    for (i, &left) in labels.iter().enumerate() {
        for (j, &right) in labels.iter().enumerate() {
            let full_entry = full.get(i, j).ok_or(WideError::DimensionMismatch)?;
            let alias_entry = alias.get(i, j).ok_or(WideError::DimensionMismatch)?;
            let rank_entry = rank_coefficient
                .checked_mul(rank_vector[i])?
                .checked_mul(rank_vector[j])?;
            if full_entry != rank_entry.checked_add(alias_entry)? {
                return Ok(None);
            }

            let full_term = weighted_entry(full_entry, weights[i], weights[j])?;
            let alias_term = weighted_entry(alias_entry, weights[i], weights[j])?;
            let rank_term = weighted_entry(rank_entry, weights[i], weights[j])?;
            total = total.checked_add(full_term)?;
            if i == j {
                alias_diagonal = alias_diagonal.checked_add(alias_term)?;
            } else {
                alias_off_diagonal = alias_off_diagonal.checked_add(alias_term)?;
            }
            // The product bound was checked for the largest label.
            regions[cutoffs.region(left * right)].add(full_term, alias_term, rank_term)?;
        }
    }

    let rank_one = factored_rank_one(weights, rank_vector, rank_coefficient)?;
    let [low, balanced, corner] = regions;
    let corner_compensation = corner.rank_one.checked_neg()?;
    let direct_alias = alias_diagonal.checked_add(alias_off_diagonal)?;
    if total != rank_one.checked_add(direct_alias)?
        || total
            != low
                .full
                .checked_add(balanced.full)?
                .checked_add(corner.full)?
        || direct_alias
            != low
                .alias
                .checked_add(balanced.alias)?
                .checked_add(corner.alias)?
        || rank_one
            != low
                .rank_one
                .checked_add(balanced.rank_one)?
                .checked_add(corner.rank_one)?
        || corner.alias != corner.full.checked_add(corner_compensation)?
    {
        return Ok(None);
    }

    Ok(Some(VerifiedProductKernel {
        ledger: ProductKernelLedger {
            full_energy: total,
            rank_one,
            alias_diagonal,
            alias_off_diagonal,
            low,
            balanced,
            corner,
            corner_compensation,
        },
        alias,
        weights,
    }))
}

fn weighted_entry(
    entry: Rational128,
    left: Rational128,
    right: Rational128,
) -> Result<Rational128, WideError> {
    entry.checked_mul(left)?.checked_mul(right)
}

fn factored_rank_one(
    weights: &[Rational128],
    rank_vector: &[Rational128],
    coefficient: Rational128,
) -> Result<Rational128, WideError> {
    if coefficient == Rational128::ZERO {
        return Ok(Rational128::ZERO);
    }
    let mut dot = Rational128::ZERO;
    for (&weight, &component) in weights.iter().zip(rank_vector) {
        dot = dot.checked_add(weight.checked_mul(component)?)?;
    }
    coefficient.checked_mul(dot)?.checked_mul(dot)
}
