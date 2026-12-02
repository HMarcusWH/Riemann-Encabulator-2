//! Bounded exact fraction-free D1 elimination and original-coordinate replay.

use super::integer::{Error as IntegerError, Int};

#[derive(Debug, Default)]
pub struct Metrics {
    pub input_bits: usize,
    pub stored_bits: usize,
    pub product_bits: usize,
    pub update_bits: usize,
    pub quotient_bits: usize,
    pub output_bits: usize,
    pub verification_bits: usize,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Rational {
    pub numerator: Int,
    pub denominator: Int,
}

#[derive(Debug)]
pub enum VerificationError {
    Shape(String),
    Arithmetic {
        stage: &'static str,
        cause: IntegerError,
    },
}

impl std::fmt::Display for VerificationError {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Shape(detail) => out.write_str(detail),
            Self::Arithmetic { stage, cause } => write!(out, "{stage}: {cause}"),
        }
    }
}

#[derive(Debug)]
pub struct ResultData {
    pub rank: usize,
    pub augmented_rank: usize,
    pub determinant: Option<Int>,
    /// Unique solution in variable-major order, with RHS columns in each row.
    pub solution: Option<Vec<Vec<Rational>>>,
}

/// Caller-owned storage for an indexed rectangle of coefficient and RHS cells.
/// The caller supplies capacity for the entire input rectangle before the run.
pub trait Cells {
    fn get(&self, row: usize, col: usize) -> Int;
    fn set(&mut self, row: usize, col: usize, value: Int) -> Result<(), String>;
}

#[cfg(d1_rank_skeleton)]
pub struct PivotStep {
    pub position: usize,
    pub active_row: usize,
    pub column: usize,
}

#[cfg(d1_rank_skeleton)]
type PivotObserver<'a> = &'a mut dyn FnMut(PivotStep);

#[cfg(test)]
struct FixedCells {
    width: usize,
    values: Vec<Int>,
}

#[cfg(test)]
impl Cells for FixedCells {
    fn get(&self, row: usize, col: usize) -> Int {
        self.values[row * self.width + col].clone()
    }

    fn set(&mut self, row: usize, col: usize, value: Int) -> Result<(), String> {
        self.values[row * self.width + col] = value;
        Ok(())
    }
}

#[derive(Clone, Copy)]
struct Shape {
    rows: usize,
    cols: usize,
    rhs_cols: usize,
    width: usize,
}

fn shape(matrix: &[Vec<Int>], rhs: &[Vec<Int>]) -> Result<Shape, String> {
    let rows = matrix.len();
    let cols = matrix.first().map_or(0, Vec::len);
    let rhs_cols = rhs.first().map_or(0, Vec::len);
    if matrix.iter().any(|row| row.len() != cols)
        || (!rhs.is_empty() && rhs.len() != rows)
        || rhs.iter().any(|row| row.len() != rhs_cols)
    {
        return Err("D1 matrix or right-hand side shape mismatch".into());
    }
    let width = cols
        .checked_add(rhs_cols)
        .ok_or("D1 matrix width overflow")?;
    Ok(Shape {
        rows,
        cols,
        rhs_cols,
        width,
    })
}

fn checked<T, E: std::fmt::Debug>(result: Result<T, E>, phase: &str) -> Result<T, String> {
    result.map_err(|error| format!("{phase}: {error:?}"))
}

fn observe(bits: &mut usize, value: &Int) {
    *bits = (*bits).max(value.bits());
}

#[cfg(test)]
pub fn run(
    matrix: &[Vec<Int>],
    rhs: &[Vec<Int>],
    work: &mut Metrics,
) -> Result<ResultData, String> {
    let shape = shape(matrix, rhs)?;
    let len = shape
        .rows
        .checked_mul(shape.width)
        .ok_or("D1 matrix size overflow")?;
    let mut cells = FixedCells {
        width: shape.width,
        values: vec![Int::zero(); len],
    };
    run_in(
        matrix,
        rhs,
        shape,
        work,
        &mut cells,
        true,
        #[cfg(d1_rank_skeleton)]
        None,
    )
}

pub fn run_with(
    matrix: &[Vec<Int>],
    rhs: &[Vec<Int>],
    work: &mut Metrics,
    cells: &mut impl Cells,
) -> Result<ResultData, String> {
    run_in(
        matrix,
        rhs,
        shape(matrix, rhs)?,
        work,
        cells,
        true,
        #[cfg(d1_rank_skeleton)]
        None,
    )
}

