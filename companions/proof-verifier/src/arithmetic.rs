use crate::wire::{array, index, string, Limits};
use crate::{require, Result, Status};
use num_bigint::{BigInt, Sign};
use num_rational::BigRational;
use num_traits::{One, Signed, Zero};
use serde_json::Value;
use std::collections::BTreeSet;

pub(crate) type Scalar = BigRational;
pub(crate) type Vector = Vec<Scalar>;
pub(crate) type Matrix = Vec<Vector>;

pub(crate) fn integer(value: i32) -> Scalar {
    Scalar::from_integer(BigInt::from(value))
}

pub(crate) struct Arithmetic {
    limits: Limits,
    used: usize,
}

impl Arithmetic {
    pub fn new(limits: Limits) -> Self {
        Self { limits, used: 0 }
    }

    /// Apply the dimension ceiling of one rule; the work meter carries over.
    pub fn select(&mut self, limits: Limits) {
        self.limits = limits;
    }

    pub fn used(&self) -> usize {
        self.used
    }

    pub fn tick(&mut self) -> Result<()> {
        require(
            self.used < self.limits.work,
            Status::ResourceLimit,
            "aggregate verification budget exceeded",
        )?;
        self.used += 1;
        Ok(())
    }

    // Keep the logical work and the first failing tick of a skipped sequence.
    pub fn charge_skipped(&mut self, count: usize) -> Result<()> {
        for _ in 0..count {
            self.tick()?;
        }
        Ok(())
    }

    fn check_width(&self, numerator: &BigInt, denominator: &BigInt) -> Result<()> {
        let bits = self.limits.bits as u64;
        require(
            numerator.bits() <= bits && denominator.bits() <= bits,
            Status::ResourceLimit,
            "exact component bit budget exceeded",
        )
    }

    // Unlike parsed rationals, synthesized coefficients (e.g. binomials) may
    // exceed a caller's bit cap even when an arithmetic identity applies.
    fn identity(&self, value: &Scalar) -> Result<Scalar> {
        self.check_width(value.numer(), value.denom())?;
        Ok(value.clone())
    }

    fn normalize(&self, numerator: BigInt, denominator: BigInt) -> Result<Scalar> {
        require(!denominator.is_zero(), Status::Rejected, "division by zero")?;
        self.check_width(&numerator, &denominator)?;
        // A denominator of +1 is already positive and coprime to every numerator.
        if denominator.is_one() {
            Ok(Scalar::new_raw(numerator, denominator))
        } else {
            Ok(Scalar::new(numerator, denominator))
        }
    }

    pub fn parse_scalar(&mut self, value: &Value) -> Result<Scalar> {
        self.parse_scalar_with_digits(value, self.limits.digits)
    }

    pub fn parse_result(&mut self, value: &Value) -> Result<Scalar> {
        // 4,933 decimal digits suffice for all 16,384-bit signed components.
        self.parse_scalar_with_digits(value, 4_933)
    }

    fn parse_scalar_with_digits(&mut self, value: &Value, limit: usize) -> Result<Scalar> {
        fn integer(text: &str, limit: usize) -> Result<BigInt> {
            let digits = text.strip_prefix('-').unwrap_or(text);
            require(
                digits.len() <= limit,
                Status::ResourceLimit,
                "rational digit budget exceeded",
            )?;
            require(
                !digits.is_empty()
                    && digits.bytes().all(|byte| byte.is_ascii_digit())
                    && (!digits.starts_with('0') || text == "0"),
                Status::InvalidInput,
                "expected a canonical integer component",
            )?;
            let mut value = BigInt::parse_bytes(digits.as_bytes(), 10)
                .expect("nonempty ASCII digits have a BigInt representation");
            if text.starts_with('-') {
                value = -value;
            }
            Ok(value)
        }

        let text = string(value)?;
        self.tick()?;
        let Some((num, den)) = text.split_once('/') else {
            // integer() already enforces the unique signed decimal representation.
            return self.normalize(integer(text, limit)?, BigInt::one());
        };
        let numerator = integer(num, limit)?;
        let denominator = integer(den, limit)?;
        require(
            denominator.sign() == Sign::Plus,
            Status::InvalidInput,
            "rational denominator must be positive",
        )?;
        let rational = self.normalize(numerator, denominator)?;
        require(
            rational.to_string() == text,
            Status::InvalidInput,
            "rational is not reduced",
        )?;
        Ok(rational)
    }

