//! Standalone H13 residual timing driver. The Python runner stages the exact arithmetic modules.

#![forbid(unsafe_code)]

use std::hint::black_box;
use std::io::{self, Read};
use std::time::Instant;

const ORDER: usize = 13;
const HEADER: &str = "id\tshift_denominator\titerations\texpected_squared_residual\tretained_bits";
const LANES: [&str; 2] = ["checked-i128", "fixed-limbs"];

struct Case<'a> {
    id: &'a str,
    shift_denominator: usize,
    iterations: usize,
    expected: &'a str,
    retained_bits: usize,
}

struct Sample {
    total_ns: Option<u128>,
    retained_bits: usize,
    scratch_bits: usize,
    rational_bytes: usize,
}

// These adapters expand inside the existing module scope. They reuse the
// original kernels and keep the solver timing driver and its sources intact.
macro_rules! limb_trials {
    () => {
        pub(crate) fn trial(
            case: &crate::Case<'_>,
            repeats: usize,
            measured: bool,
        ) -> Result<crate::Sample, String> {
            let matrix = (0..crate::ORDER * crate::ORDER)
                .map(|index| {
                    Rat::from_small(1, (index / crate::ORDER + index % crate::ORDER + 1) as u64)
                })
                .collect::<Result<Vec<_>, _>>()?;
            let shift = Rat::from_small(1, case.shift_denominator as u64)?.neg();
            let expected = Rat::parse(case.expected, &mut Widths::default())?;
            crate::evaluate(
                case,
                repeats,
                measured,
                std::mem::size_of::<Rat>(),
                &expected,
                || {
                    let matrix = std::hint::black_box(&matrix);
                    let shift = std::hint::black_box(&shift);
                    let mut widths = Widths::default();
                    let mut total = Rat::zero();
                    for (index, entry) in matrix.iter().enumerate() {
                        let adjusted;
                        let residual = if index / crate::ORDER == index % crate::ORDER {
                            adjusted = entry.add(shift, &mut widths)?;
                            &adjusted
                        } else {
                            entry
                        };
                        widths.retain(residual);
                        let square = residual.mul(residual, &mut widths)?;
                        total = total.add(&square, &mut widths)?;
                    }
                    Ok((total, widths.retained, widths.scratch))
                },
            )
        }
    };
}

macro_rules! native_trials {
    () => {
        pub(crate) fn trial(
            case: &crate::Case<'_>,
            repeats: usize,
            measured: bool,
        ) -> Result<crate::Sample, String> {
            let matrix: Vec<_> = (0..crate::ORDER * crate::ORDER)
                .map(|index| Rat {
                    n: 1,
                    d: (index / crate::ORDER + index % crate::ORDER + 1) as i128,
                })
                .collect();
            let shift = Rat {
                n: 1,
                d: case.shift_denominator as i128,
            };
            let expected = Rat::parse(case.expected, &mut Widths::default())
                .map_err(|error| format!("{error:?}"))?;
            crate::evaluate(
                case,
                repeats,
                measured,
                std::mem::size_of::<Rat>(),
                &expected,
                || {
                    let matrix = std::hint::black_box(&matrix);
                    let mut widths = Widths::default();
                    let total = squared_residual(
                        crate::ORDER,
                        0,
                        |row, col| matrix[row * crate::ORDER + col],
                        |_, _| Rat::ZERO,
                        std::hint::black_box(shift),
                        &mut widths,
                    )
                    .map_err(|error| format!("{error:?}"))?;
                    Ok((total, widths.retained as usize, widths.scratch as usize))
                },
            )
        }
    };
}

#[allow(dead_code)]
mod integer;
#[allow(dead_code)]
mod scalar;
#[allow(dead_code)]
mod small;

