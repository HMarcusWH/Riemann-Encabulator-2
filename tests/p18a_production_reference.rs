use riemann_encabulator::{
    selector::{
        opposed_product, positive_square_change, signed_selector_comparison,
        weighted_opposed_remainder, weighted_selector_distance, Bound, EnergyChange, Failure,
        Polarity,
    },
    wide::Rational128 as Q,
};

fn rational(raw: &str) -> Q {
    let (numerator, denominator) = raw.split_once('/').unwrap_or((raw, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn vector(raw: &str) -> Vec<Q> {
    if raw == "-" {
        Vec::new()
    } else {
        raw.split(',').map(rational).collect()
    }
}

fn change(result: EnergyChange) -> String {
    format!(
        "{},{},{}",
        result.change, result.budget, result.within_budget
    )
}

fn bound(result: Bound) -> String {
    format!(
        "{},{},{}",
        result.value, result.budget, result.within_budget
    )
}

fn evaluate(operation: &str, raw: &str) -> Result<String, Failure> {
    let parts: Vec<_> = raw.split(';').collect();
    if operation == "polarity" {
        return Ok(format!(
            "{:?}",
            Polarity::try_from(raw.parse::<i8>().unwrap())?
        ));
    }
    if let ("scalar", [left, right, height]) = (operation, parts.as_slice()) {
        return positive_square_change(rational(left), rational(right), rational(height))
            .map(change);
    }
    let polarity = Polarity::try_from(parts[0].parse::<i8>().unwrap())?;
    match (operation, &parts[1..]) {
        ("signed", [weights, left, right, heights]) => signed_selector_comparison(
            &vector(weights),
            &vector(left),
            &vector(right),
            &vector(heights),
            polarity,
        )
        .map(change),
        ("distance", [weights, left, right]) => {
            weighted_selector_distance(&vector(weights), &vector(left), &vector(right), polarity)
                .map(bound)
        }
        ("opposed", [even, odd]) => {
            let result = opposed_product(rational(even), rational(odd), polarity)?;
            Ok(format!(
                "{},{},{},{}",
                result.charge,
                result.discrepancy,
                result.cost,
                bound(result.remainder)
            ))
        }
        ("remainder", [weights, even, odd]) => {
            weighted_opposed_remainder(&vector(weights), &vector(even), &vector(odd), polarity)
                .map(bound)
        }
        _ => panic!("malformed P18a fixture {operation} {raw}"),
    }
}

#[test]
fn p18a_production_reference_cases() {
    println!();
    for row in include_str!("fixtures/p18a-production.tsv").lines() {
        let fields: Vec<_> = row.split('\t').collect();
        let [id, operation, input, expected] = fields.as_slice() else {
            panic!("expected four fixture fields: {row}");
        };
        let result = evaluate(operation, input).unwrap_or_else(|error| format!("{error:?}"));
        assert_eq!(&result, expected, "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}
