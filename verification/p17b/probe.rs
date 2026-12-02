//! Exercise the verification-only completion with independently generated cases.

#![forbid(unsafe_code)]

use std::io::{self, BufRead};

use p17b_completion::{
    check_completion, check_zero_sum_restriction, completion_vector_into, Completion,
    CompletionError, RankBound, Restriction,
};
use riemann_encabulator::{matrix::RationalMatrix, rational::Rational};

fn rational(text: &str) -> Result<Rational, String> {
    let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
    let numerator = numerator.parse().map_err(|_| "invalid numerator")?;
    let denominator = denominator.parse().map_err(|_| "invalid denominator")?;
    Rational::new(numerator, denominator).map_err(|error| error.to_string())
}

fn rational_list(text: &str) -> Result<Vec<Rational>, String> {
    text.split(',').map(rational).collect()
}

fn display(value: Rational) -> String {
    if value.denominator() == 1 {
        value.numerator().to_string()
    } else {
        format!("{}/{}", value.numerator(), value.denominator())
    }
}

fn solve(line: &str) -> Result<String, String> {
    let columns: Vec<_> = line.split('\t').collect();
    let [case, order, pivot, entries, vector] = columns.as_slice() else {
        return Err("invalid case row".into());
    };
    let order = order.parse::<usize>().map_err(|_| "invalid order")?;
    let pivot = pivot.parse::<usize>().map_err(|_| "invalid pivot")?;
    let entries = rational_list(entries)?;
    let vector = rational_list(vector)?;
    let matrix = RationalMatrix::new(order, order, &entries).map_err(|error| error.to_string())?;
    let sentinel = Rational::from_integer(42);
    let mut output = vec![sentinel; order];
    let mut scratch = vec![sentinel; order];
    match completion_vector_into(matrix, pivot, &mut output, &mut scratch) {
        Ok(Completion::Complete(completed)) => {
            let expected = check_completion(matrix, completed.vector());
            if expected != Ok(Some(completed))
                || check_zero_sum_restriction(matrix, pivot) != Ok(Restriction::Vanishes)
            {
                return Err(format!("completion replay disagrees for {case}"));
            }
            let category = match completed.rank_bound() {
                RankBound::Zero => "zero",
                RankBound::One => "one",
                RankBound::AtMostTwo => "at-most-two",
            };
            let coefficients: Vec<_> = completed.vector().iter().copied().map(display).collect();
            let energy = completed
                .quadratic(&vector)
                .map_err(|error| format!("{error:?}"))?;
            if matrix.quadratic(&vector) != Ok(energy) {
                return Err(format!("dense quadratic replay disagrees for {case}"));
            }
            Ok(format!(
                "{case}\tcomplete\t{category}\t{}\t{}",
                coefficients.join(","),
                display(energy)
            ))
        }
        Ok(Completion::Nonmatching(pairing)) => {
            if output.iter().any(|&value| value != sentinel)
                || check_zero_sum_restriction(matrix, pivot) != Ok(Restriction::Nonzero(pairing))
            {
                return Err(format!("nonmatching replay disagrees for {case}"));
            }
            Ok(format!("{case}\tnonmatching"))
        }
        Err(CompletionError::Asymmetric) => Ok(format!("{case}\tasymmetric")),
        Err(error) => Err(format!("{case} produced {error:?}")),
    }
}

