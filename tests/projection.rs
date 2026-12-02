use riemann_encabulator::{
    elimination::{RankCertificate, RankWorkspace},
    inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock},
    least_squares::{
        check_gram_innovation, check_gram_least_squares, gram_innovation_into,
        gram_least_squares_into, GramColumn, GramFitError, GramInnovation, GramTarget,
    },
    metric::{prepare_metric, MetricError, PreparedMetric},
    projection::{
        check_least_squares, least_squares_into, prepare_projection, project_into,
        projection_workspace_size, ProjectionError,
    },
    wide::{Rational128, Rational128Matrix, WideError},
};

type Q = Rational128;

fn integer(value: i128) -> Q {
    Q::from_i128(value)
}

fn rational(text: &str) -> Q {
    let (n, d) = text.split_once('/').unwrap_or((text, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn list(text: &str) -> Vec<Q> {
    text.split(',').map(rational).collect()
}

fn fixture(id: &str) -> Vec<&'static str> {
    include_str!("fixtures/x06_projection.tsv")
        .lines()
        .find(|row| row.split_once('\t').unwrap().0 == id)
        .unwrap()
        .split('\t')
        .collect()
}

fn with_metric<T>(
    entries: &[Q],
    order: usize,
    run: impl FnOnce(Result<PreparedMetric<'_>, MetricError>) -> T,
) -> T {
    let shape = congruence_workspace_size(order).unwrap();
    let mut perm = vec![0; shape.permutation];
    let mut lower = vec![Q::ZERO; shape.lower];
    let mut pivots = vec![PivotBlock::Zero; shape.pivots];
    let mut integers = vec![0; shape.scratch.integers];
    let mut indices = vec![0; shape.scratch.indices];
    let mut rationals = vec![Q::ZERO; shape.scratch.rationals];
    run(prepare_metric(
        Rational128Matrix::new(order, order, entries).unwrap(),
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    ))
}

fn data_metric() -> [Q; 9] {
    [2, 1, 0, 1, 3, 1, 0, 1, 2].map(integer)
}

#[test]
fn full_metric_dependent_design() {
    let id = "REF-X06-METRIC-PROJECTION";
    let row = fixture(id);
    let entries = [1, 2, 0, 0, 1, 2].map(integer);
    let design = Rational128Matrix::new(3, 2, &entries).unwrap();
    let target = [1, 2, 0].map(integer);
    let column_factor = [integer(2)];
    let rank = RankCertificate {
        row_indices: &[0],
        column_indices: &[0],
        coefficients: &column_factor,
    };
    with_metric(&data_metric(), 3, |metric| {
        let metric = metric.unwrap();
        let size = projection_workspace_size(3, 1).unwrap();
        let mut gram = vec![Q::ZERO; size.gram];
        let mut indices = vec![0; size.permutation];
        let mut work = vec![Q::ZERO; size.prepare];
        let p =
            prepare_projection(design, metric, rank, &mut gram, &mut indices, &mut work).unwrap();
        work.fill(integer(31)); // Preparation-only scratch is not part of the proof object.
        let mut scratch = vec![Q::ZERO; size.apply];
        let mut result = [Q::ZERO; 3];
        project_into(&p, &target, &mut result, &mut scratch).unwrap();
        assert_eq!(result.as_slice(), list(row[2]));
        let mut coeff = [Q::ONE; 2];
        let mut residual = [Q::ZERO; 3];
        let error =
            least_squares_into(&p, &target, &mut coeff, &mut residual, &mut scratch).unwrap();
        assert_eq!(coeff, [rational(row[1]), Q::ZERO]);
        assert_eq!(residual.as_slice(), list(row[3]));
        assert_eq!(error, rational(row[4]));
        assert!(
            check_least_squares(design, metric, &target, &coeff, &residual, error, &mut work)
                .unwrap()
        );
        // A different coefficient vector in the same fibre remains an exact optimum.
        assert!(check_least_squares(
            design,
            metric,
            &target,
            &[Q::ZERO, Q::new(3, 4).unwrap()],
            &residual,
            error,
            &mut work
        )
        .unwrap());
    });
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn zero_range_and_zero_ambient() {
    let id = "REF-X06-ZERO-RANGE";
    let row = fixture(id);
    let empty_rank = RankCertificate {
        row_indices: &[],
        column_indices: &[],
        coefficients: &[],
    };
    with_metric(&data_metric(), 3, |metric| {
        let metric = metric.unwrap();
        let design = Rational128Matrix::new(3, 0, &[]).unwrap();
        let p = prepare_projection(
            design,
            metric,
            empty_rank,
            &mut [],
            &mut [],
            &mut [Q::ZERO; 3],
        )
        .unwrap();
        let target = [1, 2, 0].map(integer);
        let mut fit = [Q::ONE; 3];
        project_into(&p, &target, &mut fit, &mut []).unwrap();
        assert_eq!(fit.as_slice(), list(row[1]));
        let mut residual = [Q::ZERO; 3];
        let error =
            least_squares_into(&p, &target, &mut [], &mut residual, &mut [Q::ZERO; 3]).unwrap();
        assert_eq!(residual.as_slice(), list(row[2]));
        assert_eq!(error, rational(row[3]));
    });
    with_metric(&[], 0, |metric| {
        let design = Rational128Matrix::new(0, 2, &[]).unwrap();
        let p = prepare_projection(
            design,
            metric.unwrap(),
            empty_rank,
            &mut [],
            &mut [],
            &mut [],
        )
        .unwrap();
        let mut coefficients = [Q::ONE; 2];
        assert_eq!(
            least_squares_into(&p, &[], &mut coefficients, &mut [], &mut []),
            Ok(Q::ZERO)
        );
        assert_eq!(coefficients, [Q::ZERO; 2]);
    });
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

fn grant_innovation(id: &str) {
    let row = fixture(id);
    let b = [Q::ONE];
    let cross = [rational(row[1])];
    let target = GramTarget {
        pairings: &b,
        squared_norm: integer(3),
    };
    let added = GramColumn {
        pairings: &cross,
        squared_norm: rational(row[2]),
        target_pairing: rational(row[3]),
    };
    with_metric(&[integer(2)], 1, |metric| {
        let metric = metric.unwrap();
        let mut response = [Q::ZERO];
        let mut solved_cross = [Q::ZERO];
        let mut scratch = [Q::ZERO];
        let optimum = gram_least_squares_into(metric, target, &mut response, &mut scratch).unwrap();
        assert_eq!(response, [rational(row[4])]);
        assert_eq!(optimum, rational(row[6]));
        assert!(check_gram_least_squares(metric, target, &response, optimum).unwrap());
        let obtained = gram_innovation_into(
            metric,
            target,
            added,
            &mut response,
            &mut solved_cross,
            &mut scratch,
        )
        .unwrap();
        assert_eq!(solved_cross, [rational(row[5])]);
        let expected = GramInnovation {
            old_error: rational(row[6]),
            innovation_norm: rational(row[7]),
            residual_pairing: rational(row[8]),
            gain: rational(row[9]),
            new_error: rational(row[10]),
        };
        assert_eq!(obtained, expected);
        assert!(
            check_gram_innovation(metric, target, added, &response, &solved_cross, expected)
                .unwrap()
        );
        assert!(
            !check_gram_innovation(metric, target, added, &[Q::ONE], &solved_cross, expected)
                .unwrap()
        );
    });
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn strictly_improves() {
    grant_innovation("REF-X06-GRAM-STRICT");
}

#[test]
fn independent_column_zero_gain() {
    grant_innovation("REF-X06-GRAM-ZERO-PAIRING");
}

#[test]
fn dependent_column_zero_gain() {
    grant_innovation("REF-X06-GRAM-DEPENDENT");
}

#[test]
fn empty_gram() {
    let id = "REF-X06-EMPTY-GRAM";
    let row = fixture(id);
    with_metric(&[], 0, |metric| {
        let metric = metric.unwrap();
        let target = GramTarget {
            pairings: &[],
            squared_norm: rational(row[1]),
        };
        let column = GramColumn {
            pairings: &[],
            squared_norm: rational(row[2]),
            target_pairing: rational(row[3]),
        };
        let value =
            gram_innovation_into(metric, target, column, &mut [], &mut [], &mut []).unwrap();
        assert_eq!(value.new_error, rational(row[4]));
        assert_eq!(value.gain, target.squared_norm);
    });
    println!("RUST_REFERENCE_CASE {id}: PASS");
}

#[test]
fn forged_full_target_gram() {
    with_metric(&[integer(2)], 1, |metric| {
        let metric = metric.unwrap();
        let target = GramTarget {
            pairings: &[Q::ONE],
            squared_norm: integer(3),
        };
        let mut work = [Q::ZERO];
        let mut a = [Q::ZERO];
        let mut c = [Q::ZERO];
        // The column-only enlargement is SPD and the old target Gram is PSD,
        // but the entire 3-by-3 enlarged target is indefinite.
        let forged = GramColumn {
            pairings: &[Q::ONE],
            squared_norm: integer(2),
            target_pairing: integer(3),
        };
        assert_eq!(
            gram_innovation_into(metric, target, forged, &mut a, &mut c, &mut work),
            Err(GramFitError::NotPositiveSemidefinite)
        );
        // A zero conditional norm does not license a nonzero residual pairing.
        let dependent = GramColumn {
            pairings: &[integer(2)],
            squared_norm: integer(2),
            target_pairing: integer(2),
        };
        assert_eq!(
            gram_innovation_into(metric, target, dependent, &mut a, &mut c, &mut work),
            Err(GramFitError::NotPositiveSemidefinite)
        );
        let false_target = GramTarget {
            squared_norm: Q::ZERO,
            ..target
        };
        assert_eq!(
            gram_least_squares_into(metric, false_target, &mut a, &mut work),
            Err(GramFitError::NotPositiveSemidefinite)
        );
    });
}

#[test]
fn reject_metric_and_false_projection_evidence() {
    with_metric(&[Q::ZERO], 1, |metric| {
        assert!(matches!(metric, Err(MetricError::NotPositiveDefinite)))
    });
    with_metric(&[Q::ONE], 1, |metric| {
        let metric = metric.unwrap();
        let design = Rational128Matrix::new(1, 1, &[Q::ONE]).unwrap();
        let invalid = RankCertificate {
            row_indices: &[],
            column_indices: &[],
            coefficients: &[],
        };
        assert!(matches!(
            prepare_projection(design, metric, invalid, &mut [], &mut [], &mut [Q::ZERO]),
            Err(ProjectionError::InvalidRankCertificate)
        ));
        let rank = RankCertificate {
            row_indices: &[0],
            column_indices: &[0],
            coefficients: &[],
        };
        assert!(matches!(
            prepare_projection(design, metric, rank, &mut [], &mut [], &mut [Q::ZERO]),
            Err(ProjectionError::Arithmetic(WideError::DimensionMismatch))
        ));
        assert!(!check_least_squares(
            design,
            metric,
            &[Q::ONE],
            &[Q::ZERO],
            &[Q::ONE],
            Q::ONE,
            &mut [Q::ZERO]
        )
        .unwrap());
        assert!(!check_least_squares(
            design,
            metric,
            &[Q::ONE],
            &[Q::ONE],
            &[Q::ZERO],
            Q::ONE,
            &mut [Q::ZERO]
        )
        .unwrap());
        assert!(!check_least_squares(
            design,
            metric,
            &[Q::ONE],
            &[Q::ONE],
            &[Q::ONE],
            Q::ONE,
            &mut [Q::ZERO]
        )
        .unwrap());
    });
}

#[test]
fn two_independent_columns() {
    let id = "REF-X06-RANK-TWO";
    let row = fixture(id);
    // Store the transpose to exercise logical-coordinate operations.
    let data = [1, 1, 0, 0, 1, 2].map(integer);
    let design = Rational128Matrix::new(2, 3, &data).unwrap().transpose();
    let target = [1, 2, 0].map(integer);
    let rank = RankCertificate {
        row_indices: &[0, 1],
        column_indices: &[0, 1],
        coefficients: &[],
    };
    with_metric(&data_metric(), 3, |metric| {
        let metric = metric.unwrap();
        let mut gram = [Q::ZERO; 4];
        let mut permutation = [0; 2];
        let mut work = [Q::ZERO; 3];
        let prepared =
            prepare_projection(design, metric, rank, &mut gram, &mut permutation, &mut work)
                .unwrap();
        let mut scratch = [Q::ZERO; 7];
        let mut fit = [Q::ZERO; 3];
        project_into(&prepared, &target, &mut fit, &mut scratch).unwrap();
        assert_eq!(fit.as_slice(), list(row[2]));
        let mut coefficients = [Q::ZERO; 2];
        let mut residual = [Q::ZERO; 3];
        let square = least_squares_into(
            &prepared,
            &target,
            &mut coefficients,
            &mut residual,
            &mut scratch,
        )
        .unwrap();
        assert_eq!(coefficients.as_slice(), list(row[1]));
        assert_eq!(residual.as_slice(), list(row[3]));
        assert_eq!(square, rational(row[4]));
        assert!(check_least_squares(
            design,
            metric,
            &target,
            &coefficients,
            &residual,
            square,
            &mut work
        )
        .unwrap());
    });
    println!("RUST_REFERENCE_CASE {id}: PASS");
}
