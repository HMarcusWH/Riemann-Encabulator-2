//! Replay the independent B04 structured-lift fixtures against the implementation.
//!
//! The reference reaches each entry of the geometric evaluation matrix by
//! direct exponentiation, `pow(theta, i*j, m)`, never by the identity under
//! test, and separately verifies that identity as a statement about integers.
//! This replay checks that the implementation builds the same scalings and
//! band, that its checker accepts them, and that it refuses a lift with one
//! band entry shifted.

use riemann_encabulator_integer_lattice::{
    check_folded_lift, check_rank_floor, check_two_sided, check_uniform_order, combine_orders,
    construct_folded_lift, coprime_assignment, folded_lift_cost, folded_lift_entry,
    folded_lift_workspace_size, frobenius_floor, least_unit_exponent, order_growth,
    order_prime_divisors, rank_floor_cost, ratio_search_cost, split_moduli, FloorShape,
    LatticeError, OrderVerdict, RankFloorPremise, RankFloorVerdict, MAX_FLOOR_RANK,
    MAX_LIFT_DIMENSION, MAX_MEASUREMENTS, MAX_ORDER_PRIMES, MAX_RATIO_ORDER, MAX_RATIO_WORK,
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
    assert_eq!(replayed, 30, "every published case is replayed");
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

    // A shape with no positions is charged nothing, because the checker agrees
    // the shape and returns. Charging the strides of a column-free shape
    // charged 65,538 multiplications at the row ceiling that the checker used
    // to spend walking rows it never read.
    for rows in [0usize, 1, 2, 256, 1024, 4096] {
        assert_eq!(
            folded_lift_cost(rows, 0),
            Ok(0),
            "rows {rows} with no columns"
        );
        assert_eq!(
            folded_lift_cost(0, rows),
            Ok(0),
            "no rows with {rows} columns"
        );
    }
    // The dimension ceiling still binds on a degenerate shape.
    assert_eq!(
        folded_lift_cost(MAX_LIFT_DIMENSION + 1, 0).unwrap_err(),
        LatticeError::Capacity
    );

    // The exponentiation term is exact, not a flat charge per row. At the
    // dimension ceiling the strides cost 65,538 multiplications; charging 32
    // each made it 131,072 and refused shapes whose work fits.
    assert_eq!(folded_lift_cost(4096, 1355).unwrap(), 16_715_778);
    assert_eq!(folded_lift_cost(4096, 1359).unwrap(), 16_764_930);
    assert_eq!(
        folded_lift_cost(4096, 1360).unwrap_err(),
        LatticeError::Capacity
    );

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
            assert_eq!(
                admissible, None,
                "{case}: unrealizable ranks publish no verdict"
            );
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
    assert_eq!(admitted, 7, "admissible claims replayed");
    assert_eq!(refuted, 7, "refuted claims replayed");
    assert_eq!(unrealizable, 2, "unrealizable claims replayed");
}

#[test]
fn the_floor_never_exceeds_a_consistent_two_sided_rank() {
    // The checkable conclusion is about the Frobenius floor, and it implies
    // the Lean conclusion only because the floor never exceeds the true rank.
    // `check_two_sided` adds the ceiling the cited theorem does not give: the
    // product cannot out-rank either factor. A claim is consistent exactly
    // when it lies in the closed window between the two, and the window is
    // never empty, which is the first assertion below.
    for rank in 0..12u64 {
        for left in 0..=rank {
            for right in 0..=rank {
                let floor = frobenius_floor(rank, left, right)
                    .expect("floor")
                    .expect("realizable");
                let ceiling = left.min(right);
                assert!(floor <= rank, "the floor cannot exceed the rank it bounds");
                assert!(
                    floor <= ceiling,
                    "the window is empty at rank {rank}, left {left}, right {right}"
                );
                for claimed in 0..=rank {
                    assert_eq!(
                        check_two_sided(rank, left, right, claimed).expect("claim"),
                        Some(claimed >= floor && claimed <= ceiling),
                        "rank {rank}, left {left}, right {right}, claimed {claimed}"
                    );
                }
            }
        }
    }
}