fn main() -> Result<(), String> {
    for line in io::stdin().lock().lines() {
        println!("{}", solve(&line.map_err(|error| error.to_string())?)?);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use riemann_encabulator::Error;

    use super::*;

    #[test]
    fn rejects_unmatched_diagonal_and_asymmetric_reconstruction() {
        let entries = [Rational::ONE; 4];
        let matrix = RationalMatrix::new(2, 2, &entries).unwrap();
        let altered = [Rational::ZERO, Rational::ONE];
        assert_eq!(check_completion(matrix, &altered), Ok(None));
        assert_eq!(
            check_completion(matrix, &[]),
            Err(CompletionError::CandidateLength)
        );

        let asymmetric = [Rational::ZERO, Rational::ONE, Rational::ZERO, Rational::ONE];
        let matrix = RationalMatrix::new(2, 2, &asymmetric).unwrap();
        assert_eq!(
            check_zero_sum_restriction(matrix, 0),
            Err(CompletionError::Asymmetric)
        );
    }

    #[test]
    fn nonzero_pairing_reports_original_coordinates_and_value() {
        let entries = [Rational::ONE, Rational::ZERO, Rational::ZERO, Rational::ONE];
        let matrix = RationalMatrix::new(2, 2, &entries).unwrap();
        let Restriction::Nonzero(pairing) = check_zero_sum_restriction(matrix, 0).unwrap() else {
            panic!("identity matrix has a nonzero zero-sum restriction");
        };
        assert_eq!(
            (pairing.row, pairing.column, pairing.value),
            (1, 1, Rational::from_integer(2))
        );
    }

    #[test]
    fn preflight_failures_leave_caller_buffers_untouched() {
        let sentinel = Rational::from_integer(41);
        let entries = [Rational::ZERO; 4];
        let empty = RationalMatrix::new(0, 0, &[]).unwrap();
        let rectangle = RationalMatrix::new(1, 4, &entries).unwrap();
        let matrix = RationalMatrix::new(2, 2, &entries).unwrap();
        assert_eq!(
            check_zero_sum_restriction(empty, 0),
            Err(CompletionError::Empty)
        );
        assert_eq!(
            check_zero_sum_restriction(rectangle, 0),
            Err(CompletionError::NotSquare)
        );
        assert_eq!(
            check_zero_sum_restriction(matrix, 2),
            Err(CompletionError::PivotOutOfBounds)
        );

        let mut output = [sentinel; 2];
        let mut scratch = [sentinel; 2];
        assert_eq!(
            completion_vector_into(matrix, 0, &mut output[..1], &mut scratch),
            Err(CompletionError::OutputLength)
        );
        assert_eq!(
            completion_vector_into(matrix, 0, &mut output, &mut scratch[..1]),
            Err(CompletionError::InsufficientScratch)
        );
        assert_eq!(output, [sentinel; 2]);
        assert_eq!(scratch, [sentinel; 2]);
    }

    #[test]
    fn staged_arithmetic_failure_preserves_entire_output() {
        let max = i64::MAX;
        let off = Rational::new(max / 2 + 1, max).unwrap();
        let values = [Rational::ONE, off, off, Rational::new(1, max).unwrap()];
        let matrix = RationalMatrix::new(2, 2, &values).unwrap();
        assert_eq!(
            check_zero_sum_restriction(matrix, 0),
            Ok(Restriction::Vanishes)
        );
        let sentinel = Rational::from_integer(41);
        let mut output = [sentinel; 2];
        let mut scratch = [sentinel; 2];
        assert_eq!(
            completion_vector_into(matrix, 0, &mut output, &mut scratch),
            Err(CompletionError::Arithmetic(Error::Overflow))
        );
        assert_eq!(output, [sentinel; 2]);
        assert_eq!(scratch, [Rational::new(1, 2).unwrap(), sentinel]);
    }

    #[test]
    fn structured_quadratic_validates_length_and_short_circuits_zero_sum() {
        let entries = [Rational::from_integer(4); 4];
        let matrix = RationalMatrix::new(2, 2, &entries).unwrap();
        let mut output = [Rational::ZERO; 2];
        let mut scratch = [Rational::ZERO; 2];
        let Completion::Complete(completed) =
            completion_vector_into(matrix, 0, &mut output, &mut scratch).unwrap()
        else {
            panic!("constant matrix should complete");
        };
        assert_eq!(completed.quadratic(&[]), Err(CompletionError::VectorLength));
        let max = Rational::from_integer(i64::MAX);
        assert_eq!(
            completed.quadratic(&[max, max.checked_neg().unwrap()]),
            Ok(Rational::ZERO)
        );
        assert_eq!(
            completed.quadratic(&[max, Rational::ZERO]),
            Err(CompletionError::Arithmetic(Error::Overflow))
        );
    }
}
