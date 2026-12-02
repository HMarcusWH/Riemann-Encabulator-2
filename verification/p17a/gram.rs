//! Experimental finite P17a/G01 operations using the pinned 1.x arithmetic.

#![no_std]
#![forbid(unsafe_code)]

use riemann_encabulator::gram::RationalGram2;
use riemann_encabulator::matrix::RationalMatrix;
use riemann_encabulator::numeric::rational_dot;
use riemann_encabulator::rational::Rational;
use riemann_encabulator::Error;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Failure {
    Shape,
    Workspace,
    Capacity,
    Premise,
    Symmetry,
    CandidateMismatch,
}

impl From<Error> for Failure {
    fn from(value: Error) -> Self {
        match value {
            Error::DimensionMismatch => Self::Shape,
            Error::InvalidDomain => Self::Premise,
            Error::Overflow => Self::Capacity,
        }
    }
}

#[derive(Clone, Copy, Debug)]
pub struct SignedBlock<'a> {
    x: &'a [Rational],
    y: &'a [Rational],
    weight: Rational,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Witness {
    pub gram: RationalGram2,
    pub determinant: Rational,
    pub energy: Rational,
    pub strict_negative: bool,
}

#[derive(Debug)]
pub struct CheckedWitness<'a> {
    block: SignedBlock<'a>,
    summary: Witness,
    direction: &'a [Rational],
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Margin {
    pub squared_norm: Rational,
    pub magnitude: Rational,
    pub inertia: (usize, usize, usize),
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Background {
    pub frobenius_squared: Rational,
    pub background_energy: Rational,
    pub target_energy: Rational,
    pub frobenius_certifies_negative: bool,
}

impl<'a> SignedBlock<'a> {
    pub fn new(x: &'a [Rational], y: &'a [Rational], weight: Rational) -> Result<Self, Failure> {
        if x.len() != y.len() {
            return Err(Failure::Shape);
        }
        Ok(Self { x, y, weight })
    }

    fn gram(self) -> Result<RationalGram2, Failure> {
        Ok(RationalGram2 {
            aa: rational_dot(self.x, self.x)?,
            ab: rational_dot(self.x, self.y)?,
            bb: rational_dot(self.y, self.y)?,
        })
    }

    /// Evaluate the signed rank-two block on any vector of the same length.
    pub fn energy(self, vector: &[Rational]) -> Result<Rational, Failure> {
        if self.weight == Rational::ZERO {
            return if vector.len() == self.x.len() {
                Ok(Rational::ZERO)
            } else {
                Err(Failure::Shape)
            };
        }
        let x_projection = rational_dot(self.x, vector)?;
        let y_projection = rational_dot(self.y, vector)?;
        if x_projection == Rational::ZERO {
            return self.transverse_energy(y_projection);
        }
        Ok(self.weight.checked_mul(
            x_projection
                .checked_mul(x_projection)?
                .checked_sub(y_projection.checked_mul(y_projection)?)?,
        )?)
    }

    fn transverse_energy(self, y_projection: Rational) -> Result<Rational, Failure> {
        Ok(Rational::ZERO.checked_sub(
            self.weight
                .checked_mul(y_projection)?
                .checked_mul(y_projection)?,
        )?)
    }

    /// Write the canonical direction. Discard all output on a late arithmetic failure.
    pub fn witness_into(self, out: &mut [Rational]) -> Result<Witness, Failure> {
        if self.x.len() != out.len() {
            return Err(Failure::Shape);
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
            strict_negative: self.weight > Rational::ZERO && determinant > Rational::ZERO,
        })
    }

    /// Recompute the Gram entries and verify the witness in the supplied coordinates.
    pub fn check_witness(
        self,
        claimed: Witness,
        direction: &'a [Rational],
    ) -> Result<CheckedWitness<'a>, Failure> {
        if self.x.len() != direction.len() {
            return Err(Failure::Shape);
        }
        let gram = self.gram()?;
        if gram != claimed.gram || gram.determinant()? != claimed.determinant {
            return Err(Failure::CandidateMismatch);
        }
        for ((&wi, &xi), &yi) in direction.iter().zip(self.x).zip(self.y) {
            // Checking the coordinate equation excludes vectors with an added
            // component orthogonal to both x and y.
            if wi
                != gram
                    .aa
                    .checked_mul(yi)?
                    .checked_sub(gram.ab.checked_mul(xi)?)?
            {
                return Err(Failure::CandidateMismatch);
            }
        }
        let strict_negative = self.weight > Rational::ZERO && claimed.determinant > Rational::ZERO;
        let x_projection = rational_dot(self.x, direction)?;
        let y_projection = rational_dot(self.y, direction)?;
        if x_projection != Rational::ZERO
            || y_projection != claimed.determinant
            || self.transverse_energy(y_projection)? != claimed.energy
            || strict_negative != claimed.strict_negative
            || (claimed.energy < Rational::ZERO) != strict_negative
        {
            return Err(Failure::CandidateMismatch);
        }
        Ok(CheckedWitness {
            block: self,
            summary: claimed,
            direction,
        })
    }
}

