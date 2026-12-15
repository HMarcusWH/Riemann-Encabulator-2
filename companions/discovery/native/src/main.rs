#![forbid(unsafe_code)]
//! Line-oriented adapter for the existing finite rational solve contract.

use encabulator::{
    elimination::{rank_with_certificate, rank_workspace_size, EliminationError, RankWorkspace},
    solve::{
        check_inconsistency_witness, check_solution, prepare_linear_system, solve_into, SolveError,
        SolveOutcome,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};
use std::{
    io::{self, BufRead, Read, Write},
    num::IntErrorKind,
};

const MAX_DIMENSION: usize = 24;
const MAX_FRAME_BYTES: usize = 50_000;
const MAX_BATCH: usize = 168;

#[derive(Debug, PartialEq, Eq)]
enum Refusal {
    InputFormat,
    DimensionLimit,
    InputCapacity,
    FrameLimit,
    RankCapacity,
    SolveCapacity,
    NativeValidation,
}

impl Refusal {
    fn code(&self) -> &'static str {
        match self {
            Self::InputFormat => "input-format",
            Self::DimensionLimit => "dimension-limit",
            Self::InputCapacity => "input-capacity",
            Self::FrameLimit => "frame-limit",
            Self::RankCapacity => "rank-capacity",
            Self::SolveCapacity => "solve-capacity",
            Self::NativeValidation => "native-validation",
        }
    }

    fn from_rank(error: EliminationError) -> Self {
        match error {
            EliminationError::Capacity(_) => Self::RankCapacity,
            _ => Self::NativeValidation,
        }
    }

    fn from_solve(error: SolveError) -> Self {
        match error {
            SolveError::Arithmetic(WideError::Overflow) => Self::SolveCapacity,
            SolveError::Elimination(error) => Self::from_rank(error),
            _ => Self::NativeValidation,
        }
    }
}

fn is_unsigned_decimal(token: &str) -> bool {
    !token.is_empty()
        && token.bytes().all(|byte| byte.is_ascii_digit())
        && (token == "0" || !token.starts_with('0'))
}

fn dimension(token: Option<&str>) -> Result<usize, Refusal> {
    let token = token.ok_or(Refusal::InputFormat)?;
    if !is_unsigned_decimal(token) {
        return Err(Refusal::InputFormat);
    }
    token
        .parse::<usize>()
        .ok()
        .filter(|value| (1..=MAX_DIMENSION).contains(value))
        .ok_or(Refusal::DimensionLimit)
}

fn integer(token: &str, allow_negative: bool) -> Result<i128, Refusal> {
    let digits = if allow_negative {
        token.strip_prefix('-').unwrap_or(token)
    } else {
        token
    };
    if token == "-0" || !is_unsigned_decimal(digits) {
        return Err(Refusal::InputFormat);
    }
    token.parse::<i128>().map_err(|error| match error.kind() {
        IntErrorKind::PosOverflow | IntErrorKind::NegOverflow => Refusal::InputCapacity,
        _ => Refusal::InputFormat,
    })
}

fn fraction(token: &str) -> Result<Rational128, Refusal> {
    let (numerator, denominator) = token.split_once('/').unwrap_or((token, "1"));
    let numerator = integer(numerator, true)?;
    let denominator = integer(denominator, false)?;
    let ratio = Rational128::new(numerator, denominator).map_err(|error| match error {
        WideError::Overflow => Refusal::InputCapacity,
        _ => Refusal::InputFormat,
    })?;
    if ratio.numerator() != numerator || ratio.denominator() != denominator {
        return Err(Refusal::InputFormat);
    }
    Ok(ratio)
}

#[derive(Debug, PartialEq, Eq)]
enum Reply {
    Consistent(Vec<Rational128>),
    Inconsistent(Vec<Rational128>),
}

