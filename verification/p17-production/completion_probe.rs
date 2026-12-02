//! Exercise the verification-only completion with independently generated cases.

#![forbid(unsafe_code)]

use std::io::{self, BufRead};

use riemann_encabulator::completion::{
    check_completion, check_zero_sum_restriction, completion_vector_into, Completion,
    CompletionError, CompletionRankBound as RankBound, Restriction,
};
use riemann_encabulator::wide::{Rational128 as Rational, Rational128Matrix as RationalMatrix};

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
    let sentinel = Rational::from_i128(42);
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
