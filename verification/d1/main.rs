//! Verification-only driver. Build directly with the pinned Rust compiler.

#![forbid(unsafe_code)]

mod bareiss;
mod determinant;
mod dixon;
mod integer;
mod scalar;
mod small;
mod storage;
mod timing;

use std::io::{self, BufRead};
use std::mem::size_of;

use bareiss::{Metrics, Rational, ResultData};
use integer::Int;
use storage::{Descriptor, Fixed, Layout, Slab, StorageUse};

const HEADER: &str =
    "id\trows\tcols\trhs_cols\ta\tb\trow_scales\trank\taugmented_rank\tdeterminant\tsolution";
const MAX_ROWS: usize = 64;
const MAX_COLS: usize = 64;
const MAX_RHS: usize = 8;
// Keep the strided and packed payload reservations at 128 and 48 bytes per cell.
const STRIDED_WORDS: usize = 128 / size_of::<integer::Word>();
const PACKED_WORDS_PER_CELL: usize = 48 / size_of::<integer::Word>();
const BAD_PRIME_SCHEDULE: &[u32] = &[2, 3, 2_147_483_647];
const MAX_LIFTS: usize = 32;

struct OutputWidths {
    scale: usize,
    determinant: usize,
    determinant_folded_peak: usize,
    solution: usize,
}

struct Fixture<'a> {
    id: &'a str,
    matrix: Vec<Vec<Int>>,
    rhs: Vec<Vec<Int>>,
    scales: Vec<Int>,
    rank: usize,
    augmented_rank: usize,
    determinant: &'a str,
    solution: &'a str,
}

fn integer(value: &str) -> Result<Int, String> {
    Int::parse(value).map_err(|error| format!("invalid integer {value:?}: {error:?}"))
}

fn size(value: &str, limit: usize) -> Result<usize, String> {
    let value = value.parse::<usize>().map_err(|error| error.to_string())?;
    if value > limit {
        return Err(format!("fixture dimension {value} exceeds {limit}"));
    }
    Ok(value)
}

fn entries(field: &str, expected: usize) -> Result<Vec<Int>, String> {
    if expected == 0 && field == "-" {
        return Ok(Vec::new());
    }
    let values = field
        .split(',')
        .map(integer)
        .collect::<Result<Vec<_>, _>>()?;
    if values.len() != expected {
        return Err(format!(
            "expected {expected} fixture entries, found {}",
            values.len()
        ));
    }
    Ok(values)
}

fn matrix(field: &str, rows: usize, columns: usize) -> Result<Vec<Vec<Int>>, String> {
    let mut values = entries(field, rows * columns)?.into_iter();
    Ok((0..rows)
        .map(|_| values.by_ref().take(columns).collect())
        .collect())
}

impl<'a> Fixture<'a> {
    fn parse(line: &'a str) -> Result<Self, String> {
        let fields = line.split('\t').collect::<Vec<_>>();
        let [id, rows, cols, rhs_cols, a, b, row_scales, rank, augmented_rank, determinant, solution] =
            fields.as_slice()
        else {
            return Err("invalid fixture column count".into());
        };
        let rows = size(rows, MAX_ROWS)?;
        let cols = size(cols, MAX_COLS)?;
        let rhs_cols = size(rhs_cols, MAX_RHS)?;
        if id.is_empty() || rows == 0 || cols == 0 {
            return Err("invalid fixture ID or empty coefficient dimensions".into());
        }
        let scales = entries(row_scales, rows)?;
        if scales
            .iter()
            .any(|value| value.is_zero() || value.is_negative())
        {
            return Err("row scales must be positive".into());
        }
        Ok(Self {
            id,
            matrix: matrix(a, rows, cols)?,
            rhs: matrix(b, rows, rhs_cols)?,
            scales,
            rank: size(rank, rows.min(cols))?,
            augmented_rank: size(augmented_rank, rows.min(cols + rhs_cols))?,
            determinant,
            solution,
        })
    }