    pub fn dimension(&self, value: &Value, minimum: usize) -> Result<usize> {
        let size = array(value)?.len();
        require(
            size >= minimum,
            Status::InvalidInput,
            "dimension below required minimum",
        )?;
        require(
            size <= self.limits.dimension,
            Status::ResourceLimit,
            "dimension budget exceeded",
        )?;
        Ok(size)
    }

    pub fn explicit_dimension(&self, value: &Value) -> Result<usize> {
        let size = index(value)?;
        require(
            size <= self.limits.dimension,
            Status::ResourceLimit,
            "dimension budget exceeded",
        )?;
        Ok(size)
    }

    pub fn vector(&mut self, value: &Value, size: usize) -> Result<Vector> {
        let values = array(value)?;
        require(
            values.len() == size,
            Status::InvalidInput,
            "vector dimension mismatch",
        )?;
        values
            .iter()
            .map(|value| self.parse_scalar(value))
            .collect()
    }

    pub fn matrix(&mut self, value: &Value, rows: usize, columns: usize) -> Result<Matrix> {
        let values = array(value)?;
        require(
            values.len() == rows,
            Status::InvalidInput,
            "matrix row count mismatch",
        )?;
        values.iter().map(|row| self.vector(row, columns)).collect()
    }

    pub fn symmetric(&mut self, value: &Value) -> Result<Matrix> {
        let size = self.dimension(value, 1)?;
        let matrix = self.matrix(value, size, size)?;
        require(
            matrix.iter().enumerate().all(|(i, row)| {
                row[..i]
                    .iter()
                    .enumerate()
                    .all(|(j, entry)| *entry == matrix[j][i])
            }),
            Status::InvalidInput,
            "matrix is not symmetric",
        )?;
        Ok(matrix)
    }

    pub fn add(&mut self, a: &Scalar, b: &Scalar) -> Result<Scalar> {
        self.tick()?;
        if a.is_zero() {
            return self.identity(b);
        }
        if b.is_zero() {
            return self.identity(a);
        }
        self.normalize(
            a.numer() * b.denom() + b.numer() * a.denom(),
            a.denom() * b.denom(),
        )
    }

    pub fn sub(&mut self, a: &Scalar, b: &Scalar) -> Result<Scalar> {
        self.tick()?;
        if a.is_zero() {
            return Ok(-self.identity(b)?);
        }
        if b.is_zero() {
            return self.identity(a);
        }
        self.normalize(
            a.numer() * b.denom() - b.numer() * a.denom(),
            a.denom() * b.denom(),
        )
    }

    pub fn mul(&mut self, a: &Scalar, b: &Scalar) -> Result<Scalar> {
        self.tick()?;
        if a.is_zero() || b.is_zero() {
            return Ok(Scalar::zero());
        }
        if a.is_one() {
            return self.identity(b);
        }
        if b.is_one() {
            return self.identity(a);
        }
        self.normalize(a.numer() * b.numer(), a.denom() * b.denom())
    }

    pub fn div(&mut self, a: &Scalar, b: &Scalar) -> Result<Scalar> {
        self.tick()?;
        if b.is_one() {
            return self.identity(a);
        }
        self.normalize(a.numer() * b.denom(), a.denom() * b.numer())
    }

    pub fn dot(&mut self, a: &[Scalar], b: &[Scalar]) -> Result<Scalar> {
        require(
            a.len() == b.len(),
            Status::InvalidInput,
            "dot dimensions differ",
        )?;
        self.dot_pairs(a.iter().zip(b))
    }

