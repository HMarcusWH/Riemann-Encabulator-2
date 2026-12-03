use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::energy_bounds::BudgetIdentity;
use riemann_encabulator::energy_exchange::{
    certify_exchange, exchange_components, exchange_mixed_bound, exchange_norm_bound,
    exchange_workspace_size, old_late_exchange_budget, weighted_exchange_budget, CertifiedExchange,
    ClassifiedExchange, ExchangeCertificationWorkspace, ExchangeError, ExchangeIndex,
    ExchangeInventory, ExchangeRegime, ExchangeWindows, WeightedExchange,
};
use riemann_encabulator::inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::{prepare_metric, PreparedMetric};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError};

fn integer(value: i128) -> Q {
    Q::from_i128(value)
}
fn fraction(n: i128, d: i128) -> Q {
    Q::new(n, d).unwrap()
}
fn rational(value: &str) -> Q {
    let (a, b) = value.split_once('/').unwrap_or((value, "1"));
    fraction(a.parse().unwrap(), b.parse().unwrap())
}
fn vector(value: &str) -> Vec<Q> {
    value.split(',').map(rational).collect()
}

struct InertiaWork {
    permutation: Vec<usize>,
    lower: Vec<Q>,
    pivots: Vec<PivotBlock>,
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}
impl InertiaWork {
    fn new(n: usize) -> Self {
        let need = congruence_workspace_size(n).unwrap();
        Self {
            permutation: vec![0; need.permutation],
            lower: vec![Q::ZERO; need.lower],
            pivots: vec![PivotBlock::Zero; need.pivots],
            integers: vec![0; need.scratch.integers],
            indices: vec![0; need.scratch.indices],
            rationals: vec![Q::ZERO; need.scratch.rationals],
        }
    }
    fn borrow(&mut self) -> (CongruenceOutput<'_>, RankWorkspace<'_>) {
        (
            CongruenceOutput {
                permutation: &mut self.permutation,
                lower: &mut self.lower,
                pivots: &mut self.pivots,
            },
            RankWorkspace {
                integers: &mut self.integers,
                indices: &mut self.indices,
                rationals: &mut self.rationals,
            },
        )
    }
    fn metric<'a>(&'a mut self, n: usize, data: &'a [Q]) -> PreparedMetric<'a> {
        let (factors, rank) = self.borrow();
        prepare_metric(Matrix::new(n, n, data).unwrap(), factors, rank).unwrap()
    }
}

fn certify<'a>(
    windows: ExchangeWindows<'a>,
    domain: PreparedMetric<'a>,
    c: Q,
) -> Result<CertifiedExchange<'a>, ExchangeError> {
    let (n, m) = (windows.domain_size(), windows.codomain_size());
    let mut work = InertiaWork::new(n);
    let (factors, rank) = work.borrow();
    certify_exchange(
        windows,
        domain,
        c,
        ExchangeCertificationWorkspace {
            form: &mut vec![Q::ZERO; n * n],
            columns: &mut vec![Q::ZERO; 2 * m],
            factors,
            rank,
        },
    )
}

#[test]
fn exact_non_diagonal_metric_exchange_matches_the_fraction_oracle() {
    let g = [3, 1, 1, 2].map(integer);
    let w = [2, 1, 1, 2].map(integer);
    let mut carried_g = InertiaWork::new(2);
    let mut carried_w = InertiaWork::new(2);
    let domain = carried_g.metric(2, &g);
    let codomain = carried_w.metric(2, &w);
    for (id, line) in include_str!("fixtures/s02_exchange.tsv")
        .lines()
        .enumerate()
    {
        let cols: Vec<_> = line.split('\t').collect();
        let windows: Vec<_> = cols[..4].iter().map(|field| vector(field)).collect();
        let matrix = |i: usize| Matrix::new(2, 2, &windows[i]).unwrap();
        let first = ExchangeWindows::new(matrix(0), matrix(1), codomain).unwrap();
        let second = ExchangeWindows::new(matrix(2), matrix(3), codomain).unwrap();
        let first_cert = certify(first, domain, integer(12)).unwrap();
        let second_cert = certify(second, domain, integer(11)).unwrap();
        let need = exchange_workspace_size(first).unwrap();
        let mut work = vec![Q::ZERO; need.weighted];
        let u = vector(cols[4]);
        let v = vector(cols[5]);
        let point = exchange_components(first, &u, &mut work[..need.components]).unwrap();
        assert_eq!(
            (point.plus, point.minus, point.concentration),
            (rational(cols[6]), rational(cols[7]), rational(cols[8]))
        );
        assert_eq!(point.signed, point.plus.checked_sub(point.minus).unwrap());
        let mixed = exchange_mixed_bound(first, &u, &v, &mut work[..need.mixed]).unwrap();
        assert_eq!(
            (mixed.input_energy, mixed.test_energy, mixed.signed),
            (rational(cols[8]), rational(cols[9]), rational(cols[10]))
        );
        assert_eq!(
            mixed.inequality.value,
            mixed.signed.checked_mul(mixed.signed).unwrap()
        );
        assert_eq!(
            mixed.inequality.budget,
            mixed.input_energy.checked_mul(mixed.test_energy).unwrap()
        );
        let mut solved = [Q::ZERO; 2];
        let norm =
            exchange_norm_bound(first_cert, &u, &mut solved, &mut work[..need.action]).unwrap();
        assert_eq!(solved.as_slice(), vector(cols[11]));
        assert_eq!(norm.inequality.value, rational(cols[12]));
        assert_eq!(
            norm.inequality.budget,
            integer(12).checked_mul(norm.input_energy).unwrap()
        );
        let terms = [
            WeightedExchange {
                weight: fraction(-3, 2),
                exchange: first_cert,
            },
            WeightedExchange {
                weight: fraction(2, 3),
                exchange: second_cert,
            },
        ];
        let budget =
            weighted_exchange_budget(&terms, domain, codomain, &u, &v, &mut solved, &mut work)
                .unwrap();
        assert_eq!(
            (
                budget.mixed.input_energy,
                budget.mixed.test_energy,
                budget.mixed.signed
            ),
            (rational(cols[13]), rational(cols[14]), rational(cols[15]))
        );
        assert_eq!(solved.as_slice(), vector(cols[16]));
        assert_eq!(budget.norm.inequality.value, rational(cols[17]));
        assert_eq!(budget.norm.constant, fraction(76, 3));
        assert_eq!(
            budget.norm.inequality.budget,
            budget
                .norm
                .constant
                .checked_mul(budget.mixed.input_energy)
                .unwrap()
        );
        assert!(budget.mixed.inequality.within_budget && budget.norm.inequality.within_budget);
        println!("RUST_REFERENCE_CASE REF-S02-{id:03}: PASS");
    }
}

