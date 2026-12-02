use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::{
    chart_norm_bounds, check_metric_adjoint, compress_form_into, metric_adjoint_into,
    physical_gram_apply_into, physical_gram_into, physical_lower_bound_into,
    physical_to_seed_tolerance, prepare_metric, seed_to_physical_tolerance, MetricError,
    PhysicalBoundWorkspace, PreparedMetric,
};
use riemann_encabulator::moment_space::{
    apply_parity_shift, apply_seed_chart, basis_dimension, build_moment_basis_into, centered_len,
    check_parity_sequence, check_seed_vector, invert_parity_shift, invert_seed_chart, Parity,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError};

fn integer(n: i128) -> Q {
    Q::from_i128(n)
}
fn fraction(n: i128, d: i128) -> Q {
    Q::new(n, d).unwrap()
}
fn reference(identity: &str) -> Vec<Q> {
    let rows = include_str!("fixtures/p22a_production.tsv");
    rows.lines()
        .find_map(|row| row.split_once('\t').filter(|(id, _)| *id == identity))
        .unwrap()
        .1
        .split(',')
        .map(|value| {
            let (n, d) = value.split_once('/').unwrap_or((value, "1"));
            fraction(n.parse().unwrap(), d.parse().unwrap())
        })
        .collect()
}
fn add(a: Q, b: Q) -> Q {
    a.checked_add(b).unwrap()
}
fn sub(a: Q, b: Q) -> Q {
    a.checked_sub(b).unwrap()
}
fn mul(a: Q, b: Q) -> Q {
    a.checked_mul(b).unwrap()
}
fn div(a: Q, b: Q) -> Q {
    a.checked_div(b).unwrap()
}
fn dot(left: &[Q], right: &[Q]) -> Q {
    left.iter()
        .zip(right)
        .fold(Q::ZERO, |sum, (&a, &b)| add(sum, mul(a, b)))
}

fn direct_moment(values: &[Q], order: u32) -> Q {
    let center = (values.len() / 2) as i128;
    values
        .iter()
        .enumerate()
        .fold(Q::ZERO, |sum, (position, &value)| {
            add(
                sum,
                mul(value, integer((position as i128 - center).pow(order))),
            )
        })
}

fn rank_of_reduced_constraints(k: usize, parity: Parity) -> usize {
    let (begin, first_order) = if parity == Parity::Even {
        (0, 0)
    } else {
        (1, 1)
    };
    let mut rows: [Vec<Q>; 4] = std::array::from_fn(|r| {
        (begin..=k)
            .map(|node| {
                let index = node as i128;
                integer(index.pow(first_order + 2 * r as u32) * if node == 0 { 1 } else { 2 })
            })
            .collect()
    });
    let mut rank = 0;
    for column in 0..rows[0].len() {
        let Some(pivot) = (rank..4).find(|&r| rows[r][column] != Q::ZERO) else {
            continue;
        };
        rows.swap(rank, pivot);
        for row in rank + 1..4 {
            let factor = div(rows[row][column], rows[rank][column]);
            for i in column..rows[0].len() {
                rows[row][i] = sub(rows[row][i], mul(factor, rows[rank][i]));
            }
        }
        rank += 1;
    }
    rank
}

