//! Rank-one pinning of a weighted incidence pairing modulo `L^2`.
//!
//! Checks the finite-array criterion that forces two scalar assignments to be
//! proportional. Everything here is a sum over supplied arrays: no geometry,
//! no normal form, no factorization of `L`.
//!
//! # What is concluded
//!
//! Given two scalar assignments `a` and `b` on an index set, the conclusion is
//! that every two-by-two minor vanishes,
//!
//! ```text
//! a i * b j == a j * b i   for all i, j   (mod L)
//! ```
//!
//! which says the pair `(a, b)` spans at most a line. That is the pinning: a
//! generator extracted by [`SolutionModule::extract_primitive_into`] is then
//! unique up to a unit rather than one of many candidates, because the
//! projected span it generates is free of rank one.
//!
//! # The criterion
//!
//! Write `w` for the weights, `H` for the distinguished vector, `M i` for the
//! incidence array at index `i`, and
//!
//! ```text
//! against(i, x) = sum over t of  w t * M i t x * H t
//! entry(i, j, x, y) = sum over t of  w t * M i t x * M j t y
//! ```
//!
//! Five conditions are checked, in increasing cost:
//!
//! 1. **Even scalars.** `a` and `b` are unchanged by the index negation.
//! 2. **Scaled norm.** `sum over t of w t * H t * H t` is `L` times a unit of
//!    `Z/L^2Z`.
//! 3. **Row action.** Reducing modulo `L`, each `M i` carries the left vector
//!    to `a i` times `H`, and the right vector to `b i` times `H`.
//! 4. **Orthogonality.** `against(i, x) == 0` for every index and column.
//! 5. **Swap.** `entry(i, j, x, y) == entry(j, i, x, y)` for every pair of
//!    indices that is neither equal nor negated, and all columns.
//!
//! Conditions 2, 4 and 5 are the three pairing identities of the source: the
//! scaled norm, the annihilation of mixed terms, and the symmetry that makes
//! the cross terms cancel under interchange.
//!
//! # What this does and does not establish
//!
//! The criterion is checked, not derived. In the source these conditions come
//! from tangent planes on a quadric and the incidence identities that go with
//! them; a caller supplying `w`, `H`, `M` and the negation directly is
//! **asserting** them, not proving them. This checker confirms the identities
//! hold over `Z/L^2Z` for the arrays given. Their geometric provenance is the
//! caller's premise, in the same way that an inherited jet certificate takes
//! its source expansion as given.
//!
//! Because the conclusion follows from the conditions, a report of
//! [`RankOneVerdict::Inconsistent`] — conditions met but a minor nonzero —
//! cannot occur unless the criterion or this transcription of it is wrong. It
//! is reported rather than assumed away, and the replay pins that it never
//! occurs on data satisfying the conditions.

use crate::{
    gcd, require_modulus,
    residue_arithmetic::{add_mod, canonical, multiply_mod, sub_mod},
    LatticeError,
};

/// Largest row, column or index count accepted by the pinning checker.
pub const MAX_PINNING_DIMENSION: usize = 128;

/// Largest bounded residue multiplication count accepted by the pinning
/// checker.
///
/// The swap condition dominates at `rows * indices * (indices - 1) * cols *
/// (cols - 1)` products, which grows fast enough that an unbounded request is
/// never meaningful. A caller
/// wanting a larger certificate must split it. Compared against the bound of
/// [`rank_one_pinning_cost`], so an accepted shape cannot perform more
/// multiplications than this.
pub const MAX_PINNING_WORK: u64 = 1 << 24;

/// The shape of a pinning certificate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PinningShape {
    /// Rows of each incidence array, the summation index of every product.
    pub rows: usize,
    /// Columns of each incidence array, the coordinates acted on.
    pub cols: usize,
    /// Number of incidence arrays, indexed by the negation map.
    pub indices: usize,
}

/// Which condition of the criterion failed.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RankOnePremise {
    /// A scalar assignment is changed by the index negation.
    EvenScalars,
    /// The weighted self-product of the distinguished vector is not `L` times
    /// a unit.
    ScaledNorm,
    /// An incidence array does not carry a supplied vector to its scalar
    /// multiple of the distinguished vector modulo `L`.
    RowAction,
    /// A column product against the distinguished vector is nonzero.
    Orthogonality,
    /// A mixed product is not symmetric under interchanging two distinct,
    /// nonnegated indices.
    Swap,
}

