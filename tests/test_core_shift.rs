use riemann_encabulator::core_certificate::{
    core_shift_certificate, core_shift_workspace_size, CoreShiftError, CoreShiftInput,
    CoreShiftRejection, CoreShiftScratch, CoreShiftVerdict, CoreShiftWorkspace,
};
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, Inertia, PivotBlock};
use riemann_encabulator::wide::{Rational128, Rational128Matrix};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn rational(numerator: i128, denominator: i128) -> Rational128 {
    Rational128::new(numerator, denominator).unwrap()
}

fn input<'a>(
    ambient: usize,
    core: usize,
    h: &'a [Rational128],
    b: &'a [Rational128],
    c: &'a [Rational128],
    eta: Rational128,
    eps: Rational128,
) -> CoreShiftInput<'a> {
    CoreShiftInput {
        form: Rational128Matrix::new(ambient, ambient, h).unwrap(),
        basis: Rational128Matrix::new(ambient, core, b).unwrap(),
        coordinates: Rational128Matrix::new(core, ambient, c).unwrap(),
        leakage_bound: eta,
        shift: eps,
    }
}

struct Work {
    core: Vec<Rational128>,
    products: Vec<Rational128>,
    permutation: Vec<usize>,
    lower: Vec<Rational128>,
    pivots: Vec<PivotBlock>,
    rank_integers: Vec<i128>,
    rank_indices: Vec<usize>,
    rank_rationals: Vec<Rational128>,
}

impl Work {
    fn new(ambient: usize, order: usize) -> Self {
        let need = core_shift_workspace_size(ambient, order).unwrap();
        Self {
            core: vec![Rational128::ZERO; need.core],
            products: vec![Rational128::ZERO; need.products],
            permutation: vec![0; need.congruence.permutation],
            lower: vec![Rational128::ZERO; need.congruence.lower],
            pivots: vec![PivotBlock::Zero; need.congruence.pivots],
            rank_integers: vec![0; need.congruence.scratch.integers],
            rank_indices: vec![0; need.congruence.scratch.indices],
            rank_rationals: vec![Rational128::ZERO; need.congruence.scratch.rationals],
        }
    }

    fn workspace(&mut self) -> CoreShiftWorkspace<'_> {
        CoreShiftWorkspace {
            core: &mut self.core,
            products: &mut self.products,
            factors: CongruenceOutput {
                permutation: &mut self.permutation,
                lower: &mut self.lower,
                pivots: &mut self.pivots,
            },
            rank: RankWorkspace {
                integers: &mut self.rank_integers,
                indices: &mut self.rank_indices,
                rationals: &mut self.rank_rationals,
            },
        }
    }
}

#[test]
fn actual_gram_metric_preserves_scaled_nonorthogonal_coordinates() {
    // B = (2,2)^T, C = (1/4,1/4), and H = -3P/4. The Gram is [8],
    // the unshifted core is [-6], and the shifted core is [4/3].
    let h = [rational(-3, 8); 4];
    let b = [integer(2); 2];
    let c = [rational(1, 4); 2];
    let mut work = Work::new(2, 1);
    let result = core_shift_certificate(
        input(2, 1, &h, &b, &c, integer(0), integer(1)),
        work.workspace(),
    )
    .unwrap();
    let CoreShiftVerdict::Verified(evidence) = result else {
        panic!("expected a verified shift")
    };
    assert_eq!(evidence.leakage_squared(), integer(0));
    assert_eq!(
        evidence.core_inertia(),
        Inertia {
            positive: 1,
            negative: 0,
            zero: 0
        }
    );
    assert_eq!(work.core, [rational(4, 3)]);
}

#[test]
fn complement_energy_is_checked_even_when_cross_coupling_vanishes() {
    let form = [0, 0, 0, -100].map(integer);
    let axis = [1, 0].map(integer);
    let mut work = Work::new(2, 1);
    assert_eq!(
        core_shift_certificate(
            input(2, 1, &form, &axis, &axis, rational(1, 4), integer(1)),
            work.workspace()
        ),
        Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::LeakageExceeded {
                squared: integer(10_000)
            }
        ))
    );
    let counterfeit = [1, 1].map(integer);
    assert_eq!(
        core_shift_certificate(
            input(2, 1, &form, &axis, &counterfeit, rational(1, 4), integer(1)),
            work.workspace()
        ),
        Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::ProjectionIdentity { row: 0, column: 1 }
        ))
    );
}

#[test]
fn genuine_cross_leakage_can_saturate_the_budget() {
    let h = [
        rational(-11, 12),
        rational(1, 4),
        rational(1, 4),
        integer(0),
    ];
    let axis = [1, 0].map(integer);
    let mut work = Work::new(2, 1);
    let result = core_shift_certificate(
        input(2, 1, &h, &axis, &axis, rational(1, 4), integer(1)),
        work.workspace(),
    )
    .unwrap();
    let CoreShiftVerdict::Verified(evidence) = result else {
        panic!("expected a verified shift")
    };
    assert_eq!(evidence.leakage_squared(), rational(1, 16));
    assert_eq!(evidence.core_inertia().zero, 1);
}

