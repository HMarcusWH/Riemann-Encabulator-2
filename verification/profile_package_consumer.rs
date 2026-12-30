use analytic_core::{minimum_rank, psd_budget, signed_comb_feasible, trace_rank, Rational};
use riemann_encabulator_arbitrary_precision::Arithmetic;
use riemann_encabulator_exact_complex::{GaussianRational, Rational128 as Q};
use riemann_encabulator_finite_combinatorics::threshold_determinant;
use riemann_encabulator_integer_lattice::{
    construct_smith_log, verify_smith, verify_smith_log, IntegerMatrix, SmithCertificate,
    TransformStep,
};
use riemann_encabulator_multivariate::sparse::{evaluate_at, Limits, Polynomial, Term};
use riemann_encabulator_validated_real::{
    replay_euler_maclaurin, replay_literal_ramp, Interval, EULER_MACLAURIN_PREFIX,
    LITERAL_RAMP_PREFIX,
};

fn synthetic_boundary_checks(arithmetic: Arithmetic) {
    use riemann_encabulator_arbitrary_precision::{
        ArithmeticError::{Capacity, DivisionByZero, InvalidInteger},
        MeteredArithmeticError::{Arithmetic as Charged, WorkLimitExceeded},
    };

    // Construct the two adjacent magnitudes independently of checked arithmetic.
    let bits = arithmetic.max_bits();
    let one = arithmetic.parse_integer("1").unwrap();
    let over = &one << bits;
    let max = &over - &one;
    assert_eq!(arithmetic.parse_integer(&max.to_string()), Ok(max.clone()));
    let negative = arithmetic.parse_integer(&format!("-00{max}")).unwrap();
    assert_eq!(negative, -&max);
    assert_eq!(arithmetic.parse_integer(&over.to_string()), Err(Capacity));
    let signed_over = arithmetic.parse_integer(&format!("-{over}")).unwrap_err();
    assert_eq!(signed_over, Capacity);
    let underflow = arithmetic.subtract_integer(&negative, &one).unwrap_err();
    assert_eq!(underflow, Capacity);
    // Even exact cancellation must reject an over-width operand.
    assert_eq!(arithmetic.subtract_integer(&over, &over), Err(Capacity));
    let two = arithmetic.parse_integer("2").unwrap();
    let (quotient, remainder) = arithmetic.div_rem_integer(&negative, &two).unwrap();
    assert_eq!(
        arithmetic.div_rem_integer(&negative, &-&two),
        Ok((-&quotient, remainder.clone()))
    );
    // The product alone may exceed the magnitude budget by one bit.
    // Check this identity with the consumer's unbounded integer operators.
    assert_eq!(&quotient * &two + &remainder, negative);
    assert!(remainder >= 0.into() && remainder < two);
    let even = arithmetic.subtract_integer(&max, &one).unwrap();
    let (exact, rest) = arithmetic.div_rem_integer(&even, &-&two).unwrap();
    assert_eq!(rest, 0.into());
    assert_eq!(arithmetic.multiply_integer(&exact, &-&two).unwrap(), even);

    let reduced = arithmetic.rational(even, (-6).into()).unwrap();
    let zero = arithmetic.rational(0.into(), negative.clone()).unwrap();
    assert_eq!((zero.numer(), zero.denom()), (&0.into(), &one));
    let unit = arithmetic.divide_rational(&reduced, &reduced).unwrap();
    assert_eq!((unit.numer(), unit.denom()), (&one, &one));
    let bad_den = arithmetic.rational(one.clone(), 0.into()).unwrap_err();
    let bad_ratio = arithmetic.rational(over.clone(), over.clone()).unwrap_err();
    assert_eq!(bad_den, DivisionByZero);
    assert_eq!(bad_ratio, Capacity);
    assert_eq!(
        arithmetic.divide_rational(&reduced, &zero),
        Err(DivisionByZero)
    );

    // A refused charge leaves enough work for an exact-length retry.
    let mut meter = arithmetic.with_work_limit(2);
    let refused = meter.parse_integer("+01").unwrap_err();
    assert_eq!(refused, WorkLimitExceeded);
    assert_eq!(meter.remaining_work(), 2);
    assert_eq!(meter.parse_integer("-0"), Ok(0.into()));
    assert_eq!(meter.remaining_work(), 0);
    assert_eq!(meter.add_integer(&one, &one), Err(WorkLimitExceeded));
    assert_eq!(meter.remaining_work(), 0);

    // Calls reaching arithmetic spend their charge even when rejected.
    let mut meter = arithmetic.with_work_limit(2);
    assert_eq!(meter.add_integer(&max, &one), Err(Charged(Capacity)));
    assert_eq!(meter.remaining_work(), 1);
    assert_eq!(
        meter.div_rem_integer(&one, &0.into()),
        Err(Charged(DivisionByZero))
    );
    assert_eq!(meter.remaining_work(), 0);
    // The minimum charge is one, and non-ASCII input costs its UTF-8 bytes.
    for input in ["", "+", "1_0", " 1", "1\0", "\u{0661}"] {
        let mut meter = arithmetic.with_work_limit(input.len().max(1) as u64);
        assert_eq!(meter.parse_integer(input), Err(Charged(InvalidInteger)));
        assert_eq!(meter.remaining_work(), 0);
    }

    eprintln!(
        "SYNTHETIC_BOUNDARY bits={bits} exact_limit=PASS one_bit_over=PASS signed=PASS work_limit=PASS failed_charge=PASS invalid_input=PASS"
    );
    eprintln!(
        "SYNTHETIC_ARITHMETIC bits={bits} min={negative} quotient={quotient} remainder={remainder} exact={exact} fraction={}/{} zero={}/{} signed_over={signed_over:?} underflow={underflow:?} zero_denominator={bad_den:?} oversized_ratio={bad_ratio:?} refused={refused:?}",
        reduced.numer(), reduced.denom(), zero.numer(), zero.denom()
    );
}

