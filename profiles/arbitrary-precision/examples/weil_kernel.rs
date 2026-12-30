//! Bounded text adapter for the offline direct-source qualification.
use num_bigint::BigInt as Z;
use riemann_encabulator_arbitrary_precision::{prime_modes, secant};
use std::io::{self, Read, Write};
use std::str::{FromStr, SplitAsciiWhitespace};

fn next<T: FromStr>(fields: &mut SplitAsciiWhitespace<'_>) -> Result<T, &'static str> {
    let token = fields.next().ok_or("short input")?;
    if token.len() > 128 {
        return Err("integer budget");
    }
    token.parse().map_err(|_| "invalid value")
}

fn run() -> Result<(), &'static str> {
    let mut raw = String::new();
    let cap = 40_000_000;
    io::stdin()
        .take(cap + 1)
        .read_to_string(&mut raw)
        .map_err(|_| "read")?;
    if raw.len() as u64 > cap || !raw.is_ascii() {
        return Err("input budget");
    }
    let mut fields = raw.split_ascii_whitespace();
    let mut out = io::BufWriter::new(io::stdout().lock());
    match fields.next() {
        Some("events") => {
            let k: usize = next(&mut fields)?;
            let n: usize = next(&mut fields)?;
            let work: usize = next(&mut fields)?;
            if k > 17_211 || n > 250_000 || n.checked_mul(k + 1).is_none_or(|cost| cost > work) {
                return Err("preflight");
            }
            let mut rows = Vec::with_capacity(n);
            for _ in 0..n {
                rows.push(prime_modes::Event {
                    cos: next(&mut fields)?,
                    sin: next(&mut fields)?,
                    diagonal: next(&mut fields)?,
                    mode: next(&mut fields)?,
                });
            }
            if fields.next().is_some() {
                return Err("long input");
            }
            let values = prime_modes::sum(&rows, k, work).map_err(|_| "invalid channel")?;
            for ((d, m), r) in values.diagonal.iter().zip(values.modes).zip(values.radii) {
                writeln!(out, "{d} {m} {r}").map_err(|_| "write")?;
            }
        }
        Some("action") => {
            let n: usize = next(&mut fields)?;
            let work: usize = next(&mut fields)?;
            if n > 34_423 {
                return Err("shape");
            }
            let (mut d, mut p, mut v) = (
                Vec::<Z>::with_capacity(n),
                Vec::<Z>::with_capacity(n),
                Vec::<Z>::with_capacity(n),
            );
            for _ in 0..n {
                d.push(next(&mut fields)?);
                p.push(next(&mut fields)?);
                v.push(next(&mut fields)?);
            }
            if fields.next().is_some() {
                return Err("long input");
            }
            let result = secant::action(&d, &p, &v, 128, 1024, work).map_err(|_| "action")?;
            writeln!(out, "{}", result.work).map_err(|_| "write")?;
            for (center, radius) in result.center.iter().zip(result.radius) {
                writeln!(out, "{center} {radius}").map_err(|_| "write")?;
            }
        }
        _ => return Err("unknown operation"),
    }
    out.flush().map_err(|_| "flush")
}

fn main() {
    if let Err(reason) = run() {
        eprintln!("{reason}");
        std::process::exit(1);
    }
}
