use riemann_encabulator::{
    calibration::{
        two_shell_bound, weighted_two_shell_bound, TwoShellSample, WeightedTwoShellSample,
    },
    selector::{Bound, Failure, Polarity},
    survivor::{conservation_terms, finite_transfer_budget, PopulationCounts, TransferCell},
    wide::Rational128 as Q,
};

fn rational(raw: &str) -> Q {
    let (numerator, denominator) = raw.split_once('/').unwrap_or((raw, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn counts(fields: &[&str]) -> PopulationCounts {
    let [original, removed, positive, negative] = fields else {
        panic!("expected four counts");
    };
    PopulationCounts {
        original: original.parse().unwrap(),
        removed: removed.parse().unwrap(),
        positive: positive.parse().unwrap(),
        negative: negative.parse().unwrap(),
    }
}

fn cell(raw: &str) -> TransferCell {
    let fields: Vec<_> = raw.split(',').collect();
    let [original, removed, positive, negative, mass, raw_charge, removed_charge, height, weight] =
        fields.as_slice()
    else {
        panic!("expected nine cell fields");
    };
    TransferCell {
        counts: counts(&[original, removed, positive, negative]),
        reference_mass: rational(mass),
        raw_charge: raw_charge.parse().unwrap(),
        removed_charge: removed_charge.parse().unwrap(),
        height: rational(height),
        weight: rational(weight),
    }
}

fn sample(fields: &[&str]) -> TwoShellSample {
    let [x, y, f, u1, u2] = fields else {
        panic!("expected five sample fields");
    };
    TwoShellSample {
        vector: [rational(x), rational(y)],
        f: rational(f),
        coefficients: [rational(u1), rational(u2)],
    }
}

fn weighted(raw: &str) -> WeightedTwoShellSample {
    let fields: Vec<_> = raw.split(',').collect();
    WeightedTwoShellSample {
        weight: rational(fields[0]),
        sample: sample(&fields[1..]),
    }
}

fn bound(result: Bound) -> String {
    format!(
        "{},{},{}",
        result.value, result.budget, result.within_budget
    )
}

fn evaluate(operation: &str, raw: &str) -> Result<String, Failure> {
    let mut parts = raw.split(';');
    let first = parts.next().unwrap();
    if operation == "conservation" {
        let fields: Vec<_> = first.split(',').collect();
        let result = conservation_terms(counts(&fields[..4]), rational(fields[4]))?;
        return Ok(format!(
            "{},{},{},{},{}",
            result.center,
            result.even_deviation,
            result.odd_deviation,
            result.survivor_charge,
            result.discrepancy
        ));
    }
    if operation == "transfer" {
        let polarity = Polarity::try_from(first.parse::<i8>().unwrap())?;
        let cells: Vec<_> = parts.map(cell).collect();
        let result = finite_transfer_budget(&cells, polarity)?;
        return Ok(format!(
            "{},{},{},{}",
            result.opposed_cost,
            result.discrepancy_budget,
            result.removal_budget,
            bound(result.raw_energy)
        ));
    }
    let vectors: Vec<_> = first.split(',').map(rational).collect();
    let [a, b, c, d] = vectors[..] else {
        panic!("expected four calibrator coordinates");
    };
    match operation {
        "scalar-shell" => {
            let values: Vec<_> = parts.next().unwrap().split(',').collect();
            two_shell_bound([[a, b], [c, d]], sample(&values)).map(bound)
        }
        "weighted-shell" => {
            let samples: Vec<_> = parts.map(weighted).collect();
            weighted_two_shell_bound([[a, b], [c, d]], &samples).map(bound)
        }
        _ => panic!("malformed P18b fixture {operation} {raw}"),
    }
}

#[test]
fn p18b_production_reference_cases() {
    println!();
    for row in include_str!("fixtures/p18b-production.tsv").lines() {
        let fields: Vec<_> = row.split('\t').collect();
        let [id, operation, input, expected] = fields.as_slice() else {
            panic!("expected four fixture fields: {row}");
        };
        let result = evaluate(operation, input).unwrap_or_else(|error| format!("{error:?}"));
        assert_eq!(&result, expected, "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}