    fn determinant_text(
        &self,
        determinant: Option<&Int>,
    ) -> Result<(String, usize, usize, usize), String> {
        let Some(value) = determinant else {
            return Ok(("-".into(), 0, 0, 0));
        };
        #[cfg(not(d1_compact))]
        let (scale_bits, numerator, denominator) = {
            let mut scale = Int::one();
            for row_scale in &self.scales {
                scale = scale
                    .mul(row_scale)
                    .map_err(|error| format!("determinant scale: {error:?}"))?;
            }
            let divisor = value
                .gcd(&scale)
                .map_err(|error| format!("determinant gcd: {error:?}"))?;
            let numerator = value
                .div_exact(&divisor)
                .map_err(|error| format!("determinant numerator: {error:?}"))?;
            let denominator = scale
                .div_exact(&divisor)
                .map_err(|error| format!("determinant denominator: {error:?}"))?;
            (scale.bits(), numerator, denominator)
        };
        #[cfg(d1_compact)]
        let scale_bits = 0; // No raw scale product in this run.
        let (folded, folded_peak) = determinant::recover(value, &self.scales)
            .map_err(|error| format!("determinant recovery: {error:?}"))?;
        #[cfg(not(d1_compact))]
        if folded.numerator != numerator || folded.denominator != denominator {
            return Err("row-by-row cancellation changed determinant".into());
        }
        let width = folded.numerator.bits().max(folded.denominator.bits());
        Ok((
            fraction_text(&folded.numerator, &folded.denominator),
            scale_bits,
            width,
            folded_peak,
        ))
    }

    fn verify_bareiss(&self, result: &ResultData) -> Result<OutputWidths, String> {
        let (determinant, scale_bits, det_bits, folded_peak) =
            self.determinant_text(result.determinant.as_ref())?;
        if result.rank != self.rank || result.augmented_rank != self.augmented_rank {
            return Err(format!("rank mismatch on {}", self.id));
        }
        if determinant != self.determinant {
            return Err(format!("determinant mismatch on {}", self.id));
        }
        self.verify_solution(result.solution.as_deref())?;
        let solution_bits = result
            .solution
            .iter()
            .flatten()
            .flatten()
            .map(|value| value.numerator.bits().max(value.denominator.bits()))
            .max()
            .unwrap_or(0);
        Ok(OutputWidths {
            scale: scale_bits,
            determinant: det_bits,
            determinant_folded_peak: folded_peak,
            solution: solution_bits,
        })
    }

    fn verify_solution(&self, solution: Option<&[Vec<Rational>]>) -> Result<(), String> {
        let solution = solution_text(solution);
        if solution != self.solution {
            return Err(format!("solution mismatch on {}", self.id));
        }
        Ok(())
    }
}

fn fraction_text(numerator: &Int, denominator: &Int) -> String {
    if *denominator == Int::one() {
        numerator.to_string()
    } else {
        format!("{numerator}/{denominator}")
    }
}

fn solution_text(solution: Option<&[Vec<Rational>]>) -> String {
    match solution {
        Some(solution) => solution
            .iter()
            .flatten()
            .map(|value| fraction_text(&value.numerator, &value.denominator))
            .collect::<Vec<_>>()
            .join(","),
        None => "-".into(),
    }
}

fn report_bareiss(
    fixture: &Fixture<'_>,
    name: &str,
    storage: StorageUse,
    metrics: &Metrics,
    widths: OutputWidths,
) {
    println!(
        "bareiss\t{}\t{name}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
        fixture.id,
        metrics.input_bits,
        metrics.stored_bits,
        metrics.product_bits,
        metrics.update_bits,
        metrics.quotient_bits,
        metrics.output_bits,
        metrics.verification_bits,
        widths.scale,
        widths.determinant,
        widths.determinant_folded_peak,
        widths.solution,
        storage.reserved_bytes,
        storage.peak_payload_bytes,
        storage.moved_payload_words
    );
}

fn fraction_free(fixture: &Fixture<'_>) -> Result<(), String> {
    let rows = fixture.matrix.len();
    let columns = fixture.matrix[0].len() + fixture.rhs[0].len();
    let count = rows * columns;

    {
        let mut values = vec![Int::zero(); count];
        let mut fixed = Fixed::new(columns, &mut values);
        let mut metrics = Metrics::default();
        let result = bareiss::run_with(&fixture.matrix, &fixture.rhs, &mut metrics, &mut fixed)?;
        let widths = fixture.verify_bareiss(&result)?;
        report_bareiss(fixture, "fixed", fixed.usage(), &metrics, widths);
    }

    for (name, layout, words_per_cell) in [
        ("strided", Layout::Strided(STRIDED_WORDS), STRIDED_WORDS),
        ("packed", Layout::Packed, PACKED_WORDS_PER_CELL),
    ] {
        let mut table = vec![Descriptor::default(); count];
        let mut words = vec![0; count * words_per_cell];
        let mut slab = Slab::new(rows, columns, layout, &mut table, &mut words)?;
        let mut metrics = Metrics::default();
        let result = bareiss::run_with(&fixture.matrix, &fixture.rhs, &mut metrics, &mut slab)?;
        let widths = fixture.verify_bareiss(&result)?;
        report_bareiss(fixture, name, slab.usage(), &metrics, widths);
    }
    Ok(())
}

