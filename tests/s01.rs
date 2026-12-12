use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{CongruenceCertificate, CongruenceOutput, PivotBlock},
    metric::{prepare_metric, PreparedMetric},
    residual_iteration::{
        certify_step_bound, check_iterate_transition, kernel_residual_floor,
        prepare_metric_adjoint, residual_step, residual_step_with_limit, verify_residual_trace,
        IteratedResidual, ResidualError, ResidualMap, ResidualWorkspace, StepRecord, StepSize,
        TraceBound,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(field: &str) -> Vec<Q> {
    field.split(',').map(q).collect()
}

struct MetricBuffers {
    lower: [Q; 4],
    pivots: [PivotBlock; 2],
    perm: [usize; 2],
}

impl MetricBuffers {
    fn new() -> Self {
        Self {
            lower: [Q::ZERO; 4],
            pivots: [PivotBlock::Zero; 2],
            perm: [0; 2],
        }
    }

    fn factor<'a>(&'a mut self, a: Matrix<'a>) -> PreparedMetric<'a> {
        let n = a.rows();
        prepare_metric(
            a,
            CongruenceOutput {
                permutation: &mut self.perm[..n],
                lower: &mut self.lower[..n * n],
                pivots: &mut self.pivots[..n],
            },
            RankWorkspace {
                integers: &mut [0; 4],
                indices: &mut [0; 4],
                rationals: &mut [Q::ZERO; 4],
            },
        )
        .unwrap()
    }
}

struct Workspace {
    values: [[Q; 2]; 5],
}

impl Workspace {
    fn new() -> Self {
        Self {
            values: [[Q::ZERO; 2]; 5],
        }
    }
    fn borrow(&mut self) -> ResidualWorkspace<'_> {
        let [weighted_residual, transpose_rhs, direction, image, solve] = &mut self.values;
        ResidualWorkspace {
            weighted_residual,
            transpose_rhs,
            direction,
            image,
            solve,
        }
    }
}

fn adaptive_two_metrics(
    a: Matrix<'_>,
    x: PreparedMetric<'_>,
    y: PreparedMetric<'_>,
    e: &[Q],
    out: &mut [Q],
) -> StepRecord {
    let map = prepare_metric_adjoint(a, x, y).unwrap();
    residual_step(&map, e, StepSize::Adaptive, out, Workspace::new().borrow())
        .unwrap()
        .unwrap()
}

#[test]
fn s01_actual_nondiagonal_metric_steps() {
    let gx = values("2,1,1,3");
    let gy = values("4,-1,-1,2");
    let mut x = MetricBuffers::new();
    let mut y = MetricBuffers::new();
    let x = x.factor(Matrix::new(2, 2, &gx).unwrap());
    let y = y.factor(Matrix::new(2, 2, &gy).unwrap());
    for line in include_str!("data/s01.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [id, a, residual, expected, step, descent] = fields.as_slice() else {
            panic!("bad S01 fixture");
        };
        let a = values(a);
        let mut out = [Q::ZERO; 2];
        let record = adaptive_two_metrics(
            Matrix::new(2, 2, &a).unwrap(),
            x,
            y,
            &values(residual),
            &mut out,
        );
        assert_eq!(out.as_slice(), values(expected), "{id}");
        assert_eq!((record.step, record.descent), (q(step), q(descent)), "{id}");
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}

fn fixed(map: &ResidualMap<'_>, h: Q, out: &mut [Q]) -> Option<StepRecord> {
    residual_step(
        map,
        &[Q::ONE],
        StepSize::Fixed(h),
        out,
        Workspace::new().borrow(),
    )
    .unwrap()
}

#[test]
fn s01_fixed_limit_and_zero_step_distinctions() {
    let mut metric = MetricBuffers::new();
    let metric = metric.factor(Matrix::new(1, 1, &[Q::ONE]).unwrap());
    let entries = [q("2")];
    let map = prepare_metric_adjoint(Matrix::new(1, 1, &entries).unwrap(), metric, metric).unwrap();
    let mut out = [q("9")];
    assert!(fixed(&map, Q::ONE, &mut out).is_none());
    assert_eq!(out, [q("9")]);
    let zero = fixed(&map, Q::ZERO, &mut out).unwrap();
    assert!(!zero.stationary);
    assert_eq!(zero.descent, Q::ZERO);
    let at_limit = fixed(&map, q("1/2"), &mut out).unwrap();
    assert_eq!(out, [q("-1")]);
    assert_eq!(at_limit.descent, Q::ZERO);
    let certificate = CongruenceCertificate {
        permutation: &[0],
        lower: &[Q::ONE],
        pivots: &[PivotBlock::Zero],
    };
    let limit = certify_step_bound(
        &map,
        q("4"),
        &mut [Q::ZERO],
        &mut [Q::ZERO],
        certificate,
        RankWorkspace {
            integers: &mut [0],
            indices: &mut [0; 2],
            rationals: &mut [Q::ZERO],
        },
    )
    .unwrap()
    .unwrap();
    let check = residual_step_with_limit(
        &limit,
        &[Q::ONE],
        q("1/2"),
        &mut out,
        Workspace::new().borrow(),
    );
    assert_eq!(check, Ok(Some(at_limit)));
    assert_eq!(
        residual_step_with_limit(
            &limit,
            &[Q::ONE],
            Q::ONE,
            &mut out,
            Workspace::new().borrow()
        ),
        Ok(None)
    );
}

