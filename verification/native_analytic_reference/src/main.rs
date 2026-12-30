use riemann_encabulator_validated_real::{
    replay_euler_maclaurin, replay_literal_ramp, Interval, Rational128,
};
use std::io::{self, BufRead};

fn rational(value: &str) -> Rational128 {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Rational128::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn decode(value: &str) -> Vec<u8> {
    assert_eq!(value.len() % 2, 0);
    (0..value.len())
        .step_by(2)
        .map(|index| u8::from_str_radix(&value[index..index + 2], 16).unwrap())
        .collect()
}

fn print_intervals(id: &str, values: &[Interval]) {
    print!("{id}\tok");
    for value in values {
        let (lo, hi) = value.endpoints();
        print!("\t{lo}\t{hi}");
    }
    println!();
}

fn main() {
    if std::env::args().nth(1).as_deref() == Some("--build-rustc") {
        print!(
            "{}",
            include_str!(concat!(env!("OUT_DIR"), "/build-rustc.txt"))
        );
        return;
    }
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        let [id, adapter, number, x, r, pin, candidate] = fields.as_slice() else {
            panic!("invalid reference fixture");
        };
        let number = number.parse().unwrap();
        let pin = decode(pin);
        let candidate = decode(candidate);
        let x = rational(x);
        match *adapter {
            "ramp" => match replay_literal_ramp(number, x, rational(r), &pin, &candidate) {
                Ok(v) => print_intervals(
                    id,
                    &[
                        v.half_autocorrelation,
                        v.zero_frequency,
                        v.real_frequency,
                        v.pole_sum,
                        v.prime_sum,
                        v.normalized_literal,
                    ],
                ),
                Err(e) => println!("{id}\terr\t{e:?}"),
            },
            "euler" => match replay_euler_maclaurin(number, x, &pin, &candidate) {
                Ok(v) => print_intervals(
                    id,
                    &[
                        Interval::point(v.partial_sum),
                        Interval::point(v.bernoulli[0]),
                        Interval::point(v.bernoulli[1]),
                        Interval::point(v.bernoulli[2]),
                        v.remainder,
                        v.zeta,
                    ],
                ),
                Err(e) => println!("{id}\terr\t{e:?}"),
            },
            _ => panic!("unknown reference adapter"),
        }
    }
}