/* Public synthetic integer fixtures. No key files, ciphertexts or external input.
 * The wide shared-factor cases deliberately violate independent factor generation.
 * A capped trial-division baseline is intentionally only a toy search. */
fn synthetic_integer_checks() {
    let fixtures: &[(u64, &str, &str, &str, &str)] = &[
        (16, "197", "223", "229", "211"),
        (24, "3593", "3847", "3251", "3319"),
        (32, "55457", "53189", "63331", "55331"),
        (64, "4240784837", "3653673367", "3309289651", "4237822213"),
        (
            128,
            "16759235254928962951",
            "15812304014369412959",
            "18211106260432305161",
            "15504373029938803943",
        ),
        (
            256,
            "318161539344118977769083285032995222877",
            "314252888098532290196114598835019273957",
            "268818672088201464523299959868105075947",
            "319441252696363415475967014267500431939",
        ),
        (
            512,
            "105471473261577590027363385314195075759550655594379720573097966101372031876661",
            "92343224660315545032602950188923894463909516479583587723428687330604108611673",
            "95656293116701323443742530690583914414103298142150485742867770717810373176309",
            "110151118107843911015946200562523208199705118790841698953003617100231426885253",
        ),
    ];
    for &(bits, p, q, r, s) in fixtures {
        let arithmetic = Arithmetic::new(bits).unwrap();
        synthetic_boundary_checks(arithmetic);
        let p = arithmetic.parse_integer(p).unwrap();
        let q = arithmetic.parse_integer(q).unwrap();
        let r = arithmetic.parse_integer(r).unwrap();
        let s = arithmetic.parse_integer(s).unwrap();
        let one = arithmetic.parse_integer("1").unwrap();
        let n = arithmetic.multiply_integer(&p, &q).unwrap();
        let shared = arithmetic.multiply_integer(&p, &r).unwrap();
        let independent = arithmetic.multiply_integer(&r, &s).unwrap();
        assert_eq!(
            (n.bits(), shared.bits(), independent.bits()),
            (bits, bits, bits)
        );
        assert_eq!(
            Arithmetic::new(bits - 1)
                .unwrap()
                .parse_integer(&n.to_string()),
            Err(riemann_encabulator_arbitrary_precision::ArithmeticError::Capacity)
        );

        let mut meter = arithmetic.with_work_limit(3);
        let start = std::time::Instant::now();
        let common = meter.gcd(&n, &shared).unwrap();
        let gcd_wall_ns = start.elapsed().as_nanos();
        assert_eq!(common, p);
        assert!(common > one && common < n);
        let (cofactor, remainder) = meter.div_rem_integer(&n, &common).unwrap();
        assert_eq!(remainder, 0.into());
        assert_eq!(cofactor, q);
        assert_eq!(meter.multiply_integer(&common, &cofactor).unwrap(), n);
        assert_eq!(meter.remaining_work(), 0);
        assert_eq!(arithmetic.gcd(&n, &independent).unwrap(), one);
        assert_ne!(arithmetic.div_rem_integer(&n, &r).unwrap().1, 0.into());

        // Only fixed public inputs. For large widths this small, explicitly
        // capped baseline is a negative control, not a cryptographic solver.
        let cap: u64 = if bits <= 32 { 65_536 } else { 4_096 };
        let mut meter = arithmetic.with_work_limit(cap);
        let start = std::time::Instant::now();
        let mut found = None;
        for i in 2..=cap + 1 {
            let divisor = i.into();
            let (quotient, remainder) = meter.div_rem_integer(&n, &divisor).unwrap();
            if remainder == 0.into() {
                found = Some((divisor, quotient));
                break;
            }
        }
        let baseline_wall_ns = start.elapsed().as_nanos();
        let calls = cap - meter.remaining_work();
        let disposition = if let Some((divisor, quotient)) = found {
            assert!(bits <= 32);
            assert!(divisor > one && divisor < n);
            assert_eq!(&divisor, if p < q { &p } else { &q });
            assert_eq!(arithmetic.multiply_integer(&divisor, &quotient).unwrap(), n);
            "VERIFIED_TOY_FACTOR"
        } else {
            assert!(bits > 32);
            assert_eq!(calls, cap);
            "OPEN_BUDGET_EXHAUSTED"
        };
        // stderr leaves the staged consumer's stable stdout contract intact.
        eprintln!(
            "SYNTHETIC_INTEGER bits={bits} shared_factor=VERIFIED coprime_control=PASS capacity_control=PASS gcd_wall_ns={gcd_wall_ns} baseline={disposition} baseline_calls={calls} baseline_wall_ns={baseline_wall_ns}"
        );
    }
}

