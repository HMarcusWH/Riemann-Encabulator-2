//! Public complete population, sparse fingerprints, and removal controls.

use riemann_encabulator::{
    population::{
        verify_population_into, CellPopulation, FingerprintCount, FingerprintReference,
        IntegerRegion, PopulationCell, PopulationError, PopulationInput, PopulationLabel,
        PopulationLabelSlot, PopulationOutput, PopulationWorkspace, RemovalRecord, ThresholdSide,
    },
    selector::{Failure, Polarity},
    wide::{Rational128 as Q, WideError},
};

fn ratio(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}

fn array<'a, T>(raw: &'a str, parse: impl FnMut(&'a str) -> T) -> Vec<T> {
    if raw == "-" {
        return Vec::new();
    }
    raw.split(',').map(parse).collect()
}

fn parts(raw: &str) -> Vec<&str> {
    raw.split(':').collect()
}

fn optional<T: core::str::FromStr>(raw: &str) -> Option<T> {
    if raw == "-" {
        None
    } else {
        Some(raw.parse().ok().expect("invalid optional fixture field"))
    }
}

fn population_fixture(id: &str, args: &[&str], expected: &str) {
    let [regions, cells, labels, bins, density, removals, removed_ids, threshold] = args else {
        panic!("malformed population fixture {id}");
    };
    let regions = array(regions, |raw| {
        let fields = parts(raw);
        IntegerRegion {
            lo: fields[0].parse().unwrap(),
            hi: fields[1].parse().unwrap(),
        }
    });
    let cells = array(cells, |raw| {
        let fields = parts(raw);
        PopulationCell {
            region: IntegerRegion {
                lo: fields[0].parse().unwrap(),
                hi: fields[1].parse().unwrap(),
            },
            reference_mass: ratio(fields[2]),
            weight: ratio(fields[3]),
        }
    });
    let labels = array(labels, |raw| {
        let fields = parts(raw);
        PopulationLabel {
            id: fields[0].parse().unwrap(),
            coordinate: fields[1].parse().unwrap(),
            cell: fields[2].parse().unwrap(),
            fingerprint: fields[3].parse().unwrap(),
            polarity: Polarity::try_from(fields[4].parse::<i8>().unwrap()).unwrap(),
        }
    });
    let reference = array(bins, |raw| {
        let fields = parts(raw);
        FingerprintReference {
            fingerprint: fields[0].parse().unwrap(),
            density: ratio(fields[1]),
        }
    });
    let removals = array(removals, |raw| {
        let fields = parts(raw);
        RemovalRecord {
            target: fields[0].parse().unwrap(),
            spent_partner: optional(fields[1]),
            credit_local_cancellation: fields[2] == "1",
        }
    });
    let removed_ids = array(removed_ids, |raw| raw.parse().unwrap());
    let input = PopulationInput {
        regions: &regions,
        cells: &cells,
        labels: &labels,
        reference: &reference,
        reference_density: ratio(density),
        removals: &removals,
        removed_ids: &removed_ids,
        late_threshold: optional(threshold),
    };
    let mut label_slots = vec![PopulationLabelSlot::EMPTY_SLOT; labels.len()];
    let mut transfers = vec![CellPopulation::EMPTY_SLOT.transfer; cells.len()];
    let mut cell_out = vec![CellPopulation::EMPTY_SLOT; cells.len()];
    let mut bins_out = vec![FingerprintCount::EMPTY_SLOT; labels.len()];
    let ledger = verify_population_into(
        input,
        PopulationWorkspace {
            labels: &mut label_slots,
            transfers: &mut transfers,
        },
        PopulationOutput {
            cells: &mut cell_out,
            occupied_bins: &mut bins_out,
        },
    );
    let error = match expected {
        "InvalidRemoval" => Some(PopulationError::InvalidRemoval),
        "InvalidPartition" => Some(PopulationError::InvalidPartition),
        "InvalidMembership" => Some(PopulationError::InvalidMembership),
        "InvalidReference" => Some(PopulationError::InvalidReference),
        "DuplicateId" => Some(PopulationError::DuplicateId),
        _ => None,
    };
    if let Some(error) = error {
        assert_eq!(ledger.err(), Some(error), "{id}");
        return;
    }
    let ledger = ledger.unwrap_or_else(|error| panic!("{id} {error}"));
    let expected: Vec<_> = expected.split(';').collect();
    let header = array(expected[0], ratio);
    let transfer = ledger.bipolar;
    assert!(transfer.energy.within_budget, "{id}");
    assert_eq!(
        [
            ledger.fingerprint_discrepancy,
            transfer.opposed_positive,
            transfer.opposed_negative,
            transfer.shared_discrepancy,
            transfer.shared_removal,
            transfer.energy.value,
            transfer.energy.budget
        ],
        header.as_slice(),
        "{id}"
    );

    let expected_cells = array(expected[1], parts);
    assert_eq!(ledger.cells().len(), expected_cells.len(), "{id}");
    for (cell, fields) in ledger.cells().iter().zip(expected_cells) {
        let counts = cell.transfer.counts;
        let count = |index: usize| fields[index].parse::<u128>().unwrap();
        let signed = |index: usize| fields[index].parse::<i128>().unwrap();
        assert_eq!(
            [
                counts.original,
                counts.removed,
                counts.positive,
                counts.negative
            ],
            [count(0), count(1), count(2), count(3)],
            "{id}"
        );
        assert_eq!(cell.transfer.raw_charge, signed(4), "{id}");
        assert_eq!(cell.transfer.removed_charge, signed(5), "{id}");
        assert_eq!(cell.transfer.height, ratio(fields[6]), "{id}");
        let conservation = cell.conservation;
        assert_eq!(
            [
                conservation.center,
                conservation.even_deviation,
                conservation.odd_deviation,
                conservation.survivor_charge,
                conservation.discrepancy,
                cell.fingerprint_l1
            ],
            [
                ratio(fields[7]),
                ratio(fields[8]),
                ratio(fields[9]),
                ratio(fields[10]),
                ratio(fields[11]),
                ratio(fields[12])
            ],
            "{id}"
        );
        assert_eq!(cell.credited_pairs, fields[13].parse().unwrap(), "{id}");
        let side = match fields[14] {
            "old" => Some(ThresholdSide::Old),
            "late" => Some(ThresholdSide::Late),
            "-" => None,
            _ => panic!("invalid threshold fixture"),
        };
        assert_eq!(cell.threshold_side, side, "{id}");
    }
    let expected_histogram = array(expected[2], |raw| {
        let fields = parts(raw);
        FingerprintCount {
            cell: fields[0].parse().unwrap(),
            fingerprint: fields[1].parse().unwrap(),
            count: fields[2].parse().unwrap(),
        }
    });
    for &bin in &expected_histogram {
        assert_eq!(
            ledger.fingerprint_count(bin.cell, bin.fingerprint),
            Some(bin.count),
            "{id}"
        );
    }
    let expected_sparse: Vec<_> = expected_histogram
        .into_iter()
        .filter(|bin| bin.count != 0)
        .collect();
    assert_eq!(ledger.occupied_bins(), expected_sparse, "{id}");
    assert_eq!(ledger.fingerprint_count(cells.len(), 1), None, "{id}");
    assert_eq!(ledger.fingerprint_count(0, u64::MAX), None, "{id}");
}