/// Outcome of checking a pinning certificate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RankOneVerdict {
    /// Every condition holds, so the two scalar assignments span a line.
    Pinned,
    /// A condition does not hold. Nothing is concluded about the assignments.
    PremiseUnmet(RankOnePremise),
    /// Every condition holds but a minor is nonzero. See the module
    /// documentation: this is unreachable while the criterion is sound and
    /// faithfully transcribed, and is reported rather than assumed away.
    Inconsistent,
}

/// Upper bound on the residue multiplications a complete check of this shape
/// performs.
///
/// Four of the five terms are exact. Only the swap is loose: it skips the pairs
/// whose two indices are equal or negated, which the negation map decides and
/// the shape does not carry, so every unordered pair is charged.
///
/// Returns [`LatticeError::Capacity`] when any dimension exceeds
/// [`MAX_PINNING_DIMENSION`], when the count overflows, or when it exceeds
/// [`MAX_PINNING_WORK`].
pub fn rank_one_pinning_cost(shape: PinningShape) -> Result<u64, LatticeError> {
    let PinningShape {
        rows,
        cols,
        indices,
    } = shape;
    if rows > MAX_PINNING_DIMENSION
        || cols > MAX_PINNING_DIMENSION
        || indices > MAX_PINNING_DIMENSION
    {
        return Err(LatticeError::Capacity);
    }
    let (rows, cols, indices) = (rows as u64, cols as u64, indices as u64);
    // Norm, then the row action, then orthogonality, then the swap, then the
    // two-by-two minors of the conclusion.
    let norm = rows.checked_mul(2).ok_or(LatticeError::Capacity)?;
    // Each row action performs one multiplication per column and one more for
    // the expected value, and there are two of them. Charging `2 * cols` per
    // index and row instead both overstated it for wide shapes and understated
    // it at `cols == 0`, where the expected value is still computed: a
    // `(128, 0, 128)` certificate was charged 256 multiplications and performed
    // 65,792.
    let action = indices
        .checked_mul(rows)
        .and_then(|value| value.checked_mul(cols.checked_add(1)?))
        .and_then(|value| value.checked_mul(2))
        .ok_or(LatticeError::Capacity)?;
    let orthogonal = indices
        .checked_mul(cols)
        .and_then(|value| value.checked_mul(rows))
        .and_then(|value| value.checked_mul(2))
        .ok_or(LatticeError::Capacity)?;
    // The swap visits unordered index pairs and unordered column pairs, so
    // `indices * (indices - 1) / 2` pairs each cost `cols * (cols - 1) / 2`
    // comparisons of two sums of `rows` terms at two multiplications each. The
    // halves cancel against the four. Charging every ordered tuple instead
    // overstated it by `4 * cols / (cols - 1)`, which refused shapes whose work
    // fits: at `(17, 4, 124)` the ordered sweep was charged 16,797,818 against
    // the 3,180,138 the unordered one performs.
    let swap = indices
        .checked_mul(indices.saturating_sub(1))
        .and_then(|value| value.checked_mul(cols))
        .and_then(|value| value.checked_mul(cols.saturating_sub(1)))
        .and_then(|value| value.checked_mul(rows))
        .ok_or(LatticeError::Capacity)?;
    // The conclusion runs after every premise holds, so a complete check always
    // reaches it. Leaving it out let a shape pass the ceiling and then exceed
    // it: at `(17, 4, 124)` the other four terms sum to 16,767,066 and the
    // minors take the total to 16,797,818, past `MAX_PINNING_WORK`.
    let minor = indices
        .checked_mul(indices)
        .and_then(|value| value.checked_mul(2))
        .ok_or(LatticeError::Capacity)?;
    let total = norm
        .checked_add(action)
        .and_then(|value| value.checked_add(orthogonal))
        .and_then(|value| value.checked_add(swap))
        .and_then(|value| value.checked_add(minor))
        .ok_or(LatticeError::Capacity)?;
    if total > MAX_PINNING_WORK {
        return Err(LatticeError::Capacity);
    }
    Ok(total)
}

/// A weighted incidence pairing over `Z/L^2Z`, with its index negation.
///
/// Entries are reduced on read. `incidence` holds the arrays consecutively:
/// the entry at index `i`, row `t` and column `x` is at
/// `(i * rows + t) * cols + x`.
#[derive(Debug)]
pub struct RankOnePinning<'a> {
    modulus: u128,
    square: u128,
    shape: PinningShape,
    weight: &'a [u128],
    distinguished: &'a [u128],
    incidence: &'a [u128],
    negate: &'a [usize],
}

