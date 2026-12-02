//! Host adapter for the independent P16b.2 arithmetic replay.

#![forbid(unsafe_code)]

#[allow(dead_code)]
#[path = "../../src/arithmetic/rational128.rs"]
mod rational128;

use rational128::{Checked, Rational128, Widths};
use std::io::{self, BufRead};

fn integer(text: &str) -> Result<i128, String> {
    text.parse().map_err(|_| "invalid replay operand".into())
}

fn operands(n: &str, d: &str) -> Result<Rational128, String> {
    Rational128::new(integer(n)?, integer(d)?, &mut Widths::default())
        .map_err(|error| format!("invalid replay rational: {error:?}"))
}

fn result(value: Checked<Rational128>) -> String {
    match value {
        Ok(value) => format!("exact:{}/{}", value.numerator(), value.denominator()),
        Err(error) => format!("error:{error:?}"),
    }
}

fn main() -> Result<(), String> {
    for line in io::stdin().lock().lines() {
        let line = line.map_err(|error| error.to_string())?;
        let fields: Vec<_> = line.split('\t').collect();
        let [id, operation, n, d, c, e] = fields.as_slice() else {
            return Err("invalid replay fixture fields".into());
        };
        let mut widths = Widths::default();
        let observation = if *operation == "new" {
            result(Rational128::new(integer(n)?, integer(d)?, &mut widths))
        } else {
            let a = operands(n, d)?;
            let b = operands(c, e)?;
            match *operation {
                "add" => result(a.add(b, &mut widths)),
                "sub" => result(a.sub(b, &mut widths)),
                "mul" => result(a.mul(b, &mut widths)),
                "div" => result(a.div(b, &mut widths)),
                "neg" => result(a.neg(&mut widths)),
                "cmp" => format!("order:{:?}", a.cmp(b, &mut widths)),
                _ => return Err("unknown replay operation".into()),
            }
        };
        println!(
            "{id}\t{observation}\t{}\t{}",
            widths.retained_bits(),
            widths.scratch_bits()
        );
    }
    Ok(())
}