    pub fn dot_pairs<'a>(
        &mut self,
        pairs: impl Iterator<Item = (&'a Scalar, &'a Scalar)>,
    ) -> Result<Scalar> {
        pairs
            .into_iter()
            .try_fold(Scalar::zero(), |sum, (left, right)| {
                if left.is_zero() || right.is_zero() {
                    // Charge the product and addition even when the sum is unchanged.
                    self.tick()?;
                    self.tick()?;
                    return Ok(sum);
                }
                let term = self.mul(left, right)?;
                self.add(&sum, &term)
            })
    }

    pub fn apply(&mut self, matrix: &[Vector], vector: &[Scalar]) -> Result<Vector> {
        matrix.iter().map(|row| self.dot(row, vector)).collect()
    }

    pub fn transpose_apply(
        &mut self,
        matrix: &[Vector],
        vector: &[Scalar],
        width: usize,
    ) -> Result<Vector> {
        require(
            matrix.len() == vector.len(),
            Status::InvalidInput,
            "dot dimensions differ",
        )?;
        (0..width)
            .map(|j| self.dot_pairs(matrix.iter().map(|row| &row[j]).zip(vector)))
            .collect()
    }

    pub fn restriction(&mut self, matrix: &[Vector], columns: &[Vector]) -> Result<Matrix> {
        let transformed: Matrix = columns
            .iter()
            .map(|column| self.apply(matrix, column))
            .collect::<Result<_>>()?;
        columns
            .iter()
            .map(|column| self.apply(&transformed, column))
            .collect()
    }

    pub fn nonsingular_minor(
        &mut self,
        matrix: &[Vector],
        rows: &[usize],
        columns: &[usize],
    ) -> Result<bool> {
        let mut minor: Matrix = rows
            .iter()
            .map(|&i| columns.iter().map(|&j| matrix[i][j].clone()).collect())
            .collect();
        for column in 0..rows.len() {
            let Some(pivot) = (column..rows.len()).find(|&row| !minor[row][column].is_zero())
            else {
                return Ok(false);
            };
            minor.swap(pivot, column);
            for i in column + 1..rows.len() {
                if minor[i][column].is_zero() {
                    // The pivot is nonzero and the canonical zero has denominator 1.
                    // Its division, then all products and subtractions, fit by construction.
                    self.charge_skipped(1 + 2 * (columns.len() - column - 1))?;
                    continue;
                }
                let scale = self.div(&minor[i][column], &minor[column][column])?;
                for j in column + 1..columns.len() {
                    let term = self.mul(&scale, &minor[column][j])?;
                    minor[i][j] = self.sub(&minor[i][j], &term)?;
                }
            }
        }
        Ok(true)
    }

    pub fn ldl(&mut self, matrix: &[Vector], witness: &Value, semidefinite: bool) -> Result<()> {
        let [lower, diagonal] = crate::wire::fields(witness, ["lower", "diagonal"])?;
        let size = matrix.len();
        let lower = self.matrix(lower, size, size)?;
        let diagonal = self.vector(diagonal, size)?;
        for (i, row) in lower.iter().enumerate() {
            require(
                !diagonal[i].is_negative() && (semidefinite || !diagonal[i].is_zero()),
                Status::Rejected,
                "LDL pivot sign is invalid",
            )?;
            require(
                row[i].is_one() && row[i + 1..].iter().all(Zero::is_zero),
                Status::Rejected,
                "LDL factor is not unit lower triangular",
            )?;
            for (j, other) in lower.iter().take(i + 1).enumerate() {
                let mut sum = Scalar::zero();
                for ((left, right), weight) in row.iter().zip(other).zip(&diagonal).take(j + 1) {
                    // A zero weight alone cannot bypass the first product's bit limit.
                    if left.is_zero() || right.is_zero() {
                        self.tick()?;
                        self.tick()?;
                        self.tick()?;
                        continue;
                    }
                    let pairs = self.mul(left, right)?;
                    let term = self.mul(weight, &pairs)?;
                    sum = self.add(&sum, &term)?;
                }
                require(
                    sum == matrix[i][j],
                    Status::Rejected,
                    "LDL factors do not reconstruct the matrix",
                )?;
            }
        }
        Ok(())
    }
}

pub(crate) fn indices(value: &Value, count: usize, bound: usize) -> Result<Vec<usize>> {
    let raw = array(value)?;
    require(
        raw.len() == count,
        Status::InvalidInput,
        "minor index count is wrong",
    )?;
    let indices: Vec<_> = raw.iter().map(index).collect::<Result<_>>()?;
    let unique: BTreeSet<_> = indices.iter().copied().collect();
    require(
        unique.len() == count && unique.last().is_none_or(|&last| last < bound),
        Status::Rejected,
        "minor indices are duplicated or out of range",
    )?;
    Ok(indices)
}

pub(crate) fn write_vector(vector: &[Scalar]) -> Vec<String> {
    vector.iter().map(ToString::to_string).collect()
}

pub(crate) fn write_matrix(matrix: &[Vector]) -> Vec<Vec<String>> {
    matrix.iter().map(|row| write_vector(row)).collect()
}
