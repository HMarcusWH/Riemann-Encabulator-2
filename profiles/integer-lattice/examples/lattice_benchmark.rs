//! Fixed factor-free modular examples, with correctness-checked host timings.
//!
//! This mirrors the core crate's `math_benchmark` example for the B-series
//! additions: composite-modulus elimination, unit-ideal extraction, rank-one
//! pinning, the structured lift and the rank floor. Each case checks an independently specified answer before
//! any timing is accepted, and the expected answers come from the
//! reference-generated fixtures beside the replay tests rather than from this
//! implementation.
//!
//! Two cases deliberately sit above the 64-bit boundary, where the residue
//! multiplication takes its overflow-free double-and-add path instead of the
//! checked-multiply fast path. Comparing them with their narrow counterparts
//! is the point: it shows what the wide path costs.
//!
//! The timed region includes building the solution module, because a caller
//! cannot reuse one across independent systems. Setup that a caller really can
//! hoist is reported separately in the `setup_ns` column.
#![forbid(unsafe_code)]

use riemann_encabulator_integer_lattice::{
    apply_centre_shift, check_approximate, check_folded_lift, check_rank_floor,
    check_uniform_order, combine_orders, construct_folded_lift, folded_lift_entry,
    folded_lift_workspace_size, least_unit_exponent, module_elimination_workspace_size,
    obstruction_divisor, split_moduli, subtract_end_around, unitary_split, DigitShape, FloorShape,
    OrderVerdict, PinningShape, RankFloorVerdict, RankOnePinning, RankOneVerdict, ShiftVerdict,
    SolutionModule,
};
use std::{
    hint::black_box,
    sync::atomic::{AtomicUsize, Ordering},
    time::Instant,
};

/// The fixture rows measured so far, so the closing summary can confirm that
/// every one of them was.
static MEASURED: AtomicUsize = AtomicUsize::new(0);

/// The case and refusal counts the performance documentation quotes. Asserted
/// rather than counted by eye: adding a case or changing a verdict must move
/// the documented figures with it.
const EXPECTED_CASES: usize = 24;
const EXPECTED_REFUSALS: usize = 3;

/// The expected answer of every fixture row, in file order.
fn expected_answers() -> Vec<&'static str> {
    include_str!("../tests/fixtures/lattice_benchmark.tsv")
        .lines()
        .filter(|line| !line.starts_with('#') && !line.is_empty())
        .map(|line| {
            let (_, rest) = line.split_once('\t').expect("case and the rest");
            let (_, expected) = rest.split_once('\t').expect("dimensions and the answer");
            expected
        })
        .collect()
}

/// A 92-bit modulus with two coprime factors, both Mersenne primes.
/// Neither the split nor the extraction factors it; the value is only chosen
/// so the expected answer can be stated independently.
const WIDE: u128 = 4_951_760_154_835_678_088_235_319_297;
const WIDE_LEFT: u128 = 2_305_843_009_213_693_951;
const WIDE_RIGHT: u128 = 2_147_483_647;
/// The smallest prime above 2^64, so the fallback multiply is exercised.
const ABOVE_64: u128 = 18_446_744_073_709_551_629;

/// Residues of uniform multiplicative order two, three and six modulo
/// [`WIDE`], and one whose order is two at the larger prime factor and one
/// at the smaller, so the uniform-order test splits on it.
const RATIO_TWO: u128 = 4_951_760_154_835_678_088_235_319_296;
const RATIO_THREE: u128 = 2_608_424_070_786_461_587_422_589_082;
const RATIO_SIX: u128 = 3_239_248_324_543_262_139_320_576_264;
const RATIO_SPLIT: u128 = 4_951_760_145_612_306_051_380_543_492;

struct Workload<'a> {
    case: &'a str,
    dimensions: &'a str,
    setup_ns: u128,
    caller_bytes: usize,
}

struct Mode {
    batches: usize,
    iterations: usize,
}

