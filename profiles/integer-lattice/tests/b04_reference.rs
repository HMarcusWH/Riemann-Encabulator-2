//! Replay the independent B04 structured-lift fixtures against the implementation.
//!
//! The reference reaches each entry of the geometric evaluation matrix by
//! direct exponentiation, `pow(theta, i*j, m)`, never by the identity under
//! test, and separately verifies that identity as a statement about integers.
//! This replay checks that the implementation builds the same scalings and
//! band, that its checker accepts them, and that it refuses a lift with one
//! band entry shifted.

use riemann_encabulator_integer_lattice::{
    check_folded_lift, check_rank_floor, check_two_sided, construct_folded_lift, folded_lift_cost,
    folded_lift_entry, folded_lift_workspace_size, frobenius_floor, rank_floor_cost, FloorShape,
    LatticeError, RankFloorPremise, RankFloorVerdict, MAX_FLOOR_RANK, MAX_LIFT_DIMENSION,
    MAX_MEASUREMENTS,
};

fn fixture(name: &str) -> String {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/");
    std::fs::read_to_string(format!("{path}{name}")).expect("fixture is readable")
}

fn parse_list(field: &str) -> Vec<u128> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds decimal residues"))
        .collect()
}

/// `θ^exponent` by square-and-multiply over `u128`, independent of the
/// profile's own residue arithmetic, so the replay does not check the
/// implementation against itself.
fn power(base: u128, exponent: u128, modulus: u128) -> u128 {
    let mut result = 1 % modulus;
    let mut factor = base % modulus;
    let mut remaining = exponent;
    while remaining != 0 {
        if remaining & 1 != 0 {
            result = multiply(result, factor, modulus);
        }
        remaining >>= 1;
        if remaining != 0 {
            factor = multiply(factor, factor, modulus);
        }
    }
    result
}

/// Overflow-free modular multiplication by double-and-add.
fn multiply(mut left: u128, mut right: u128, modulus: u128) -> u128 {
    if let Some(product) = left.checked_mul(right) {
        return product % modulus;
    }
    let mut total = 0u128;
    left %= modulus;
    while right != 0 {
        if right & 1 != 0 {
            total = (total + left) % modulus;
        }
        right >>= 1;
        left = (left << 1) % modulus;
    }
    total
}

#[test]
fn shared_b04_folded_lift_cases() {
    let text = fixture("folded_lift.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\trows\tcols\tmodulus\ttheta\texists\tverified\trow_scale\tcol_scale\tband"
    );
    let mut replayed = 0;
    let mut existing = 0;
    let mut absent = 0;
    let mut wide = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 10, "{line}");
        let case = fields[0];
        let rows: usize = fields[1].parse().expect("rows");
        let cols: usize = fields[2].parse().expect("cols");
        let modulus: u128 = fields[3].parse().expect("modulus");
        let theta: u128 = fields[4].parse().expect("theta");
        let exists = fields[5] == "1";
        let verified = fields[6] == "1";
        let published_rows = parse_list(fields[7]);
        let published_cols = parse_list(fields[8]);
        let published_band = parse_list(fields[9]);

        if modulus > u64::MAX as u128 {
            wide += 1;
        }

        // The caller allocates from the declared shape, not from the outcome:
        // a lift that turns out not to exist still has its arrays sized and
        // checked first, so a shape error cannot hide behind a missing lift.
        let span = folded_lift_workspace_size(rows, cols).expect("workspace");
        let (want_rows, want_cols, want_band) = if rows == 0 || cols == 0 {
            (0, 0, 0)
        } else {
            (rows, cols, rows + cols - 1)
        };
        assert_eq!(
            span,
            want_rows + want_cols + want_band,
            "{case}: the workspace size disagrees with the declared shape"
        );
        if exists {
            // Only a lift that exists has published arrays to compare.
            assert_eq!(
                (
                    published_rows.len(),
                    published_cols.len(),
                    published_band.len()
                ),
                (want_rows, want_cols, want_band),
                "{case}: published arrays do not match the declared shape"
            );
        } else {
            assert!(
                published_rows.is_empty() && published_cols.is_empty() && published_band.is_empty(),
                "{case}: a lift that cannot exist published arrays anyway"
            );
        }

        let mut row_scale = vec![0u128; want_rows];
        let mut col_scale = vec![0u128; want_cols];
        let mut band = vec![0u128; want_band];
        let built = construct_folded_lift(
            rows,
            cols,
            modulus,
            theta,
            &mut row_scale,
            &mut col_scale,
            &mut band,
        )
        .expect("construct");

        assert_eq!(
            built, exists,
            "{case}: disagreed about whether a lift exists"
        );
        if !exists {
            // A non-unit theta admits no lift. That is an answer about the
            // input, so the checker must not be consulted at all.
            assert!(!verified, "{case}: fixture claims a lift that cannot exist");
            absent += 1;
            replayed += 1;
            continue;
        }

        assert_eq!(row_scale, published_rows, "{case}: row scalings differ");
        assert_eq!(col_scale, published_cols, "{case}: column scalings differ");
        assert_eq!(band, published_band, "{case}: Hankel band differs");

        let accepted = check_folded_lift(rows, cols, modulus, theta, &row_scale, &col_scale, &band)
            .expect("check");
        assert_eq!(
            accepted, verified,
            "{case}: checker disagreed with the reference"
        );

        // Independently of the checker, every entry the lift reports must
        // equal the matrix entry reached by direct exponentiation.
        for row in 0..rows {
            for column in 0..cols {
                let reported =
                    folded_lift_entry(modulus, &row_scale, &col_scale, &band, row, column)
                        .expect("entry");
                let direct = power(theta, (row as u128) * (column as u128), modulus);
                assert_eq!(
                    reported, direct,
                    "{case}: entry ({row},{column}) is {reported}, not {direct}"
                );
            }
        }
        existing += 1;
        replayed += 1;
    }
    assert_eq!(replayed, 22, "every published case is replayed");
    assert!(existing >= 15, "the fixture must cover lifts that exist");
    assert!(absent >= 3, "the fixture must cover a non-unit theta");
    assert!(wide >= 2, "the fixture must cross the 64-bit boundary");
}

