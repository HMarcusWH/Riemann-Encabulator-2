use crate::arithmetic::{write_vector, Arithmetic, Matrix, Scalar, Vector};
use crate::wire::{array, fields};
use crate::{require, Result, Status};
use num_traits::Zero;
use serde_json::{json, Value};

pub(crate) struct System<'a> {
    original: &'a Value,
    variables: usize,
    matrix: Matrix,
    rhs: Vector,
}

impl<'a> System<'a> {
    pub fn parse(original: &'a Value, arithmetic: &mut Arithmetic) -> Result<Self> {
        let [variables, matrix, rhs] = fields(original, ["variables", "matrix", "rhs"])?;
        let variables = arithmetic.explicit_dimension(variables)?;
        let rows = arithmetic.dimension(matrix, 0)?;
        Ok(Self {
            original,
            variables,
            matrix: arithmetic.matrix(matrix, rows, variables)?,
            rhs: arithmetic.vector(rhs, rows)?,
        })
    }

    pub fn check_inconsistency(
        &self,
        witness: &Value,
        arithmetic: &mut Arithmetic,
    ) -> Result<Value> {
        let [left] = fields(witness, ["left"])?;
        let left = arithmetic.vector(left, self.rhs.len())?;
        let adjoint = arithmetic.transpose_apply(&self.matrix, &left, self.variables)?;
        require(
            adjoint.iter().all(Zero::is_zero) && !arithmetic.dot(&self.rhs, &left)?.is_zero(),
            Status::Rejected,
            "left witness does not contradict the original system",
        )?;
        Ok(json!({"type": "linearSystemInconsistent", "system": self.original}))
    }
}

pub(crate) fn polynomial(coefficients: &Value, arithmetic: &mut Arithmetic) -> Result<Vector> {
    let length = arithmetic.dimension(coefficients, 1)?;
    let coefficients = arithmetic.vector(coefficients, length)?;
    require(
        length == 1 || coefficients.last().is_some_and(|term| !term.is_zero()),
        Status::InvalidInput,
        "target polynomial has a redundant leading zero",
    )?;
    Ok(coefficients)
}

pub(crate) fn sum_of_squares(
    polynomial: &[Scalar],
    witness: &Value,
    arithmetic: &mut Arithmetic,
) -> Result<Value> {
    let [squares] = fields(witness, ["squares"])?;
    arithmetic.dimension(squares, 0)?;
    let mut total = vec![Scalar::zero(); polynomial.len()];
    for square in array(squares)? {
        let length = arithmetic.dimension(square, 1)?;
        let factor = arithmetic.vector(square, length)?;
        let active = factor.iter().rposition(|term| !term.is_zero());
        let Some(degree) = active else { continue };
        require(
            degree * 2 < polynomial.len(),
            Status::Rejected,
            "square exceeds the target polynomial degree",
        )?;
        for (i, left) in factor[..=degree].iter().enumerate() {
            for (j, right) in factor[..=degree].iter().enumerate() {
                let product = arithmetic.mul(left, right)?;
                total[i + j] = arithmetic.add(&total[i + j], &product)?;
            }
        }
    }
    require(
        total == polynomial,
        Status::Rejected,
        "squares do not reproduce the target polynomial",
    )?;
    Ok(json!({"type": "polynomialNonnegative", "coefficients": write_vector(polynomial)}))
}