/// Whether a reported result is a mathematical refusal rather than a decision
/// the check reached.
///
/// Each case reports its verdict as text, so this has to name every refusal
/// spelling the cases can produce. An earlier revision tested for
/// `PremiseUnmet` alone, which is how the pinning and rank-floor checks refuse,
/// and so counted `digit_shift_refuse` as accepted: the centring shift refuses
/// an approximation that does not hold as `NotApproximate`, and the summary
/// reported two refusals where there are three.
///
/// `Escaped` is the shift's other refutation, reserved for the approximation
/// holding while the shifted result leaves the central window. No case reaches
/// it -- that branch is unreachable unless the theorem or its transcription is
/// wrong -- but if one ever did it would be a refusal and not a decision.
///
/// The three non-`Uniform` order verdicts are deliberately not listed. They are
/// the answer to what the order of a residue is, not a premise the check found
/// unmet, which is why the replay counts the four of them separately rather
/// than as accepted against refused. `uniform_order_split` is therefore counted
/// here as a decision the check reached, which it is.
fn refused(result: &str) -> bool {
    result.starts_with("PremiseUnmet")
        || result.starts_with("NotApproximate")
        || result.starts_with("Escaped")
        || result == "false"
}

fn check_and_measure(mode: &Mode, workload: Workload<'_>, mut operation: impl FnMut() -> String) {
    let mut matched = include_str!("../tests/fixtures/lattice_benchmark.tsv")
        .lines()
        .filter(|line| !line.starts_with('#') && !line.is_empty())
        .filter_map(|line| line.split_once('\t'))
        .filter(|(id, _)| *id == workload.case);
    let (_, rest) = matched.next().expect("missing benchmark reference");
    assert!(matched.next().is_none(), "duplicate benchmark reference");
    let (dims, expected) = rest.split_once('\t').expect("reference fields");
    assert_eq!(dims, workload.dimensions);
    MEASURED.fetch_add(1, Ordering::Relaxed);
    // Check the exact independently specified answer before accepting any timing.
    let preflight = operation();
    assert_eq!(
        preflight, expected,
        "{} disagrees with its reference answer",
        workload.case
    );
    // A premise that is not met is a mathematical refusal, not an error: it is
    // counted as rejected so the row totals say how many calls returned a
    // decision of each kind. The loop below asserts that every iteration
    // reports the same text as this one, so the kind cannot differ between
    // iterations and is settled once, outside the timed region.
    let refusal = refused(&preflight);
    for batch in 0..mode.batches {
        let start = Instant::now();
        for _ in 0..mode.iterations {
            let result = black_box(operation());
            assert_eq!(result, preflight);
        }
        let elapsed_ns = start.elapsed().as_nanos();
        let (accepted, rejected) = if refusal {
            (0, mode.iterations)
        } else {
            (mode.iterations, 0)
        };
        println!(
            "BENCHMARK\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            workload.case,
            workload.dimensions,
            batch,
            mode.iterations,
            accepted,
            rejected,
            workload.setup_ns,
            elapsed_ns,
            workload.caller_bytes,
            expected
        );
    }
}

/// Build a module over `modulus` with `cols` columns and push every row,
/// returning the order the last row divided the index by.
fn eliminate(scratch: &mut [u128], cols: usize, modulus: u128, rows: &[&[u128]]) -> String {
    let mut module = SolutionModule::new(scratch, cols, modulus).expect("module");
    let mut last = 0;
    for row in rows {
        last = module.push_row(row).expect("row");
    }
    last.to_string()
}