#[test]
fn a_two_sided_rank_above_either_factor_is_refuted() {
    // `rank(V T Vᵀ) <= rank(V T)` and `<= rank(V Tᵀ)`, because a product
    // cannot out-rank either factor. Without the ceiling these four ranks
    // passed as consistent although no matrices realize them.
    assert_eq!(check_two_sided(1, 1, 1, 2), Ok(Some(false)));
    assert_eq!(check_two_sided(6, 6, 2, 3), Ok(Some(false)));
    assert_eq!(check_two_sided(6, 2, 6, 3), Ok(Some(false)));
    // One step down, at the ceiling itself, stands.
    assert_eq!(check_two_sided(6, 2, 6, 2), Ok(Some(true)));
    assert_eq!(check_two_sided(1, 1, 1, 1), Ok(Some(true)));
    // A zero one-sided rank forces a zero two-sided rank, floor and ceiling
    // agreeing at zero.
    assert_eq!(check_two_sided(5, 0, 4, 0), Ok(Some(true)));
    assert_eq!(check_two_sided(5, 0, 4, 1), Ok(Some(false)));
    // The unrealizable branch still answers before either bound.
    assert_eq!(check_two_sided(3, 4, 3, 0), Ok(None));
}

#[test]
fn the_constructor_and_the_checker_agree_on_every_small_shape_and_base() {
    // Two findings in a row were the same defect at different ends of one
    // boundary: the constructor refused a shape its own checker accepts. A
    // sweep states the agreement itself instead of sampling it, so the next
    // one cannot be a coverage gap.
    //
    // The refusal condition is restated here from the mathematics rather than
    // copied from the implementation: a scaling exponent is `C(i,2)`, so the
    // inverse is needed exactly when some written scaling index reaches two.
    // A shape with an empty dimension writes no scaling at all.
    for modulus in [8u128, 9, 12, 16, 35] {
        for theta in 0..modulus {
            for rows in 0..=4usize {
                for cols in 0..=4usize {
                    let empty = rows == 0 || cols == 0;
                    let needs_inverse = !empty && (rows >= 3 || cols >= 3);
                    let unit = {
                        // gcd by subtraction, to avoid reusing the crate's own
                        // cofactor routine in the statement of its contract.
                        let (mut a, mut b) = (theta % modulus, modulus);
                        while b != 0 {
                            let next = a % b;
                            a = b;
                            b = next;
                        }
                        a == 1
                    };
                    let (row_len, col_len, band_len) = if empty {
                        (0, 0, 0)
                    } else {
                        (rows, cols, rows + cols - 1)
                    };
                    let mut row_scale = vec![0u128; row_len];
                    let mut col_scale = vec![0u128; col_len];
                    let mut band = vec![0u128; band_len];
                    let built = construct_folded_lift(
                        rows,
                        cols,
                        modulus,
                        theta,
                        &mut row_scale,
                        &mut col_scale,
                        &mut band,
                    )
                    .expect("shape and modulus are admissible");
                    assert_eq!(
                        built,
                        unit || !needs_inverse,
                        "modulus {modulus}, theta {theta}, {rows}x{cols}"
                    );
                    if !built {
                        assert!(
                            row_scale.iter().chain(col_scale.iter()).all(|&v| v == 0)
                                && band.iter().all(|&v| v == 0),
                            "a refusal writes nothing"
                        );
                        continue;
                    }
                    // Built: the checker must accept it, and every entry must
                    // be the matrix by direct exponentiation.
                    assert_eq!(
                        check_folded_lift(
                            rows, cols, modulus, theta, &row_scale, &col_scale, &band
                        ),
                        Ok(true),
                        "modulus {modulus}, theta {theta}, {rows}x{cols}"
                    );
                    for row in 0..row_len {
                        for column in 0..col_len {
                            let rebuilt = folded_lift_entry(
                                modulus, &row_scale, &col_scale, &band, row, column,
                            )
                            .expect("entry");
                            let mut expected = 1u128 % modulus;
                            for _ in 0..(row * column) {
                                expected = expected * (theta % modulus) % modulus;
                            }
                            assert_eq!(
                                rebuilt, expected,
                                "modulus {modulus}, theta {theta}, {rows}x{cols} at ({row}, {column})"
                            );
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn a_lift_that_needs_no_inverse_exists_for_any_base() {
    // Every negated binomial exponent is zero within two rows and two columns,
    // so the scalings are the unit and the lift exists for a non-unit base.
    // `check_folded_lift` has always accepted these; the constructor used to
    // refuse them, which is the asymmetry this pins.
    let modulus = 8u128;
    let theta = 2u128;
    // The empty shapes are here too: they write nothing, so no exponent is
    // ever formed and `check_folded_lift` accepts them vacuously. Refusing
    // them left the same asymmetry at the other end of the range.
    for (rows, cols) in [
        (1usize, 1usize),
        (2, 2),
        (2, 1),
        (1, 2),
        (0, 3),
        (3, 0),
        (0, 0),
    ] {
        let size = folded_lift_workspace_size(rows, cols).expect("size");
        let empty = rows == 0 || cols == 0;
        let mut row_scale = vec![0u128; if empty { 0 } else { rows }];
        let mut col_scale = vec![0u128; if empty { 0 } else { cols }];
        let mut band = vec![0u128; if empty { 0 } else { size - rows - cols }];
        assert_eq!(
            construct_folded_lift(
                rows,
                cols,
                modulus,
                theta,
                &mut row_scale,
                &mut col_scale,
                &mut band,
            ),
            Ok(true),
            "{rows}x{cols} needs no inverse"
        );
        assert_eq!(
            check_folded_lift(rows, cols, modulus, theta, &row_scale, &col_scale, &band),
            Ok(true),
            "{rows}x{cols} must verify"
        );
        // And the entries are the matrix, reached by direct exponentiation.
        // An empty shape has none, which is why the checker is vacuous there.
        for row in 0..row_scale.len() {
            for column in 0..col_scale.len() {
                let rebuilt =
                    folded_lift_entry(modulus, &row_scale, &col_scale, &band, row, column)
                        .expect("entry");
                let mut expected = 1u128;
                for _ in 0..(row * column) {
                    expected = expected * theta % modulus;
                }
                assert_eq!(rebuilt, expected, "{rows}x{cols} entry ({row}, {column})");
            }
        }
    }
    // One row more and the inverse is needed again, at the same base.
    let size = folded_lift_workspace_size(3, 2).expect("size");
    let mut row_scale = vec![0u128; 3];
    let mut col_scale = vec![0u128; 2];
    let mut band = vec![0u128; size - 5];
    assert_eq!(
        construct_folded_lift(
            3,
            2,
            modulus,
            theta,
            &mut row_scale,
            &mut col_scale,
            &mut band,
        ),
        Ok(false)
    );
    assert_eq!(row_scale, vec![0u128; 3], "a refusal writes nothing");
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

// --- B04.3: the deterministic ratio search ---------------------------------

fn verdict_name(verdict: OrderVerdict) -> &'static str {
    match verdict {
        OrderVerdict::Uniform => "uniform",
        OrderVerdict::NotAnExponent => "not-an-exponent",
        OrderVerdict::Smaller { .. } => "smaller",
        OrderVerdict::Split { .. } => "split",
    }
}

#[test]
fn shared_b04_uniform_order_cases() {
    let text = fixture("uniform_order.tsv");
    let mut seen = [0usize; 4];
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 9, "{line}");
        let name = field[0];
        let base: u128 = field[1].parse().expect("base");
        let order: u32 = field[2].parse().expect("order");
        let modulus: u128 = field[3].parse().expect("modulus");
        let limit: u32 = field[7].parse().expect("limit");

        let verdict = check_uniform_order(base, order, modulus).expect("the case is answerable");
        assert_eq!(verdict_name(verdict), field[4], "{name}: verdict");
        match verdict {
            OrderVerdict::Uniform => seen[0] += 1,
            OrderVerdict::NotAnExponent => seen[1] += 1,
            OrderVerdict::Smaller { prime } => {
                seen[2] += 1;
                assert_eq!(prime.to_string(), field[5], "{name}: witnessing prime");
                assert_eq!(field[6], "-", "{name}: a smaller order reports no divisor");
                // The witness means the power is one modulo the whole modulus.
                assert_eq!(
                    power(base % modulus, u128::from(order / prime), modulus),
                    1 % modulus,
                    "{name}: the witness does not reach one"
                );
            }
            OrderVerdict::Split { prime, divisor } => {
                seen[3] += 1;
                assert_eq!(prime.to_string(), field[5], "{name}: witnessing prime");
                assert_eq!(divisor.to_string(), field[6], "{name}: split divisor");
                // A split divisor must be proper, or it is not a split.
                assert!(
                    1 < divisor && divisor < modulus,
                    "{name}: {divisor} is not proper"
                );
                assert_eq!(modulus % divisor, 0, "{name}: {divisor} does not divide");
                // and the value it came from must be a nonzero nonunit.
                let reduced = power(base % modulus, u128::from(order / prime), modulus);
                let difference = (reduced + modulus - 1 % modulus) % modulus;
                assert_ne!(difference, 0, "{name}: the witness is zero");
            }
        }

        // The successive-power order computation on the same residue.
        let least = least_unit_exponent(base, limit, modulus).expect("the limit is in range");
        match least {
            None => assert_eq!(field[8], "-", "{name}: least exponent"),
            Some(value) => {
                assert_eq!(value.to_string(), field[8], "{name}: least exponent");
                assert!(value <= limit, "{name}: the answer exceeds the limit");
                assert_eq!(
                    power(base % modulus, u128::from(value), modulus),
                    1 % modulus,
                    "{name}: the reported exponent does not reach one"
                );
                for smaller in 1..value {
                    assert_ne!(
                        power(base % modulus, u128::from(smaller), modulus),
                        1 % modulus,
                        "{name}: {smaller} reaches one before the reported exponent"
                    );
                }
            }
        }
    }
    // Every outcome must be exercised, or the replay is not a replay of all
    // four branches.
    assert_eq!(seen, [10, 5, 4, 5], "per-verdict case counts");
}

#[test]
fn shared_b04_order_prime_divisors() {
    let text = fixture("order_primes.tsv");
    let mut cases = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 3, "{line}");
        let name = field[0];
        let order: u32 = field[1].parse().expect("order");
        let mut primes = [0u32; MAX_ORDER_PRIMES];
        let found = order_prime_divisors(order, &mut primes).expect("the order is positive");
        let published: Vec<u32> = if field[2] == "-" {
            Vec::new()
        } else {
            field[2]
                .split(',')
                .map(|value| value.parse().expect("prime"))
                .collect()
        };
        assert_eq!(&primes[..found], &published[..], "{name}: prime divisors");
        // Ascending, dividing, and covering: dividing the order by every
        // published prime as often as it goes must leave one.
        let mut residual = order;
        for (index, prime) in published.iter().enumerate() {
            assert_eq!(order % prime, 0, "{name}: {prime} does not divide");
            if index > 0 {
                assert!(published[index - 1] < *prime, "{name}: not ascending");
            }
            while residual % prime == 0 {
                residual /= prime;
            }
        }
        assert_eq!(
            residual, 1,
            "{name}: the published primes do not cover the order"
        );
        assert!(
            found <= MAX_ORDER_PRIMES,
            "{name}: the stated bound is exceeded"
        );
        cases += 1;
    }
    assert_eq!(cases, 9, "order factorization cases");
}

#[test]
fn shared_b04_order_merge_cases() {
    let text = fixture("order_merge.tsv");
    let mut grew = 0;
    let mut held = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 12, "{line}");
        let name = field[0];
        let left: u128 = field[1].parse().expect("left");
        let left_order: u32 = field[2].parse().expect("left order");
        let right: u128 = field[3].parse().expect("right");
        let right_order: u32 = field[4].parse().expect("right order");
        let modulus: u128 = field[5].parse().expect("modulus");

        // Both inputs must really have the uniform orders the case claims.
        assert_eq!(
            check_uniform_order(left, left_order, modulus).expect("answerable"),
            OrderVerdict::Uniform,
            "{name}: the left input is not uniform"
        );
        assert_eq!(
            check_uniform_order(right, right_order, modulus).expect("answerable"),
            OrderVerdict::Uniform,
            "{name}: the right input is not uniform"
        );

        let (multiple, left_keep, right_keep) =
            coprime_assignment(left_order, right_order).expect("the orders are positive");
        assert_eq!(multiple.to_string(), field[6], "{name}: multiple");
        assert_eq!(left_keep.to_string(), field[7], "{name}: left keep");
        assert_eq!(right_keep.to_string(), field[8], "{name}: right keep");

        let (element, reported) =
            combine_orders(left, left_order, right, right_order, modulus).expect("answerable");
        assert_eq!(reported, multiple, "{name}: the two entry points disagree");
        assert_eq!(element.to_string(), field[9], "{name}: merged residue");
        assert_eq!(
            verdict_name(check_uniform_order(element, multiple, modulus).expect("answerable")),
            field[10],
            "{name}: the merged residue's verdict"
        );

        match order_growth(left_order, right_order).expect("the orders are positive") {
            None => {
                assert_eq!(field[11], "-", "{name}: growth");
                assert_eq!(multiple, left_order, "{name}: no growth means no change");
                held += 1;
            }
            Some(value) => {
                assert_eq!(value.to_string(), field[11], "{name}: growth");
                assert_eq!(value, multiple, "{name}: growth is the multiple");
                assert!(value >= 2 * left_order, "{name}: the doubling bound failed");
                grew += 1;
            }
        }
    }
    assert_eq!((grew, held), (7, 2), "growing and held merge cases");
}

#[test]
fn shared_b04_modulus_split_cases() {
    let text = fixture("modulus_split.tsv");
    let mut split = 0;
    let mut refused = 0;
    let mut discarded = 0;
    for line in text.lines().skip(1) {
        let field: Vec<&str> = line.split('\t').collect();
        assert_eq!(field.len(), 5, "{line}");
        let name = field[0];
        let modulus: u128 = field[1].parse().expect("modulus");
        let witness: u128 = field[2].parse().expect("witness");
        match split_moduli(modulus, witness).expect("the modulus is at least two") {
            None => {
                assert_eq!((field[3], field[4]), ("-", "-"), "{name}: no split");
                refused += 1;
            }
            Some((first, second)) => {
                assert_eq!(first.to_string(), field[3], "{name}: first part");
                assert_eq!(second.to_string(), field[4], "{name}: second part");
                assert!(
                    1 < first && first < modulus,
                    "{name}: the first part is not proper"
                );
                assert_eq!(modulus % first, 0, "{name}: the first part does not divide");
                if second == 1 {
                    discarded += 1;
                } else {
                    assert!(second < modulus, "{name}: the second part is not proper");
                    assert_eq!(
                        modulus % second,
                        0,
                        "{name}: the second part does not divide"
                    );
                }
                // Coprime, by Euclid on the spot rather than by the profile.
                let (mut a, mut b) = (first, second);
                while b != 0 {
                    (a, b) = (b, a % b);
                }
                assert_eq!(a, 1, "{name}: the parts are not coprime");
                // Every prime of the modulus divides the product, tested
                // without factoring: the modulus divides a high power of it.
                let bits = u128::from(128 - modulus.leading_zeros());
                let covered = power(multiply(first, second, modulus), bits, modulus);
                assert_eq!(covered, 0, "{name}: the parts miss a prime of the modulus");
                split += 1;
            }
        }
    }
    assert_eq!(
        (split, refused, discarded),
        (7, 2, 3),
        "split, refused and discarded cases"
    );
}

#[test]
fn the_merge_is_always_a_coprime_split_of_the_multiple() {
    // The structural guarantee, over every small pair rather than the fixture.
    for left in 1u32..120 {
        for right in 1u32..120 {
            let (multiple, left_keep, right_keep) =
                coprime_assignment(left, right).expect("the orders are positive");
            assert_eq!(
                left_keep * right_keep,
                multiple,
                "{left},{right}: not a split"
            );
            assert_eq!(
                left % left_keep,
                0,
                "{left},{right}: left keep does not divide"
            );
            assert_eq!(
                right % right_keep,
                0,
                "{left},{right}: right keep does not divide"
            );
            let (mut a, mut b) = (left_keep, right_keep);
            while b != 0 {
                (a, b) = (b, a % b);
            }
            assert_eq!(a, 1, "{left},{right}: the keeps are not coprime");
            assert_eq!(
                multiple % left,
                0,
                "{left},{right}: not a multiple of the left order"
            );
            assert_eq!(
                multiple % right,
                0,
                "{left},{right}: not a multiple of the right order"
            );

            // The doubling bound, stated exactly: the multiple equals the
            // maintained order when the candidate divides it, and is at least
            // twice it otherwise.
            match order_growth(left, right).expect("the orders are positive") {
                None => {
                    assert_eq!(left % right, 0, "{left},{right}: held without dividing");
                    assert_eq!(multiple, left);
                }
                Some(value) => {
                    assert_ne!(left % right, 0, "{left},{right}: grew while dividing");
                    assert!(
                        value >= 2 * left,
                        "{left},{right}: the doubling bound failed"
                    );
                }
            }
        }
    }
}

#[test]
fn combining_coprime_orders_multiplies_them() {
    // Over a prime modulus the residue field is the whole ring, so the merged
    // order can be read off directly and compared with the claim.
    let modulus = 2731u128; // 2731 - 1 = 2 * 3 * 5 * 7 * 13
    for left in 2u128..60 {
        for right in 2u128..60 {
            let Ok(Some(left_order)) = least_unit_exponent(left, 2730, modulus) else {
                continue;
            };
            let Ok(Some(right_order)) = least_unit_exponent(right, 2730, modulus) else {
                continue;
            };
            let Ok((element, multiple)) =
                combine_orders(left, left_order, right, right_order, modulus)
            else {
                continue;
            };
            assert_eq!(
                check_uniform_order(element, multiple, modulus).expect("answerable"),
                OrderVerdict::Uniform,
                "{left}^{left_order} and {right}^{right_order} merged to a non-uniform residue"
            );
            assert_eq!(
                least_unit_exponent(element, 2730, modulus).expect("in range"),
                Some(multiple),
                "the merged residue's order is not the multiple"
            );
        }
    }
}

#[test]
fn the_ratio_search_refuses_degenerate_input() {
    // A modulus below two is not a residue ring.
    assert_eq!(
        check_uniform_order(1, 1, 1),
        Err(LatticeError::InvalidModulus)
    );
    assert_eq!(
        least_unit_exponent(1, 4, 0),
        Err(LatticeError::InvalidModulus)
    );
    assert_eq!(split_moduli(1, 0), Err(LatticeError::InvalidModulus));
    assert_eq!(
        combine_orders(1, 1, 1, 1, 1),
        Err(LatticeError::InvalidModulus)
    );
    // An order of zero would make every residue pass vacuously.
    assert_eq!(
        check_uniform_order(1, 0, 7),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        coprime_assignment(0, 3),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        coprime_assignment(3, 0),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        order_prime_divisors(0, &mut [0u32; MAX_ORDER_PRIMES]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(order_growth(0, 1), Err(LatticeError::DimensionMismatch));
    // The prime list must have room for the widest a u32 admits.
    let mut tight = [0u32; MAX_ORDER_PRIMES - 1];
    assert_eq!(
        order_prime_divisors(6, &mut tight),
        Err(LatticeError::DimensionMismatch)
    );
    // The scan is bounded, and a zero limit is not a scan.
    assert_eq!(ratio_search_cost(0), Err(LatticeError::DimensionMismatch));
    assert_eq!(
        least_unit_exponent(2, 0, 7),
        Err(LatticeError::DimensionMismatch)
    );
    let over = u32::try_from(MAX_RATIO_WORK + 1).expect("the ceiling fits a u32");
    assert_eq!(ratio_search_cost(over), Err(LatticeError::Capacity));
    assert_eq!(least_unit_exponent(2, over, 7), Err(LatticeError::Capacity));
    let at = u32::try_from(MAX_RATIO_WORK).expect("the ceiling fits a u32");
    // One fewer than the limit: the power tested at the limit is never
    // advanced, because the next exponent is outside the range. The ceiling is
    // still compared against the limit, so the shorter count does not admit a
    // longer search than before.
    assert_eq!(ratio_search_cost(at), Ok(MAX_RATIO_WORK - 1));
    assert_eq!(ratio_search_cost(1), Ok(0));
    assert_eq!(ratio_search_cost(2), Ok(1));
    // A multiple beyond the exponent width cannot be used as one.
    assert_eq!(
        coprime_assignment(65537, 65539),
        Err(LatticeError::Capacity)
    );
    assert_eq!(
        coprime_assignment(1 << 31, 3 * (1 << 30)),
        Err(LatticeError::Capacity)
    );
    // Just inside the width: the largest multiple an exponent can carry.
    assert_eq!(
        coprime_assignment(MAX_RATIO_ORDER, MAX_RATIO_ORDER),
        Ok((MAX_RATIO_ORDER, MAX_RATIO_ORDER, 1))
    );
    // No split is available at a unit or at zero, and that is an answer.
    assert_eq!(split_moduli(15, 4), Ok(None));
    assert_eq!(split_moduli(15, 0), Ok(None));
    assert_eq!(split_moduli(15, 15), Ok(None));
    assert_eq!(split_moduli(7, 3), Ok(None));
}

/// The published lift cost must equal what a complete check really performs.
///
/// The per-position part is three multiplications by construction — two to
/// rebuild the entry and one to advance the reference. The exponentiation part
/// is the only part that could drift, so it is recomputed here from a mirror of
/// `power_mod`'s own loop, for every row count up to the dimension ceiling.
#[test]
fn the_lift_cost_counts_the_exponentiation_exactly() {
    fn power_mod_multiplications(exponent: u32) -> u64 {
        let mut count = 0;
        let mut remaining = exponent;
        while remaining != 0 {
            if remaining & 1 != 0 {
                count += 1;
            }
            remaining >>= 1;
            if remaining != 0 {
                count += 1;
            }
        }
        count
    }

    let mut strides = 0;
    for rows in 1..=MAX_LIFT_DIMENSION {
        strides += power_mod_multiplications((rows - 1) as u32);
        // One column, so the per-position part is exactly `3 * rows` and the
        // remainder is the exponentiation the strides cost.
        let reported = folded_lift_cost(rows, 1).unwrap();
        assert_eq!(
            reported - 3 * rows as u64,
            strides,
            "row count {rows} misreports the stride exponentiation"
        );
    }
    assert_eq!(strides, 65_538);
}

/// A shape with no positions is agreed and returned, not walked.
///
/// `check_folded_lift` used to set a stride for every row before looking at
/// the columns, so a column-free shape spent one exponentiation per row with
/// no position to spend it on: 65,538 multiplications at the row ceiling, all
/// of them establishing nothing. The shape is still validated first, so a
/// degenerate shape carrying data is still a `DimensionMismatch` and one past
/// the dimension ceiling is still `Capacity`.
#[test]
fn a_shape_with_no_positions_is_agreed_without_walking_it() {
    for rows in [0usize, 1, 2, 255, 4096] {
        for cols in [0usize, 1] {
            if rows != 0 && cols != 0 {
                continue;
            }
            assert_eq!(
                check_folded_lift(rows, cols, 1_000_003, 7, &[], &[], &[]),
                Ok(true),
                "{rows}x{cols} has no position to verify"
            );
        }
    }

    // Data where the shape says there is none is still refused, before the
    // early return, so the return does not hide a length error.
    assert_eq!(
        check_folded_lift(4096, 0, 1_000_003, 7, &[1], &[], &[]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        check_folded_lift(0, 4096, 1_000_003, 7, &[], &[1], &[]),
        Err(LatticeError::DimensionMismatch)
    );
    assert_eq!(
        check_folded_lift(0, 0, 1_000_003, 7, &[], &[], &[1]),
        Err(LatticeError::DimensionMismatch)
    );
    // And the ceilings still bind.
    assert_eq!(
        check_folded_lift(MAX_LIFT_DIMENSION + 1, 0, 1_000_003, 7, &[], &[], &[]),
        Err(LatticeError::Capacity)
    );
    assert_eq!(
        check_folded_lift(4096, 0, 1, 7, &[], &[], &[]),
        Err(LatticeError::InvalidModulus)
    );

    // The constructor agrees with the checker on these shapes, as it must.
    assert_eq!(
        construct_folded_lift(4096, 0, 1_000_003, 7, &mut [], &mut [], &mut []),
        Ok(true)
    );
}

/// The exponent at the limit is tested; only the power past it is not formed.
///
/// The search used to advance the power after testing the last exponent, which
/// spent a multiplication on `base^(limit + 1)` — an exponent no answer ever
/// mentions. Removing it must not move the boundary, so this pins both sides:
/// an order exactly at the limit is still found, and one just past it is still
/// `Ok(None)`.
#[test]
fn the_search_tests_the_limit_and_never_reaches_past_it() {
    // 3 has order 6 modulo 7: at a limit of 6 it is found, at 5 it is not.
    assert_eq!(least_unit_exponent(3, 6, 7), Ok(Some(6)));
    assert_eq!(least_unit_exponent(3, 5, 7), Ok(None));
    assert_eq!(least_unit_exponent(3, 7, 7), Ok(Some(6)));

    // Every unit of a few small moduli, at the limit that is its own order and
    // at one below, recomputing the order by multiplication here rather than
    // reading it from the crate.
    let mut found = 0usize;
    let mut missed = 0usize;
    for modulus in [5u128, 7, 9, 11, 13, 16, 17] {
        for base in 0..modulus {
            let mut power = base % modulus;
            let mut order = None;
            for exponent in 1..=64u32 {
                if power == 1 {
                    order = Some(exponent);
                    break;
                }
                power = power * base % modulus;
            }
            let Some(order) = order else { continue };
            assert_eq!(
                least_unit_exponent(base, order, modulus),
                Ok(Some(order)),
                "base {base} modulo {modulus} has order {order}"
            );
            found += 1;
            if order > 1 {
                assert_eq!(
                    least_unit_exponent(base, order - 1, modulus),
                    Ok(None),
                    "base {base} modulo {modulus} reaches one before {order}"
                );
                missed += 1;
            }
        }
    }
    assert!(found >= 40, "the sweep must cover a range of orders");
    assert!(missed >= 30, "the sweep must cover the exhausted search");
}
