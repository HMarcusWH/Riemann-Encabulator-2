//! TSV replay driver for the independent exact P18a reference.

#![forbid(unsafe_code)]

use std::io::{self, BufRead, Write};

use p18a_selector::{
    opposed_product, positive_square_change, signed_selector_comparison,
    weighted_opposed_remainder, weighted_selector_distance, Bound, EnergyChange, Polarity,
};
use riemann_encabulator::rational::Rational;

fn rational(field: &str) -> Result<Rational, String> {
    let (numerator, denominator) = field.split_once('/').unwrap_or((field, "1"));
    let numerator = numerator
        .parse()
        .map_err(|_| "invalid numerator".to_string())?;
    let denominator = denominator
        .parse()
        .map_err(|_| "invalid denominator".to_string())?;
    Rational::new(numerator, denominator).map_err(|error| error.to_string())
}

fn vector(field: &str) -> Result<Vec<Rational>, String> {
    if field == "-" {
        return Ok(Vec::new());
    }
    field.split(',').map(rational).collect()
}

fn polarity(field: &str) -> Result<i8, String> {
    field
        .parse()
        .map_err(|_| "invalid polarity field".to_string())
}

fn energy_change(result: EnergyChange) -> String {
    format!(
        "{}\t{}\t{}",
        result.change, result.budget, result.within_budget
    )
}

fn bound(result: Bound) -> String {
    format!(
        "{}\t{}\t{}",
        result.value, result.budget, result.within_budget
    )
}

fn evaluate(line: &str) -> Result<String, String> {
    let mut fields = line.split('\t');
    let id = fields
        .next()
        .ok_or_else(|| "missing fixture ID".to_string())?;
    let fields: Vec<_> = fields.collect();
    let result = match fields.as_slice() {
        ["S", left, right, height] => {
            positive_square_change(rational(left)?, rational(right)?, rational(height)?)
                .map(energy_change)
        }
        ["C", pol, weights, left, right, heights] => {
            let (weights, left, right, heights) = (
                vector(weights)?,
                vector(left)?,
                vector(right)?,
                vector(heights)?,
            );
            Polarity::try_from(polarity(pol)?)
                .and_then(|pol| signed_selector_comparison(&weights, &left, &right, &heights, pol))
                .map(energy_change)
        }
        ["D", pol, weights, left, right] => {
            let (weights, left, right) = (vector(weights)?, vector(left)?, vector(right)?);
            Polarity::try_from(polarity(pol)?)
                .and_then(|pol| weighted_selector_distance(&weights, &left, &right, pol))
                .map(bound)
        }
        ["O", pol, e, o] => {
            let (e, o) = (rational(e)?, rational(o)?);
            Polarity::try_from(polarity(pol)?)
                .and_then(|pol| opposed_product(e, o, pol))
                .map(|row| {
                    format!(
                        "{}\t{}\t{}\t{}",
                        row.charge,
                        row.discrepancy,
                        row.cost,
                        bound(row.remainder)
                    )
                })
        }
        ["R", pol, weights, e, o] => {
            let (weights, e, o) = (vector(weights)?, vector(e)?, vector(o)?);
            Polarity::try_from(polarity(pol)?)
                .and_then(|pol| weighted_opposed_remainder(&weights, &e, &o, pol))
                .map(bound)
        }
        _ => return Err("unknown fixture shape".to_string()),
    };
    Ok(match result {
        Ok(value) => format!("{id}\tOK\t{value}"),
        Err(error) => format!("{id}\tERR\t{error:?}"),
    })
}

fn main() -> Result<(), String> {
    let output = io::stdout();
    let mut output = io::BufWriter::new(output.lock());
    for (index, line) in io::stdin().lock().lines().enumerate() {
        let line = line.map_err(|error| error.to_string())?;
        let value = evaluate(&line).map_err(|error| format!("fixture {}: {error}", index + 1))?;
        writeln!(output, "{value}").map_err(|error| error.to_string())?;
    }
    output.flush().map_err(|error| error.to_string())
}
