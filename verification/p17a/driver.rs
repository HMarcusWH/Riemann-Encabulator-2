//! Line-based fixture driver for the independent P17a/G01 replay.

#![forbid(unsafe_code)]

use std::io::{self, BufRead, Write};

use p17a_gram::{Failure, SignedBlock};
use riemann_encabulator::matrix::RationalMatrix;
use riemann_encabulator::rational::Rational;

fn failure(error: Failure) -> String {
    format!("{error:?}")
}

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

fn vector_text(entries: &[Rational]) -> String {
    if entries.is_empty() {
        return "-".to_owned();
    }
    entries
        .iter()
        .map(ToString::to_string)
        .collect::<Vec<_>>()
        .join(",")
}

fn evaluate(row: &str) -> Result<Vec<String>, String> {
    let fields: Vec<_> = row.split('\t').collect();
    let [id, x_text, y_text, weight, vector_field, background_field] = fields.as_slice() else {
        return Err("expected six fixture fields".to_string());
    };
    let x = vector(x_text)?;
    let y = vector(y_text)?;
    let direction = vector(vector_field)?;
    let block = SignedBlock::new(&x, &y, rational(weight)?).map_err(failure)?;
    let mut witness = vec![Rational::ZERO; x.len()];
    let summary = block.witness_into(&mut witness).map_err(failure)?;
    let checked = block.check_witness(summary, &witness).map_err(failure)?;
    let energy = block.energy(&direction).map_err(failure)?;

    let mut result = vec![
        (*id).to_string(),
        vector_text(&witness),
        summary.gram.aa.to_string(),
        summary.gram.bb.to_string(),
        summary.gram.ab.to_string(),
        summary.determinant.to_string(),
        summary.energy.to_string(),
        energy.to_string(),
        summary.strict_negative.to_string(),
    ];
    if summary.strict_negative {
        let mut positive = vec![Rational::ZERO; x.len()];
        let mut scratch = vec![Rational::ZERO; x.len()];
        let margin = checked
            .positive_into(&mut positive, &mut scratch)
            .map_err(failure)?;
        let (positive_inertia, negative_inertia, zero_inertia) = margin.inertia;
        result.extend([
            vector_text(&positive),
            margin.squared_norm.to_string(),
            margin.magnitude.to_string(),
            format!("{positive_inertia},{negative_inertia},{zero_inertia}"),
        ]);
    } else {
        result.extend(std::iter::repeat_n("-".to_string(), 4));
    }

    if *background_field == "-" {
        result.extend(std::iter::repeat_n("-".to_string(), 4));
    } else {
        let entries = vector(background_field)?;
        let background =
            RationalMatrix::new(x.len(), x.len(), &entries).map_err(|error| error.to_string())?;
        let result_background = checked.compare_background(background).map_err(failure)?;
        result.extend([
            result_background.frobenius_squared.to_string(),
            result_background.background_energy.to_string(),
            result_background.target_energy.to_string(),
            result_background.frobenius_certifies_negative.to_string(),
        ]);
    }
    Ok(result)
}

fn main() -> Result<(), String> {
    let output = io::stdout();
    let mut output = io::BufWriter::new(output.lock());
    for (index, line) in io::stdin().lock().lines().enumerate() {
        let line = line.map_err(|error| error.to_string())?;
        let result = evaluate(&line).map_err(|error| format!("fixture {}: {error}", index + 1))?;
        writeln!(output, "{}", result.join("\t")).map_err(|error| error.to_string())?;
    }
    output.flush().map_err(|error| error.to_string())
}
