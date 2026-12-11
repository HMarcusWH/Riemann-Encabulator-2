#![forbid(unsafe_code)]

use analytic_core::{psd_budget, trace_rank, Error, Rational};
use std::process::ExitCode;

fn run(args: &[String]) -> Result<i128, Error> {
    match args {
        [command, a, b, energy, cap, weight] if command == "trace-rank" => {
            let p = Rational::parse_integer(cap)?;
            trace_rank(a.parse()?, b.parse()?, energy.parse()?, p, weight.parse()?)
        }
        [command, epsilon, eta, gamma] if command == "psd-budget" => Ok(i128::from(psd_budget(
            epsilon.parse()?,
            eta.parse()?,
            gamma.parse()?,
        )?)),
        _ => Err(Error::InvalidInput),
    }
}

fn main() -> ExitCode {
    let args: Result<Vec<_>, _> = std::env::args_os()
        .skip(1)
        .take(7)
        .map(|arg| arg.into_string().map_err(|_| Error::InvalidInput))
        .collect();
    match args.and_then(|args| run(&args)) {
        Ok(result) => {
            println!("{result}");
            ExitCode::SUCCESS
        }
        Err(Error::InvalidInput) => {
            eprintln!("invalid-input");
            ExitCode::from(2)
        }
        Err(Error::ArithmeticLimit) => {
            eprintln!("arithmetic-limit");
            ExitCode::from(3)
        }
    }
}