pub fn solve_with(
    matrix: &[Vec<Int>],
    rhs: &[Vec<Int>],
    work: &mut Metrics,
    cells: &mut impl Cells,
) -> Result<Vec<Vec<Rational>>, String> {
    run_in(
        matrix,
        rhs,
        shape(matrix, rhs)?,
        work,
        cells,
        false,
        #[cfg(d1_rank_skeleton)]
        None,
    )?
    .solution
    .ok_or_else(|| "D1 solve-only trial requires a unique solution".into())
}

/// Expose coefficient pivot positions to the separate rank-certificate prototype.
#[cfg(d1_rank_skeleton)]
pub fn rank_with(
    matrix: &[Vec<Int>],
    work: &mut Metrics,
    cells: &mut impl Cells,
    observer: PivotObserver<'_>,
) -> Result<usize, String> {
    Ok(run_in(
        matrix,
        &[],
        shape(matrix, &[])?,
        work,
        cells,
        false,
        Some(observer),
    )?
    .rank)
}

fn run_in(
    matrix: &[Vec<Int>],
    rhs: &[Vec<Int>],
    shape: Shape,
    work: &mut Metrics,
    cells: &mut impl Cells,
    determinant_requested: bool,
    #[cfg(d1_rank_skeleton)] mut observer: Option<PivotObserver<'_>>,
) -> Result<ResultData, String> {
    let Shape {
        rows,
        cols,
        rhs_cols,
        width,
    } = shape;
    for (row, entries) in matrix.iter().enumerate() {
        let right = rhs.get(row).into_iter().flatten();
        for (col, value) in entries.iter().chain(right).enumerate() {
            observe(&mut work.input_bits, value);
            observe(&mut work.stored_bits, value);
            cells.set(row, col, value.clone())?;
        }
    }

    let mut previous = Int::one();
    let mut rank = 0;
    let mut augmented_rank = 0;
    let mut odd_coefficient_permutation = false;
    for col in 0..width {
        let Some(pivot_row) = (augmented_rank..rows).find(|row| !cells.get(*row, col).is_zero())
        else {
            continue;
        };
        #[cfg(d1_rank_skeleton)]
        if let Some(observe_pivot) = &mut observer {
            observe_pivot(PivotStep {
                position: augmented_rank,
                active_row: pivot_row,
                column: col,
            });
        }
        if pivot_row != augmented_rank {
            for entry in 0..width {
                let top = cells.get(augmented_rank, entry);
                let bottom = cells.get(pivot_row, entry);
                // Shrink the longer cell before growing the shorter one.
                // In packed storage the full permutation needs no new words.
                let mut first = (augmented_rank, bottom);
                let mut second = (pivot_row, top);
                if first.1.magnitude().len() > second.1.magnitude().len() {
                    core::mem::swap(&mut first, &mut second);
                }
                cells.set(first.0, entry, first.1)?;
                cells.set(second.0, entry, second.1)?;
            }
            if col < cols {
                odd_coefficient_permutation = !odd_coefficient_permutation;
            }
        }

        // A missing active pivot leaves that column zero below all prior
        // pivots. After the coefficient columns, the remaining RHS pivots
        // measure the increase in rank on adjoining all RHS columns.
        let pivot = cells.get(augmented_rank, col);
        for row in augmented_rank + 1..rows {
            let factor = cells.get(row, col);
            for entry in col + 1..width {
                // Zero factors still require the pivot/previous scaling.
                let left = checked(pivot.mul(&cells.get(row, entry)), "Bareiss product")?;
                observe(&mut work.product_bits, &left);
                let right = checked(
                    factor.mul(&cells.get(augmented_rank, entry)),
                    "Bareiss product",
                )?;
                observe(&mut work.product_bits, &right);
                let update = checked(left.sub(&right), "Bareiss update")?;
                observe(&mut work.update_bits, &update);
                let quotient = checked(update.div_exact(&previous), "Bareiss exact division")?;
                observe(&mut work.quotient_bits, &quotient);
                observe(&mut work.stored_bits, &quotient);
                cells.set(row, entry, quotient)?;
            }
            cells.set(row, col, Int::zero())?;
        }
        previous = pivot;
        augmented_rank += 1;
        if col < cols {
            rank += 1;
        }
        if augmented_rank == rows {
            break;
        }
    }

    let determinant = if !determinant_requested || rows != cols {
        None
    } else if rows == 0 {
        Some(Int::one())
    } else if rank < cols {
        Some(Int::zero())
    } else {
        let last = cells.get(rows - 1, cols - 1);
        Some(if odd_coefficient_permutation {
            last.neg()
        } else {
            last
        })
    };
    if let Some(value) = &determinant {
        observe(&mut work.output_bits, value);
    }

    let solution = if rhs_cols > 0 && rank == cols && augmented_rank == rank {
        let solution = solve_triangle(cells, shape, work)?;
        if !verify_solution(matrix, rhs, &solution, work).map_err(|error| error.to_string())? {
            return Err("D1 exact original-coordinate residual verification failed".into());
        }
        Some(solution)
    } else {
        None
    };
    Ok(ResultData {
        rank,
        augmented_rank,
        determinant,
        solution,
    })
}

