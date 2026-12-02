//! Exact Euclidean Gram witnesses for supplied signed rank-two blocks.
//!
//! For vectors `x` and `y`, let `a = xᵀx`, `b = yᵀy`, `g = xᵀy`,
//! `Δ = ab − g²` and `w = ay − gx`. Then `xᵀw = 0`, `yᵀw = Δ`, and
//! `wᵀB w = −cΔ²` for `B = c(xxᵀ − yyᵀ)`. A checked witness is strictly
//! negative for this block when `c > 0` and `Δ > 0`. Its sign for `B + E`
//! depends on the supplied symmetric background `E`.

use crate::wide::{Rational128, Rational128Matrix, WideError};

/// Shape, premise, evidence or arithmetic failure in the Gram-witness operations.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum GramWitnessError {
    /// A vector or matrix does not have the required dimensions.
    DimensionMismatch,
    /// Caller scratch is shorter than the required vector length.
    InsufficientScratch,
    /// The isolated block lacks the strict premises for a normalized margin.
    MissingStrictWitness,
    /// The supplied background is not transpose-symmetric.
    AsymmetricBackground,
    /// The supplied witness coordinates or claimed invariants are incorrect.
    WitnessMismatch,
    /// A checked scalar or matrix operation failed.
    Arithmetic(WideError),
}

impl core::fmt::Display for GramWitnessError {
    fn fmt(&self, out: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Self::DimensionMismatch => out.write_str("dimension mismatch"),
            Self::InsufficientScratch => out.write_str("insufficient Gram-witness scratch"),
            Self::MissingStrictWitness => out.write_str("a strict Gram witness is required"),
            Self::AsymmetricBackground => {
                out.write_str("the background is not transpose-symmetric")
            }
            Self::WitnessMismatch => {
                out.write_str("the witness coordinates or invariants do not agree")
            }
            Self::Arithmetic(error) => core::fmt::Display::fmt(error, out),
        }
    }
}

impl core::error::Error for GramWitnessError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Arithmetic(error) => Some(error),
            _ => None,
        }
    }
}

impl From<WideError> for GramWitnessError {
    fn from(error: WideError) -> Self {
        Self::Arithmetic(error)
    }
}

/// A borrowed symmetric form `c(xxᵀ − yyᵀ)` in exact rational coordinates.
#[derive(Clone, Copy, Debug)]
pub struct SignedBlock<'a> {
    x: &'a [Rational128],
    y: &'a [Rational128],
    weight: Rational128,
}

/// Entries of the Euclidean Gram matrix for the two input vectors.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct GramEntries {
    /// The squared norm of `x`.
    pub aa: Rational128,
    /// The inner product of `x` and `y`.
    pub ab: Rational128,
    /// The squared norm of `y`.
    pub bb: Rational128,
}

impl GramEntries {
    fn determinant(self) -> Result<Rational128, WideError> {
        self.aa
            .checked_mul(self.bb)?
            .checked_sub(self.ab.checked_mul(self.ab)?)
    }
}

/// Invariants of the canonical direction `w = ay − gx`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Witness {
    /// The three Euclidean Gram entries.
    pub gram: GramEntries,
    /// The exact Gram determinant `Δ`.
    pub determinant: Rational128,
    /// The signed block energy `−cΔ²` in the canonical direction.
    pub energy: Rational128,
    /// Whether `c > 0` and `Δ > 0`, so that this block energy is negative.
    pub strict_negative: bool,
}

/// The verified canonical direction and the exact block that it concerns.
#[derive(Debug)]
pub struct CheckedWitness<'a> {
    block: SignedBlock<'a>,
    summary: Witness,
    direction: &'a [Rational128],
}

/// Exact inertia counts of a symmetric block.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BlockInertia {
    /// Number of positive directions in the inertia.
    pub positive: usize,
    /// Number of negative directions in the inertia.
    pub negative: usize,
    /// Dimension of the zero subspace.
    pub zero: usize,
}

/// A checked negative direction on the rank-one degenerate branch.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RankOneWitness<'a> {
    /// The nonzero spanning vector borrowed from the supplied block.
    pub direction: &'a [Rational128],
    /// Its exact strict negative block energy.
    pub energy: Rational128,
    /// The isolated block's inertia.
    pub inertia: BlockInertia,
}

/// Exact normalized negativity margin of the canonical direction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Margin {
    /// The squared norm `aΔ` of `w`.
    pub squared_norm: Rational128,
    /// The positive Rayleigh magnitude `cΔ/a` of the isolated block along `w`.
    pub magnitude: Rational128,
    /// Inertia of the isolated block `B`.
    pub inertia: BlockInertia,
}