impl CheckedWitness<'_> {
    fn require_strict(&self) -> Result<(), Failure> {
        if !self.summary.strict_negative || self.summary.gram.aa <= Rational::ZERO {
            return Err(Failure::Premise);
        }
        Ok(())
    }

    fn magnitude(&self) -> Result<Rational, Failure> {
        Ok(self
            .block
            .weight
            .checked_mul(self.summary.determinant)?
            .checked_div(self.summary.gram.aa)?)
    }

    /// Write the positive direction with caller scratch, leaving output unchanged on failure.
    pub fn positive_into(
        &self,
        out: &mut [Rational],
        scratch: &mut [Rational],
    ) -> Result<Margin, Failure> {
        let n = self.direction.len();
        if out.len() != n {
            return Err(Failure::Shape);
        }
        let scratch = scratch.get_mut(..n).ok_or(Failure::Workspace)?;
        self.require_strict()?;
        let zero = n.checked_sub(2).ok_or(Failure::Premise)?;
        let gram = self.summary.gram;
        let margin = Margin {
            squared_norm: gram.aa.checked_mul(self.summary.determinant)?,
            magnitude: self.magnitude()?,
            inertia: (1, 1, zero),
        };
        for ((entry, &xi), &yi) in scratch.iter_mut().zip(self.block.x).zip(self.block.y) {
            *entry = gram
                .bb
                .checked_mul(xi)?
                .checked_sub(gram.ab.checked_mul(yi)?)?;
        }
        out.copy_from_slice(scratch);
        Ok(margin)
    }

    /// Return the background and target contractions with no Frobenius calculation.
    pub fn background_energy(
        &self,
        matrix: RationalMatrix<'_>,
    ) -> Result<(Rational, Rational), Failure> {
        let n = self.direction.len();
        if matrix.rows() != n || matrix.cols() != n {
            return Err(Failure::Shape);
        }
        if !matrix.is_symmetric() {
            return Err(Failure::Symmetry);
        }
        self.require_strict()?;
        let background = matrix.quadratic(self.direction)?;
        Ok((background, self.summary.energy.checked_add(background)?))
    }

    /// Check the supplied symmetric perturbation against the strict Frobenius bound and target energy.
    pub fn compare_background(&self, matrix: RationalMatrix<'_>) -> Result<Background, Failure> {
        let (background_energy, target_energy) = self.background_energy(matrix)?;
        let margin = self.magnitude()?;
        let n = self.direction.len();
        let mut frobenius_squared = Rational::ZERO;
        for i in 0..n {
            for j in 0..n {
                let entry = matrix.get(i, j).ok_or(Failure::Shape)?;
                frobenius_squared = frobenius_squared.checked_add(entry.checked_mul(entry)?)?;
            }
        }
        Ok(Background {
            frobenius_squared,
            background_energy,
            target_energy,
            frobenius_certifies_negative: frobenius_squared < margin.checked_mul(margin)?,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const ZERO: Rational = Rational::ZERO;
    const ONE: Rational = Rational::ONE;

    fn integer(value: i64) -> Rational {
        Rational::from_integer(value)
    }

    #[test]
    fn canonical_check_rejects_null_component_and_corrupted_claims() {
        let x = [ONE, ZERO, ZERO];
        let y = [ONE, integer(2), ZERO];
        let block = SignedBlock::new(&x, &y, ONE).unwrap();
        let mut direction = [ZERO; 3];
        let summary = block.witness_into(&mut direction).unwrap();
        assert_eq!(direction, [ZERO, integer(2), ZERO]);
        assert!(block.check_witness(summary, &direction).is_ok());

        let added_component = [ZERO, integer(2), ONE];
        assert_eq!(block.energy(&added_component), Ok(summary.energy));
        assert_eq!(
            block.check_witness(summary, &added_component).unwrap_err(),
            Failure::CandidateMismatch,
        );
        for corrupted in [
            Witness {
                gram: RationalGram2 {
                    aa: ZERO,
                    ..summary.gram
                },
                ..summary
            },
            Witness {
                determinant: ZERO,
                ..summary
            },
            Witness {
                energy: ZERO,
                ..summary
            },
            Witness {
                strict_negative: false,
                ..summary
            },
        ] {
            assert_eq!(
                block.check_witness(corrupted, &direction).unwrap_err(),
                Failure::CandidateMismatch,
            );
        }
    }

    #[test]
    fn insufficient_workspace_and_shape_leave_output_intact() {
        let x = [ONE, ZERO];
        let y = [ONE, integer(2)];
        let block = SignedBlock::new(&x, &y, ONE).unwrap();
        let mut short = [ONE];
        assert_eq!(block.witness_into(&mut short), Err(Failure::Shape));
        assert_eq!(short, [ONE]);

        let mut direction = [ZERO; 2];
        let summary = block.witness_into(&mut direction).unwrap();
        let checked = block.check_witness(summary, &direction).unwrap();
        let mut positive = [ONE; 2];
        assert_eq!(
            checked.positive_into(&mut positive, &mut short),
            Err(Failure::Workspace)
        );
        assert_eq!(positive, [ONE; 2]);
        assert_eq!(
            checked.positive_into(&mut short, &mut positive),
            Err(Failure::Shape)
        );
        assert_eq!(short, [ONE]);

        let mut scratch = [ONE; 3];
        let margin = checked.positive_into(&mut positive, &mut scratch).unwrap();
        assert_eq!(positive, [integer(4), integer(-2)]);
        assert_eq!(scratch[2], ONE);
        assert_eq!(margin.magnitude, integer(4));
        assert_eq!(margin.squared_norm, integer(4));
        assert_eq!(margin.inertia, (1, 1, 0));
    }

    #[test]
    fn capacity_failure_is_distinct_from_a_nonstrict_witness() {
        let x = [integer(i64::MAX), ZERO];
        let y = [ZERO, ONE];
        let zero_block = SignedBlock::new(&x, &y, ZERO).unwrap();
        assert_eq!(zero_block.energy(&x), Ok(ZERO));
        assert_eq!(zero_block.energy(&x[..1]), Err(Failure::Shape));
        let block = SignedBlock::new(&x, &y, ONE).unwrap();
        let mut direction = [ONE; 2];
        assert_eq!(block.witness_into(&mut direction), Err(Failure::Capacity));
        assert_eq!(direction, [ONE; 2]);

        let zero_vector = [ZERO; 2];
        let block = SignedBlock::new(&zero_vector, &y, ONE).unwrap();
        let summary = block.witness_into(&mut direction).unwrap();
        assert_eq!(direction, zero_vector);
        assert!(!summary.strict_negative);
        assert_eq!(summary.energy, ZERO);
        assert_eq!(block.energy(&y), Ok(integer(-1)));
        let checked = block.check_witness(summary, &direction).unwrap();
        assert_eq!(
            checked.positive_into(&mut [ONE; 2], &mut [ZERO; 2]),
            Err(Failure::Premise)
        );
    }

    #[test]
    fn transverse_energy_can_apply_weight_before_the_square() {
        let x = [ONE, ZERO];
        let y = [ZERO, integer(10_000_000)];
        let weight = Rational::new(1, 1_000_000_000_000_000_000).unwrap();
        let block = SignedBlock::new(&x, &y, weight).unwrap();
        let mut direction = [ZERO; 2];
        let summary = block.witness_into(&mut direction).unwrap();
        assert_eq!(
            summary.determinant.checked_mul(summary.determinant),
            Err(Error::Overflow)
        );
        assert_eq!(summary.energy, integer(-10_000_000_000));
        assert_eq!(block.energy(&direction), Ok(summary.energy));
        assert!(block.check_witness(summary, &direction).is_ok());
    }

    #[test]
    fn background_uses_strict_bound_and_reports_the_actual_energy() {
        let x = [ONE, ZERO];
        let y = [ONE, integer(2)];
        let block = SignedBlock::new(&x, &y, ONE).unwrap();
        let mut direction = [ZERO; 2];
        let witness = block.witness_into(&mut direction).unwrap();
        let checked = block.check_witness(witness, &direction).unwrap();
        let cases = [
            ([ZERO, ONE, ONE, ZERO], 2, 0, -16, true),
            ([integer(4), ZERO, ZERO, ZERO], 16, 0, -16, false),
            ([ZERO, ZERO, ZERO, integer(4)], 16, 16, 0, false),
            ([integer(5), ZERO, ZERO, integer(5)], 50, 20, 4, false),
        ];
        for (entries, norm, perturbation, target, bound) in cases {
            let result = checked.compare_background(RationalMatrix::new(2, 2, &entries).unwrap());
            assert_eq!(
                result,
                Ok(Background {
                    frobenius_squared: integer(norm),
                    background_energy: integer(perturbation),
                    target_energy: integer(target),
                    frobenius_certifies_negative: bound,
                })
            );
        }

        let asymmetric = RationalMatrix::new(2, 2, &[ONE, ZERO, ONE, ONE]).unwrap();
        assert_eq!(
            checked.compare_background(asymmetric),
            Err(Failure::Symmetry)
        );
        let wrong_shape = RationalMatrix::new(1, 1, &[ONE]).unwrap();
        assert_eq!(checked.compare_background(wrong_shape), Err(Failure::Shape));
        let large_entries = [integer(i64::MAX), ZERO, ZERO, ZERO];
        let large = RationalMatrix::new(2, 2, &large_entries).unwrap();
        assert_eq!(checked.background_energy(large), Ok((ZERO, integer(-16))));
        assert_eq!(checked.compare_background(large), Err(Failure::Capacity));
    }
}