fn solve_triangle(
    cells: &impl Cells,
    shape: Shape,
    work: &mut Metrics,
) -> Result<Vec<Vec<Rational>>, String> {
    let Shape { cols, rhs_cols, .. } = shape;
    let mut solution: Vec<_> = (0..cols).map(|_| Vec::with_capacity(rhs_cols)).collect();
    if cols == 0 {
        return Ok(solution);
    }
    // The last Bareiss coefficient pivot is the determinant of the selected
    // nonsingular row minor. Cramer's rule makes each determinant-scaled
    // unknown integral, so triangular substitution uses only exact division.
    let mut common = cells.get(cols - 1, cols - 1);
    if common.is_negative() {
        common = common.neg();
    }
    for rhs_col in 0..rhs_cols {
        let mut scaled = vec![Int::zero(); cols];
        for row in (0..cols).rev() {
            let mut residual =
                checked(common.mul(&cells.get(row, cols + rhs_col)), "solve product")?;
            observe(&mut work.product_bits, &residual);
            for (col, value) in scaled.iter().enumerate().skip(row + 1) {
                let term = checked(cells.get(row, col).mul(value), "solve product")?;
                observe(&mut work.product_bits, &term);
                residual = checked(residual.sub(&term), "solve update")?;
                observe(&mut work.update_bits, &residual);
            }
            let value = checked(
                residual.div_exact(&cells.get(row, row)),
                "solve exact division",
            )?;
            observe(&mut work.quotient_bits, &value);
            observe(&mut work.stored_bits, &value);
            scaled[row] = value;
        }
        for (row, value) in scaled.into_iter().enumerate() {
            let gcd = checked(value.gcd(&common), "solution normalization gcd")?;
            let numerator = checked(value.div_exact(&gcd), "solution normalization numerator")?;
            let denominator =
                checked(common.div_exact(&gcd), "solution normalization denominator")?;
            for entry in [&numerator, &denominator] {
                observe(&mut work.quotient_bits, entry);
                observe(&mut work.output_bits, entry);
            }
            solution[row].push(Rational {
                numerator,
                denominator,
            });
        }
    }
    Ok(solution)
}