fn main() {
    let mode = match std::env::args().nth(1).as_deref() {
        None | Some("--smoke") => Mode {
            batches: 1,
            iterations: 1,
        },
        Some("--measure") => Mode {
            batches: 3,
            iterations: 1_000,
        },
        Some(other) => {
            eprintln!("unknown mode: {other}");
            std::process::exit(2);
        }
    };

    let span = module_elimination_workspace_size(2).expect("workspace");
    let wide_span = module_elimination_workspace_size(3).expect("workspace");

    // --- B01: composite-modulus elimination, narrow and wide ---
    let started = Instant::now();
    let mut scratch = vec![0u128; span];
    let setup_ns = started.elapsed().as_nanos();
    check_and_measure(
        &mode,
        Workload {
            case: "elimination_narrow",
            dimensions: "2 columns mod 6",
            setup_ns,
            caller_bytes: span * core::mem::size_of::<u128>(),
        },
        || eliminate(&mut scratch, 2, 6, &[&[2, 0]]),
    );

    let started = Instant::now();
    let mut scratch = vec![0u128; span];
    let setup_ns = started.elapsed().as_nanos();
    check_and_measure(
        &mode,
        Workload {
            case: "elimination_wide",
            dimensions: "2 columns mod 2^64+13",
            setup_ns,
            caller_bytes: span * core::mem::size_of::<u128>(),
        },
        || eliminate(&mut scratch, 2, ABOVE_64, &[&[1, 0]]),
    );

    // --- B02: unit-ideal splitting, narrow and wide ---
    check_and_measure(
        &mode,
        Workload {
            case: "unitary_split_narrow",
            dimensions: "modulus 6",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let (retained, split) = unitary_split(6, 2, 6).expect("split");
            format!("{retained},{split}")
        },
    );

    check_and_measure(
        &mode,
        Workload {
            case: "unitary_split_wide",
            dimensions: "92-bit modulus",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let (retained, split) = unitary_split(WIDE, WIDE_LEFT, WIDE).expect("split");
            format!("{retained},{split}")
        },
    );

    // --- B02: unit-ideal generator extraction at full width ---
    let started = Instant::now();
    let mut wide_scratch = vec![0u128; wide_span];
    let mut generator = vec![0u128; 3];
    let setup_ns = started.elapsed().as_nanos();
    check_and_measure(
        &mode,
        Workload {
            case: "primitive_extract_wide",
            dimensions: "3 columns, 92-bit modulus",
            setup_ns,
            caller_bytes: (wide_span + 3) * core::mem::size_of::<u128>(),
        },
        || {
            let mut module = SolutionModule::new(&mut wide_scratch, 3, WIDE).expect("module");
            module.push_row(&[WIDE_LEFT, 0, 0]).expect("row");
            module.push_row(&[0, WIDE_RIGHT, 0]).expect("row");
            module
                .extract_primitive_into(&[0, 1], &mut generator)
                .expect("extract")
                .to_string()
        },
    );

    // --- B02: obstruction divisor ---
    check_and_measure(
        &mode,
        Workload {
            case: "obstruction_divisor",
            dimensions: "modulus 6",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            obstruction_divisor(2, 6)
                .expect("divisor")
                .expect("nonvanishing")
                .to_string()
        },
    );

    // --- B03: rank-one pinning, accepted and refused ---
    let accept_shape = PinningShape {
        rows: 2,
        cols: 1,
        indices: 2,
    };
    check_and_measure(
        &mode,
        Workload {
            case: "pinning_accept",
            dimensions: "2x1x2 mod 2",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let pinning =
                RankOnePinning::new(2, accept_shape, &[1, 1], &[1, 1], &[1, 3, 1, 3], &[0, 1])
                    .expect("pinning");
            match pinning.check(&[1, 1], &[1, 1], &[1], &[1]).expect("check") {
                RankOneVerdict::Pinned => "Pinned".to_string(),
                RankOneVerdict::PremiseUnmet(p) => format!("PremiseUnmet({p:?})"),
                RankOneVerdict::Inconsistent => "Inconsistent".to_string(),
            }
        },
    );

    let refuse_shape = PinningShape {
        rows: 2,
        cols: 2,
        indices: 2,
    };
    check_and_measure(
        &mode,
        Workload {
            case: "pinning_refuse",
            dimensions: "2x2x2 mod 2",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let pinning = RankOnePinning::new(
                2,
                refuse_shape,
                &[1, 1],
                &[1, 1],
                &[1, 0, 3, 0, 0, 1, 0, 3],
                &[0, 1],
            )
            .expect("pinning");
            match pinning
                .check(&[1, 0], &[0, 1], &[1, 0], &[0, 1])
                .expect("check")
            {
                RankOneVerdict::Pinned => "Pinned".to_string(),
                RankOneVerdict::PremiseUnmet(p) => format!("PremiseUnmet({p:?})"),
                RankOneVerdict::Inconsistent => "Inconsistent".to_string(),
            }
        },
    );

    // A shape where the swap condition is the work. The two above are too
    // small to reach it: the swap charges
    // `rows * indices * (indices - 1) * cols * (cols - 1)` multiplications, so
    // at 2x1x2 it charges none at all and at 2x2x2 it charges eight. Here it
    // charges 26,880 of the 28,484 the whole check performs, which is the
    // proportion a caller meets at any useful size.
    //
    // Every premise holds by construction, so the sweep runs to completion
    // rather than stopping at the first disagreement, and the answer is
    // derivable without running anything. The weights are `[L, 1]` and the
    // distinguished vector `[1, 0]`, so the scaled norm is `L * 1 * 1` and its
    // quotient by `L` is the unit. The first row of every incidence array is
    // `L`, so each product against the distinguished vector is `L * L = 0`
    // modulo `L^2`. The scalars and both vectors are zero, so the row action
    // is `0 = 0` and the minors vanish. The second incidence row is all ones,
    // which makes every mixed product `L * L * L + 1 * 1 * 1 = 1` modulo
    // `L^2`, the same value at every index and column pair, so the swap holds.
    let swap_shape = PinningShape {
        rows: 2,
        cols: 8,
        indices: 16,
    };
    let started = Instant::now();
    let mut swap_incidence = vec![0u128; 16 * 2 * 8];
    for index in 0..16 {
        for column in 0..8 {
            swap_incidence[(index * 2) * 8 + column] = 2;
            swap_incidence[(index * 2 + 1) * 8 + column] = 1;
        }
    }
    let swap_negate: Vec<usize> = (0..16).map(|index| index ^ 1).collect();
    let swap_setup_ns = started.elapsed().as_nanos();
    check_and_measure(
        &mode,
        Workload {
            case: "pinning_swap_sweep",
            dimensions: "2x8x16 mod 2",
            setup_ns: swap_setup_ns,
            caller_bytes: 0,
        },
        || {
            let pinning = RankOnePinning::new(
                2,
                swap_shape,
                &[2, 1],
                &[1, 0],
                &swap_incidence,
                &swap_negate,
            )
            .expect("pinning");
            match pinning
                .check(&[0; 16], &[0; 16], &[0; 8], &[0; 8])
                .expect("check")
            {
                RankOneVerdict::Pinned => "Pinned".to_string(),
                RankOneVerdict::PremiseUnmet(p) => format!("PremiseUnmet({p:?})"),
                RankOneVerdict::Inconsistent => "Inconsistent".to_string(),
            }
        },
    );

    // --- B04: the structured lift of the geometric evaluation matrix ---
    // A 64-by-64 shape above the 64-bit boundary. The lift stores 255
    // residues where the matrix itself would need 4096, and the entry case
    // shows what recovering one of them costs.
    const LIFT_SIDE: usize = 64;
    const LIFT_THETA: u128 = 3;
    let lift_bytes = folded_lift_workspace_size(LIFT_SIDE, LIFT_SIDE).expect("lift workspace")
        * core::mem::size_of::<u128>();
    let mut row_scale = [0u128; LIFT_SIDE];
    let mut col_scale = [0u128; LIFT_SIDE];
    let mut band = [0u128; 2 * LIFT_SIDE - 1];

    check_and_measure(
        &mode,
        Workload {
            case: "lift_construct",
            dimensions: "64x64 mod 2^64+13",
            setup_ns: 0,
            caller_bytes: lift_bytes,
        },
        || {
            construct_folded_lift(
                LIFT_SIDE,
                LIFT_SIDE,
                ABOVE_64,
                LIFT_THETA,
                &mut row_scale,
                &mut col_scale,
                &mut band,
            )
            .expect("construct")
            .to_string()
        },
    );

    // Build once more outside the timed region, so the checker and the entry
    // case measure only their own work.
    let (mut rows_scale, mut cols_scale, mut band_scale) = (
        [0u128; LIFT_SIDE],
        [0u128; LIFT_SIDE],
        [0u128; 2 * LIFT_SIDE - 1],
    );
    let built = Instant::now();
    assert!(construct_folded_lift(
        LIFT_SIDE,
        LIFT_SIDE,
        ABOVE_64,
        LIFT_THETA,
        &mut rows_scale,
        &mut cols_scale,
        &mut band_scale,
    )
    .expect("construct"));
    let lift_setup = built.elapsed().as_nanos();

    check_and_measure(
        &mode,
        Workload {
            case: "lift_verify",
            dimensions: "64x64 mod 2^64+13",
            setup_ns: lift_setup,
            caller_bytes: lift_bytes,
        },
        || {
            check_folded_lift(
                LIFT_SIDE,
                LIFT_SIDE,
                ABOVE_64,
                LIFT_THETA,
                &rows_scale,
                &cols_scale,
                &band_scale,
            )
            .expect("check")
            .to_string()
        },
    );

    check_and_measure(
        &mode,
        Workload {
            case: "lift_entry",
            dimensions: "entry 63,63 mod 2^64+13",
            setup_ns: lift_setup,
            caller_bytes: lift_bytes,
        },
        || {
            folded_lift_entry(
                ABOVE_64,
                &rows_scale,
                &cols_scale,
                &band_scale,
                LIFT_SIDE - 1,
                LIFT_SIDE - 1,
            )
            .expect("entry")
            .to_string()
        },
    );

    // --- B04: the two-sided rank floor ---
    // Pure integer arithmetic over a measurement list, so these rows exist to
    // show the contrast with the lift above rather than to find a hot spot.
    let floor_verdict = |verdict| match verdict {
        RankFloorVerdict::Guaranteed { measurement, floor } => {
            format!("Guaranteed({measurement},{floor})")
        }
        RankFloorVerdict::PremiseUnmet(premise) => format!("PremiseUnmet({premise:?})"),
        RankFloorVerdict::Inconsistent => "Inconsistent".to_string(),
    };

    check_and_measure(
        &mode,
        Workload {
            case: "rank_floor_accept",
            dimensions: "rank 8, 4 measurements",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let shape = FloorShape {
                measurements: 4,
                order: 8,
                window: 8,
            };
            floor_verdict(check_rank_floor(8, shape, &[8, 6, 6, 5], &[7, 6, 6, 6]).expect("floor"))
        },
    );

    // The floor is reached only at the last measurement, so this row times a
    // full scan rather than an immediate hit.
    check_and_measure(
        &mode,
        Workload {
            case: "rank_floor_scan",
            dimensions: "rank 12, 5 measurements",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let shape = FloorShape {
                measurements: 5,
                order: 51,
                window: 41,
            };
            floor_verdict(
                check_rank_floor(12, shape, &[5, 5, 12, 12, 12], &[12, 12, 5, 5, 12])
                    .expect("floor"),
            )
        },
    );

    check_and_measure(
        &mode,
        Workload {
            case: "rank_floor_refuse",
            dimensions: "rank 2, 2 measurements",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let shape = FloorShape {
                measurements: 2,
                order: 3,
                window: 4,
            };
            floor_verdict(check_rank_floor(2, shape, &[2, 2], &[2, 2]).expect("floor"))
        },
    );

    // --- B04: the deterministic ratio search ---
    // The uniform-order test is a handful of modular exponentiations plus the
    // trial factorization of the small order, so these rows separate the cost
    // of the test from the cost of the successive-power order computation,
    // which is the only part that grows with the bound.
    let order_verdict = |verdict| match verdict {
        OrderVerdict::Uniform => "Uniform".to_string(),
        OrderVerdict::NotAnExponent => "NotAnExponent".to_string(),
        OrderVerdict::Smaller { prime } => format!("Smaller({prime})"),
        OrderVerdict::Split { prime, divisor } => format!("Split({prime},{divisor})"),
    };

    check_and_measure(
        &mode,
        Workload {
            case: "uniform_order_wide",
            dimensions: "order 6, 92-bit modulus",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || order_verdict(check_uniform_order(RATIO_SIX, 6, WIDE).expect("order")),
    );

    // Returns at the first prime, so this row is the cheapest outcome of the
    // same test and bounds how much of the row above is the scan.
    check_and_measure(
        &mode,
        Workload {
            case: "uniform_order_split",
            dimensions: "order 2, 92-bit modulus",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || order_verdict(check_uniform_order(RATIO_SPLIT, 2, WIDE).expect("order")),
    );

    // The only unbounded cost here: one modular multiplication per step, and
    // this base is a primitive root so every step is taken.
    check_and_measure(
        &mode,
        Workload {
            case: "least_exponent_scan",
            dimensions: "limit 2730, 12-bit modulus",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || match least_unit_exponent(3, 2730, 2731).expect("exponent") {
            Some(value) => value.to_string(),
            None => "none".to_string(),
        },
    );

    check_and_measure(
        &mode,
        Workload {
            case: "order_merge_wide",
            dimensions: "orders 2 and 3, 92-bit modulus",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || {
            let (element, multiple) =
                combine_orders(RATIO_TWO, 2, RATIO_THREE, 3, WIDE).expect("merge");
            format!("{element},{multiple}")
        },
    );

    // One gcd and one modular exponentiation, with no factoring of the
    // modulus: the rule of section 8.4 at the widest modulus here.
    check_and_measure(
        &mode,
        Workload {
            case: "modulus_split_wide",
            dimensions: "92-bit modulus",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || match split_moduli(WIDE, WIDE_RIGHT).expect("split") {
            Some((first, second)) => format!("{first},{second}"),
            None => "none".to_string(),
        },
    );

    // The section 2 digit shift is linear in the number of positions, so one
    // width measures nothing. These three sit at the admissibility boundary,
    // where the split is exactly thirty-two per position, and the exponents
    // they move are far past any machine integer: at 256 positions and split
    // 8192 the modulus has over six thousand bits. The digits and the expected
    // answers come from wide_shift.tsv, which the reference generates.
    //
    // Each iteration shifts and then undoes the shift, so the digits are
    // pristine at the end of every call and nothing is copied inside the
    // timed region. The row therefore measures a round trip, not one
    // direction: the undo is the same ripple with a complemented addend.
    let wide = include_str!("../tests/fixtures/wide_shift.tsv");
    let wide_case = |name: &str| -> Vec<Vec<u64>> {
        let line = wide
            .lines()
            .find(|line| line.starts_with(name))
            .expect("the wide fixture holds this case");
        line.split('\t')
            .skip(3)
            .take(4)
            .map(|field| {
                field
                    .split(',')
                    .map(|value| value.parse().expect("decimal digit"))
                    .collect()
            })
            .collect()
    };

    for (name, case, positions, split) in [
        ("digit_shift_16", "REF-B05-WIDE-16", 16usize, 512u64),
        ("digit_shift_64", "REF-B05-WIDE-64", 64, 2048),
        ("digit_shift_256", "REF-B05-WIDE-256", 256, 8192),
    ] {
        let setup = Instant::now();
        let loaded = wide_case(case);
        let shape = DigitShape { positions, split };
        let (nu, mu) = (loaded[2].clone(), loaded[3].clone());
        let mut high = loaded[0].clone();
        let mut low = loaded[1].clone();
        let mut shift_high = vec![0u64; positions];
        let mut shift_low = vec![0u64; positions];
        let setup_ns = setup.elapsed().as_nanos();
        check_and_measure(
            &mode,
            Workload {
                case: name,
                dimensions: &format!("{positions} positions, split {split}"),
                setup_ns,
                caller_bytes: 4 * positions * core::mem::size_of::<u64>(),
            },
            || {
                let verdict = apply_centre_shift(
                    shape,
                    black_box(&mut high),
                    black_box(&mut low),
                    &nu,
                    &mu,
                    &mut shift_high,
                    &mut shift_low,
                )
                .expect("the shape is admissible");
                let reported = match verdict {
                    ShiftVerdict::Centred => {
                        format!("Centred,{},{}", high[0], low[positions - 1])
                    }
                    ShiftVerdict::NotApproximate { position } => {
                        format!("NotApproximate({position})")
                    }
                    ShiftVerdict::Escaped { position } => format!("Escaped({position})"),
                };
                subtract_end_around(shape, &mut high, &mut low, &shift_high, &shift_low)
                    .expect("undo");
                reported
            },
        );
    }

    // The refusal path at width: the window fails at the middle position, so
    // the scan stops halfway and the digits are never touched. Comparing it
    // with digit_shift_64 is the point, since that row does the whole ripple.
    let refuse = wide_case("REF-B05-WIDE-REFUSE");
    let refuse_shape = DigitShape {
        positions: 64,
        split: 2048,
    };
    check_and_measure(
        &mode,
        Workload {
            case: "digit_shift_refuse",
            dimensions: "64 positions, split 2048",
            setup_ns: 0,
            caller_bytes: 0,
        },
        || match check_approximate(refuse_shape, &refuse[0], &refuse[1], &refuse[2], &refuse[3])
            .expect("the shape is admissible")
        {
            Some(position) => format!("NotApproximate({position})"),
            None => "none".to_string(),
        },
    );

    // The outcome totals the documentation quotes, taken from the fixture's
    // own answers rather than from the implementation, and checked here so a
    // new case or a changed verdict cannot leave them stale.
    let answers = expected_answers();
    let refusals = answers.iter().filter(|answer| refused(answer)).count();
    assert_eq!(
        MEASURED.load(Ordering::Relaxed),
        answers.len(),
        "every fixture row must be measured exactly once"
    );
    assert_eq!(
        (answers.len(), refusals),
        (EXPECTED_CASES, EXPECTED_REFUSALS),
        "the case and refusal counts the documentation quotes"
    );
    println!(
        "SUMMARY\t{}\t{}\t{}\t{}",
        answers.len(),
        mode.batches * mode.iterations * (answers.len() - refusals),
        mode.batches * mode.iterations * refusals,
        mode.batches
    );
}