#[test]
fn shared_b04_folded_lift_controls_are_refused() {
    let text = fixture("folded_lift_controls.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\trows\tcols\tmodulus\ttheta\ttarget\tposition\tamount\trow_scale\tcol_scale\tband\tverified"
    );
    // Every stored array must be disturbed by some control. A checker that
    // verified the band and trusted the two scalings would pass a fixture made
    // only of band controls, so the counts are asserted per target.
    let (mut band_controls, mut row_controls, mut col_controls) = (0, 0, 0);
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 12, "{line}");
        let case = fields[0];
        let rows: usize = fields[1].parse().expect("rows");
        let cols: usize = fields[2].parse().expect("cols");
        let modulus: u128 = fields[3].parse().expect("modulus");
        let theta: u128 = fields[4].parse().expect("theta");
        let target = fields[5];
        let row_scale = parse_list(fields[8]);
        let col_scale = parse_list(fields[9]);
        let band = parse_list(fields[10]);
        assert_eq!(fields[11], "0", "{case}: a control must be refused");

        let accepted = check_folded_lift(rows, cols, modulus, theta, &row_scale, &col_scale, &band)
            .expect("check");
        assert!(
            !accepted,
            "{case}: a shifted {target} entry was accepted, so the checker is not checking"
        );
        match target {
            "band" => band_controls += 1,
            "row" => row_controls += 1,
            "col" => col_controls += 1,
            other => panic!("{case}: unknown control target {other}"),
        }
    }
    assert_eq!(band_controls, 8, "band controls replayed");
    assert_eq!(row_controls, 4, "row-scaling controls replayed");
    assert_eq!(col_controls, 4, "column-scaling controls replayed");
}

#[test]
fn the_lift_is_the_identity_it_claims_to_be() {
    // Spot-check the factorization against the matrix it stands for on a shape
    // where the band genuinely repeats, so a wrong index into it would show.
    let (rows, cols, modulus, theta) = (6usize, 6usize, 35u128, 8u128);
    let span = folded_lift_workspace_size(rows, cols).unwrap();
    assert_eq!(span, rows + cols + (rows + cols - 1));
    let mut row_scale = vec![0u128; rows];
    let mut col_scale = vec![0u128; cols];
    let mut band = vec![0u128; rows + cols - 1];
    assert!(construct_folded_lift(
        rows,
        cols,
        modulus,
        theta,
        &mut row_scale,
        &mut col_scale,
        &mut band
    )
    .unwrap());

    // The band depends only on the index sum, which is what makes it Hankel:
    // two positions with equal sums must report the same entry up to the
    // scalings, so reading the band directly must agree with the identity.
    for row in 0..rows {
        for column in 0..cols {
            let combined = row + column;
            assert_eq!(
                band[combined],
                power(
                    theta,
                    (combined * combined.saturating_sub(1) / 2) as u128,
                    modulus
                ),
                "band entry {combined} is not theta^C({combined},2)"
            );
        }
    }

    // And the scalings really are the inverse powers: scaling times the
    // forward power is one.
    for (index, &scale) in row_scale.iter().enumerate() {
        let forward = power(
            theta,
            (index * index.saturating_sub(1) / 2) as u128,
            modulus,
        );
        assert_eq!(multiply(scale, forward, modulus), 1 % modulus);
    }
}

