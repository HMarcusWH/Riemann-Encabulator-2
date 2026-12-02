//! Standalone host probe for exact rational determinants and rank certificates.

#![forbid(unsafe_code)]

#[allow(dead_code)]
#[path = "../d1/bareiss.rs"]
mod bareiss;
#[path = "../d1/determinant.rs"]
mod determinant;
#[allow(dead_code)]
#[path = "../d1/integer.rs"]
mod integer;
#[allow(dead_code)]
#[path = "../d1/storage.rs"]
mod storage;

mod checker;
mod fraction;
mod matrix;
mod producer;

use std::io::{self, BufRead};

use bareiss::Rational;
use integer::Int;
use matrix::Matrix;

fn parse_fraction(text: &str) -> Result<Rational, String> {
    let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
    Ok(Rational {
        numerator: Int::parse(numerator).map_err(|error| error.to_string())?,
        denominator: Int::parse(denominator).map_err(|error| error.to_string())?,
    })
}

fn display(value: &Rational) -> String {
    if value.denominator == Int::one() {
        value.numerator.to_string()
    } else {
        format!("{}/{}", value.numerator, value.denominator)
    }
}

fn csv<T>(values: &[T], format: impl FnMut(&T) -> String) -> String {
    if values.is_empty() {
        "-".into()
    } else {
        values.iter().map(format).collect::<Vec<_>>().join(",")
    }
}

fn run_case(line: &str) -> Result<String, String> {
    let fields: Vec<_> = line.split('\t').collect();
    let [id, rows, columns, entries] = fields.as_slice() else {
        return Err("invalid P20a fixture row".into());
    };
    let rows = rows.parse::<usize>().map_err(|error| error.to_string())?;
    let columns = columns
        .parse::<usize>()
        .map_err(|error| error.to_string())?;
    if rows > 64 || columns > 64 {
        return Err("P20a fixture dimension exceeds 64".into());
    }
    let entries = if *entries == "-" {
        Vec::new()
    } else {
        entries
            .split(',')
            .map(parse_fraction)
            .collect::<Result<Vec<_>, _>>()?
    };
    let matrix =
        Matrix::new(rows, columns, &entries).map_err(|error| format!("{id}: {error:?}"))?;
    let certificate =
        producer::rank_with_certificate(matrix).map_err(|error| format!("{id}: {error:?}"))?;
    let rank = certificate.rows.len();
    let determinant = if rows == columns {
        let value = producer::determinant(matrix).map_err(|error| format!("{id}: {error:?}"))?;
        if value.numerator.is_zero() == (rank == rows) {
            return Err(format!(
                "{id}: exact determinant disagrees with certified rank"
            ));
        }
        display(&value)
    } else {
        "-".into()
    };
    Ok(format!(
        "{id}\t{determinant}\t{rank}\t{}\t{}\t{}",
        csv(&certificate.rows, usize::to_string),
        csv(&certificate.columns, usize::to_string),
        csv(&certificate.coefficients, display),
    ))
}

fn main() -> Result<(), String> {
    for line in io::stdin().lock().lines() {
        println!("{}", run_case(&line.map_err(|error| error.to_string())?)?);
    }
    Ok(())
}

#[cfg(test)]
mod tests;