fn native_profiles() {
    use riemann_encabulator_arbitrary_precision::linear::{
        parse_rational, product_work, Budget, SparseMatrix,
    };
    use riemann_encabulator_arbitrary_precision::ratio::discover_ratio;
    use riemann_encabulator_finite_combinatorics::mobius::SignedPrefixPlan;

    let q = |text| parse_rational(text, 64).unwrap();
    {
        use riemann_encabulator_arbitrary_precision::divided_power::{check_primitive, primitive};
        let mut meter = Arithmetic::new(64).unwrap().with_work_limit(32);
        let f = [q("0"), q("0"), q("1")];
        let p = primitive(&q("2"), &f, &mut meter).unwrap().unwrap();
        assert_eq!(p, [q("-1/8"), q("-1/4"), q("-1/2")]);
        assert!(check_primitive(&q("2"), &f, &p, &mut meter).unwrap());
        assert!(!check_primitive(&q("3"), &f, &p, &mut meter).unwrap());
    }
    // J = [1 -1] and S = [1 1]^T, so JS = 0 with two products formed and the logical charge kept.
    let j = SparseMatrix::new(1, 2, vec![(0, 0, q("1")), (0, 1, q("-1"))]).unwrap();
    let s = SparseMatrix::new(2, 1, vec![(0, 0, q("1")), (1, 0, q("1"))]).unwrap();
    let mut budget = Budget::new(3);
    let (zero, work) = product_work(&j, &s, &mut budget).unwrap();
    assert!(zero && work.touched == 2 && budget.used() == 3);

    {
        use riemann_encabulator_arbitrary_precision::linear::{
            certify_affine_support, check_affine_support,
        };
        let mut work = Budget::new(100_000);
        let cert = certify_affine_support(&j, &[q("1")], &[0, 1], &mut work).unwrap();
        check_affine_support(&j, &[q("1")], &[0, 1], &cert, &mut work).unwrap();
    }

    {
        use riemann_encabulator_arbitrary_precision::linear::support_trace::{
            check_ordered_trace, reduce_windows, Stage,
        };
        let mut work = Budget::profiled(100_000);
        let stage = Stage {
            relations: &s,
            targets: &s,
            from_previous: None,
            candidate: None,
        };
        let result = reduce_windows(&[stage], true, &mut work);
        assert!(result.aborted.is_none());
        assert_eq!(result.completed[0].residual_dimension(), 0);
        assert!(work.elimination_stats().unwrap().modular_passes > 0);
        let groups = SparseMatrix::new(1, 1, vec![(0, 0, q("1"))]).unwrap();
        let flat = check_ordered_trace(
            &s,
            &[q("1"), q("1")],
            &[0, 1],
            &groups,
            &[q("0"), q("0")],
            &mut work,
        )
        .unwrap();
        assert_eq!(flat, vec![q("1")]);
    }

    let plan = SignedPrefixPlan::new(8, 9, 8).unwrap();
    let mut cells = [0; 8];
    let mut sieve = vec![0; plan.sieve_len()];
    plan.fill(&mut sieve, &mut cells).unwrap();
    assert_eq!(cells[3], 1);

    // Recur on predictions. No held-out observation is used to fit or correct the law.
    assert_eq!(RATIO_INPUTS.lines().count(), 107);
    for (row, line) in RATIO_INPUTS.lines().enumerate() {
        let mut m = Arithmetic::new(16384).unwrap().with_work_limit(1_000_000);
        let mut terms = line.split_ascii_whitespace();
        let train: Vec<_> = terms
            .by_ref()
            .take(32)
            .map(|s| m.parse_integer(s).unwrap())
            .collect();
        let law = discover_ratio(&train, &mut m).unwrap().unwrap();
        let mut value = train[31].clone();
        for n in 31..79 {
            let prediction = law.next(n, &value, &mut m).unwrap();
            assert!(prediction.is_integer());
            value = prediction.to_integer();
            assert_eq!(value.to_string(), terms.next().unwrap(), "row {row}, n={n}");
        }
        assert!(terms.next().is_none());
    }
}