#[test]
fn projection_independence_zero_bounds_and_empty_axes() {
    let zero = integer(0);
    let one = integer(1);
    let ambient = [1, 0, 0, 0].map(integer);
    let dependent = [1, 1, 0, 0].map(integer);
    assert_eq!(
        core_shift_certificate(
            input(2, 2, &ambient, &dependent, &dependent, zero, one),
            Work::new(2, 2).workspace()
        ),
        Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::DependentBasis
        ))
    );
    let axis = [1, 0].map(integer);
    assert!(matches!(
        core_shift_certificate(
            input(2, 1, &ambient, &axis, &axis, zero, zero),
            Work::new(2, 1).workspace()
        ),
        Ok(CoreShiftVerdict::Verified(_))
    ));
    let negative_core = [-2, 0, 0, 0].map(integer);
    assert!(matches!(
        core_shift_certificate(
            input(2, 1, &negative_core, &axis, &axis, zero, one),
            Work::new(2, 1).workspace()
        ),
        Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::NegativeCore(Inertia { negative: 1, .. })
        ))
    ));
    let small_ambient = [rational(-1, 8)];
    assert!(matches!(
        core_shift_certificate(
            input(1, 0, &small_ambient, &[], &[], rational(1, 4), one),
            Work::new(1, 0).workspace()
        ),
        Ok(CoreShiftVerdict::Verified(_))
    ));
    assert!(matches!(
        core_shift_certificate(
            input(0, 0, &[], &[], &[], zero, zero),
            Work::new(0, 0).workspace()
        ),
        Ok(CoreShiftVerdict::Verified(_))
    ));
    assert_eq!(
        core_shift_certificate(
            input(2, 1, &ambient, &axis, &axis, integer(-1), one),
            Work::new(2, 1).workspace()
        ),
        Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::NegativeBound
        ))
    );
    assert_eq!(
        core_shift_certificate(
            input(2, 1, &ambient, &axis, &axis, rational(1, 3), one),
            Work::new(2, 1).workspace()
        ),
        Ok(CoreShiftVerdict::Rejected(
            CoreShiftRejection::LeakageBudget
        ))
    );
}

#[test]
fn all_accepted_two_by_two_cases_pass_independent_ambient_principal_minors() {
    let axis = [1, 0].map(integer);
    let mut work = Work::new(2, 1);
    let mut cases = 0;
    let mut accepted = 0;
    for a in -12..=4 {
        for b in -4..=4 {
            for c in -4..=4 {
                let expected = a >= -11 && b * b + c * c <= 9;
                let h = [a, b, b, c].map(|x| rational(x, 12));
                let status = core_shift_certificate(
                    input(2, 1, &h, &axis, &axis, rational(1, 4), integer(1)),
                    work.workspace(),
                )
                .unwrap();
                let verified = matches!(status, CoreShiftVerdict::Verified(_));
                assert_eq!(verified, expected, "{a} {b} {c}");
                cases += 1;
                if verified {
                    accepted += 1;
                    assert!(
                        a + 12 >= 0 && c + 12 >= 0 && (a + 12) * (c + 12) - b * b >= 0,
                        "{a} {b} {c}"
                    );
                }
            }
        }
    }
    assert_eq!(
        format!("REF-P22C-CORE-SHIFT-GRID\t{cases},{accepted}\n"),
        include_str!("fixtures/p22c_production.tsv")
    );
    println!("RUST_REFERENCE_CASE REF-P22C-CORE-SHIFT-GRID: PASS");
}

#[test]
fn shape_and_workspace_are_checked_before_writes() {
    let ambient = [1, 0, 0, 0].map(integer);
    let asymmetric = [1, 2, 0, 0].map(integer);
    let axis = [1, 0].map(integer);
    let mut work = Work::new(2, 1);
    work.core[0] = integer(99);
    let valid = input(2, 1, &ambient, &axis, &axis, integer(0), integer(1));
    let wrong = CoreShiftInput {
        coordinates: valid.coordinates.transpose(),
        ..valid
    };
    assert_eq!(
        core_shift_certificate(wrong, work.workspace()),
        Err(CoreShiftError::DimensionMismatch)
    );
    let wrong = CoreShiftInput {
        form: Rational128Matrix::new(2, 2, &asymmetric).unwrap(),
        ..valid
    };
    assert_eq!(
        core_shift_certificate(wrong, work.workspace()),
        Err(CoreShiftError::FormNotSymmetric)
    );
    work.products.truncate(1);
    assert_eq!(
        core_shift_certificate(valid, work.workspace()),
        Err(CoreShiftError::InsufficientWorkspace {
            scratch: CoreShiftScratch::Products,
            required: 2,
            available: 1,
        })
    );
    assert_eq!(work.core, [integer(99)]);
    assert_eq!(
        core_shift_workspace_size(usize::MAX, 2),
        Err(CoreShiftError::SizeOverflow)
    );
}