impl<'a> RankOnePinning<'a> {
    /// Validate the shape and the modulus before any arithmetic.
    ///
    /// The modulus must be at least two and its square must fit a `u128`, so
    /// this path stops at `L < 2^64` where the elimination accepts any
    /// `u128` modulus. The squared ring is what the criterion lives in; the
    /// limit is the representation's, not the criterion's.
    ///
    /// `negate` maps each index to its negation. No law is imposed on it: the
    /// criterion uses it only to say which index pairs are exempt from the
    /// swap condition and which scalars must agree, so it is checked as
    /// supplied.
    pub fn new(
        modulus: u128,
        shape: PinningShape,
        weight: &'a [u128],
        distinguished: &'a [u128],
        incidence: &'a [u128],
        negate: &'a [usize],
    ) -> Result<Self, LatticeError> {
        require_modulus(modulus)?;
        rank_one_pinning_cost(shape)?;
        let square = modulus.checked_mul(modulus).ok_or(LatticeError::Capacity)?;
        let expected = shape
            .indices
            .checked_mul(shape.rows)
            .and_then(|value| value.checked_mul(shape.cols))
            .ok_or(LatticeError::Capacity)?;
        if weight.len() != shape.rows
            || distinguished.len() != shape.rows
            || incidence.len() != expected
            || negate.len() != shape.indices
        {
            return Err(LatticeError::DimensionMismatch);
        }
        if negate.iter().any(|&index| index >= shape.indices) {
            return Err(LatticeError::DimensionMismatch);
        }
        Ok(Self {
            modulus,
            square,
            shape,
            weight,
            distinguished,
            incidence,
            negate,
        })
    }

    /// The modulus `L`. The criterion itself lives modulo `L * L`.
    pub fn modulus(&self) -> u128 {
        self.modulus
    }

    /// The shape of the supplied arrays.
    pub fn shape(&self) -> PinningShape {
        self.shape
    }

    fn weight_at(&self, row: usize) -> u128 {
        canonical(self.weight[row], self.square)
    }

    fn distinguished_at(&self, row: usize) -> u128 {
        canonical(self.distinguished[row], self.square)
    }

    fn incidence_at(&self, index: usize, row: usize, column: usize) -> u128 {
        let offset = (index * self.shape.rows + row) * self.shape.cols + column;
        canonical(self.incidence[offset], self.square)
    }

    /// `sum over t of w t * M i t x * H t`, modulo `L * L`.
    fn against(&self, index: usize, column: usize) -> u128 {
        let mut total = 0;
        for row in 0..self.shape.rows {
            let scaled = multiply_mod(
                self.weight_at(row),
                self.incidence_at(index, row, column),
                self.square,
            );
            total = add_mod(
                total,
                multiply_mod(scaled, self.distinguished_at(row), self.square),
                self.square,
            );
        }
        total
    }

    /// `sum over t of w t * M i t x * M j t y`, modulo `L * L`.
    fn entry(&self, left: usize, right: usize, column: usize, other: usize) -> u128 {
        let mut total = 0;
        for row in 0..self.shape.rows {
            let scaled = multiply_mod(
                self.weight_at(row),
                self.incidence_at(left, row, column),
                self.square,
            );
            total = add_mod(
                total,
                multiply_mod(scaled, self.incidence_at(right, row, other), self.square),
                self.square,
            );
        }
        total
    }

    /// Is the weighted self-product of the distinguished vector `L` times a
    /// unit of `Z/L^2Z`?
    fn scaled_norm_holds(&self) -> bool {
        let mut total = 0;
        for row in 0..self.shape.rows {
            let weighted =
                multiply_mod(self.weight_at(row), self.distinguished_at(row), self.square);
            total = add_mod(
                total,
                multiply_mod(weighted, self.distinguished_at(row), self.square),
                self.square,
            );
        }
        // `total == L * v` with `v` a unit exactly when L divides it and the
        // quotient, which determines `v` modulo L, is coprime to L.
        total % self.modulus == 0 && gcd(total / self.modulus, self.modulus) == 1
    }

    /// Does `M i` carry `vector` to `scalar i` times the distinguished vector,
    /// modulo `L`?
    ///
    /// `vector` has one entry per column and `scalars` one per index; both are
    /// checked against the declared shape by [`RankOnePinning::check`], the
    /// only caller.
    fn row_action_holds(&self, vector: &[u128], scalars: &[u128]) -> bool {
        for (index, &assigned) in scalars.iter().enumerate() {
            let scalar = canonical(assigned, self.modulus);
            for row in 0..self.shape.rows {
                let mut total = 0;
                for (column, &coordinate) in vector.iter().enumerate() {
                    let entry = self.incidence_at(index, row, column) % self.modulus;
                    let scaled =
                        multiply_mod(entry, canonical(coordinate, self.modulus), self.modulus);
                    total = add_mod(total, scaled, self.modulus);
                }
                let expected = multiply_mod(
                    scalar,
                    self.distinguished_at(row) % self.modulus,
                    self.modulus,
                );
                if total != expected {
                    return false;
                }
            }
        }
        true
    }