#[test]
fn rejects_invalid_shapes_moduli_and_lengths() {
    let mut row_scale = [0u128; 3];
    let mut col_scale = [0u128; 3];
    let mut band = [0u128; 5];

    // A modulus below two is not a residue ring.
    assert_eq!(
        construct_folded_lift(3, 3, 1, 2, &mut row_scale, &mut col_scale, &mut band).unwrap_err(),
        LatticeError::InvalidModulus
    );
    assert_eq!(
        check_folded_lift(3, 3, 0, 2, &row_scale, &col_scale, &band).unwrap_err(),
        LatticeError::InvalidModulus
    );
    assert_eq!(
        folded_lift_entry(1, &row_scale, &col_scale, &band, 0, 0).unwrap_err(),
        LatticeError::InvalidModulus
    );

    // Every array length is checked against the declared shape.
    assert_eq!(
        construct_folded_lift(3, 3, 7, 2, &mut row_scale[..2], &mut col_scale, &mut band)
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        construct_folded_lift(3, 3, 7, 2, &mut row_scale, &mut col_scale, &mut band[..4])
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        check_folded_lift(3, 3, 7, 2, &row_scale, &col_scale[..1], &band).unwrap_err(),
        LatticeError::DimensionMismatch
    );

    // Reading outside the shape is a shape error, not a wrapped index.
    assert_eq!(
        folded_lift_entry(7, &row_scale, &col_scale, &band, 3, 0).unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        folded_lift_entry(7, &row_scale, &col_scale, &band, 0, 3).unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        folded_lift_entry(7, &row_scale, &col_scale, &band[..3], 2, 2).unwrap_err(),
        LatticeError::DimensionMismatch
    );
}

#[test]
fn the_preflight_bounds_the_shape_and_the_work() {
    // The workspace is two scalings and a band.
    assert_eq!(folded_lift_workspace_size(3, 4).unwrap(), 3 + 4 + 6);
    // A shape with no entries stores nothing.
    assert_eq!(folded_lift_workspace_size(0, 4).unwrap(), 0);
    assert_eq!(folded_lift_workspace_size(4, 0).unwrap(), 0);

    // Each dimension is bounded on its own.
    assert_eq!(
        folded_lift_workspace_size(MAX_LIFT_DIMENSION + 1, 1).unwrap_err(),
        LatticeError::Capacity
    );
    assert_eq!(
        folded_lift_workspace_size(1, MAX_LIFT_DIMENSION + 1).unwrap_err(),
        LatticeError::Capacity
    );
    assert_eq!(
        folded_lift_cost(MAX_LIFT_DIMENSION + 1, 1).unwrap_err(),
        LatticeError::Capacity
    );

    // And the product is bounded even when both dimensions are legal, so the
    // checker's work cannot be unbounded at the dimension ceiling.
    assert_eq!(
        folded_lift_cost(MAX_LIFT_DIMENSION, MAX_LIFT_DIMENSION).unwrap_err(),
        LatticeError::Capacity
    );
    assert!(folded_lift_cost(64, 64).is_ok());

    // A shape the cost preflight refuses must also be refused by the checker,
    // rather than quietly doing the work anyway.
    let empty: [u128; 0] = [];
    assert_eq!(
        check_folded_lift(
            MAX_LIFT_DIMENSION,
            MAX_LIFT_DIMENSION,
            7,
            2,
            &empty,
            &empty,
            &empty
        )
        .unwrap_err(),
        LatticeError::Capacity
    );
}