fn evaluate<R: Eq>(
    case: &Case<'_>,
    repeats: usize,
    measured: bool,
    rational_bytes: usize,
    expected: &R,
    mut calculate: impl FnMut() -> Result<(R, usize, usize), String>,
) -> Result<Sample, String> {
    let mut sample = Sample {
        total_ns: measured.then_some(0),
        retained_bits: 0,
        scratch_bits: 0,
        rational_bytes,
    };
    for _ in 0..repeats {
        let start = measured.then(Instant::now);
        let calculation = black_box(calculate());
        let elapsed = start.map(|clock| clock.elapsed().as_nanos());
        let (result, retained_bits, scratch_bits) = calculation?;
        if result != *expected || retained_bits != case.retained_bits {
            return Err(format!(
                "{} did not match the pinned exact residual",
                case.id
            ));
        }
        if let (Some(total), Some(delta)) = (sample.total_ns.as_mut(), elapsed) {
            *total = total
                .checked_add(delta)
                .ok_or("scalar timing total overflow")?;
        }
        sample.retained_bits = sample.retained_bits.max(retained_bits);
        sample.scratch_bits = sample.scratch_bits.max(scratch_bits);
    }
    Ok(sample)
}

fn parse_limit(value: &str, maximum: usize) -> Result<usize, String> {
    value
        .parse::<usize>()
        .ok()
        .filter(|count| *count > 0 && *count <= maximum)
        .ok_or_else(|| "invalid scalar timing count".into())
}

fn parse_case(line: &str) -> Result<Case<'_>, String> {
    let fields: Vec<_> = line.split('\t').collect();
    let [id, shift_denominator, iterations, expected, retained_bits] = fields.as_slice() else {
        return Err("invalid scalar timing fixture".into());
    };
    let shift_denominator = parse_limit(shift_denominator, 13)?;
    let iterations = parse_limit(iterations, 64)?;
    let retained_bits = parse_limit(retained_bits, integer::MAX_BITS)?;
    Ok(Case {
        id,
        shift_denominator,
        iterations,
        expected,
        retained_bits,
    })
}

fn run(warmups: usize, trials: usize, measured: bool) -> Result<(), String> {
    let mut fixture_input = String::new();
    io::stdin()
        .read_to_string(&mut fixture_input)
        .map_err(|error| error.to_string())?;
    let mut rows = fixture_input.lines();
    if rows.next() != Some(HEADER) {
        return Err("unexpected scalar timing fixture schema".into());
    }
    let mut ids = std::collections::BTreeSet::new();
    let mut cases = Vec::new();
    for row in rows {
        let case = parse_case(row)?;
        if case.id.is_empty() || !ids.insert(case.id) {
            return Err("duplicate or empty scalar fixture ID".into());
        }
        cases.push(case);
    }
    if cases.len() != 3 {
        return Err("expected three scalar timing fixtures".into());
    }
    println!(
        "scalar-timing\t1\t{}\t{}",
        integer::Word::BITS,
        integer::MAX_BITS
    );
    for case in &cases {
        let iterations = if measured { case.iterations } else { 1 };
        for round in 0..warmups + trials {
            for offset in 0..LANES.len() {
                let lane = (round + offset) % LANES.len();
                let sampled = measured && round >= warmups;
                let sample = match lane {
                    0 => small::trial(case, iterations, sampled),
                    _ => scalar::trial(case, iterations, sampled),
                }
                .map_err(|error| format!("{} {}: {error}", case.id, LANES[lane]))?;
                if round >= warmups {
                    let elapsed = sample
                        .total_ns
                        .map_or_else(|| "-".into(), |value| value.to_string());
                    println!(
                        "trial\t{}\t{}\t{}\t{iterations}\t{elapsed}\t{}\t{}\t{}",
                        case.id,
                        LANES[lane],
                        round - warmups,
                        sample.retained_bits,
                        sample.scratch_bits,
                        sample.rational_bytes,
                    );
                }
            }
        }
    }
    Ok(())
}

fn main() -> Result<(), String> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [flag] if flag == "--dry" => run(0, 1, false),
        [flag, warmups, trials] if flag == "--measure" => {
            run(parse_limit(warmups, 32)?, parse_limit(trials, 32)?, true)
        }
        _ => Err("usage: scalar-timing --dry | --measure WARMUPS TRIALS".into()),
    }
}