    /// Check the criterion against two scalar assignments and their vectors.
    ///
    /// `first` and `second` hold one scalar per index, `left` and `right` one
    /// entry per column, all modulo `L` and reduced on read. Needs no
    /// workspace.
    ///
    /// Returns [`LatticeError::DimensionMismatch`] when any length disagrees
    /// with the declared shape.
    pub fn check(
        &self,
        first: &[u128],
        second: &[u128],
        left: &[u128],
        right: &[u128],
    ) -> Result<RankOneVerdict, LatticeError> {
        if first.len() != self.shape.indices || second.len() != self.shape.indices {
            return Err(LatticeError::DimensionMismatch);
        }
        if left.len() != self.shape.cols || right.len() != self.shape.cols {
            return Err(LatticeError::DimensionMismatch);
        }

        // 1. The scalar assignments are even under the index negation.
        for index in 0..self.shape.indices {
            let negated = self.negate[index];
            if canonical(first[index], self.modulus) != canonical(first[negated], self.modulus)
                || canonical(second[index], self.modulus)
                    != canonical(second[negated], self.modulus)
            {
                return Ok(RankOneVerdict::PremiseUnmet(RankOnePremise::EvenScalars));
            }
        }

        // 2. The scaled norm.
        if !self.scaled_norm_holds() {
            return Ok(RankOneVerdict::PremiseUnmet(RankOnePremise::ScaledNorm));
        }

        // 3. Each array acts on each vector by its scalar.
        if !self.row_action_holds(left, first) || !self.row_action_holds(right, second) {
            return Ok(RankOneVerdict::PremiseUnmet(RankOnePremise::RowAction));
        }

        // 4. Mixed terms against the distinguished vector vanish.
        for index in 0..self.shape.indices {
            for column in 0..self.shape.cols {
                if self.against(index, column) != 0 {
                    return Ok(RankOneVerdict::PremiseUnmet(RankOnePremise::Orthogonality));
                }
            }
        }

        // 5. Mixed products are symmetric on distinct, nonnegated pairs. Equal
        //    and negated pairs are exempt: the criterion does not ask for them
        //    and the conclusion there comes from the evenness above.
        //
        //    Only unordered pairs are visited, on the indices and on the
        //    columns alike. `entry(i, j, x, y)` and `entry(j, i, y, x)` are the
        //    same sum with the two factors of each term written the other way
        //    round, so they are equal for every input. The criterion's
        //    equality at `(i, j, x, y)` is therefore the same equality as at
        //    `(j, i, x, y)` and as at `(i, j, y, x)`, and at `x == y` it is
        //    trivially true. Visiting every ordered tuple checked each real
        //    equality `4 * cols / (cols - 1)` times over.
        //
        //    An index pair is exempt only when *both* orientations are. No law
        //    is imposed on `negate`, so it need not be an involution, and under
        //    a map that is not one `(i, j)` can be exempt while `(j, i)` is
        //    not. The equality is still asked for then, because the ordered
        //    sweep asked for it through the orientation that is not exempt.
        for left_index in 0..self.shape.indices {
            for right_index in (left_index + 1)..self.shape.indices {
                if left_index == self.negate[right_index] && right_index == self.negate[left_index]
                {
                    continue;
                }
                for column in 0..self.shape.cols {
                    for other in (column + 1)..self.shape.cols {
                        if self.entry(left_index, right_index, column, other)
                            != self.entry(left_index, right_index, other, column)
                        {
                            return Ok(RankOneVerdict::PremiseUnmet(RankOnePremise::Swap));
                        }
                    }
                }
            }
        }

        // The conclusion. Every two-by-two minor of the pair must vanish.
        for i in 0..self.shape.indices {
            for j in 0..self.shape.indices {
                let left_minor = multiply_mod(
                    canonical(first[i], self.modulus),
                    canonical(second[j], self.modulus),
                    self.modulus,
                );
                let right_minor = multiply_mod(
                    canonical(first[j], self.modulus),
                    canonical(second[i], self.modulus),
                    self.modulus,
                );
                if sub_mod(left_minor, right_minor, self.modulus) != 0 {
                    return Ok(RankOneVerdict::Inconsistent);
                }
            }
        }
        Ok(RankOneVerdict::Pinned)
    }
}