#[test]
fn s09_shared_exact_population_ledger() {
    let mut ids = std::collections::BTreeSet::new();
    for line in include_str!("fixtures/s09.tsv").lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        let [id, "population", args, expected] = fields.as_slice() else {
            panic!("malformed S09 fixture");
        };
        assert!(ids.insert(*id), "duplicate {id}");
        population_fixture(id, &args.split(';').collect::<Vec<_>>(), expected);
        println!("RUST_REFERENCE_CASE REF-{id}: PASS");
    }
    assert_eq!(ids.len(), 35);
}

#[test]
fn s09_extent_and_negative_weight_controls() {
    let blank = CellPopulation::EMPTY_SLOT;
    let mut output = [blank];
    let mut transfers = [blank.transfer];
    let cases = [
        (
            IntegerRegion {
                lo: i128::MIN,
                hi: i128::MAX,
            },
            Q::ZERO,
            PopulationError::Arithmetic(WideError::Overflow),
        ),
        (
            IntegerRegion { lo: 0, hi: 1 },
            Q::from_i128(-1),
            PopulationError::Transfer(Failure::NegativeWeight),
        ),
    ];
    for (region, weight, expected) in cases {
        let cells = [PopulationCell {
            region,
            reference_mass: Q::ZERO,
            weight,
        }];
        let regions = [region];
        let input = PopulationInput {
            regions: &regions,
            cells: &cells,
            labels: &[],
            reference: &[],
            reference_density: Q::ZERO,
            removals: &[],
            removed_ids: &[],
            late_threshold: None,
        };
        assert_eq!(
            verify_population_into(
                input,
                PopulationWorkspace {
                    labels: &mut [],
                    transfers: &mut transfers
                },
                PopulationOutput {
                    cells: &mut output,
                    occupied_bins: &mut []
                },
            )
            .err(),
            Some(expected)
        );
        assert_eq!(output, [blank]);
    }
}

#[test]
fn s09_label_and_histogram_capacity_are_separate() {
    let region = IntegerRegion { lo: 0, hi: 1 };
    let regions = [region];
    let cells = [PopulationCell {
        region,
        reference_mass: Q::ONE,
        weight: Q::ONE,
    }];
    let labels = [PopulationLabel {
        id: 1,
        coordinate: 0,
        cell: 0,
        fingerprint: 100,
        polarity: Polarity::Positive,
    }];
    let reference = [FingerprintReference {
        fingerprint: 100,
        density: Q::ONE,
    }];
    let input = PopulationInput {
        regions: &regions,
        cells: &cells,
        labels: &labels,
        reference: &reference,
        reference_density: Q::ONE,
        removals: &[],
        removed_ids: &[],
        late_threshold: None,
    };
    let blank = CellPopulation::EMPTY_SLOT;
    let mut output = [blank];
    let mut transfers = [blank.transfer];
    let mut bins = [FingerprintCount::EMPTY_SLOT];
    let error = Some(PopulationError::Arithmetic(WideError::DimensionMismatch));
    assert_eq!(
        verify_population_into(
            input,
            PopulationWorkspace {
                labels: &mut [],
                transfers: &mut transfers
            },
            PopulationOutput {
                cells: &mut output,
                occupied_bins: &mut bins
            },
        )
        .err(),
        error
    );
    assert_eq!(output, [blank]);
    assert_eq!(bins, [FingerprintCount::EMPTY_SLOT]);
    let mut slots = [PopulationLabelSlot::EMPTY_SLOT];
    assert_eq!(
        verify_population_into(
            input,
            PopulationWorkspace {
                labels: &mut slots,
                transfers: &mut transfers
            },
            PopulationOutput {
                cells: &mut output,
                occupied_bins: &mut []
            },
        )
        .err(),
        error
    );
    let checked = verify_population_into(
        input,
        PopulationWorkspace {
            labels: &mut slots,
            transfers: &mut transfers,
        },
        PopulationOutput {
            cells: &mut output,
            occupied_bins: &mut bins,
        },
    )
    .unwrap();
    assert_eq!(checked.fingerprint_count(0, 100), Some(1));
}
