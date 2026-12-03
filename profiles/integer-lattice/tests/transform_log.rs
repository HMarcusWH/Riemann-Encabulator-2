use riemann_encabulator_integer_lattice::{
    construct_hermite, construct_hermite_log, construct_smith, construct_smith_log,
    verify_hermite_log, verify_smith_log, ElementaryTransform as Op, IntegerMatrix,
    LatticeConstructionError as Error, LatticeError, SmithOutput, TransformAxis as Axis,
    TransformOutput, TransformStep,
};

fn matrix(rows: usize, cols: usize, entries: &[i128]) -> IntegerMatrix<'_> {
    IntegerMatrix::new(rows, cols, entries).unwrap()
}

fn step(axis: Axis, operation: Op) -> TransformStep {
    TransformStep { axis, operation }
}

#[test]
fn compact_and_dense_normal_forms_agree_on_all_small_rectangles() {
    for (rows, cols) in [(2, 2), (2, 3), (3, 2)] {
        let length = rows * cols;
        for mut digits in 0..3_usize.pow(length as u32) {
            let entries: Vec<_> = (0..length)
                .map(|_| {
                    let value = (digits % 3) as i128 - 1;
                    digits /= 3;
                    value
                })
                .collect();
            let a = matrix(rows, cols, &entries);
            let mut u = vec![0; rows * rows];
            let mut ui = u.clone();
            let mut v = vec![0; cols * cols];
            let mut vi = v.clone();
            let mut d = vec![0; rows.min(cols)];
            let mut compact_d = d.clone();
            let mut scratch = vec![0; length];
            let mut replay = scratch.clone();
            let mut log = [TransformStep::PADDING; 64];
            let out = SmithOutput {
                left: TransformOutput {
                    forward: &mut u,
                    inverse: &mut ui,
                },
                right: TransformOutput {
                    forward: &mut v,
                    inverse: &mut vi,
                },
                diagonal: &mut d,
            };
            let rank = construct_smith(a, out, &mut scratch, 64).unwrap();
            let summary =
                construct_smith_log(a, &mut compact_d, &mut scratch, &mut log, 64).unwrap();
            assert_eq!(compact_d, d);
            assert_eq!(summary.rank, rank);
            assert_eq!(
                verify_smith_log(a, &d, &log[..summary.steps], &mut replay, summary.steps),
                Ok(Some(rank))
            );

            let mut h = vec![0; length];
            let dense = TransformOutput {
                forward: &mut u,
                inverse: &mut ui,
            };
            let rank = construct_hermite(a, dense, &mut h, 64).unwrap();
            let summary = construct_hermite_log(a, &mut scratch, &mut log, 64).unwrap();
            assert_eq!(summary.rank, rank);
            assert_eq!(scratch, h);
            assert_eq!(
                verify_hermite_log(
                    a,
                    matrix(rows, cols, &h),
                    &log[..summary.steps],
                    &mut replay,
                    summary.steps
                ),
                Ok(Some(rank))
            );
        }
    }
}

#[test]
fn hand_authored_noncommuting_logs_bind_the_original_matrix_and_form() {
    let a = matrix(2, 2, &[2, 1, 0, 1]);
    // R0 -= R1 gives [2,0;0,1]. Exchange both axes to get [1,0;0,2].
    let log = [
        step(
            Axis::Row,
            Op::Subtract {
                target: 0,
                source: 1,
                times: 1,
            },
        ),
        step(
            Axis::Row,
            Op::Swap {
                first: 0,
                second: 1,
            },
        ),
        step(
            Axis::Column,
            Op::Swap {
                first: 0,
                second: 1,
            },
        ),
    ];
    let mut scratch = [0; 4];
    assert_eq!(
        verify_smith_log(a, &[1, 2], &log, &mut scratch, 3),
        Ok(Some(2))
    );
    assert_eq!(
        verify_smith_log(a, &[1, 2], &[log[1], log[0], log[2]], &mut scratch, 3),
        Ok(None)
    );
    assert_eq!(
        verify_smith_log(a, &[1, 2], &log[..2], &mut scratch, 3),
        Ok(None)
    );
    assert_eq!(
        verify_smith_log(matrix(2, 2, &[2, 2, 0, 1]), &[1, 2], &log, &mut scratch, 3),
        Ok(None)
    );
    assert_eq!(
        verify_smith_log(a, &[1, 4], &log, &mut scratch, 3),
        Ok(None)
    );
    assert_eq!(
        verify_smith_log(matrix(2, 2, &[2, 0, 0, 3]), &[2, 3], &[], &mut scratch, 0),
        Ok(None)
    );
    assert_eq!(
        verify_hermite_log(a, matrix(2, 2, &[2, 0, 0, 1]), &log[..1], &mut scratch, 1),
        Ok(Some(2))
    );
    assert_eq!(verify_hermite_log(a, a, &[], &mut scratch, 0), Ok(None));
    let identity = matrix(2, 2, &[1, 0, 0, 1]);
    assert_eq!(
        verify_hermite_log(identity, identity, &[log[2], log[2]], &mut scratch, 2),
        Ok(None)
    );
}