/// Exact tests of a symmetric background on the verified direction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BackgroundComparison {
    /// The full squared Frobenius norm of the background.
    pub frobenius_squared: Rational128,
    /// The background energy `wᵀEw`.
    pub background_energy: Rational128,
    /// The target energy `wᵀ(B + E)w`.
    pub target_energy: Rational128,
    /// Whether the squared Frobenius norm is strictly below the squared margin.
    pub frobenius_certifies_negative: bool,
}

fn inner_product(left: &[Rational128], right: &[Rational128]) -> Result<Rational128, WideError> {
    left.iter()
        .zip(right)
        .try_fold(Rational128::ZERO, |sum, (&a, &b)| {
            sum.checked_add(a.checked_mul(b)?)
        })
}

impl<'a> SignedBlock<'a> {
    /// Borrow two equal-length vectors with a rational weight. Empty vectors are valid.
    pub fn new(
        x: &'a [Rational128],
        y: &'a [Rational128],
        weight: Rational128,
    ) -> Result<Self, GramWitnessError> {
        if x.len() != y.len() {
            return Err(GramWitnessError::DimensionMismatch);
        }
        Ok(Self { x, y, weight })
    }

    fn gram(self) -> Result<GramEntries, WideError> {
        Ok(GramEntries {
            aa: inner_product(self.x, self.x)?,
            ab: inner_product(self.x, self.y)?,
            bb: inner_product(self.y, self.y)?,
        })
    }

    /// Compute the exact block energy on a supplied vector of the same length.
    ///
    /// The calculation uses linear scalar work and constant auxiliary storage.
    pub fn energy(self, vector: &[Rational128]) -> Result<Rational128, GramWitnessError> {
        if vector.len() != self.x.len() {
            return Err(GramWitnessError::DimensionMismatch);
        }
        if self.weight == Rational128::ZERO {
            return Ok(Rational128::ZERO);
        }
        let x_projection = inner_product(self.x, vector)?;
        let y_projection = inner_product(self.y, vector)?;
        if x_projection == Rational128::ZERO {
            return Ok(self.transverse_energy(y_projection)?);
        }
        if y_projection == Rational128::ZERO {
            return Ok(self
                .weight
                .checked_mul(x_projection)?
                .checked_mul(x_projection)?);
        }
        Ok(self.weight.checked_mul(
            x_projection
                .checked_mul(x_projection)?
                .checked_sub(y_projection.checked_mul(y_projection)?)?,
        )?)
    }

    fn transverse_energy(self, projection: Rational128) -> Result<Rational128, WideError> {
        // Applying the weight before squaring can cross-cancel a large projection.
        let weighted = self.weight.checked_mul(projection)?;
        if weighted.numerator() > 0 {
            // Negate before the last product so an exact i128::MIN result
            // never needs its unrepresentable positive counterpart.
            weighted.checked_neg()?.checked_mul(projection)
        } else {
            weighted.checked_mul(projection)?.checked_neg()
        }
    }

    /// Write `ay − gx` to an exact-length caller slice and return its invariants.
    ///
    /// This operation uses linear scalar work and constant auxiliary storage.
    /// Shape and scalar invariants are checked before writing. A capacity error
    /// during the coordinate loop invalidates the entire output. No witness is
    /// returned on an error.
    ///
    /// ```
    /// use riemann_encabulator::{gram_witness::SignedBlock, wide::Rational128};
    ///
    /// let zero = Rational128::ZERO;
    /// let one = Rational128::ONE;
    /// let two = Rational128::from_i128(2);
    /// let (x, y) = ([one, zero], [one, two]);
    /// let block = SignedBlock::new(&x, &y, one).unwrap();
    /// let mut direction = [zero; 2];
    /// let claim = block.witness_into(&mut direction).unwrap();
    /// assert_eq!(direction, [zero, two]);
    /// assert_eq!(claim.energy, Rational128::from_i128(-16));
    /// assert!(block.check_witness(claim, &direction).is_ok());
    /// ```
    pub fn witness_into(self, out: &mut [Rational128]) -> Result<Witness, GramWitnessError> {
        if self.x.len() != out.len() {
            return Err(GramWitnessError::DimensionMismatch);
        }
        let gram = self.gram()?;
        let determinant = gram.determinant()?;
        let energy = self.transverse_energy(determinant)?;
        for ((entry, &xi), &yi) in out.iter_mut().zip(self.x).zip(self.y) {
            *entry = gram
                .aa
                .checked_mul(yi)?
                .checked_sub(gram.ab.checked_mul(xi)?)?;
        }
        Ok(Witness {
            gram,
            determinant,
            energy,
            strict_negative: self.weight > Rational128::ZERO && determinant > Rational128::ZERO,
        })
    }