#[test]
fn sparse_basis_matches_direct_constraints_and_independent_rank() {
    for k in 0..=20 {
        for parity in [Parity::Even, Parity::Odd] {
            let dimension = basis_dimension(k, parity).unwrap();
            let label = if parity == Parity::Even {
                "EVEN"
            } else {
                "ODD"
            };
            let identity = format!("REF-P22A-KERNEL-{label}-{k:02}");
            assert_eq!(reference(&identity), [integer(dimension as i128)]);
            let reduced = if parity == Parity::Even { k + 1 } else { k };
            assert_eq!(dimension, reduced - rank_of_reduced_constraints(k, parity));
            let mut rows = vec![[Q::ZERO; 4]; dimension];
            let basis = build_moment_basis_into(k, parity, &mut rows).unwrap();
            assert_eq!(basis.ambient_len(), 2 * k + 1);
            let first_order = u32::from(parity == Parity::Odd);
            for i in 0..dimension {
                let mut column = vec![Q::ZERO; basis.ambient_len()];
                basis.column_into(i, &mut column).unwrap();
                let reflected_sign = integer(if parity == Parity::Even { 1 } else { -1 });
                assert!(column
                    .iter()
                    .zip(column.iter().rev())
                    .all(|(&a, &b)| a == mul(reflected_sign, b)));
                for order in [
                    first_order,
                    first_order + 2,
                    first_order + 4,
                    first_order + 6,
                ] {
                    assert_eq!(direct_moment(&column, order), Q::ZERO);
                }
                for j in 0..dimension {
                    let node = basis.free_node(j).unwrap();
                    assert_eq!(column[k + node], if i == j { Q::ONE } else { Q::ZERO });
                }
            }
            println!("RUST_REFERENCE_CASE {identity}: PASS");
        }
    }
    assert_eq!(centered_len(usize::MAX), Err(WideError::Overflow));
    let mut sentinel = [[Q::ONE; 4]];
    assert_eq!(
        build_moment_basis_into(5, Parity::Even, &mut sentinel),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(sentinel, [[Q::ONE; 4]]);
}

#[test]
fn actual_k5_paper_frame_and_gram_polynomials_are_reproduced() {
    let mut even_anchors = [[Q::ZERO; 4]; 2];
    let mut odd_anchors = [[Q::ZERO; 4]; 1];
    let even = build_moment_basis_into(5, Parity::Even, &mut even_anchors).unwrap();
    let odd = build_moment_basis_into(5, Parity::Odd, &mut odd_anchors).unwrap();
    assert!(check_parity_sequence(even, odd).unwrap());
    let mut e = [Q::ZERO; 11];
    let mut v = [Q::ZERO; 11];
    let mut t = [Q::ZERO; 11];
    even.column_into(0, &mut e).unwrap();
    odd.column_into(0, &mut v).unwrap();
    assert_eq!(
        e[5..],
        [
            Q::ONE,
            fraction(-4, 5),
            fraction(2, 5),
            fraction(-4, 35),
            fraction(1, 70),
            Q::ZERO
        ]
    );
    assert_eq!(v[5..], [0, 42, -48, 27, -8, 1].map(integer));
    apply_parity_shift(&v, &mut t).unwrap();
    assert_eq!(
        reference("REF-P22A-K5-PARITY"),
        [e, v, t].into_iter().flatten().collect::<Vec<_>>()
    );
    let mut recovered = [Q::ZERO; 11];
    invert_parity_shift(&t, &mut recovered).unwrap();
    assert_eq!(recovered, v);
    assert_eq!(
        invert_parity_shift(&e, &mut recovered),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        apply_parity_shift(&e, &mut recovered),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(recovered, v);
    let mut charted_odd = [Q::ZERO; 11];
    let mut charted_even = [Q::ZERO; 11];
    apply_seed_chart(&v, fraction(2, 3), &mut charted_odd).unwrap();
    apply_seed_chart(&t, fraction(2, 3), &mut charted_even).unwrap();
    for (i, (&a, &b)) in charted_odd.iter().zip(&charted_even).enumerate() {
        assert_eq!(mul(a, integer(i as i128 - 5)), b);
    }
    println!("RUST_REFERENCE_CASE REF-P22A-K5-PARITY: PASS");

    // In the paper's order (t, e), t is five times the canonical free-node-5
    // even column. Five distinct beta values determine the quartic exactly.
    let polynomial = |b: Q, c: &[i128]| {
        c.iter()
            .rev()
            .fold(Q::ZERO, |value, &term| add(mul(value, b), integer(term)))
    };
    for (index, beta) in [
        fraction(1, 7),
        fraction(2, 3),
        Q::ONE,
        integer(2),
        integer(5),
    ]
    .into_iter()
    .enumerate()
    {
        let mut canonical = [Q::ZERO; 4];
        physical_gram_into(even, beta, &mut canonical).unwrap();
        let [g22, c12, c21, c11] = canonical;
        assert_eq!(c12, c21);
        let (g11, g12) = (mul(integer(25), c11), mul(integer(5), c12));
        assert_eq!(
            g11,
            mul(integer(44), polynomial(beta, &[43565, 10426, 845]))
        );
        assert_eq!(
            g12,
            mul(fraction(-88, 35), polynomial(beta, &[1205, 442, 65]))
        );
        assert_eq!(
            g22,
            mul(fraction(33, 2450), polynomial(beta, &[640, 416, 195]))
        );
        let determinant = sub(mul(g11, g22), mul(g12, g12));
        let identity = format!("REF-P22A-PAPER-GRAM-{index}");
        assert_eq!(reference(&identity), [g11, g12, g22, determinant]);
        assert_eq!(
            determinant,
            mul(
                fraction(3146, 49),
                polynomial(beta, &[114400, 124000, 88785, 16354, 1105])
            )
        );
        assert!(determinant > Q::ZERO && g12 < Q::ZERO);
        println!("RUST_REFERENCE_CASE {identity}: PASS");
    }
}

#[test]
fn chart_transport_is_an_inverse_and_preserves_exact_moment_formulas() {
    let input = [2, -3, 5, 1, -2, 2, 1].map(integer);
    let beta = fraction(2, 3);
    let mut charted = [Q::ZERO; 7];
    apply_seed_chart(&input, beta, &mut charted).unwrap();
    assert_eq!(reference("REF-P22A-CENTERED-CHART"), charted);
    for order in 0..=7 {
        assert_eq!(
            direct_moment(&charted, order),
            add(
                mul(beta, direct_moment(&input, order)),
                direct_moment(&input, order + 2)
            )
        );
    }
    let mut uncharted = [Q::ZERO; 7];
    invert_seed_chart(&charted, beta, &mut uncharted).unwrap();
    assert_eq!(uncharted, input);
    assert!(!check_seed_vector(&input, Parity::Odd).unwrap());
    assert_eq!(
        check_seed_vector(&[], Parity::Even),
        Err(WideError::DimensionMismatch)
    );
    assert_eq!(
        apply_seed_chart(&input, Q::ZERO, &mut uncharted),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(uncharted, input);
    let (lo, hi) = chart_norm_bounds(3, beta, dot(&input, &input)).unwrap();
    assert!(lo <= dot(&charted, &charted) && dot(&charted, &charted) <= hi);
    let tolerances = reference("REF-P22A-PHYSICAL-TOLERANCE");
    assert_eq!(seed_to_physical_tolerance(beta, Q::ONE), Ok(tolerances[0]));
    assert_eq!(
        physical_to_seed_tolerance(3, beta, Q::ONE),
        Ok(tolerances[1])
    );
    assert_eq!(
        seed_to_physical_tolerance(beta, integer(-1)),
        Err(WideError::InvalidDomain)
    );
    let mut storage = [];
    let small_even = build_moment_basis_into(3, Parity::Even, &mut storage).unwrap();
    let mut odd_storage = [];
    let small_odd = build_moment_basis_into(3, Parity::Odd, &mut odd_storage).unwrap();
    assert_eq!(
        check_parity_sequence(small_even, small_odd),
        Err(WideError::InvalidDomain)
    );
    println!("RUST_REFERENCE_CASE REF-P22A-CENTERED-CHART: PASS");
    println!("RUST_REFERENCE_CASE REF-P22A-PHYSICAL-TOLERANCE: PASS");
}

#[test]
fn sparse_gram_and_form_match_full_centered_matrix_contractions() {
    let beta = fraction(5, 3);
    let n = 15;
    let ambient: Vec<_> = (0..n * n)
        .map(|index| {
            let (row, column) = ((index / n) as i128, (index % n) as i128);
            integer(row - 6)
                .checked_mul(integer(column - 6))
                .unwrap()
                .checked_add(if row == column { integer(3) } else { Q::ZERO })
                .unwrap()
        })
        .collect();
    let form = Matrix::new(n, n, &ambient).unwrap();
    for parity in [Parity::Even, Parity::Odd] {
        let r = basis_dimension(7, parity).unwrap();
        let mut storage = vec![[Q::ZERO; 4]; r];
        let seed = build_moment_basis_into(7, parity, &mut storage).unwrap();
        let physical: Vec<_> = (0..r)
            .map(|column| {
                let mut coeff = vec![Q::ZERO; n];
                let mut result = vec![Q::ZERO; n];
                seed.column_into(column, &mut coeff).unwrap();
                apply_seed_chart(&coeff, beta, &mut result).unwrap();
                result
            })
            .collect();
        let input: Vec<_> = (0..r).map(|i| integer(i as i128 - 1)).collect();
        let mut gram = vec![Q::ZERO; r * r];
        let mut compressed = vec![Q::ZERO; r * r];
        let mut applied = vec![Q::ZERO; r];
        physical_gram_into(seed, beta, &mut gram).unwrap();
        physical_gram_apply_into(seed, beta, &input, &mut applied).unwrap();
        compress_form_into(seed, beta, form, &mut compressed).unwrap();
        for (i, left) in physical.iter().enumerate() {
            for (j, right) in physical.iter().enumerate() {
                let dense_image: Vec<_> =
                    ambient.chunks_exact(n).map(|row| dot(row, right)).collect();
                assert_eq!(gram[i * r + j], dot(left, right));
                assert_eq!(compressed[i * r + j], dot(left, &dense_image));
            }
            assert_eq!(applied[i], dot(&gram[i * r..(i + 1) * r], &input));
        }
        assert_ne!(gram[1], Q::ZERO);
    }
}

struct FactorBuffers {
    permutation: Vec<usize>,
    lower: Vec<Q>,
    pivots: Vec<PivotBlock>,
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}

impl FactorBuffers {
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
    fn buffers(&mut self) -> (CongruenceOutput<'_>, RankWorkspace<'_>) {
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
    fn metric<'a>(&'a mut self, matrix: Matrix<'a>) -> Result<PreparedMetric<'a>, MetricError> {
        let (out, scratch) = self.buffers();
        prepare_metric(matrix, out, scratch)
    }
}

#[test]
fn rectangular_metric_adjoint_satisfies_the_original_pairing() {
    let domain = [2, 1, 1, 3].map(integer);
    let codomain = [3, 1, 0, 1, 2, 1, 0, 1, 2].map(integer);
    let map = [1, 2, 0, -1, 3, 1].map(integer);
    let mut domain_buffers = FactorBuffers::new(2);
    let mut codomain_buffers = FactorBuffers::new(3);
    let domain_metric = domain_buffers
        .metric(Matrix::new(2, 2, &domain).unwrap())
        .unwrap();
    let codomain_metric = codomain_buffers
        .metric(Matrix::new(3, 3, &codomain).unwrap())
        .unwrap();
    let operator = Matrix::new(3, 2, &map).unwrap();
    let mut adjoint = [Q::ZERO; 6];
    metric_adjoint_into(
        operator,
        domain_metric,
        codomain_metric,
        &mut adjoint,
        &mut [Q::ZERO; 2],
    )
    .unwrap();
    let expected = reference("REF-P22A-RECTANGULAR-ADJOINT");
    assert_eq!(adjoint.as_slice(), expected);
    let x = [integer(-2), Q::ONE];
    let y = [Q::ONE, integer(3), integer(-1)];
    let mapped: Vec<_> = map.chunks_exact(2).map(|row| dot(row, &x)).collect();
    let weighted_y: Vec<_> = codomain.chunks_exact(3).map(|row| dot(row, &y)).collect();
    let adjoint_y: Vec<_> = expected.chunks_exact(3).map(|row| dot(row, &y)).collect();
    let weighted_adjoint: Vec<_> = domain
        .chunks_exact(2)
        .map(|row| dot(row, &adjoint_y))
        .collect();
    assert_eq!(dot(&mapped, &weighted_y), dot(&x, &weighted_adjoint));
    adjoint[0] = Q::ZERO;
    assert!(!check_metric_adjoint(
        operator,
        domain_metric,
        codomain_metric,
        Matrix::new(2, 3, &adjoint).unwrap()
    )
    .unwrap());
    let mut empty_buffers = FactorBuffers::new(0);
    let empty = empty_buffers
        .metric(Matrix::new(0, 0, &[]).unwrap())
        .unwrap();
    metric_adjoint_into(
        Matrix::new(0, 2, &[]).unwrap(),
        domain_metric,
        empty,
        &mut [],
        &mut [],
    )
    .unwrap();
    metric_adjoint_into(
        Matrix::new(3, 0, &[]).unwrap(),
        empty,
        codomain_metric,
        &mut [],
        &mut [],
    )
    .unwrap();
    let dependent = [Q::ONE; 4];
    let mut dependent_buffers = FactorBuffers::new(2);
    assert!(matches!(
        dependent_buffers.metric(Matrix::new(2, 2, &dependent).unwrap()),
        Err(MetricError::NotPositiveDefinite)
    ));
    println!("RUST_REFERENCE_CASE REF-P22A-RECTANGULAR-ADJOINT: PASS");
}

#[test]
fn whole_slice_lower_bound_checks_the_full_metric() {
    let mut anchors = [[Q::ZERO; 4]; 2];
    let basis = build_moment_basis_into(5, Parity::Even, &mut anchors).unwrap();
    let mut negative_identity = [Q::ZERO; 121];
    for i in 0..11 {
        negative_identity[i * 11 + i] = integer(-1);
    }
    let physical = Matrix::new(11, 11, &negative_identity).unwrap();
    let mut buffers = FactorBuffers::new(2);
    let (factors, inertia) = buffers.buffers();
    assert!(physical_lower_bound_into(
        basis,
        Q::ONE,
        physical,
        Q::ONE,
        PhysicalBoundWorkspace {
            gram: &mut [Q::ZERO; 4],
            shifted: &mut [Q::ZERO; 4],
            factors,
            inertia,
        }
    )
    .unwrap());
    let (factors, inertia) = buffers.buffers();
    assert!(!physical_lower_bound_into(
        basis,
        Q::ONE,
        physical,
        fraction(1, 2),
        PhysicalBoundWorkspace {
            gram: &mut [Q::ZERO; 4],
            shifted: &mut [Q::ZERO; 4],
            factors,
            inertia,
        }
    )
    .unwrap());
}
