//! Host-side capacity and timing probe for three bounded production paths.

use std::{
    hint::black_box,
    io::{self, Read},
    mem::size_of,
    time::Instant,
};

use riemann_encabulator::{
    elimination::{
        determinant_2048_with_workspace, determinant_with_workspace, determinant_workspace_size,
        EliminationError, RankWorkspace,
    },
    inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock},
    integer2048::Integer2048,
    pencil::{check_generalized_pair, GeneralizedPair},
    structured_minors::{diagonal_cauchy_binet, CauchyBinetWorkspace, StructuredError},
    sylvester::{
        check_separation_certificate, separation_certificate, separation_workspace_size,
        SeparationCertificate, SeparationWorkspace, SylvesterError,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn timed<T>(samples: &mut Vec<u128>, operation: impl FnOnce() -> T) -> T {
    let start = Instant::now();
    let result = black_box(operation());
    samples.push(start.elapsed().as_nanos());
    result
}

fn timing(label: &str, samples: &mut [u128]) {
    samples.sort_unstable();
    eprintln!(
        "{label}\t{}\t{}\t{}\t{}",
        samples.len(),
        samples[0],
        samples[samples.len() / 2],
        samples[samples.len() - 1],
    );
}

fn fraction(text: &str) -> Q {
    let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
    Q::new(numerator.parse().unwrap(), denominator.parse().unwrap()).unwrap()
}

fn hilbert_32(trials: usize) {
    let mut request = String::new();
    io::stdin().read_to_string(&mut request).unwrap();
    let fields: Vec<_> = request.trim_end().split('\t').collect();
    let ["hilbert-32", "32", "32", entries] = fields[..] else {
        panic!("expected the existing P20a Hilbert-32 fixture");
    };
    let entries: Vec<_> = entries.split(',').map(fraction).collect();
    let matrix = Matrix::new(32, 32, &entries).unwrap();
    let count = determinant_workspace_size(32).unwrap();
    let mut native = vec![0_i128; count];
    let mut wide = vec![Integer2048::ZERO; count];
    let mut native_times = Vec::with_capacity(trials);
    let mut wide_times = Vec::with_capacity(trials);
    let mut outcome = None;
    for _ in 0..trials {
        let native_result = timed(&mut native_times, || {
            determinant_with_workspace(black_box(matrix), &mut native)
        });
        let Err(EliminationError::Capacity(stage)) = native_result else {
            panic!("expected a checked native capacity failure: {native_result:?}");
        };
        let determinant = timed(&mut wide_times, || {
            determinant_2048_with_workspace(black_box(matrix), &mut wide)
        })
        .unwrap();
        let result = (stage, determinant);
        if let Some(previous) = &outcome {
            assert_eq!(previous, &result);
        }
        outcome = Some(result);
    }
    let (stage, determinant) = outcome.unwrap();
    println!(
        "hilbert-32\t{count}\t{}\t{}\t{stage:?}\t{determinant}",
        native.len() * size_of::<i128>(),
        wide.len() * size_of::<Integer2048>(),
    );
    timing("hilbert-32-native", &mut native_times);
    timing("hilbert-32-wide", &mut wide_times);
}

fn congruent_diagonal(frame: [[i128; 4]; 4], diagonal: [i128; 4]) -> [Q; 16] {
    std::array::from_fn(|position| {
        let (i, j) = (position / 4, position % 4);
        Q::from_i128(
            (0..4)
                .map(|k| frame[k][i] * diagonal[k] * frame[k][j])
                .sum(),
        )
    })
}

fn checked_pair<'a>(form: &'a [Q; 16], gram: &'a [Q; 16]) -> GeneralizedPair<'a> {
    let size = congruence_workspace_size(4).unwrap();
    check_generalized_pair(
        Matrix::new(4, 4, form).unwrap(),
        Matrix::new(4, 4, gram).unwrap(),
        CongruenceOutput {
            permutation: &mut vec![0; size.permutation],
            lower: &mut vec![Q::ZERO; size.lower],
            pivots: &mut vec![PivotBlock::Zero; size.pivots],
        },
        RankWorkspace {
            integers: &mut vec![0; size.scratch.integers],
            indices: &mut vec![0; size.scratch.indices],
            rationals: &mut vec![Q::ZERO; size.scratch.rationals],
        },
    )
    .unwrap()
}

fn dense_sylvester(trials: usize) {
    const ORDER: usize = 16;
    let left_frame = [[1, 1, 1, 0], [0, 1, -1, 1], [0, 0, 1, 1], [0, 0, 0, 1]];
    let right_frame = [[1, -1, 2, 1], [0, 1, 1, -1], [0, 0, 1, -1], [0, 0, 0, 1]];
    let left = congruent_diagonal(left_frame, [0, 2, 4, 6]);
    let right = congruent_diagonal(right_frame, [1, 3, 5, 7]);
    let left_gram = congruent_diagonal(left_frame, [1; 4]);
    let right_gram = congruent_diagonal(right_frame, [1; 4]);
    let domain = checked_pair(&left, &left_gram);
    let codomain = checked_pair(&right, &right_gram);
    let size = separation_workspace_size(4, 4, ORDER).unwrap();
    let marker = Q::from_i128(59);
    let mut dense = vec![marker; size.dense];
    let mut kernel = vec![marker; size.kernel];
    let mut rank_integer = vec![59_i128; size.rank.integers];
    let mut rank_index = vec![59; size.rank.indices];
    let mut rank_rational = vec![marker; size.rank.rationals];
    let rejected = separation_certificate(
        domain,
        codomain,
        ORDER - 1,
        SeparationWorkspace {
            dense: &mut dense,
            rank: RankWorkspace {
                integers: &mut rank_integer,
                indices: &mut rank_index,
                rationals: &mut rank_rational,
            },
            kernel: &mut kernel,
        },
    );
    assert!(matches!(
        rejected,
        Err(SylvesterError::DenseOrderLimit {
            requested: 16,
            maximum: 15
        })
    ));
    assert!(dense
        .iter()
        .chain(&kernel)
        .chain(&rank_rational)
        .all(|&value| value == marker));
    assert!(rank_integer.iter().all(|&value| value == 59));
    assert!(rank_index.iter().all(|&value| value == 59));

    let mut rebuilt = vec![Q::ZERO; size.dense];
    let mut checker = vec![Q::ZERO; size.dense];
    let mut producer_times = Vec::with_capacity(trials);
    let mut checker_times = Vec::with_capacity(trials);
    let (mut output_rows, mut output_cols, mut output_coefficients) = (0, 0, 0);
    for _ in 0..trials {
        let evidence = timed(&mut producer_times, || {
            separation_certificate(
                black_box(domain),
                black_box(codomain),
                ORDER,
                SeparationWorkspace {
                    dense: &mut dense,
                    rank: RankWorkspace {
                        integers: &mut rank_integer,
                        indices: &mut rank_index,
                        rationals: &mut rank_rational,
                    },
                    kernel: &mut kernel,
                },
            )
        })
        .unwrap();
        let SeparationCertificate::Separated(rank) = evidence else {
            panic!("distinct fixture spectra must be separated");
        };
        assert!(timed(&mut checker_times, || {
            check_separation_certificate(domain, codomain, ORDER, rank, &mut rebuilt, &mut checker)
        })
        .unwrap());
        output_rows = rank.row_indices.len();
        output_cols = rank.column_indices.len();
        output_coefficients = rank.coefficients.len();
    }
    let mut determinant_scratch = vec![0_i128; determinant_workspace_size(ORDER).unwrap()];
    let determinant = determinant_with_workspace(
        Matrix::new(ORDER, ORDER, &rebuilt).unwrap(),
        &mut determinant_scratch,
    )
    .unwrap();
    let producer_bytes = (dense.len() + kernel.len() + rank_rational.len()) * size_of::<Q>()
        + rank_integer.len() * size_of::<i128>()
        + rank_index.len() * size_of::<usize>();
    let checker_bytes = (rebuilt.len() + checker.len()) * size_of::<Q>();
    println!(
        "dense-sylvester\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{output_rows}\t{output_cols}\t{output_coefficients}\t{determinant}\t{producer_bytes}\t{checker_bytes}",
        size.order, dense.len(), kernel.len(), rank_integer.len(), rank_index.len(),
        rank_rational.len(), determinant_scratch.len(),
    );
    timing("dense-sylvester-producer", &mut producer_times);
    timing("dense-sylvester-checker", &mut checker_times);
}

fn capped_cauchy_binet(trials: usize) {
    const ROWS: usize = 10;
    const COLUMNS: usize = 5;
    const CAP: usize = 252;
    let entries: [Q; ROWS * COLUMNS] = std::array::from_fn(|position| {
        let node = position as i128 / COLUMNS as i128 - 4;
        Q::from_i128(node.pow((position % COLUMNS) as u32))
    });
    let weights = [2, -3, 1, 4, 0, -2, 1, -1, 3, -4].map(Q::from_i128);
    let basis = Matrix::new(ROWS, COLUMNS, &entries).unwrap();
    let marker = Q::from_i128(59);
    let mut matrix = [marker; COLUMNS * COLUMNS];
    let mut determinant = vec![59_i128; determinant_workspace_size(COLUMNS).unwrap()];
    let mut rows = [59; COLUMNS];
    let denied = diagonal_cauchy_binet(
        basis,
        &weights,
        CAP - 1,
        CauchyBinetWorkspace {
            matrix: &mut matrix,
            determinant: &mut determinant,
            rows: &mut rows,
        },
    );
    assert_eq!(denied, Err(StructuredError::SubsetLimit));
    assert!(matrix.iter().all(|&value| value == marker));
    assert!(determinant.iter().all(|&value| value == 59));
    assert!(rows.iter().all(|&value| value == 59));
    let mut times = Vec::with_capacity(trials);
    let mut outcome = None;
    for _ in 0..trials {
        let result = timed(&mut times, || {
            diagonal_cauchy_binet(
                black_box(basis),
                &weights,
                CAP,
                CauchyBinetWorkspace {
                    matrix: &mut matrix,
                    determinant: &mut determinant,
                    rows: &mut rows,
                },
            )
        })
        .unwrap();
        assert!(result.identity_holds);
        if let Some(previous) = outcome {
            assert_eq!(previous, result);
        }
        outcome = Some(result);
    }
    let result = outcome.unwrap();
    let bytes = matrix.len() * size_of::<Q>()
        + determinant.len() * size_of::<i128>()
        + rows.len() * size_of::<usize>();
    println!(
        "cauchy-binet\t{ROWS}\t{COLUMNS}\t{}\t{}\t{}\t{}\t{}\t{}\t{bytes}",
        result.subset_count,
        matrix.len(),
        determinant.len(),
        rows.len(),
        result.gram_determinant,
        result.minor_sum,
    );
    timing("cauchy-binet", &mut times);
}

fn main() {
    let trials: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    assert!(trials > 0);
    println!(
        "layout\t{}\t{}\t{}\t{}",
        size_of::<usize>(),
        size_of::<Q>(),
        size_of::<i128>(),
        size_of::<Integer2048>(),
    );
    hilbert_32(trials);
    dense_sylvester(trials);
    capped_cauchy_binet(trials);
}