    /// Verify the invariants, canonical coordinates and contractions for this block.
    ///
    /// The canonical-coordinate check binds the supplied direction even if a
    /// different vector has the same two projections. Checked arithmetic in
    /// the verifier can fail independently of the constructor.
    pub fn check_witness(
        self,
        claimed: Witness,
        direction: &'a [Rational128],
    ) -> Result<CheckedWitness<'a>, GramWitnessError> {
        if self.x.len() != direction.len() {
            return Err(GramWitnessError::DimensionMismatch);
        }
        let gram = self.gram()?;
        if gram != claimed.gram || gram.determinant()? != claimed.determinant {
            return Err(GramWitnessError::WitnessMismatch);
        }
        for ((&wi, &xi), &yi) in direction.iter().zip(self.x).zip(self.y) {
            if wi
                != gram
                    .aa
                    .checked_mul(yi)?
                    .checked_sub(gram.ab.checked_mul(xi)?)?
            {
                return Err(GramWitnessError::WitnessMismatch);
            }
        }
        let strict_negative =
            self.weight > Rational128::ZERO && claimed.determinant > Rational128::ZERO;
        let x_projection = inner_product(self.x, direction)?;
        let y_projection = inner_product(self.y, direction)?;
        if x_projection != Rational128::ZERO
            || y_projection != claimed.determinant
            || self.transverse_energy(y_projection)? != claimed.energy
            || strict_negative != claimed.strict_negative
            || (claimed.energy < Rational128::ZERO) != strict_negative
        {
            return Err(GramWitnessError::WitnessMismatch);
        }
        Ok(CheckedWitness {
            block: self,
            summary: claimed,
            direction,
        })
    }

    /// Check the degenerate rank-one branch and borrow its negative direction.
    ///
    /// A zero Gram determinant makes the two input vectors dependent. The
    /// constructor tests their resulting one-dimensional form on a nonzero
    /// spanning vector. This includes `x=0`, `y≠0`, `c>0`. A strictly
    /// negative block with zero Gram determinant returns `Some`. Other
    /// verified branches return `None`. This uses constant auxiliary storage.
    pub fn negative_rank_one_witness(self) -> Result<Option<RankOneWitness<'a>>, GramWitnessError> {
        if self.weight == Rational128::ZERO {
            return Ok(None);
        }
        let gram = self.gram()?;
        if gram.determinant()? != Rational128::ZERO {
            return Ok(None);
        }
        let direction = if gram.aa > Rational128::ZERO {
            self.x
        } else if gram.bb > Rational128::ZERO {
            self.y
        } else {
            return Ok(None);
        };
        let energy = self.energy(direction)?;
        Ok((energy < Rational128::ZERO).then_some(RankOneWitness {
            direction,
            energy,
            inertia: BlockInertia {
                positive: 0,
                negative: 1,
                zero: direction.len() - 1,
            },
        }))
    }
}

