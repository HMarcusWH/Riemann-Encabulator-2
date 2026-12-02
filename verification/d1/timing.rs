//! Matched cold solve trials, separate from the untimed D1 report.

use std::hint::black_box;
use std::io::{self, BufRead};
use std::mem::size_of;
use std::time::Instant;

use super::bareiss::{self, Metrics, Rational};
use super::storage::{Descriptor, Fixed, Layout, Slab, StorageUse};
use super::{dixon, size, Fixture, Int, HEADER, MAX_LIFTS, PACKED_WORDS_PER_CELL, STRIDED_WORDS};

const MAX_ITERATIONS: usize = 512;

#[derive(Clone, Copy)]
enum Solver {
    Fixed,
    Strided,
    Packed,
    Dixon,
}

const SOLVERS: [Solver; 4] = [
    Solver::Fixed,
    Solver::Strided,
    Solver::Packed,
    Solver::Dixon,
];

impl Solver {
    fn name(self) -> &'static str {
        match self {
            Self::Fixed => "fixed",
            Self::Strided => "strided",
            Self::Packed => "packed",
            Self::Dixon => "dixon",
        }
    }

    fn solve(
        self,
        fixture: &Fixture<'_>,
    ) -> Result<(Vec<Vec<Rational>>, Option<StorageUse>), String> {
        let rows = fixture.matrix.len();
        let width = fixture.matrix[0].len() + fixture.rhs[0].len();
        let count = rows * width;
        let mut metrics = Metrics::default();
        let (solution, usage) = match self {
            Self::Fixed => {
                let mut values = vec![Int::zero(); count];
                let mut cells = Fixed::new(width, &mut values);
                let answer =
                    bareiss::solve_with(&fixture.matrix, &fixture.rhs, &mut metrics, &mut cells)?;
                (answer, Some(cells.usage()))
            }
            Self::Strided | Self::Packed => {
                let (layout, words_per_cell) = match self {
                    Self::Strided => (Layout::Strided(STRIDED_WORDS), STRIDED_WORDS),
                    _ => (Layout::Packed, PACKED_WORDS_PER_CELL),
                };
                let mut descriptors = vec![Descriptor::default(); count];
                let mut words = vec![0; count * words_per_cell];
                let mut cells = Slab::new(rows, width, layout, &mut descriptors, &mut words)?;
                let answer =
                    bareiss::solve_with(&fixture.matrix, &fixture.rhs, &mut metrics, &mut cells)?;
                (answer, Some(cells.usage()))
            }
            Self::Dixon => {
                let answer = dixon::solve(&fixture.matrix, &fixture.rhs, dixon::PRIMES, MAX_LIFTS)
                    .map_err(|error| error.to_string())?;
                (answer.solution, None)
            }
        };
        Ok((solution, usage))
    }
}

fn phase<T>(measured: bool, action: impl FnOnce() -> T) -> (T, Option<u128>) {
    let start = measured.then(Instant::now);
    let value = black_box(action());
    let elapsed = start.map(|value| value.elapsed().as_nanos());
    (value, elapsed)
}

fn counter<T: ToString>(value: Option<T>) -> String {
    value.map_or_else(|| "-".into(), |entry| entry.to_string())
}

fn trial(
    fixture: &Fixture<'_>,
    solver: Solver,
    iterations: usize,
    measured: bool,
) -> Result<(u128, u128, Option<[usize; 3]>), String> {
    let mut solve_ns = 0u128;
    let mut recheck_ns = 0u128;
    let mut measurement = None;
    for iteration in 0..iterations {
        let (solved, elapsed) = phase(measured, || solver.solve(black_box(fixture)));
        let (solution, usage) =
            solved.map_err(|error| format!("{} {}: {error}", fixture.id, solver.name()))?;
        solve_ns = solve_ns
            .checked_add(elapsed.unwrap_or(0))
            .ok_or("D1 solve sample overflow")?;
        let (verified, elapsed) = phase(measured, || {
            bareiss::verify_solution(
                &fixture.matrix,
                &fixture.rhs,
                black_box(&solution),
                &mut Metrics::default(),
            )
        });
        recheck_ns = recheck_ns
            .checked_add(elapsed.unwrap_or(0))
            .ok_or("D1 verification sample overflow")?;
        if !verified.map_err(|error| error.to_string())? {
            return Err(format!(
                "{} {} independent residual replay failed",
                fixture.id,
                solver.name()
            ));
        }
        // The independent oracle join is outside both timed intervals.
        fixture.verify_solution(Some(&solution))?;
        let usage = usage.map(|row| {
            [
                row.reserved_bytes,
                row.peak_payload_bytes,
                row.moved_payload_words,
            ]
        });
        if iteration != 0 && usage != measurement {
            return Err("D1 workspace observation changed during a trial".into());
        }
        measurement = usage;
    }
    Ok((solve_ns, recheck_ns, measurement))
}

pub fn run(warmups: usize, trials: usize, measured: bool) -> Result<(), String> {
    if trials == 0 {
        return Err("D1 timing requires at least one reported trial".into());
    }
    println!(
        "timing\t1\t{}\t{}",
        size_of::<Int>(),
        size_of::<Descriptor>()
    );
    let mut lines = io::stdin().lock().lines();
    if !matches!(lines.next(), Some(Ok(ref line)) if line == &format!("iterations\t{HEADER}")) {
        return Err("missing D1 timing fixture header".into());
    }
    let mut ids = std::collections::BTreeSet::new();
    for line in lines {
        let line = line.map_err(|error| error.to_string())?;
        let (count, record) = line
            .split_once('\t')
            .ok_or("missing D1 timing iteration count")?;
        let count = size(count, MAX_ITERATIONS)?;
        let (fixture, parse_ns) = phase(measured, || Fixture::parse(record));
        let fixture = fixture?;
        let rows = fixture.matrix.len();
        let cols = fixture.matrix[0].len();
        let rhs_cols = fixture.rhs[0].len();
        if count == 0
            || !ids.insert(fixture.id.to_owned())
            || rows != cols
            || fixture.rank != rows
            || fixture.augmented_rank != rows
            || rhs_cols == 0
        {
            return Err("D1 timing requires distinct square full-rank solve fixtures and positive iterations".into());
        }
        println!(
            "fixture\t{}\t{rows}\t{cols}\t{rhs_cols}\t{}",
            fixture.id,
            counter(parse_ns)
        );
        for round in 0..warmups + trials {
            let report = round >= warmups;
            let timed = measured && report;
            let iterations = if measured { count } else { 1 };
            for offset in 0..SOLVERS.len() {
                let solver = SOLVERS[(round + offset) % SOLVERS.len()];
                let (solve, recheck, memory) = trial(&fixture, solver, iterations, timed)?;
                if report {
                    println!(
                        "trial\t{}\t{}\t{}\t{iterations}\t{}\t{}\t{}\t{}\t{}",
                        fixture.id,
                        solver.name(),
                        round - warmups,
                        counter(timed.then_some(solve)),
                        counter(timed.then_some(recheck)),
                        counter(memory.map(|row| row[0])),
                        counter(memory.map(|row| row[1])),
                        counter(memory.map(|row| row[2])),
                    );
                }
            }
        }
    }
    if ids.is_empty() {
        return Err("missing D1 timing fixtures".into());
    }
    Ok(())
}
