use riemann_encabulator::{
    laurent::{
        add_into, affine_step_into, cauchy_coefficient_bound, coefficient_survives, invert_into,
        multiply_into, subtract_into, word_leading, AffineLedger, CircleErrors, Laurent,
        LaurentError, Valuation,
    },
    wide::{Rational128 as Q, WideError},
};

fn q(input: &str) -> Q {
    let (n, d) = input.split_once('/').unwrap_or((input, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn values(input: &str) -> Vec<Q> {
    if input == "-" {
        Vec::new()
    } else {
        input.split(',').map(q).collect()
    }
}

struct Series {
    lower: i64,
    exact: bool,
    data: Vec<Q>,
}

impl Series {
    fn parse(input: &str) -> Self {
        let (lower, tail) = input.split_once(':').unwrap();
        let (exact, coefficients) = tail.split_once(':').unwrap();
        let exact = match exact {
            "E" => true,
            "T" => false,
            _ => panic!("unexpected precision marker"),
        };
        Self {
            lower: lower.parse().unwrap(),
            exact,
            data: values(coefficients),
        }
    }

    fn view(&self) -> Laurent<'_> {
        if self.exact {
            Laurent::exact(self.lower, &self.data).unwrap()
        } else {
            Laurent::truncated(self.lower, &self.data).unwrap()
        }
    }
}

fn check(view: Laurent<'_>, start: &str, expected: &str, key: &str) {
    let start: i64 = start.parse().unwrap();
    for (offset, value) in values(expected).into_iter().enumerate() {
        let index = start + i64::try_from(offset).unwrap();
        assert_eq!(view.coefficient(index), Ok(value), "{key} at {index}");
    }
}

#[test]
fn x05_fraction_polynomials() {
    for line in include_str!("data/x05.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let key = fields[0];
        let mut out = [q("91"); 48];
        match &fields[1..] {
            [kind @ ("A" | "S" | "M"), left, right, cutoff, start, expected] => {
                let left = Series::parse(left);
                let right = Series::parse(right);
                let cutoff = cutoff.parse().unwrap();
                let operation = match *kind {
                    "A" => add_into,
                    "S" => subtract_into,
                    _ => multiply_into,
                };
                let result = operation(left.view(), right.view(), cutoff, &mut out)
                    .unwrap_or_else(|error| panic!("{key}: {error}"));
                check(result, start, expected, key);
            }
            ["H", input, shift, cutoff, start, expected] => {
                let input = Series::parse(input);
                let shift = shift.parse().unwrap();
                let result = input.view().shifted(shift).unwrap();
                assert_eq!(result.lower(), input.lower + shift, "{key}");
                assert_eq!(
                    result.known_below(),
                    (!input.exact).then(|| cutoff.parse().unwrap()),
                    "{key}"
                );
                check(result, start, expected, key);
            }
            ["I", input, cutoff, start, expected] => {
                let input = Series::parse(input);
                let result = invert_into(input.view(), cutoff.parse().unwrap(), &mut out)
                    .unwrap_or_else(|error| panic!("{key}: {error}"));
                check(result, start, expected, key);
            }
            ["F", raw, correction, factor, translation, cutoff, start, raw_expected, correction_expected, corrected_expected] =>
            {
                let [raw, correction, factor, translation] =
                    [raw, correction, factor, translation].map(|text| Series::parse(text));
                let cutoff = cutoff.parse().unwrap();
                let mut raw_data = out;
                let mut correction_data = out;
                let result = affine_step_into(
                    AffineLedger::new(raw.view(), correction.view()),
                    factor.view(),
                    translation.view(),
                    cutoff,
                    &mut raw_data,
                    &mut correction_data,
                )
                .unwrap_or_else(|error| panic!("{key}: {error}"));
                check(result.raw(), start, raw_expected, key);
                check(result.correction(), start, correction_expected, key);
                let corrected = result.corrected_into(cutoff, &mut out).unwrap();
                check(corrected, start, corrected_expected, key);
            }
            ["W", m, p, origin, completion, word, order, coefficient, derivative] => {
                let leading = word_leading(
                    m.parse().unwrap(),
                    p.parse().unwrap(),
                    q(origin),
                    q(completion),
                    q(word),
                )
                .unwrap();
                assert_eq!(leading.order(), order.parse::<i64>().unwrap(), "{key}");
                assert_eq!(leading.coefficient(), q(coefficient), "{key}");
                assert_eq!(
                    leading.residue_or_ordinary_derivative(),
                    Ok(q(derivative)),
                    "{key}"
                );
            }
            ["C", index, radius, raw, correction, recovery, expected] => {
                let errors = CircleErrors {
                    raw: q(raw),
                    correction: q(correction),
                    recovery: q(recovery),
                };
                assert_eq!(
                    cauchy_coefficient_bound(index.parse().unwrap(), q(radius), errors),
                    Ok(q(expected)),
                    "{key}"
                );
            }
            _ => panic!("unknown X05 fixture {key}"),
        }
        println!("RUST_REFERENCE_CASE {key}: PASS");
    }
}

#[test]
fn negative_products_and_inverse_lose_absolute_precision() {
    let f = Laurent::truncated(0, &[Q::ONE, Q::ZERO]).unwrap();
    let g = Laurent::exact(-2, &[Q::ONE]).unwrap();
    let mut out = [q("8"); 3];
    let product = multiply_into(f, g, 0, &mut out).unwrap();
    assert_eq!(product.lower(), -2);
    assert_eq!(product.known_below(), Some(0));
    assert_eq!(product.coefficients(), &[Q::ONE, Q::ZERO]);
    assert_eq!(
        product.coefficient(0),
        Err(LaurentError::InsufficientPrecision)
    );
    assert_eq!(out[2], q("8"));
    assert_eq!(
        multiply_into(f, g, 1, &mut out),
        Err(LaurentError::InsufficientPrecision)
    );

    let input = Laurent::truncated(2, &[Q::ONE, Q::ONE]).unwrap();
    let inverse = invert_into(input, 0, &mut out).unwrap();
    assert_eq!(inverse.lower(), -2);
    assert_eq!(inverse.known_below(), Some(0));
    assert_eq!(inverse.coefficients(), &[Q::ONE, q("-1")]);
    assert_eq!(
        invert_into(input, 1, &mut out),
        Err(LaurentError::InsufficientPrecision)
    );

    let shifted = input.shifted(-5).unwrap();
    assert_eq!(shifted.lower(), -3);
    assert_eq!(shifted.known_below(), Some(-1));
    assert_eq!(
        shifted.coefficient(-1),
        Err(LaurentError::InsufficientPrecision)
    );
}

#[test]
fn zero_prefix_and_exact_zero_are_distinct() {
    let truncated = Laurent::truncated(-2, &[Q::ZERO, Q::ZERO]).unwrap();
    let exact = Laurent::exact(-2, &[Q::ZERO, Q::ZERO]).unwrap();
    let empty = Laurent::truncated(4, &[]).unwrap();
    assert_eq!(truncated.valuation(), Valuation::AtLeast(0));
    assert_eq!(empty.valuation(), Valuation::AtLeast(4));
    assert_eq!(exact.valuation(), Valuation::Zero);
    assert_eq!(
        truncated.coefficient(0),
        Err(LaurentError::InsufficientPrecision)
    );
    assert_eq!(exact.coefficient(i64::MAX), Ok(Q::ZERO));
    assert_eq!(
        invert_into(truncated, 0, &mut []),
        Err(LaurentError::LeadingCoefficientUnknown)
    );
    assert_eq!(
        invert_into(exact, 0, &mut []),
        Err(LaurentError::ZeroSeries)
    );

    let zero = multiply_into(exact, truncated, 3, &mut []).unwrap();
    assert_eq!(zero.known_below(), None);
    assert_eq!(zero.valuation(), Valuation::Zero);
    let unknown_product = multiply_into(empty, truncated, 4, &mut []).unwrap();
    assert_eq!(unknown_product.valuation(), Valuation::AtLeast(4));
    assert_eq!(
        multiply_into(empty, truncated, 5, &mut []),
        Err(LaurentError::InsufficientPrecision)
    );

    let a_data = [q("4"), Q::ONE];
    let a = Laurent::truncated(-1, &a_data).unwrap();
    let b_data = [q("4"), Q::ZERO];
    let b = Laurent::truncated(-1, &b_data).unwrap();
    let mut out = [Q::ZERO; 2];
    let difference = subtract_into(a, b, 1, &mut out).unwrap();
    assert_eq!(difference.valuation(), Valuation::Exact(0));
    assert_eq!(difference.known_below(), Some(1));
    let canceled = subtract_into(a, a, 1, &mut out).unwrap();
    assert_eq!(canceled.valuation(), Valuation::AtLeast(1));
}

#[test]
fn exact_monomial_and_signed_overflow() {
    let monomial_data = [q("2"), Q::ZERO];
    let monomial = Laurent::exact(-2, &monomial_data).unwrap();
    let mut out = [Q::ZERO; 1];
    let inverse = invert_into(monomial, 3, &mut out).unwrap();
    assert_eq!(inverse.known_below(), None);
    assert_eq!(inverse.valuation(), Valuation::Exact(2));
    assert_eq!(inverse.coefficient(2), Ok(q("1/2")));
    assert_eq!(inverse.coefficient(3), Ok(Q::ZERO));

    assert_eq!(
        Laurent::exact(i64::MAX, &[Q::ONE]),
        Err(LaurentError::ExponentOverflow)
    );
    let bottom = Laurent::exact(i64::MIN, &[Q::ONE]).unwrap();
    let minus_one = Laurent::exact(-1, &[Q::ONE]).unwrap();
    assert_eq!(bottom.shifted(-1), Err(LaurentError::ExponentOverflow));
    assert_eq!(bottom.shifted(i64::MAX).unwrap().lower(), -1);
    assert_eq!(
        invert_into(bottom, 1, &mut out),
        Err(LaurentError::ExponentOverflow)
    );
    assert_eq!(
        multiply_into(bottom, minus_one, 0, &mut out),
        Err(LaurentError::ExponentOverflow)
    );

    let upper = Laurent::truncated(i64::MAX - 1, &[Q::ONE]).unwrap();
    assert_eq!(upper.shifted(1), Err(LaurentError::ExponentOverflow));
}

#[test]
fn affine_order_carries_the_full_correction() {
    let raw = [q("3"), q("4")];
    let correction = [Q::ONE, Q::ONE];
    let ledger = AffineLedger::new(
        Laurent::exact(-1, &raw).unwrap(),
        Laurent::exact(-1, &correction).unwrap(),
    );
    let factor = Laurent::exact(1, &[Q::ONE]).unwrap();
    let first_translation = [q("5")];
    let translation = Laurent::exact(-1, &first_translation).unwrap();
    let mut first_raw = [Q::ZERO; 3];
    let mut first_correction = [Q::ZERO; 3];
    let step = affine_step_into(
        ledger,
        factor,
        translation,
        2,
        &mut first_raw,
        &mut first_correction,
    )
    .unwrap();
    assert_eq!(step.correction().coefficient(-1), Ok(q("5")));

    let second_factor = [q("2"), q("-1")];
    let second_translation = [q("-1")];
    let factor = Laurent::exact(0, &second_factor).unwrap();
    let translation = Laurent::exact(0, &second_translation).unwrap();
    let mut second_raw = [Q::ZERO; 4];
    let mut second_correction = [Q::ZERO; 4];
    let next = affine_step_into(
        step,
        factor,
        translation,
        3,
        &mut second_raw,
        &mut second_correction,
    )
    .unwrap();
    assert_eq!(
        next.raw().coefficients(),
        &[q("10"), Q::ZERO, q("5"), q("-4")]
    );
    assert_eq!(
        next.correction().coefficients(),
        &[q("10"), q("-4"), Q::ONE, q("-1")]
    );
    let mut out = [Q::ZERO; 4];
    let corrected = next.corrected_into(3, &mut out).unwrap();
    assert_eq!(corrected.valuation(), Valuation::Exact(0));
    assert_eq!(
        corrected.coefficients(),
        &[Q::ZERO, q("4"), q("4"), q("-3")]
    );
}

#[test]
fn preflight_preserves_affine_buffers_and_arithmetic_failure_has_no_ledger() {
    let value = [Q::ONE];
    let ledger = AffineLedger::new(
        Laurent::exact(0, &value).unwrap(),
        Laurent::exact(-1, &value).unwrap(),
    );
    let factor = Laurent::exact(0, &value).unwrap();
    let zero = Laurent::exact(0, &[]).unwrap();
    let mut raw_out = [q("5")];
    let mut short_correction = [q("5")];
    assert_eq!(
        affine_step_into(ledger, factor, zero, 1, &mut raw_out, &mut short_correction),
        Err(LaurentError::DimensionMismatch)
    );
    assert_eq!(raw_out, [q("5")]);
    assert_eq!(short_correction, [q("5")]);

    let huge = [Q::from_i128(i128::MAX)];
    let huge = Laurent::exact(0, &huge).unwrap();
    assert_eq!(
        add_into(factor, huge, 1, &mut raw_out),
        Err(LaurentError::Arithmetic(WideError::Overflow))
    );
    let mut correction = [Q::ZERO; 2];
    assert_eq!(
        affine_step_into(ledger, huge, factor, 1, &mut raw_out, &mut correction),
        Err(LaurentError::Arithmetic(WideError::Overflow))
    );
}

#[test]
fn cauchy_requires_full_budgets_and_strict_survival() {
    let errors = CircleErrors {
        raw: q("1/2"),
        correction: q("1/4"),
        recovery: q("1/4"),
    };
    assert_eq!(cauchy_coefficient_bound(-2, q("2"), errors), Ok(q("4")));
    assert_eq!(cauchy_coefficient_bound(2, q("2"), errors), Ok(q("1/4")));
    assert_eq!(
        cauchy_coefficient_bound(i64::MIN, Q::ONE, errors),
        Ok(Q::ONE)
    );
    assert_eq!(
        cauchy_coefficient_bound(0, Q::ZERO, errors),
        Err(LaurentError::InvalidDomain)
    );
    let negative = CircleErrors {
        recovery: q("-1"),
        ..errors
    };
    assert_eq!(
        cauchy_coefficient_bound(0, Q::ONE, negative),
        Err(LaurentError::InvalidDomain)
    );
    assert_eq!(coefficient_survives(q("4"), q("4")), Ok(false));
    assert_eq!(coefficient_survives(q("9/2"), q("4")), Ok(true));
    assert_eq!(
        coefficient_survives(Q::ZERO, q("-1")),
        Err(LaurentError::InvalidDomain)
    );
}

#[test]
fn word_leading_requires_exact_nonzero_unit_premises() {
    assert_eq!(
        word_leading(3, 0, q("2"), q("3"), q("5")).unwrap().order(),
        -1
    );
    assert_eq!(
        word_leading(3, 0, q("2"), q("3"), q("5"))
            .unwrap()
            .residue_or_ordinary_derivative(),
        Ok(q("10"))
    );
    assert_eq!(
        word_leading(3, 2, q("2"), q("3"), q("5"))
            .unwrap()
            .residue_or_ordinary_derivative(),
        Ok(q("10800"))
    );
    assert_eq!(
        word_leading(0, 3, Q::ONE, Q::ONE, Q::ONE),
        Err(LaurentError::InvalidDomain)
    );
    assert_eq!(
        word_leading(1, 0, Q::ZERO, Q::ONE, Q::ONE),
        Err(LaurentError::InvalidDomain)
    );
    assert_eq!(
        word_leading(u64::MAX, u64::MAX, Q::ONE, Q::ONE, Q::ONE),
        Err(LaurentError::ExponentOverflow)
    );
}

#[test]
fn the_circle_budget_needs_a_pole_free_punctured_region() {
    let errors = CircleErrors {
        raw: q("1/2"),
        correction: Q::ZERO,
        recovery: Q::ZERO,
    };
    let estimate = cauchy_coefficient_bound(0, Q::ONE, errors).unwrap();
    // For f=1, g=1-1/(1-3z), |g-f| <= 1/2 on |z|=1. The pole
    // at 1/3 invalidates the domain premise. Recover g(0) from its local series.
    let denominator = [Q::ONE, q("-3")];
    let mut inverse = [Q::ZERO; 2];
    let inverse = invert_into(Laurent::exact(0, &denominator).unwrap(), 2, &mut inverse).unwrap();
    let actual_error = inverse.coefficient(0).unwrap();
    assert_eq!(actual_error, Q::ONE);
    assert!(actual_error > estimate);
    assert_eq!(coefficient_survives(Q::ONE, estimate), Ok(true));
    assert_eq!(coefficient_survives(Q::ONE, actual_error), Ok(false));

    // The pair 1/z and 3/(2z) has only a central pole. At radius 2
    // the uniform error is 1/4, bounding the residue difference by 1/2.
    let residue = cauchy_coefficient_bound(
        -1,
        q("2"),
        CircleErrors {
            raw: q("1/4"),
            ..errors
        },
    )
    .unwrap();
    assert_eq!(residue, q("1/2"));
    assert_eq!(coefficient_survives(Q::ONE, residue), Ok(true));
    assert_eq!(coefficient_survives(residue, residue), Ok(false));
}