#[test]
fn rejects_aliases_padding_bad_indices_and_overflow() {
    let zero = matrix(1, 2, &[0, 0]);
    for entry in [
        TransformStep::PADDING,
        step(
            Axis::Column,
            Op::Subtract {
                target: 0,
                source: 0,
                times: 2,
            },
        ),
        step(
            Axis::Column,
            Op::Subtract {
                target: 0,
                source: 1,
                times: 0,
            },
        ),
        step(Axis::Row, Op::Negate { line: 1 }),
        step(
            Axis::Column,
            Op::Swap {
                first: 0,
                second: usize::MAX,
            },
        ),
    ] {
        assert_eq!(
            verify_smith_log(zero, &[0], &[entry], &mut [0; 2], 1),
            Ok(None)
        );
    }
    let negate = step(Axis::Row, Op::Negate { line: 0 });
    assert_eq!(
        verify_smith_log(matrix(1, 1, &[i128::MIN]), &[1], &[negate], &mut [0], 1),
        Err(Error::Lattice(LatticeError::Capacity))
    );
}

#[test]
fn zero_shapes_exact_limits_and_shape_preflight() {
    for (rows, cols) in [(0, 0), (0, 2), (2, 0)] {
        let a = matrix(rows, cols, &[]);
        assert_eq!(
            construct_smith_log(a, &mut [], &mut [], &mut [], 0)
                .unwrap()
                .steps,
            0
        );
        assert_eq!(
            construct_hermite_log(a, &mut [], &mut [], 0).unwrap().steps,
            0
        );
        assert_eq!(verify_smith_log(a, &[], &[], &mut [], 0), Ok(Some(0)));
        assert_eq!(verify_hermite_log(a, a, &[], &mut [], 0), Ok(Some(0)));
    }
    let a = matrix(1, 1, &[-2]);
    let mut scratch = [88];
    let mut log = [TransformStep::PADDING];
    assert_eq!(
        construct_smith_log(a, &mut [], &mut scratch, &mut log, 1),
        Err(Error::Lattice(LatticeError::DimensionMismatch))
    );
    assert_eq!(scratch, [88]);
    assert_eq!(
        verify_smith_log(a, &[2], &log, &mut scratch, 0),
        Err(Error::WorkLimit)
    );
    assert_eq!(scratch, [88]);
    assert_eq!(
        construct_hermite_log(a, &mut scratch, &mut log, 0),
        Err(Error::WorkLimit)
    );
    assert_eq!(
        construct_hermite_log(a, &mut scratch, &mut [], 1),
        Err(Error::Lattice(LatticeError::Capacity))
    );
    let summary = construct_hermite_log(a, &mut scratch, &mut log, 1).unwrap();
    assert_eq!((summary.rank, summary.steps), (1, 1));
    assert_eq!(log[0], step(Axis::Row, Op::Negate { line: 0 }));
}

#[test]
fn compact_form_can_fit_when_the_dense_transform_exceeds_i128() {
    let a = matrix(1, 2, &[1, i128::MIN]);
    let mut log = [TransformStep::PADDING];
    let mut scratch = [0; 2];
    let mut diagonal = [0];
    let summary = construct_smith_log(a, &mut diagonal, &mut scratch, &mut log, 1).unwrap();
    assert_eq!((summary.rank, summary.steps), (1, 1));
    assert_eq!(diagonal, [1]);
    assert_eq!(
        verify_smith_log(a, &diagonal, &log, &mut scratch, 1),
        Ok(Some(1))
    );
    let out = SmithOutput {
        left: TransformOutput {
            forward: &mut [0],
            inverse: &mut [0],
        },
        right: TransformOutput {
            forward: &mut [0; 4],
            inverse: &mut [0; 4],
        },
        diagonal: &mut diagonal,
    };
    assert_eq!(
        construct_smith(a, out, &mut scratch, 1),
        Err(Error::Lattice(LatticeError::Capacity))
    );
}
