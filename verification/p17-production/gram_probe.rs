//! Line-based fixture driver for the independent P17a/G01 replay.

#![forbid(unsafe_code)]

use std::io::{self, BufRead, Write};

use riemann_encabulator::gram_witness::{GramWitnessError as Failure, SignedBlock};
use riemann_encabulator::wide::{Rational128 as Rational, Rational128Matrix as RationalMatrix};

fn evidence_text(value: &Rational) -> String {
    format!("{}/{}", value.numerator(), value.denominator())
}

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
        .map(evidence_text)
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
        evidence_text(&summary.gram.aa),
        evidence_text(&summary.gram.bb),
        evidence_text(&summary.gram.ab),
        evidence_text(&summary.determinant),
        evidence_text(&summary.energy),
        evidence_text(&energy),
        summary.strict_negative.to_string(),
    ];
    if summary.strict_negative {
        let mut positive = vec![Rational::ZERO; x.len()];
        let mut scratch = vec![Rational::ZERO; x.len()];
        let margin = checked
            .positive_into(&mut positive, &mut scratch)
            .map_err(failure)?;
        let positive_inertia = margin.inertia.positive;
        let negative_inertia = margin.inertia.negative;
        let zero_inertia = margin.inertia.zero;
        result.extend([
            vector_text(&positive),
            evidence_text(&margin.squared_norm),
            evidence_text(&margin.magnitude),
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
            evidence_text(&result_background.frobenius_squared),
            evidence_text(&result_background.background_energy),
            evidence_text(&result_background.target_energy),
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