#[test]
fn degenerate_shapes_and_entry_reduction_are_explicit() {
    // With no entries there is nothing to store and nothing to refute.
    let empty: [u128; 0] = [];
    assert!(check_folded_lift(0, 4, 7, 3, &empty, &empty, &empty).unwrap());
    assert!(check_folded_lift(4, 0, 7, 3, &empty, &empty, &empty).unwrap());

    // theta is reduced on read, so a representative above the modulus gives
    // the same lift as its residue.
    let (rows, cols, modulus) = (4usize, 4usize, 9u128);
    let mut plain = (
        vec![0u128; rows],
        vec![0u128; cols],
        vec![0u128; rows + cols - 1],
    );
    let mut raised = (
        vec![0u128; rows],
        vec![0u128; cols],
        vec![0u128; rows + cols - 1],
    );
    assert!(construct_folded_lift(
        rows,
        cols,
        modulus,
        2,
        &mut plain.0,
        &mut plain.1,
        &mut plain.2
    )
    .unwrap());
    assert!(construct_folded_lift(
        rows,
        cols,
        modulus,
        2 + modulus * 7,
        &mut raised.0,
        &mut raised.1,
        &mut raised.2
    )
    .unwrap());
    assert_eq!(plain, raised);

    // A theta sharing a factor with the modulus has no inverse, so no lift.
    let mut row_scale = vec![0u128; rows];
    let mut col_scale = vec![0u128; cols];
    let mut band = vec![0u128; rows + cols - 1];
    assert!(!construct_folded_lift(
        rows,
        cols,
        modulus,
        3,
        &mut row_scale,
        &mut col_scale,
        &mut band
    )
    .unwrap());

    // theta = 1 makes every entry one, which must still verify rather than be
    // mistaken for a degenerate input.
    assert!(construct_folded_lift(
        rows,
        cols,
        modulus,
        1,
        &mut row_scale,
        &mut col_scale,
        &mut band
    )
    .unwrap());
    assert!(row_scale.iter().all(|&v| v == 1));
    assert!(band.iter().all(|&v| v == 1));
    assert!(check_folded_lift(rows, cols, modulus, 1, &row_scale, &col_scale, &band).unwrap());
}

// --- B04.2: the two-sided rank floor --------------------------------------
//
// The reference publishes, per configuration, the *set* of conditions that
// fail, while the implementation names one. The replay therefore checks that
// the named condition is in the set rather than equal to it, so neither side
// is pinned to the other's checking order. Two cases fail on both sides at
// once and exist to make that difference bite.

fn parse_ranks(field: &str) -> Vec<u64> {
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds decimal ranks"))
        .collect()
}

fn premise_name(premise: RankFloorPremise) -> &'static str {
    match premise {
        RankFloorPremise::Positive => "positive",
        RankFloorPremise::Window => "window",
        RankFloorPremise::LeftLoss => "leftloss",
        RankFloorPremise::RightLoss => "rightloss",
        RankFloorPremise::Realizable => "realizable",
    }
}

#[test]
fn shared_b04_rank_floor_cases() {
    let text = fixture("rank_floor.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\trank\torder\twindow\tmeasurements\tleft\tright\tviolations\tmeasurement\tfloor"
    );
    let (mut accepted, mut refused) = (0, 0);
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 10, "{line}");
        let case = fields[0];
        let rank: u64 = fields[1].parse().expect("rank");
        let shape = FloorShape {
            order: fields[2].parse().expect("order"),
            window: fields[3].parse().expect("window"),
            measurements: fields[4].parse().expect("measurements"),
        };
        let left = parse_ranks(fields[5]);
        let right = parse_ranks(fields[6]);
        assert_eq!(left.len(), shape.measurements, "{case}: left length");
        assert_eq!(right.len(), shape.measurements, "{case}: right length");

        let verdict = check_rank_floor(rank, shape, &left, &right).expect("check");
        if fields[7] == "-" {
            let measurement: usize = fields[8].parse().expect("measurement");
            let floor: u64 = fields[9].parse().expect("floor");
            assert_eq!(
                verdict,
                RankFloorVerdict::Guaranteed { measurement, floor },
                "{case}: the premises hold, so the floor must be reached where the \
                 reference reaches it"
            );
            accepted += 1;
        } else {
            let published: Vec<&str> = fields[7].split(',').collect();
            match verdict {
                RankFloorVerdict::PremiseUnmet(premise) => assert!(
                    published.contains(&premise_name(premise)),
                    "{case}: refused for {premise:?}, which the reference does not list \
                     among {published:?}"
                ),
                other => panic!("{case}: expected a refusal among {published:?}, got {other:?}"),
            }
            refused += 1;
        }
    }
    assert_eq!(accepted, 7, "accepted configurations replayed");
    assert_eq!(refused, 12, "refused configurations replayed");
}