fn solve(
    matrix: Rational128Matrix<'_>,
    right_sides: &[Rational128],
) -> Result<Vec<Result<Reply, Refusal>>, Refusal> {
    let (rows, cols) = (matrix.rows(), matrix.cols());
    let size = rank_workspace_size(rows, cols).map_err(Refusal::from_rank)?;
    let mut integers = vec![0; size.integers];
    let mut indices = vec![0; size.indices];
    let mut rationals = vec![Rational128::ZERO; size.rationals];
    let rank = rank_with_certificate(
        matrix,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .map_err(Refusal::from_rank)?;
    let dimension = rank.rank();
    let mut factor = vec![Rational128::ZERO; dimension * dimension];
    let mut order = vec![0; dimension];
    let system = prepare_linear_system(matrix, rank, &mut factor, &mut order)
        .map_err(Refusal::from_solve)?;
    let mut solution = vec![Rational128::ZERO; cols];
    let mut obstruction = vec![Rational128::ZERO; rows];
    let mut scratch = vec![Rational128::ZERO; dimension];
    Ok(right_sides
        .chunks_exact(rows)
        .map(|rhs| {
            match solve_into(&system, rhs, &mut solution, &mut obstruction, &mut scratch)
                .map_err(Refusal::from_solve)?
            {
                SolveOutcome::Consistent => {
                    if !check_solution(matrix, rhs, &solution).map_err(Refusal::from_solve)? {
                        return Err(Refusal::NativeValidation);
                    }
                    Ok(Reply::Consistent(solution.clone()))
                }
                SolveOutcome::Inconsistent => {
                    if !check_inconsistency_witness(matrix, rhs, &obstruction)
                        .map_err(Refusal::from_solve)?
                    {
                        return Err(Refusal::NativeValidation);
                    }
                    Ok(Reply::Inconsistent(obstruction.clone()))
                }
            }
        })
        .collect())
}

fn evaluate(frame: &[u8]) -> Result<Vec<Result<Reply, Refusal>>, Refusal> {
    let text = std::str::from_utf8(frame).map_err(|_| Refusal::InputFormat)?;
    let mut fields = text.split_ascii_whitespace();
    let first = fields.next();
    let (count, rows) = if first == Some("batch") {
        let count = fields.next().ok_or(Refusal::InputFormat)?;
        if !is_unsigned_decimal(count) {
            return Err(Refusal::InputFormat);
        }
        let count = count
            .parse::<usize>()
            .ok()
            .filter(|value| (1..=MAX_BATCH).contains(value))
            .ok_or(Refusal::DimensionLimit)?;
        (count, dimension(fields.next())?)
    } else {
        (1, dimension(first)?)
    };
    let cols = dimension(fields.next())?;
    let entries = rows * cols;
    let values = (0..entries + rows * count)
        .map(|_| fraction(fields.next().ok_or(Refusal::InputFormat)?))
        .collect::<Result<Vec<_>, _>>()?;
    if fields.next().is_some() {
        return Err(Refusal::InputFormat);
    }
    let (matrix, right_sides) = values.split_at(entries);
    let matrix =
        Rational128Matrix::new(rows, cols, matrix).map_err(|_| Refusal::NativeValidation)?;
    solve(matrix, right_sides)
}

fn serve(mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut frame = Vec::new();
    loop {
        frame.clear();
        let bytes = (&mut input)
            .take((MAX_FRAME_BYTES + 1) as u64)
            .read_until(b'\n', &mut frame)?;
        if bytes == 0 {
            return Ok(());
        }
        let reply = if bytes > MAX_FRAME_BYTES {
            if !frame.ends_with(b"\n") {
                input.skip_until(b'\n')?;
            }
            Err(Refusal::FrameLimit)
        } else {
            evaluate(&frame)
        };
        let replies = match reply {
            Ok(replies) => replies,
            Err(reason) => vec![Err(reason)],
        };
        for result in replies {
            let (tag, values) = match result {
                Ok(Reply::Consistent(values)) => ("consistent", values),
                Ok(Reply::Inconsistent(values)) => ("inconsistent", values),
                Err(reason) => {
                    writeln!(output, "refused {}", reason.code())?;
                    continue;
                }
            };
            write!(output, "{tag}")?;
            for value in values {
                write!(output, " {}/{}", value.numerator(), value.denominator())?;
            }
            writeln!(output)?;
        }
        output.flush()?;
    }
}

mod signed_prefix;

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.first().is_some_and(|s| s == "--signed-prefix-v1") {
        return signed_prefix::run(&args[1..], io::stdout().lock());
    }
    serve(io::stdin().lock(), io::stdout().lock())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(input: &[u8]) -> String {
        let mut output = Vec::new();
        serve(input, &mut output).unwrap();
        String::from_utf8(output).unwrap()
    }

    #[test]
    fn solves_rectangular_and_rank_deficient_systems() {
        assert_eq!(
            run(b"2 2 2 0 0 3 1 -2\n1 2 1 1 3\n2 1 1 1 0 1\n2 1 0 0 0 0\n"),
            "consistent 1/2 -2/3\nconsistent 3/1 0/1\ninconsistent -1/1 1/1\nconsistent 0/1\n"
        );
    }

    #[test]
    fn reuses_the_matrix_for_ordered_batch_replies() {
        assert_eq!(
            run(b"batch 3 2 1 1 1 0 1 3 3 -2 1\n1 1 2 6\n"),
            "inconsistent -1/1 1/1\nconsistent 3/1\ninconsistent -1/1 1/1\nconsistent 3/1\n"
        );
        assert_eq!(
            run(b"batch 0 1 1 1\nbatch 2 1 1 2 6\n"),
            "refused dimension-limit\nrefused input-format\n"
        );
    }

    #[test]
    fn rejects_bad_dimensions_counts_and_rationals() {
        for (frame, expected) in [
            ("0 1", "dimension-limit"),
            ("25 1", "dimension-limit"),
            ("1 1 2", "input-format"),
            ("1 1 2 1 extra", "input-format"),
            ("1 1 2/4 1", "input-format"),
            ("1 1 3/0 1", "input-format"),
            ("1 1 3/-1 1", "input-format"),
            ("1 1 01 1", "input-format"),
            ("1 1 +1 1", "input-format"),
            ("1 1 -0 1", "input-format"),
            (
                "1 1 170141183460469231731687303715884105728 1",
                "input-capacity",
            ),
        ] {
            assert_eq!(run(frame.as_bytes()), format!("refused {expected}\n"));
        }
    }

    #[test]
    fn preserves_framing_after_an_oversize_or_bad_frame() {
        let mut input = vec![b'x'; MAX_FRAME_BYTES + 20];
        input.extend_from_slice(b"\n\xff\n1 1 1/1 2");
        assert_eq!(
            run(&input),
            "refused frame-limit\nrefused input-format\nconsistent 2/1\n"
        );
    }

    #[test]
    fn distinguishes_rank_capacity_from_inconsistency() {
        assert_eq!(
            run(b"2 2 100000000000000000000 1 1 100000000000000000000 1 0\n"),
            "refused rank-capacity\n"
        );
    }
}