/// Verify the returned rational entries with an exact residual in the input
/// matrix coordinates, independently of the pivot sequence and row transform.
pub fn verify_solution(
    matrix: &[Vec<Int>],
    rhs: &[Vec<Int>],
    solution: &[Vec<Rational>],
    work: &mut Metrics,
) -> Result<bool, VerificationError> {
    fn checked<T>(
        result: Result<T, IntegerError>,
        stage: &'static str,
    ) -> Result<T, VerificationError> {
        result.map_err(|cause| VerificationError::Arithmetic { stage, cause })
    }

    let Shape { cols, rhs_cols, .. } = shape(matrix, rhs).map_err(VerificationError::Shape)?;
    if solution.len() != cols || solution.iter().any(|row| row.len() != rhs_cols) {
        return Ok(false);
    }
    for column in 0..rhs_cols {
        let values = solution.iter().map(|row| &row[column]);
        let mut common = Int::one();
        for value in values.clone() {
            if value.denominator.is_zero() || value.denominator.is_negative() {
                return Ok(false);
            }
            let gcd = checked(
                common.gcd(&value.denominator),
                "verification denominator gcd",
            )?;
            let reduced = checked(common.div_exact(&gcd), "verification denominator quotient")?;
            common = checked(
                reduced.mul(&value.denominator),
                "verification common denominator",
            )?;
            observe(&mut work.verification_bits, &common);
        }
        let mut scaled = Vec::with_capacity(cols);
        for value in values {
            let quotient = checked(common.div_exact(&value.denominator), "verification scale")?;
            let product = checked(
                value.numerator.mul(&quotient),
                "verification scaled numerator",
            )?;
            observe(&mut work.verification_bits, &product);
            scaled.push(product);
        }
        for (row, right) in matrix.iter().zip(rhs) {
            let mut sum = Int::zero();
            for (entry, value) in row.iter().zip(&scaled) {
                let term = checked(entry.mul(value), "verification product")?;
                observe(&mut work.verification_bits, &term);
                sum = checked(sum.add(&term), "verification sum")?;
                observe(&mut work.verification_bits, &sum);
            }
            let expected = checked(common.mul(&right[column]), "verification right-hand side")?;
            observe(&mut work.verification_bits, &expected);
            if sum != expected {
                return Ok(false);
            }
        }
    }
    Ok(true)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn integer(value: i32) -> Int {
        Int::parse(&value.to_string()).unwrap()
    }

    fn matrix(rows: &[&[i32]]) -> Vec<Vec<Int>> {
        rows.iter()
            .map(|row| row.iter().copied().map(integer).collect())
            .collect()
    }

    #[test]
    fn solves_repeated_rhs_with_a_row_swap_and_verifies_residuals() {
        let a = matrix(&[&[0, 1], &[2, 3]]);
        let rhs = matrix(&[&[4, 8], &[5, 10]]);
        let mut work = Metrics::default();
        let result = run(&a, &rhs, &mut work).unwrap();
        assert_eq!((result.rank, result.augmented_rank), (2, 2));
        assert_eq!(result.determinant, Some(integer(-2)));
        let mut answer = result.solution.unwrap();
        assert_eq!(
            answer[0][0],
            Rational {
                numerator: integer(-7),
                denominator: integer(2)
            }
        );
        assert_eq!(
            answer[0][1],
            Rational {
                numerator: integer(-7),
                denominator: integer(1)
            }
        );
        assert_eq!(
            answer[1][0],
            Rational {
                numerator: integer(4),
                denominator: integer(1)
            }
        );
        assert_eq!(
            answer[1][1],
            Rational {
                numerator: integer(8),
                denominator: integer(1)
            }
        );
        assert!(work.verification_bits > 0);
        answer[0][1].numerator = integer(7);
        assert!(!verify_solution(&a, &rhs, &answer, &mut work).unwrap());
    }

    #[test]
    fn skipped_coefficient_column_and_inconsistent_rhs_raise_augmented_rank() {
        let a = matrix(&[&[0, 2, 1], &[0, 4, 2], &[0, 1, 3]]);
        let mut right = matrix(&[&[1], &[2], &[-1]]);
        let mut work = Metrics::default();
        let result = run(&a, &right, &mut work).unwrap();
        assert_eq!((result.rank, result.augmented_rank), (2, 2));
        assert_eq!(result.determinant, Some(Int::zero()));
        assert!(result.solution.is_none());
        right[1][0] = integer(3);
        let result = run(&a, &right, &mut work).unwrap();
        assert_eq!((result.rank, result.augmented_rank), (2, 3));
        assert_eq!(result.determinant, Some(Int::zero()));
        assert!(result.solution.is_none());
    }

    #[test]
    fn pivot_row_swap_fits_tight_packed_storage() {
        use crate::storage::{Descriptor, Layout, Slab};

        let wide = Int::from_magnitude(&[0, 1], false).unwrap();
        let a = vec![vec![Int::zero(), Int::zero()], vec![wide, Int::one()]];
        let mut table = [Descriptor::default(); 4];
        let mut words = [0; 3];
        let mut cells = Slab::new(2, 2, Layout::Packed, &mut table, &mut words).unwrap();
        let result = run_with(&a, &[], &mut Metrics::default(), &mut cells).unwrap();
        assert_eq!((result.rank, result.augmented_rank), (1, 1));
        assert_eq!(result.determinant, Some(Int::zero()));
    }

    #[test]
    fn rectangular_systems_and_independent_determinant_runs() {
        let mut work = Metrics::default();
        let taller = matrix(&[&[1, 0], &[0, -2], &[2, 4]]);
        let rhs = matrix(&[&[7], &[-6], &[26]]);
        let result = run(&taller, &rhs, &mut work).unwrap();
        assert_eq!((result.rank, result.augmented_rank), (2, 2));
        assert_eq!(result.determinant, None);
        assert!(result.solution.is_some());
        let diagonal = matrix(&[&[2, 0, 0], &[0, 3, 0], &[0, 0, 5]]);
        for empty in [&[][..], &[vec![], vec![], vec![]][..]] {
            let result = run(&diagonal, empty, &mut work).unwrap();
            assert_eq!(result.determinant, Some(integer(30)));
            assert_eq!((result.rank, result.augmented_rank), (3, 3));
            assert!(result.solution.is_none());
        }
        let empty = run(&[], &[], &mut work).unwrap();
        assert_eq!(empty.determinant, Some(Int::one()));
    }
}
