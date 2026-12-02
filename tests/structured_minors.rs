use riemann_encabulator::elimination::{determinant_workspace_size, RankWorkspace};
use riemann_encabulator::filtered_half::{
    centered_index_poincare, filtered_half_basis_into, filtered_half_workspace_size,
    half_aperture_form_into, half_aperture_inertia_into,
};
use riemann_encabulator::inertia::{
    congruence_workspace_size, CongruenceOutput, Inertia, PivotBlock,
};
use riemann_encabulator::moment_filtration::{
    filtration_workspace_size, moment_filtration_into, FiltrationWorkspace, MomentRows,
};
use riemann_encabulator::moment_space::Parity;
use riemann_encabulator::structured_minors::{
    diagonal_cauchy_binet, jacobi_split_into, CauchyBinet, CauchyBinetWorkspace, Jacobi,
    JacobiOutput, StructuredError,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError};

fn integer(n: i128) -> Q {
    Q::from_i128(n)
}
fn rational(text: &str) -> Q {
    let (a, b) = text.split_once('/').unwrap_or((text, "1"));
    Q::new(a.parse().unwrap(), b.parse().unwrap()).unwrap()
}
fn vector(text: &str) -> Vec<Q> {
    if text == "-" {
        return Vec::new();
    }
    text.split(',').map(rational).collect()
}
fn fixture(tag: &str) -> impl Iterator<Item = (usize, Vec<&'static str>)> + '_ {
    include_str!("fixtures/x14_structured.tsv")
        .lines()
        .enumerate()
        .filter_map(move |(id, line)| {
            let fields: Vec<_> = line.split('\t').collect();
            (fields[0] == tag).then_some((id, fields))
        })
}

struct InertiaBuffers {
    permutation: Vec<usize>,
    lower: Vec<Q>,
    pivots: Vec<PivotBlock>,
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}
impl InertiaBuffers {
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
}

#[test]
fn exact_filtered_carriers_form_and_inertia_match_laurent_oracle() {
    for (id, case) in fixture("filter") {
        let m: usize = case[1].parse().unwrap();
        let s: usize = case[2].parse().unwrap();
        let parity = if case[3] == "even" {
            Parity::Even
        } else {
            Parity::Odd
        };
        let expected = Inertia {
            positive: case[6].parse().unwrap(),
            negative: case[7].parse().unwrap(),
            zero: 0,
        };
        let size = filtered_half_workspace_size(m, s, parity).unwrap();
        let mut data = vec![Q::ZERO; size.basis];
        let mut kernel = vec![Q::ZERO; size.kernel];
        let basis = filtered_half_basis_into(m, s, parity, &mut data, &mut kernel).unwrap();
        let matrix = basis.matrix();
        let flat: Vec<_> = (0..matrix.rows())
            .flat_map(|i| (0..matrix.cols()).map(move |j| matrix.get(i, j).unwrap()))
            .collect();
        assert_eq!(flat, vector(case[4]));
        assert_eq!(basis.expected_inertia(), expected);
        let mut form = vec![Q::ZERO; size.form];
        let mut work = InertiaBuffers::new(m + 1);
        let (factors, scratch) = work.borrow();
        assert_eq!(
            half_aperture_inertia_into(basis, &mut form, factors, scratch),
            Ok(expected)
        );
        assert_eq!(form, vector(case[5]));
        let mut direct = vec![Q::ZERO; size.form];
        half_aperture_form_into(basis, &mut direct).unwrap();
        assert_eq!(form, direct);
        // Independent equality of the complete carrier dimensions with X02.
        let rows = MomentRows::Consecutive(2 * s);
        let need = filtration_workspace_size(basis.cutoff(), Some(parity), rows).unwrap();
        let shared = moment_filtration_into(
            basis.cutoff(),
            Some(parity),
            rows,
            &mut vec![Q::ZERO; need.basis_capacity],
            FiltrationWorkspace {
                constraints: &mut vec![Q::ZERO; need.constraints],
                rank: RankWorkspace {
                    integers: &mut vec![0; need.rank.integers],
                    indices: &mut vec![0; need.rank.indices],
                    rationals: &mut vec![Q::ZERO; need.rank.rationals],
                },
            },
        )
        .map(|result| (result.rank, result.basis.cols()))
        .unwrap();
        assert_eq!(shared, (s, m + 1));
        println!("RUST_REFERENCE_CASE REF-X14-{id:03}: PASS");
    }
}

fn cauchy(matrix: Matrix<'_>, weights: &[Q], limit: usize) -> Result<CauchyBinet, StructuredError> {
    let r = matrix.cols();
    diagonal_cauchy_binet(
        matrix,
        weights,
        limit,
        CauchyBinetWorkspace {
            matrix: &mut vec![Q::ZERO; r * r],
            determinant: &mut vec![0; determinant_workspace_size(r).unwrap()],
            rows: &mut vec![0; r],
        },
    )
}

#[test]
fn signed_discrete_cauchy_binet_matches_permutation_determinants() {
    for (id, case) in fixture("cb") {
        let n: usize = case[1].parse().unwrap();
        let r: usize = case[2].parse().unwrap();
        let columns = vector(case[3]);
        let weights = vector(case[4]);
        let matrix = Matrix::new(n, r, &columns).unwrap();
        let value = cauchy(matrix, &weights, 163).unwrap();
        assert!(value.identity_holds);
        assert_eq!(value.gram_determinant, rational(case[5]));
        assert_eq!(value.gram_determinant, value.minor_sum);
        let count = if r > n {
            0
        } else {
            (0..r).fold(1, |a, j| a * (n - j) / (j + 1))
        };
        assert_eq!(value.subset_count, count);
        if count > 0 {
            assert_eq!(
                cauchy(matrix, &weights, count - 1),
                Err(StructuredError::SubsetLimit)
            );
        }
        println!("RUST_REFERENCE_CASE REF-X14-{id:03}: PASS");
    }
    let values = [Q::ONE; 9];
    let matrix = Matrix::new(3, 3, &values).unwrap();
    let mut scratch = [integer(9); 9];
    assert_eq!(
        diagonal_cauchy_binet(
            matrix,
            &[Q::ONE; 3],
            0,
            CauchyBinetWorkspace {
                matrix: &mut scratch,
                determinant: &mut [0; 12],
                rows: &mut [0; 3],
            }
        ),
        Err(StructuredError::SubsetLimit)
    );
    assert_eq!(scratch, [integer(9); 9]);
    let huge = integer(i128::MAX);
    let columns = [huge, Q::ONE];
    let matrix = Matrix::new(2, 1, &columns).unwrap();
    assert_eq!(
        cauchy(matrix, &[Q::ZERO, Q::ONE], 2).unwrap().minor_sum,
        Q::ONE
    );
}

fn jacobi(
    matrix: Matrix<'_>,
    vectors: &mut [Q],
    minors: &mut [Q],
    energies: &mut [Q],
) -> Result<Jacobi, StructuredError> {
    let mut work = InertiaBuffers::new(matrix.rows());
    let (factors, rank) = work.borrow();
    jacobi_split_into(
        matrix,
        JacobiOutput {
            vectors,
            leading_minors: minors,
            energies,
        },
        factors,
        rank,
    )
}

#[test]
fn jacobi_columns_match_direct_cofactor_oracle() {
    for (id, case) in fixture("jacobi") {
        let n: usize = case[1].parse().unwrap();
        let data = vector(case[2]);
        let matrix = Matrix::new(n, n, &data).unwrap();
        let mut minors = vec![Q::ZERO; n + 1];
        let mut energies = vec![Q::ZERO; n];
        let mut vectors = vec![Q::ZERO; n * n];
        let result = jacobi(matrix, &mut vectors, &mut minors, &mut energies).unwrap();
        assert_eq!(minors, vector(case[3]));
        assert_eq!(energies, vector(case[4]));
        assert_eq!(vectors, vector(case[5]));
        assert_eq!(
            result.inertia,
            Inertia {
                positive: case[6].parse().unwrap(),
                negative: case[7].parse().unwrap(),
                zero: 0
            }
        );
        assert_eq!(
            result.alternating_leading_minors,
            energies
                .iter()
                .enumerate()
                .all(|(i, &energy)| if i % 2 == 0 {
                    energy > Q::ZERO
                } else {
                    energy < Q::ZERO
                })
        );
        println!("RUST_REFERENCE_CASE REF-X14-{id:03}: PASS");
    }
    for diagonal in [0, 2] {
        let data = [0, 1, 1, diagonal].map(integer);
        let matrix = Matrix::new(2, 2, &data).unwrap();
        assert_eq!(
            jacobi(
                matrix,
                &mut [Q::ZERO; 4],
                &mut [Q::ZERO; 3],
                &mut [Q::ZERO; 2]
            ),
            Err(StructuredError::SingularLeadingMinor)
        );
    }
}

#[test]
fn poincare_checks_zero_sum_and_matches_direct_norms() {
    for (id, case) in fixture("poincare") {
        let data = vector(case[1]);
        let bound = centered_index_poincare(&data).unwrap();
        assert_eq!(bound.norm_squared, rational(case[2]));
        assert_eq!(bound.index_norm_squared, rational(case[3]));
        assert_eq!(
            bound.upper_bound,
            bound.index_norm_squared.checked_mul(integer(4)).unwrap()
        );
        assert!(bound.within_bound);
        assert_eq!(bound.strict, data.iter().any(|&value| value != Q::ZERO));
        println!("RUST_REFERENCE_CASE REF-X14-{id:03}: PASS");
    }
    assert_eq!(
        centered_index_poincare(&[Q::ONE]),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        centered_index_poincare(&[]),
        Err(WideError::DimensionMismatch)
    );
    let large = integer(i128::MAX);
    assert_eq!(
        centered_index_poincare(&[large, Q::ZERO, large.checked_neg().unwrap()]),
        Err(WideError::Overflow)
    );
}

#[test]
fn filtered_domains_and_capacity_are_explicit() {
    assert_eq!(
        filtered_half_workspace_size(1, 0, Parity::Even),
        Err(WideError::InvalidDomain)
    );
    assert_eq!(
        filtered_half_workspace_size(usize::MAX, 1, Parity::Odd),
        Err(WideError::Overflow)
    );
    let size = filtered_half_workspace_size(0, 70, Parity::Even).unwrap();
    let mut basis = vec![Q::ONE; size.basis];
    let mut kernel = vec![Q::ONE; size.kernel];
    assert_eq!(
        filtered_half_basis_into(0, 70, Parity::Even, &mut basis, &mut kernel).unwrap_err(),
        StructuredError::Arithmetic(WideError::Overflow)
    );
    assert!(basis.iter().all(|&entry| entry == Q::ONE));
}
