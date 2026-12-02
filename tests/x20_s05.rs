use riemann_encabulator::{
    elimination::RankWorkspace,
    energy_bounds::{
        allocation, balanced_tradeoff, bipolar_transfer, check_horizon_transfer,
        disk_support_bound, moment_interpolate, norm_ratio, power_guard_holds, selected_young,
        terminal_barrier, weighted_jensen, BudgetIdentity, HorizonBudget, SampleMode,
        SelectedPower, Tradeoff,
    },
    inertia::{CongruenceOutput, PivotBlock},
    metric::prepare_metric,
    selector::Bound,
    survivor::{PopulationCounts, TransferCell},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn integer<T: std::str::FromStr>(field: &str) -> T {
    field
        .parse()
        .unwrap_or_else(|_| panic!("invalid integer fixture field: {field}"))
}

fn q(field: &str) -> Q {
    let (n, d) = field.split_once('/').unwrap_or((field, "1"));
    Q::new(integer(n), integer(d)).unwrap()
}

fn values(raw: &str) -> Vec<Q> {
    if raw == "-" {
        return Vec::new();
    }
    raw.split(',').map(q).collect()
}

fn fixed<const N: usize>(raw: &str) -> [Q; N] {
    values(raw).try_into().expect("wrong fixed fixture length")
}

fn fields<const N: usize>(raw: &str, delimiter: char) -> [&str; N] {
    raw.split(delimiter)
        .collect::<Vec<_>>()
        .try_into()
        .expect("wrong number of fixture fields")
}

fn mode(value: &str) -> SampleMode {
    match value {
        "nonnegative" => SampleMode::Nonnegative,
        "negative" => SampleMode::NegativePart,
        "positive" => SampleMode::PositivePart,
        _ => panic!("unknown fixture sample mode"),
    }
}

fn bound(value: Bound) -> String {
    format!("{},{},{}", value.value, value.budget, value.within_budget)
}

fn outcome<T, E: std::fmt::Debug>(
    result: Result<T, E>,
    display: impl FnOnce(T) -> String,
) -> String {
    match result {
        Ok(result) => display(result),
        Err(error) => format!("{error:?}"),
    }
}

fn power(raw: &str) -> SelectedPower {
    let [observation, projection, root, numerator, denominator] = fields(raw, ',');
    SelectedPower {
        observation: q(observation),
        mode: mode(projection),
        root: q(root),
        numerator: integer(numerator),
        denominator: integer(denominator),
    }
}

fn horizon(raw: &str) -> HorizonBudget {
    let [source, horizon, index, metric, displacement, rate] = fields(raw, ',');
    HorizonBudget {
        identity: BudgetIdentity {
            source: integer(source),
            horizon: integer(horizon),
            index: integer(index),
            metric: integer(metric),
        },
        displacement: q(displacement),
        rate: q(rate),
    }
}

fn transfer_cell(raw: &str) -> TransferCell {
    let [original, removed, positive, negative, mass, raw, charge, height, weight] =
        fields(raw, ',');
    TransferCell {
        counts: PopulationCounts {
            original: integer(original),
            removed: integer(removed),
            positive: integer(positive),
            negative: integer(negative),
        },
        reference_mass: q(mass),
        raw_charge: integer(raw),
        removed_charge: integer(charge),
        height: q(height),
        weight: q(weight),
    }
}

fn tradeoff(parameters: &str, orders: &str) -> Tradeoff {
    let [point, radius, amplitude, coefficient, force, residual] = fixed(parameters);
    let [p, m, d] = fields(orders, ',').map(integer);
    Tradeoff {
        point,
        radius,
        amplitude,
        coefficient,
        force,
        residual,
        orders: [p, m],
        denominator: d,
    }
}

fn metric(operation: &str, raw: &str) -> String {
    let [entries, total, source, background, parameters] = fields(raw, ';');
    let [a, b, d] = fixed(entries);
    let gram = [a, b, b, d];
    let (mut lower, mut permutation, mut pivots) = ([Q::ZERO; 4], [0; 2], [PivotBlock::Zero; 2]);
    let metric = prepare_metric(
        Matrix::new(2, 2, &gram).unwrap(),
        CongruenceOutput {
            lower: &mut lower,
            permutation: &mut permutation,
            pivots: &mut pivots,
        },
        RankWorkspace {
            integers: &mut [0; 4],
            indices: &mut [0; 4],
            rationals: &mut [Q::ZERO; 4],
        },
    )
    .unwrap();
    let [total, source, background] = [total, source, background].map(values);
    let [offset, limit] = fixed(parameters);
    if operation == "allocate" {
        return outcome(
            allocation(metric, &total, &source, &background, offset, limit),
            |result| format!("{},{}", bound(result.upper), result.larger_term_lower),
        );
    }
    outcome(
        norm_ratio(metric, &total, &source, &background, offset, limit),
        |result| {
            format!(
                "{},{},{},{},{},{}",
                result.total_norm_squared,
                result.source_norm_squared,
                result.signed_offset_energy,
                result.common_factor,
                bound(result.total_ratio),
                bound(result.offset_ratio),
            )
        },
    )
}

fn evaluate(operation: &str, raw: &str) -> String {
    match operation {
        "jensen" => {
            let [weights, samples, selection, order] = fields(raw, ';');
            outcome(
                weighted_jensen(
                    &values(weights),
                    &values(samples),
                    mode(selection),
                    integer(order),
                ),
                |result| {
                    format!(
                        "{},{},{},{}",
                        result.mass,
                        result.first_moment,
                        result.power_moment,
                        bound(result.inequality)
                    )
                },
            )
        }
        "interpolate" => {
            let [weights, samples, orders] = fields(raw, ';');
            outcome(
                moment_interpolate(
                    &values(weights),
                    &values(samples),
                    fields(orders, ',').map(integer),
                ),
                |result| {
                    let [low, middle, high] = result.moments;
                    format!("{low},{middle},{high},{}", bound(result.inequality))
                },
            )
        }
        "young" => {
            let [left, right, cap] = fields(raw, ';');
            outcome(
                selected_young(power(left), power(right), integer(cap)),
                bound,
            )
        }
        "disk" => {
            let [point, center, coefficient, radius2, plane] = fixed(raw);
            outcome(
                disk_support_bound(point, center, coefficient, radius2, plane),
                bound,
            )
        }
        "horizon" => {
            let [source, target] = fields(raw, ';');
            outcome(
                check_horizon_transfer(horizon(source), horizon(target)),
                |value| value.to_string(),
            )
        }
        "bipolar" => {
            let cells: Vec<_> = raw
                .split(';')
                .filter(|&value| value != "-")
                .map(transfer_cell)
                .collect();
            outcome(bipolar_transfer(&cells), |result| {
                format!(
                    "{},{},{},{},{}",
                    result.opposed_positive,
                    result.opposed_negative,
                    result.shared_discrepancy,
                    result.shared_removal,
                    bound(result.energy)
                )
            })
        }
        "ratio" | "allocate" => metric(operation, raw),
        "guard" => {
            let [parameters, orders, cap] = fields(raw, ';');
            outcome(
                power_guard_holds(tradeoff(parameters, orders), integer(cap)),
                |value| value.to_string(),
            )
        }
        "tradeoff" => {
            let [parameters, orders, root, cap] = fields(raw, ';');
            let checked: Result<Option<Q>, WideError> =
                balanced_tradeoff(tradeoff(parameters, orders), q(root), integer(cap));
            outcome(checked, |value| {
                value.map_or_else(|| "None".to_owned(), |value| value.to_string())
            })
        }
        "terminal" => {
            let [barrier, memory, magnitude, length, energy] = fixed(raw);
            outcome(
                terminal_barrier(barrier, memory, magnitude, length, energy),
                bound,
            )
        }
        _ => panic!("unknown fixture operation {operation}"),
    }
}

#[test]
fn x20_s05_exact_coordinate_budgets() {
    for row in include_str!("fixtures/x20-s05.tsv").lines() {
        let [identifier, operation, input, expected] = fields(row, '\t');
        assert_eq!(evaluate(operation, input), expected, "{identifier}");
        println!("RUST_REFERENCE_CASE {identifier}: PASS");
    }
}