impl CheckedWitness<'_> {
    fn require_strict(&self) -> Result<(), GramWitnessError> {
        if !self.summary.strict_negative || self.summary.gram.aa <= Rational128::ZERO {
            return Err(GramWitnessError::MissingStrictWitness);
        }
        Ok(())
    }

    fn magnitude(&self) -> Result<Rational128, WideError> {
        self.block
            .weight
            .checked_mul(self.summary.determinant)?
            .checked_div(self.summary.gram.aa)
    }

    fn checked_margin(&self, positive: &[Rational128]) -> Result<Margin, GramWitnessError> {
        let norm = inner_product(self.direction, self.direction)?;
        let norm_formula = self.summary.gram.aa.checked_mul(self.summary.determinant)?;
        let positive_energy = self.block.energy(positive)?;
        if norm != norm_formula
            || positive_energy <= Rational128::ZERO
            || positive_energy != self.summary.energy.checked_neg()?
        {
            return Err(GramWitnessError::WitnessMismatch);
        }
        Ok(Margin {
            squared_norm: norm,
            magnitude: self.magnitude()?,
            inertia: BlockInertia {
                positive: 1,
                negative: 1,
                zero: self
                    .direction
                    .len()
                    .checked_sub(2)
                    .ok_or(GramWitnessError::MissingStrictWitness)?,
            },
        })
    }

    /// Write `bx − gy` and return the strict margin and isolated-block inertia.
    ///
    /// The output has exact length `n` and scratch has at least `n` entries.
    /// Output changes only on success. A capacity error can change the first
    /// `n` scratch entries. The inertia follows from the two independent block
    /// directions and the kernel on the perpendicular complement of `x, y`.
    pub fn positive_into(
        &self,
        out: &mut [Rational128],
        scratch: &mut [Rational128],
    ) -> Result<Margin, GramWitnessError> {
        let n = self.direction.len();
        if out.len() != n {
            return Err(GramWitnessError::DimensionMismatch);
        }
        let scratch = scratch
            .get_mut(..n)
            .ok_or(GramWitnessError::InsufficientScratch)?;
        self.require_strict()?;
        let gram = self.summary.gram;
        for ((entry, &xi), &yi) in scratch.iter_mut().zip(self.block.x).zip(self.block.y) {
            *entry = gram
                .bb
                .checked_mul(xi)?
                .checked_sub(gram.ab.checked_mul(yi)?)?;
        }
        let margin = self.checked_margin(scratch)?;
        out.copy_from_slice(scratch);
        Ok(margin)
    }

    /// Check a supplied positive companion, the actual transverse norm, and
    /// the companion's strict positive energy before returning the margin.
    ///
    /// ```
    /// use riemann_encabulator::{gram_witness::SignedBlock, wide::Rational128 as Q};
    ///
    /// let x = [1, 0].map(Q::from_i128);
    /// let y = [1, 2].map(Q::from_i128);
    /// let block = SignedBlock::new(&x, &y, Q::ONE)?;
    /// let mut negative = [Q::ZERO; 2];
    /// let claim = block.witness_into(&mut negative)?;
    /// let checked = block.check_witness(claim, &negative)?;
    /// let mut positive = [Q::ZERO; 2];
    /// let margin = checked.positive_into(&mut positive, &mut [Q::ZERO; 2])?;
    /// assert_eq!(checked.check_positive(&positive)?, margin);
    /// assert_eq!(margin.magnitude, Q::from_i128(4));
    /// # Ok::<(), riemann_encabulator::gram_witness::GramWitnessError>(())
    /// ```
    pub fn check_positive(&self, positive: &[Rational128]) -> Result<Margin, GramWitnessError> {
        if positive.len() != self.direction.len() {
            return Err(GramWitnessError::DimensionMismatch);
        }
        self.require_strict()?;
        let gram = self.summary.gram;
        for ((&value, &x), &y) in positive.iter().zip(self.block.x).zip(self.block.y) {
            if value
                != gram
                    .bb
                    .checked_mul(x)?
                    .checked_sub(gram.ab.checked_mul(y)?)?
            {
                return Err(GramWitnessError::WitnessMismatch);
            }
        }
        self.checked_margin(positive)
    }

    fn check_matrix(
        &self,
        matrix: Rational128Matrix<'_>,
        asymmetry: GramWitnessError,
    ) -> Result<(), GramWitnessError> {
        let n = self.direction.len();
        if matrix.rows() != n || matrix.cols() != n {
            return Err(GramWitnessError::DimensionMismatch);
        }
        if !matrix.is_symmetric() {
            return Err(asymmetry);
        }
        Ok(())
    }

    /// Evaluate the checked canonical direction against a supplied full,
    /// symmetric target. The returned sign concerns this target's own entries.
    pub fn full_target_energy(
        &self,
        matrix: Rational128Matrix<'_>,
    ) -> Result<Rational128, GramWitnessError> {
        self.check_matrix(matrix, WideError::InvalidDomain.into())?;
        Ok(matrix.quadratic(self.direction)?)
    }

    /// Return the exact background and target energies along the verified direction.
    ///
    /// The supplied background must be symmetric and the block witness strict.
    /// This operation checks the actual directional energies with quadratic
    /// scalar work and constant auxiliary storage.
    pub fn background_energy(
        &self,
        matrix: Rational128Matrix<'_>,
    ) -> Result<(Rational128, Rational128), GramWitnessError> {
        self.check_matrix(matrix, GramWitnessError::AsymmetricBackground)?;
        self.require_strict()?;
        let background = matrix.quadratic(self.direction)?;
        Ok((background, self.summary.energy.checked_add(background)?))
    }

    /// Compare a supplied background with the strict Frobenius bound and exact energy.
    ///
    /// The Frobenius comparison includes both orientations of off-diagonal
    /// entries. Equality leaves that comparison inconclusive. The target energy
    /// still gives the actual sign along this direction on success.
    pub fn compare_background(
        &self,
        matrix: Rational128Matrix<'_>,
    ) -> Result<BackgroundComparison, GramWitnessError> {
        let (background_energy, target_energy) = self.background_energy(matrix)?;
        let margin = self.magnitude()?;
        let n = self.direction.len();
        let mut frobenius_squared = Rational128::ZERO;
        for i in 0..n {
            for j in 0..n {
                let entry = matrix
                    .get(i, j)
                    .ok_or(GramWitnessError::DimensionMismatch)?;
                frobenius_squared = frobenius_squared.checked_add(entry.checked_mul(entry)?)?;
            }
        }
        Ok(BackgroundComparison {
            frobenius_squared,
            background_energy,
            target_energy,
            frobenius_certifies_negative: frobenius_squared < margin.checked_mul(margin)?,
        })
    }
}