// Only public APIs from the packaged dependencies are in scope.
fn calculus_consumer() {
    use riemann_encabulator_arbitrary_precision::{prime_modes, ramp, secant};
    use riemann_encabulator_validated_real::EulerMaclaurinError;

    use riemann_encabulator_validated_real::{scale, Interval, Rational128 as Fixed};
    let mut window = scale::window(307, 8).unwrap();
    assert_eq!((window.y, window.x, window.cutoff, window.dimension), (94249, 28934443, 17211, 34423));
    assert!(window.contained && window.aperture_ok && window.green_ok);
    scale::review_window(307, 8, &window).unwrap();
    window.dimension -= 1;
    assert_eq!(scale::review_window(307, 8, &window), Err(scale::Error::Mismatch));
    let input = Fixed::from_i128(16);
    let exponent = Fixed::new(3, 4).unwrap();
    let power = scale::power(input, exponent, 16).unwrap();
    assert_eq!(power, Interval::point(Fixed::from_i128(8)));
    scale::review_power(input, exponent, 16, power).unwrap();
    assert_eq!(scale::power(input, exponent, 32), Err(scale::Error::Capacity));
    assert_eq!(scale::power(Fixed::from_i128(-1), exponent, 4), Err(scale::Error::Domain));
    let unit = prime_modes::UNIT;
    let rotor = prime_modes::Event {
        cos: 0,
        sin: unit,
        diagonal: unit,
        mode: unit,
    };
    let modes = prime_modes::sum(&[rotor], 2, 3).unwrap();
    assert_eq!(modes.diagonal, [unit, 0, -unit]);
    assert_eq!(modes.modes, [0, unit, 0]);
    prime_modes::review(&[rotor], 2, 3, &modes).unwrap();
    let mut wrong = modes;
    wrong.diagonal[0] -= 1;
    assert_eq!(prime_modes::review(&[rotor], 2, 3, &wrong),Err(prime_modes::Error::Mismatch));
    assert_eq!(
        prime_modes::sum(&[rotor], 2, 2),
        Err(prime_modes::Error::Budget)
    );

    let logs = ramp::Logs::default();
    let pair = logs.integer(7).unwrap();
    logs.review_integer(7, &pair).unwrap();
    assert_eq!(logs.review_integer(8, &pair), Err(ramp::Error::Mismatch));
    assert_eq!(logs.integer(0), Err(ramp::Error::Domain));
    let events = [(2, 2), (3, 3), (4, 2), (5, 5), (7, 7), (8, 2)];
    let mut energy = ramp::integrate(4, 8, events, 768, 10_000).unwrap();
    ramp::review(4, 8, events, 768, energy.work, &energy).unwrap();
    assert_eq!(energy.cells, 3);
    energy.full.0 += 1;
    assert_eq!(
        ramp::review(4, 8, events, 768, 10_000, &energy),
        Err(ramp::Error::Mismatch)
    );

    let a = Arithmetic::new(256).unwrap();
    let integer = |n: &str| a.parse_integer(n).unwrap();
    let d = ["1", "1", "1"].map(integer);
    let psi = ["-1", "0", "1"].map(integer);
    let v = ["1", "2", "3"].map(integer);
    let mut action = secant::action(&d, &psi, &v, 64, 256, 10_000).unwrap();
    assert_eq!(action.center[0], integer("6") << 64usize);
    secant::review(&d, &psi, &v, 64, 256, action.work, &action).unwrap();
    action.radius[0] += 1;
    assert_eq!(
        secant::review(&d, &psi, &v, 64, 256, 10_000, &action),
        Err(secant::Error::Mismatch)
    );
    assert_eq!(
        secant::action(&d[..2], &psi, &v, 64, 256, 10_000),
        Err(secant::Error::Shape)
    );

    let mut sum = Q::ZERO;
    for n in 1..=7_i128 {
        sum = sum.checked_add(Q::new(1, n.pow(6)).unwrap()).unwrap();
    }
    let mut pin = EULER_MACLAURIN_PREFIX.to_vec();
    pin.push(6);
    for value in [1793, 256, sum.numerator(), sum.denominator()] {
        pin.extend_from_slice(&value.to_be_bytes());
    }
    assert_eq!(
        replay_euler_maclaurin(6, Q::new(1793, 256).unwrap(), &pin, &pin),
        Err(EulerMaclaurinError::EndpointOutOfRange)
    );
}