fn modular(fixture: &Fixture<'_>) -> Result<(), String> {
    // These are the declared applicability conditions for this solver. Other
    // systems are still tested by the rectangular fraction-free route.
    if fixture.matrix.len() != fixture.matrix[0].len()
        || fixture.rank != fixture.matrix.len()
        || fixture.rhs[0].is_empty()
    {
        return Ok(());
    }
    let schedule = if fixture.id.starts_with("bad-prime") {
        BAD_PRIME_SCHEDULE
    } else {
        dixon::PRIMES
    };
    let result = dixon::solve(&fixture.matrix, &fixture.rhs, schedule, MAX_LIFTS)
        .map_err(|error| format!("Dixon {}: {error:?}", fixture.id))?;
    fixture.verify_solution(Some(&result.solution))?;
    println!(
        "dixon\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
        fixture.id,
        result.prime,
        result.skipped_bad_primes,
        result.lift_steps,
        result.reconstruction_attempts,
        result.modulus_bits,
        result.metrics.input_bits,
        result.metrics.stored_bits,
        result.metrics.product_bits,
        result.metrics.update_bits,
        result.metrics.quotient_bits,
        result.metrics.output_bits,
        result.metrics.verification_bits
    );
    Ok(())
}

fn schedule_text(primes: &[u32]) -> String {
    primes
        .iter()
        .map(u32::to_string)
        .collect::<Vec<_>>()
        .join(",")
}

fn run() -> Result<(), String> {
    println!("d1\t1\t{}\t{}", size_of::<Int>(), size_of::<Descriptor>());
    println!(
        "limits\t{}\t{}\t{MAX_ROWS}\t{MAX_COLS}\t{MAX_RHS}\t{STRIDED_WORDS}\t{PACKED_WORDS_PER_CELL}\t{MAX_LIFTS}\t{}\t{}",
        integer::WORD_BITS,
        integer::MAX_BITS,
        schedule_text(BAD_PRIME_SCHEDULE),
        schedule_text(dixon::PRIMES)
    );
    for row in scalar::run()? {
        report_scalar(&row);
    }

    let input = io::stdin();
    let mut lines = input.lock().lines();
    if !matches!(lines.next(), Some(Ok(ref header)) if header == HEADER) {
        return Err("missing D1 fixture header".into());
    }
    let mut ids = std::collections::BTreeSet::new();
    for line in lines {
        let line = line.map_err(|error| error.to_string())?;
        let fixture = Fixture::parse(&line)?;
        if !ids.insert(fixture.id.to_owned()) {
            return Err(format!("duplicate fixture ID {}", fixture.id));
        }
        fraction_free(&fixture).map_err(|error| format!("{}: {error}", fixture.id))?;
        modular(&fixture)?;
    }
    if ids.is_empty() {
        return Err("missing D1 fixtures".into());
    }
    Ok(())
}

fn run_certificates() -> Result<(), String> {
    let input = io::read_to_string(io::stdin()).map_err(|error| error.to_string())?;
    for row in scalar::check_certificates(&input)? {
        report_scalar(&row);
    }
    Ok(())
}

fn report_scalar(row: &scalar::ScalarRow) {
    println!(
        "scalar\t{}\t{}\t{}\t{}\t{}",
        row.id, row.value, row.bound, row.retained_bits, row.scratch_bits
    );
}

fn run_i128(certificates: bool) -> Result<(), String> {
    let rows = if certificates {
        let input = io::read_to_string(io::stdin()).map_err(|error| error.to_string())?;
        small::check_certificates(&input)?
    } else {
        small::run()?
    };
    for row in rows {
        println!(
            "i128\t{}\t{}\t{}\t{}\t{}\t{:?}",
            row.id, row.value, row.bound, row.retained_bits, row.scratch_bits, row.outcome
        );
    }
    Ok(())
}

fn main() -> Result<(), String> {
    let arguments = std::env::args().skip(1).collect::<Vec<_>>();
    match arguments.as_slice() {
        [] => run(),
        [mode] if mode == "--certificates" => run_certificates(),
        [mode] if mode == "--i128" => run_i128(false),
        [mode] if mode == "--i128-certificates" => run_i128(true),
        [mode, ..] if cfg!(d1_compact) && matches!(mode.as_str(), "--timing" | "--timing-dry-run") => {
            Err("timing requires the default 4096-bit build".into())
        }
        [mode] if mode == "--timing-dry-run" => timing::run(0, 1, false),
        [mode, warmups, trials] if mode == "--timing" => {
            timing::run(size(warmups, 32)?, size(trials, 32)?, true)
        }
        _ => Err("usage: d1 [--certificates|--i128|--i128-certificates|--timing-dry-run|--timing WARMUPS TRIALS]".into()),
    }
}
