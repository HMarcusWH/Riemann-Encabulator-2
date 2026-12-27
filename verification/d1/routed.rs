//! Opt-in shape-based dispatch for the six D1 timing fixtures.
//! The parent supplies the existing solvers, common clocks and checked parser.

use super::*;

type Solution = Vec<Vec<Rational>>;

fn first(rows: usize, rhs: usize) -> Solver {
    if rows < 10 && rhs > 1 {
        Solver::Packed
    } else {
        Solver::Dixon
    }
}

// Retry only a known workspace or arithmetic capacity refusal.
// The explicit cap also lets the dry run exercise an actual refused write.
fn packed(f: &Fixture<'_>, words_per_cell: usize) -> Result<Option<Solution>, String> {
    let rows = f.matrix.len();
    let width = rows + f.rhs[0].len();
    let count = rows * width;
    let mut descriptors = vec![Descriptor::default(); count];
    let mut words = vec![0; count * words_per_cell];
    let mut cells = Slab::new(rows, width, Layout::Packed, &mut descriptors, &mut words)?;
    match bareiss::solve_with(&f.matrix, &f.rhs, &mut Metrics::default(), &mut cells) {
        Ok(solution) => Ok(Some(solution)),
        Err(message)
            if message.starts_with("packed storage needs ") || message.ends_with(": Overflow") =>
        {
            Ok(None)
        }
        Err(message) => Err(message),
    }
}

fn dispatch(f: &Fixture<'_>, words: usize, lifts: usize) -> Result<(Solver, Solution), String> {
    let order = match first(f.matrix.len(), f.rhs[0].len()) {
        Solver::Packed => [Solver::Packed, Solver::Dixon],
        _ => [Solver::Dixon, Solver::Packed],
    };
    for solver in order {
        let solution = match solver {
            Solver::Packed => packed(f, words)?,
            Solver::Dixon => match dixon::solve(&f.matrix, &f.rhs, dixon::PRIMES, lifts) {
                Ok(answer) => Some(answer.solution),
                Err(dixon::DixonError::NoGoodPrime | dixon::DixonError::LiftBudget { .. }) => None,
                Err(dixon::DixonError::Integer(ref why)) if why == "Overflow" => None,
                Err(error) => return Err(error.to_string()),
            },
            _ => unreachable!(),
        };
        if let Some(answer) = solution {
            return Ok((solver, answer));
        }
    }
    // A final bounded attempt. Its failure propagates to the caller.
    let (answer, _) = Solver::Fixed.solve(f)?;
    Ok((Solver::Fixed, answer))
}

fn recheck(f: &Fixture<'_>, solution: &[Vec<Rational>]) -> Result<(), String> {
    if !bareiss::verify_solution(&f.matrix, &f.rhs, solution, &mut Metrics::default())
        .map_err(|error| error.to_string())?
    {
        return Err("routed independent residual replay failed".into());
    }
    Ok(())
}

fn routed_trial(
    f: &Fixture<'_>,
    count: usize,
    timed: bool,
) -> Result<(&'static str, u128, u128), String> {
    let mut winner = None;
    let (mut solve_ns, mut check_ns) = (0, 0);
    for _ in 0..count {
        let (answer, elapsed) = phase(timed, || {
            dispatch(black_box(f), PACKED_WORDS_PER_CELL, MAX_LIFTS)
        });
        let (solver, solution) = answer?;
        let name = solver.name();
        if winner.replace(name).is_some_and(|prior| prior != name) {
            return Err("dispatch changed within a trial".into());
        }
        solve_ns += elapsed.unwrap_or(0);
        let (checked, elapsed) = phase(timed, || recheck(f, black_box(&solution)));
        checked?;
        check_ns += elapsed.unwrap_or(0);
        f.verify_solution(Some(&solution))?;
    }
    Ok((
        winner.ok_or("zero dispatch iterations")?,
        solve_ns,
        check_ns,
    ))
}

pub fn group(
    f: &Fixture<'_>,
    count: usize,
    warmups: usize,
    trials: usize,
    measured: bool,
) -> Result<(), String> {
    if !measured {
        // Verify both alternate paths and the fixed-storage last resort on
        // real inputs. No reduced cap is used in the measured rounds.
        for (words, lifts) in [(0, MAX_LIFTS), (PACKED_WORDS_PER_CELL, 1), (0, 1)] {
            let (solver, mut solution) = dispatch(f, words, lifts)?;
            recheck(f, &solution)?;
            f.verify_solution(Some(&solution))?;
            // A changed coordinate must fail the original-row check even
            // before joining the solution to the independent oracle.
            solution[0][0].numerator = if solution[0][0].numerator.is_zero() {
                Int::one()
            } else {
                Int::zero()
            };
            if !matches!(recheck(f, &solution), Err(message) if message == "routed independent residual replay failed")
            {
                return Err("changed coordinate escaped the residual control".into());
            }
            println!("capacity\t{}\t{words}\t{lifts}\t{}", f.id, solver.name());
        }
    }
    let lanes = [None, Some(Solver::Packed), Some(Solver::Dixon)];
    for round in 0..warmups + trials {
        let timed = measured && round >= warmups;
        let repeats = if measured { count } else { 1 };
        for offset in 0..lanes.len() {
            let (lane, solver, solve, check) = match lanes[(round + offset) % lanes.len()] {
                None => {
                    let (name, solve, check) = routed_trial(f, repeats, timed)?;
                    ("routed", name, solve, check)
                }
                Some(s) => {
                    let (solve, check, _) = trial(f, s, repeats, timed)?;
                    (s.name(), s.name(), solve, check)
                }
            };
            if round >= warmups {
                println!(
                    "route\t{}\t{}\t{lane}\t{solver}\t{repeats}\t{}\t{}",
                    f.id,
                    round - warmups,
                    counter(timed.then_some(solve)),
                    counter(timed.then_some(check))
                );
            }
        }
    }
    Ok(())
}