#[test]
fn trace_validates_shape_before_the_initial_quadratic_even_without_steps() {
    let identity = Matrix::new(1, 1, &[Q::ONE]).unwrap();
    let mut buffer = MetricBuffers::new();
    let metric = buffer.factor(identity);
    let map = prepare_metric_adjoint(identity, metric, metric).unwrap();
    let replay = |initial: Q, steps: &[StepSize], states: &[&[Q]]| {
        verify_residual_trace(
            &map,
            &[initial],
            steps,
            states,
            1,
            &mut [Q::ZERO],
            Workspace::new().borrow(),
        )
    };
    assert_eq!(
        replay(q("-3/2"), &[], &[]),
        Ok(Some(TraceBound {
            accumulated_descent: Q::ZERO,
            final_squared_norm: q("9/4")
        }))
    );
    let huge = Q::from_i128(i128::MIN);
    assert_eq!(
        replay(huge, &[], &[]),
        Err(ResidualError::Arithmetic(WideError::Overflow))
    );
    assert_eq!(
        replay(huge, &[StepSize::Adaptive], &[&[]]),
        Err(ResidualError::Arithmetic(WideError::DimensionMismatch))
    );
}

#[test]
fn s01_trace_obstruction_and_actual_iterate() {
    let identity = [Q::ONE, Q::ZERO, Q::ZERO, Q::ONE];
    let operator = [Q::ONE, Q::ZERO, Q::ZERO, Q::ZERO];
    let mut metric = MetricBuffers::new();
    let metric = metric.factor(Matrix::new(2, 2, &identity).unwrap());
    let map =
        prepare_metric_adjoint(Matrix::new(2, 2, &operator).unwrap(), metric, metric).unwrap();
    let e0 = [Q::ONE, q("4")];
    let eb = [Q::ZERO, q("4")];
    let blind = [Q::ZERO, Q::ONE];
    let floor =
        kernel_residual_floor(&map, &e0, &blind, &mut [Q::ZERO; 2], &mut [Q::ZERO; 2]).unwrap();
    assert_eq!(floor, Some(q("16")));
    assert_eq!(
        kernel_residual_floor(&map, &e0, &e0, &mut [Q::ZERO; 2], &mut [Q::ZERO; 2]),
        Ok(None)
    );
    let steps = [StepSize::Adaptive; 2];
    let result = verify_residual_trace(
        &map,
        &e0,
        &steps,
        &[&eb, &eb],
        2,
        &mut [Q::ZERO; 2],
        Workspace::new().borrow(),
    )
    .unwrap()
    .unwrap();
    assert_eq!(
        (result.accumulated_descent, result.final_squared_norm),
        (Q::ONE, q("16"))
    );
    assert!(verify_residual_trace(
        &map,
        &e0,
        &steps,
        &[&eb, &e0],
        2,
        &mut [Q::ZERO; 2],
        Workspace::new().borrow()
    )
    .unwrap()
    .is_none());
    assert!(verify_residual_trace(
        &map,
        &e0,
        &steps,
        &[&eb, &eb],
        1,
        &mut [Q::ZERO; 2],
        Workspace::new().borrow()
    )
    .is_err());
    let x = [Q::ONE, q("7")];
    let v = [Q::ZERO; 2];
    let stationary = IteratedResidual {
        iterate: &x,
        residual: &eb,
    };
    assert!(check_iterate_transition(
        &map,
        &e0,
        stationary,
        stationary,
        &v,
        Q::ONE,
        Workspace::new().borrow()
    )
    .unwrap());
    assert!(!check_iterate_transition(
        &map,
        &e0,
        stationary,
        stationary,
        &e0,
        Q::ONE,
        Workspace::new().borrow()
    )
    .unwrap());
    assert_ne!(stationary.residual, [Q::ZERO; 2]);
}

#[test]
fn s01_zero_step_and_bad_certificate_shape_precede_unused_work() {
    use riemann_encabulator::{
        inertia::{CongruenceRejection, InertiaError},
        residual_iteration::ResidualError,
    };

    let mut metric = MetricBuffers::new();
    let metric = metric.factor(Matrix::new(1, 1, &[Q::ONE]).unwrap());
    let a = [Q::from_i128(1_i128 << 63)];
    let map = prepare_metric_adjoint(Matrix::new(1, 1, &a).unwrap(), metric, metric).unwrap();
    let mut unchanged = [Q::ZERO];
    let record = fixed(&map, Q::ZERO, &mut unchanged).unwrap();
    assert_eq!(unchanged, [Q::ONE]);
    assert_eq!(
        (
            record.before,
            record.after,
            record.descent,
            record.stationary
        ),
        (Q::ONE, Q::ONE, Q::ZERO, false)
    );
    let wrong = CongruenceCertificate {
        permutation: &[],
        lower: &[],
        pivots: &[],
    };
    let mut form = [q("99")];
    let mut image = form;
    let verdict = certify_step_bound(
        &map,
        Q::ONE,
        &mut form,
        &mut image,
        wrong,
        RankWorkspace {
            integers: &mut [],
            indices: &mut [],
            rationals: &mut [],
        },
    );
    assert!(matches!(
        verdict,
        Err(ResidualError::Inertia(InertiaError::Rejected(
            CongruenceRejection::Shape
        )))
    ));
    assert_eq!((form, image), ([q("99")], [q("99")]));
}
