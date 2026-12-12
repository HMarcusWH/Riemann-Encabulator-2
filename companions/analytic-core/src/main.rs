#![forbid(unsafe_code)]

use analytic_core::{minimum_rank, psd_budget, signed_comb_feasible, trace_rank, Error, Rational};
use std::io::{self, BufRead, BufWriter, Read, Write};
use std::process::ExitCode;

const MAX_BATCH_REQUESTS: usize = 128;
const MAX_BATCH_LINE_BYTES: usize = 1024;

fn run(args: &[&str]) -> Result<i128, Error> {
    match args {
        ["trace-rank", a, b, energy, cap, weight] => {
            let p = Rational::parse_integer(cap)?;
            trace_rank(a.parse()?, b.parse()?, energy.parse()?, p, weight.parse()?)
        }
        ["psd-budget", epsilon, eta, gamma] => Ok(i128::from(psd_budget(
            epsilon.parse()?,
            eta.parse()?,
            gamma.parse()?,
        )?)),
        ["signed-comb", m, gap] => Ok(i128::from(signed_comb_feasible(
            Rational::parse_integer(m)?,
            Rational::parse_integer(gap)?,
        )?)),
        ["hidden-rank", n, p, a, total, energy] => Ok(minimum_rank(
            Rational::parse_integer(n)?,
            Rational::parse_integer(p)?,
            a.parse()?,
            total.parse()?,
            energy.parse()?,
        )?
        .unwrap_or(-1)),
        _ => Err(Error::InvalidInput),
    }
}

fn error_name(error: Error) -> &'static str {
    match error {
        Error::InvalidInput => "invalid-input",
        Error::ArithmeticLimit => "arithmetic-limit",
    }
}

// Inputs are the same ASCII tokens as the command line, one request per line.
// Oversized batches stop at the input boundary. Refusals from an individual
// request are returned in place and the next request starts from fresh inputs.
fn run_batch(mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut line = Vec::with_capacity(MAX_BATCH_LINE_BYTES + 1);
    for _ in 0..MAX_BATCH_REQUESTS {
        line.clear();
        let length = input
            .by_ref()
            .take((MAX_BATCH_LINE_BYTES + 1) as u64)
            .read_until(b'\n', &mut line)?;
        if length == 0 {
            return output.flush();
        }
        if length > MAX_BATCH_LINE_BYTES {
            return Err(io::Error::from(io::ErrorKind::InvalidData));
        }
        let result = std::str::from_utf8(&line)
            .map_err(|_| Error::InvalidInput)
            .and_then(|line| run(&line.split_ascii_whitespace().take(7).collect::<Vec<_>>()));
        match result {
            Ok(value) => writeln!(output, "{value}")?,
            Err(error) => writeln!(output, "{}", error_name(error))?,
        }
    }
    if !input.fill_buf()?.is_empty() {
        return Err(io::Error::from(io::ErrorKind::InvalidData));
    }
    output.flush()
}

fn main() -> ExitCode {
    let args: Result<Vec<_>, _> = std::env::args_os()
        .skip(1)
        .take(7)
        .map(|arg| arg.into_string().map_err(|_| Error::InvalidInput))
        .collect();
    match args.and_then(|args| {
        let args: Vec<_> = args.iter().map(String::as_str).collect();
        if args == ["batch"] {
            run_batch(io::stdin().lock(), BufWriter::new(io::stdout().lock()))
                .map_err(|_| Error::InvalidInput)?;
            return Ok(None);
        }
        run(&args).map(Some)
    }) {
        Ok(Some(result)) => {
            println!("{result}");
            ExitCode::SUCCESS
        }
        Ok(None) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{}", error_name(error));
            ExitCode::from(match error {
                Error::InvalidInput => 2,
                Error::ArithmeticLimit => 3,
            })
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn batch_reports_refusals_without_affecting_later_requests() {
        let input = b"psd-budget 1 0 0\r\nunknown\n\xff\n\
                      trace-rank 170141183460469231731687303715884105727 0 1 0 1\n\
                      psd-budget 1 0 0";
        let mut output = Vec::new();
        run_batch(&input[..], &mut output).unwrap();
        assert_eq!(
            output,
            b"1\ninvalid-input\ninvalid-input\narithmetic-limit\n1\n"
        );
    }

    #[test]
    fn batch_enforces_line_and_request_limits() {
        let mut output = Vec::new();
        let oversized = vec![b' '; MAX_BATCH_LINE_BYTES + 1];
        assert_eq!(
            run_batch(&oversized[..], &mut output).unwrap_err().kind(),
            io::ErrorKind::InvalidData
        );
        assert!(output.is_empty());

        let requests = b"psd-budget 1 0 0\n".repeat(MAX_BATCH_REQUESTS);
        run_batch(&requests[..], &mut output).unwrap();
        assert_eq!(output, b"1\n".repeat(MAX_BATCH_REQUESTS));
        output.clear();

        let requests = b"psd-budget 1 0 0\n".repeat(MAX_BATCH_REQUESTS + 1);
        assert_eq!(
            run_batch(&requests[..], &mut output).unwrap_err().kind(),
            io::ErrorKind::InvalidData
        );
        assert_eq!(output, b"1\n".repeat(MAX_BATCH_REQUESTS));
    }
}