#[test]
fn shared_b04_two_sided_claims() {
    let text = fixture("two_sided_ranks.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\trank\tleft\tright\ttwo_sided\tadmissible\tfloor"
    );
    let (mut admitted, mut refuted, mut unrealizable) = (0, 0, 0);
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 7, "{line}");
        let case = fields[0];
        let rank: u64 = fields[1].parse().expect("rank");
        let left: u64 = fields[2].parse().expect("left");
        let right: u64 = fields[3].parse().expect("right");
        let two_sided: u64 = fields[4].parse().expect("two_sided");

        let floor = frobenius_floor(rank, left, right).expect("floor");
        let admissible = check_two_sided(rank, left, right, two_sided).expect("consistency");
        if fields[5] == "-" {
            assert_eq!(floor, None, "{case}: unrealizable ranks publish no floor");
            assert_eq!(admissible, None, "{case}: unrealizable ranks publish no verdict");
            unrealizable += 1;
            continue;
        }
        let expected_floor: u64 = fields[6].parse().expect("floor");
        assert_eq!(floor, Some(expected_floor), "{case}: Frobenius floor");
        let expected = fields[5] == "1";
        assert_eq!(admissible, Some(expected), "{case}: admissibility");
        if expected {
            admitted += 1;
        } else {
            refuted += 1;
        }
    }
    assert_eq!(admitted, 6, "admissible claims replayed");
    assert_eq!(refuted, 4, "refuted claims replayed");
    assert_eq!(unrealizable, 2, "unrealizable claims replayed");
}

#[test]
fn the_floor_never_exceeds_a_consistent_two_sided_rank() {
    // The checkable conclusion is about the Frobenius floor, and it implies
    // the Lean conclusion only because the floor never exceeds the true rank.
    // That is what `check_two_sided` encodes, so the two must agree: a claimed
    // two-sided rank is admissible exactly when it is at least the floor.
    for rank in 0..12u64 {
        for left in 0..=rank {
            for right in 0..=rank {
                let floor = frobenius_floor(rank, left, right).expect("floor").expect("realizable");
                assert!(floor <= rank, "the floor cannot exceed the rank it bounds");
                for claimed in 0..=rank {
                    assert_eq!(
                        check_two_sided(rank, left, right, claimed).expect("claim"),
                        Some(claimed >= floor),
                        "rank {rank}, left {left}, right {right}, claimed {claimed}"
                    );
                }
            }
        }
    }
}

#[test]
fn rank_floor_rejects_mismatched_shapes_and_oversized_values() {
    let shape = FloorShape {
        measurements: 2,
        order: 4,
        window: 7,
    };
    assert_eq!(
        check_rank_floor(4, shape, &[4], &[4, 4]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        check_rank_floor(4, shape, &[4, 4], &[4]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        check_rank_floor(MAX_FLOOR_RANK + 1, shape, &[4, 4], &[4, 4]),
        Err(LatticeError::Capacity)
    );
    let wide = FloorShape {
        measurements: MAX_MEASUREMENTS + 1,
        order: 4,
        window: 7,
    };
    assert_eq!(
        check_rank_floor(4, wide, &[], &[]),
        Err(LatticeError::Capacity)
    );
    assert_eq!(
        frobenius_floor(MAX_FLOOR_RANK + 1, 0, 0),
        Err(LatticeError::Capacity)
    );
    assert_eq!(
        check_two_sided(4, 4, 4, MAX_FLOOR_RANK + 1),
        Err(LatticeError::Capacity)
    );
    // The preflight is charged before any condition is read.
    assert_eq!(rank_floor_cost(0), Ok(4));
    assert_eq!(rank_floor_cost(3), Ok(19));
    assert_eq!(rank_floor_cost(MAX_MEASUREMENTS), Ok(20484));
    assert_eq!(
        rank_floor_cost(MAX_MEASUREMENTS + 1),
        Err(LatticeError::Capacity)
    );
}

#[test]
fn an_empty_measurement_list_cannot_reach_the_floor() {
    // With no measurements `J*k` is zero while `4(c-1)` is not negative, so
    // the window condition fails whatever the order and window are. Without
    // that the empty scan would fall through to the branch reserved for a
    // wrong transcription, so this is what keeps that branch unreachable at
    // the degenerate shape.
    for (order, window) in [(1u64, 5u64), (1, 0), (9, 100), (0, 1)] {
        let shape = FloorShape {
            measurements: 0,
            order,
            window,
        };
        assert_eq!(
            check_rank_floor(1, shape, &[], &[]),
            Ok(RankFloorVerdict::PremiseUnmet(if order == 0 {
                // rank(T) cannot exceed the order, and here it does.
                RankFloorPremise::Realizable
            } else {
                RankFloorPremise::Window
            })),
            "empty list at order {order}, window {window}"
        );
    }
}