fn main() {
    calculus_consumer();
    native_profiles();
    mathematical_consumer::replay();
    synthetic_integer_checks();
    let arithmetic = Arithmetic::new(192).unwrap();
    let wide = arithmetic
        .parse_integer("340282366920938463463374607431768211456")
        .unwrap();
    let one = arithmetic.parse_integer("1").unwrap();
    assert_eq!(
        arithmetic.add_integer(&wide, &one).unwrap().to_string(),
        "340282366920938463463374607431768211457"
    );

    let i = GaussianRational::new(Q::ZERO, Q::ONE);
    assert_eq!(
        i.checked_mul(i).unwrap(),
        GaussianRational::new(Q::from_i128(-1), Q::ZERO)
    );

    let x = [Q::from_i128(3), Q::ONE];
    assert_eq!(threshold_determinant(&x, &[Q::ONE, Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&x, &x), Ok(0));

    let matrix = IntegerMatrix::new(1, 1, &[-6]).unwrap();
    let minus = IntegerMatrix::new(1, 1, &[-1]).unwrap();
    let plus = IntegerMatrix::new(1, 1, &[1]).unwrap();
    let cert = SmithCertificate {
        left: minus,
        left_inverse: minus,
        right: plus,
        right_inverse: plus,
        diagonal: &[6],
    };
    let smith = verify_smith(matrix, cert, &mut [0]).unwrap().unwrap();
    assert_eq!(smith.integral_rhs_compatible(&[18]), Ok(true));
    assert_eq!(smith.integral_rhs_compatible(&[2]), Ok(false));
    let extreme = IntegerMatrix::new(1, 2, &[1, i128::MIN]).unwrap();
    let mut diagonal = [0];
    let mut scratch = [0; 2];
    let mut log = [TransformStep::PADDING; 1];
    let compact = construct_smith_log(extreme, &mut diagonal, &mut scratch, &mut log, 1).unwrap();
    assert_eq!((compact.rank, compact.steps, diagonal), (1, 1, [1]));
    assert_eq!(
        verify_smith_log(extreme, &diagonal, &log[..compact.steps], &mut scratch, 1).unwrap(),
        Some(1)
    );

    let limits = Limits {
        degree: 4,
        terms: 8,
        work: 128,
    };
    let terms = [Term {
        exponents: [2, 1],
        coefficient: Q::from_i128(3),
    }];
    let polynomial = Polynomial::new(&terms, limits).unwrap();
    assert_eq!(
        evaluate_at(polynomial, &[Q::from_i128(-2), Q::from_i128(5)], limits),
        Ok(Q::from_i128(60))
    );

    let crossing = Interval::new(Q::from_i128(-2), Q::ONE).unwrap();
    let negative = Interval::new(Q::from_i128(-4), Q::from_i128(-2)).unwrap();
    assert_eq!(
        crossing.checked_mul(negative).unwrap().endpoints(),
        (Q::from_i128(-4), Q::from_i128(8))
    );
    assert_eq!(crossing.checked_reciprocal().unwrap(), None);
    let mut pin = LITERAL_RAMP_PREFIX.to_vec();
    pin.extend_from_slice(&[4, 2, 2, 3, 3, 4, 2]);
    let candidate = pin.clone();
    let ramp = replay_literal_ramp(4, Q::from_i128(4), Q::ZERO, &pin, &candidate).unwrap();
    assert_eq!(ramp.half_autocorrelation, Interval::point(Q::ZERO));
    assert_eq!(ramp.zero_frequency, Interval::point(Q::new(1, 2).unwrap()));
    assert!(ramp.prime_sum.endpoints().0 > Q::new(1, 4).unwrap());
    let mut power_sum = EULER_MACLAURIN_PREFIX.to_vec();
    power_sum.push(2);
    for value in [4i128, 1, 205, 144] {
        power_sum.extend_from_slice(&value.to_be_bytes());
    }
    let em = replay_euler_maclaurin(2, Q::from_i128(4), &power_sum, &power_sum).unwrap();
    assert_eq!(em.partial_sum, Q::new(205, 144).unwrap());
    assert_eq!(em.bernoulli[0], Q::new(-1, 2).unwrap());
    let exact = |n: &str| n.parse::<Rational>().unwrap();
    assert_eq!(
        trace_rank(exact("3"), exact("9"), exact("84"), 1, exact("9")),
        Ok(3)
    );
    assert_eq!(psd_budget(exact("5"), exact("3"), exact("2")), Ok(true));
    assert_eq!(
        psd_budget(
            exact("1/100000000000000000000"),
            exact("1/100000000000000000001"),
            exact("1/50000000000000000000")
        ),
        Ok(true)
    );
    assert!(psd_budget(exact("5"), exact("5"), exact("2")).is_err());
    assert_eq!(signed_comb_feasible(8, 16), Ok(true));
    assert_eq!(signed_comb_feasible(8, 17), Ok(false));
    assert!(signed_comb_feasible(4, 3).is_err());
    assert_eq!(
        minimum_rank(4, 1, exact("3"), exact("12"), exact("84")),
        Ok(Some(3))
    );
    assert_eq!(
        minimum_rank(4, 1, exact("3"), exact("12"), exact("83")),
        Ok(None)
    );
    println!("staged profile and analytic consumers passed");
}