#[test]
fn whole_bound_distinguishes_disjoint_overlapping_and_mixed_metrics() {
    let g = [Q::ONE, Q::ZERO, Q::ZERO, Q::ONE];
    let w = [Q::ONE];
    let wrong_w = [integer(2)];
    let mut gx = InertiaWork::new(2);
    let mut wy = InertiaWork::new(1);
    let mut bad_wy = InertiaWork::new(1);
    let domain = gx.metric(2, &g);
    let codomain = wy.metric(1, &w);
    let wrong_codomain = bad_wy.metric(1, &wrong_w);
    let left = Matrix::new(1, 2, &g[..2]).unwrap();
    let right = Matrix::new(1, 2, &g[2..]).unwrap();
    let disjoint = ExchangeWindows::new(left, right, codomain).unwrap();
    let repeated = ExchangeWindows::new(right, right, codomain).unwrap();
    assert!(matches!(
        certify(repeated, domain, Q::ONE),
        Err(ExchangeError::InvalidConcentration)
    ));
    let bound = certify(repeated, domain, integer(2)).unwrap();
    assert_eq!(bound.constant(), integer(2));
    let visible_zero = exchange_components(repeated, &g[..2], &mut [Q::ZERO; 2]).unwrap();
    assert_eq!(visible_zero.concentration, Q::ZERO); // A point bound would miss the overlapping direction.
    let diagonal_looking = [Q::ONE, Q::ONE, Q::ZERO, Q::ZERO];
    let non_psd = ExchangeWindows::new(
        Matrix::new(1, 2, &diagonal_looking[..2]).unwrap(),
        Matrix::new(1, 2, &diagonal_looking[2..]).unwrap(),
        codomain,
    )
    .unwrap();
    // The complete residual has zero diagonal and a negative direction.
    assert!(matches!(
        certify(non_psd, domain, Q::ONE),
        Err(ExchangeError::InvalidConcentration)
    ));
    let disjoint_certificate = certify(disjoint, domain, Q::ONE).unwrap();
    let u = [integer(2), integer(-3)];
    let point = exchange_components(disjoint, &u, &mut [Q::ZERO; 2]).unwrap();
    assert_eq!(
        (point.plus, point.minus, point.signed),
        (fraction(1, 2), fraction(25, 2), integer(-12))
    );
    let mut solved = [Q::ZERO; 2];
    let bound =
        exchange_norm_bound(disjoint_certificate, &u, &mut solved, &mut [Q::ZERO; 8]).unwrap();
    assert_eq!(solved, [integer(-3), integer(2)]);
    assert_eq!(bound.inequality.value, integer(13));
    assert_eq!(bound.inequality.budget, integer(13));
    assert!(matches!(
        ExchangeWindows::new(left, Matrix::new(1, 1, &w).unwrap(), codomain),
        Err(WideError::DimensionMismatch)
    ));
    let zero_term = [WeightedExchange {
        weight: Q::ZERO,
        exchange: disjoint_certificate,
    }];
    assert_eq!(
        weighted_exchange_budget(
            &zero_term,
            domain,
            wrong_codomain,
            &u,
            &u,
            &mut solved,
            &mut []
        ),
        Err(ExchangeError::MetricMismatch)
    );
    assert_eq!(solved, [integer(-3), integer(2)]);
}

#[test]
fn old_late_control_covers_labels_threshold_context_and_constants() {
    let g = [Q::ONE, Q::ZERO, Q::ZERO, Q::ONE];
    let w = [Q::ONE];
    let mut gx = InertiaWork::new(2);
    let mut wy = InertiaWork::new(1);
    let domain = gx.metric(2, &g);
    let codomain = wy.metric(1, &w);
    let left = Matrix::new(1, 2, &g[..2]).unwrap();
    let right = Matrix::new(1, 2, &g[2..]).unwrap();
    let old_pair = certify(
        ExchangeWindows::new(left, left, codomain).unwrap(),
        domain,
        integer(2),
    )
    .unwrap();
    let late_pair = certify(
        ExchangeWindows::new(left, right, codomain).unwrap(),
        domain,
        Q::ONE,
    )
    .unwrap();
    let context = BudgetIdentity {
        source: 1,
        horizon: 2,
        index: 3,
        metric: 4,
    };
    let entries = [
        ExchangeIndex {
            label: 4,
            coordinate: Q::ZERO,
        },
        ExchangeIndex {
            label: 9,
            coordinate: Q::ONE,
        },
    ];
    let inventory = || ExchangeInventory {
        identity: context,
        late_threshold: Q::ONE,
        entries: &entries,
    };
    let terms = [
        ClassifiedExchange {
            identity: context,
            index: entries[0],
            regime: ExchangeRegime::Old,
            term: WeightedExchange {
                weight: integer(2),
                exchange: old_pair,
            },
        },
        ClassifiedExchange {
            identity: context,
            index: entries[1],
            regime: ExchangeRegime::Late,
            term: WeightedExchange {
                weight: integer(3),
                exchange: late_pair,
            },
        },
    ];
    let actual = old_late_exchange_budget(inventory(), &terms, domain, codomain).unwrap();
    let encoded = [
        actual.old_mass,
        actual.late_mass,
        actual.total_mass,
        actual.concentration.value,
        actual.concentration.budget,
    ]
    .map(|entry| entry.to_string())
    .join("\t");
    assert_eq!(
        encoded,
        include_str!("fixtures/s02_old_late.tsv").trim_end()
    );
    println!("RUST_REFERENCE_CASE REF-S02-OLD-LATE: PASS");
    for corrupted in [
        ClassifiedExchange {
            regime: ExchangeRegime::Old,
            ..terms[1]
        },
        ClassifiedExchange {
            index: entries[0],
            ..terms[1]
        },
        ClassifiedExchange {
            identity: BudgetIdentity {
                horizon: 8,
                ..context
            },
            ..terms[1]
        },
        ClassifiedExchange {
            term: WeightedExchange {
                exchange: old_pair,
                ..terms[1].term
            },
            ..terms[1]
        },
        ClassifiedExchange {
            term: WeightedExchange {
                weight: integer(-3),
                ..terms[1].term
            },
            ..terms[1]
        },
    ] {
        assert_eq!(
            old_late_exchange_budget(inventory(), &[terms[0], corrupted], domain, codomain),
            Err(ExchangeError::InventoryMismatch)
        );
    }
    assert_eq!(
        old_late_exchange_budget(inventory(), &terms[..1], domain, codomain),
        Err(ExchangeError::InventoryMismatch)
    );
}

#[test]
fn empty_axes_validate_the_constant_and_return_exact_zero_actions() {
    let w = [Q::ONE];
    let mut gx = InertiaWork::new(0);
    let mut wy = InertiaWork::new(1);
    let domain = gx.metric(0, &[]);
    let codomain = wy.metric(1, &w);
    let no_domain = Matrix::new(1, 0, &[]).unwrap();
    let windows = ExchangeWindows::new(no_domain, no_domain, codomain).unwrap();
    assert!(matches!(
        certify(windows, domain, integer(-1)),
        Err(ExchangeError::InvalidConcentration)
    ));
    let valid = certify(windows, domain, Q::ZERO).unwrap();
    let sizes = exchange_workspace_size(windows).unwrap();
    assert_eq!((sizes.operator_form, sizes.weighted), (0, 0));
    assert_eq!(
        exchange_norm_bound(valid, &[], &mut [], &mut [])
            .unwrap()
            .inequality
            .value,
        Q::ZERO
    );
    assert_eq!(
        weighted_exchange_budget(&[], domain, codomain, &[], &[], &mut [], &mut [])
            .unwrap()
            .mixed
            .signed,
        Q::ZERO
    );
    let mut empty_w = InertiaWork::new(0);
    let mut gx_one = InertiaWork::new(1);
    let domain = gx_one.metric(1, &w);
    let codomain = empty_w.metric(0, &[]);
    let no_codomain = Matrix::new(0, 1, &[]).unwrap();
    let windows = ExchangeWindows::new(no_codomain, no_codomain, codomain).unwrap();
    let valid = certify(windows, domain, Q::ONE).unwrap();
    let mut action = [Q::ONE];
    exchange_norm_bound(valid, &w, &mut action, &mut []).unwrap();
    assert_eq!(action, [Q::ZERO]);
}
