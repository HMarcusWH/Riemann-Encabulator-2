//! Host-only checked signed i128 rational comparison on the D1 fixtures.

use std::collections::BTreeSet;
use std::num::IntErrorKind;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Operation {
    Input,
    Negate,
    Product,
    Sum,
    Difference,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Failure {
    Capacity(Operation),
    Invalid(&'static str),
}

type Checked<T> = Result<T, Failure>;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Outcome {
    Exact,
    ExactByScalingIdentity(Operation),
    Capacity(Operation),
}

pub struct SmallRow {
    pub id: String,
    pub value: String,
    pub bound: String,
    pub retained_bits: u32,
    pub scratch_bits: u32,
    pub outcome: Outcome,
}

#[derive(Default)]
struct Widths {
    retained: u32,
    scratch: u32,
}

impl Widths {
    fn checked(&mut self, value: Option<i128>, operation: Operation) -> Checked<i128> {
        let value = value.ok_or(Failure::Capacity(operation))?;
        self.observe(value);
        Ok(value)
    }

    fn observe(&mut self, value: i128) {
        self.scratch = self.scratch.max(bits(value));
    }

    fn retain(&mut self, value: Rat) -> Rat {
        self.retained = self.retained.max(bits(value.n)).max(bits(value.d));
        value
    }

    fn row(
        self,
        id: impl Into<String>,
        value: impl ToString,
        bound: impl ToString,
        outcome: Outcome,
    ) -> SmallRow {
        SmallRow {
            id: id.into(),
            value: value.to_string(),
            bound: bound.to_string(),
            retained_bits: self.retained,
            scratch_bits: self.scratch,
            outcome,
        }
    }
}

fn bits(value: i128) -> u32 {
    i128::BITS - value.unsigned_abs().leading_zeros()
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Every second operand is a strictly positive i128. The gcd cannot exceed it.
fn denominator_gcd(a: i128, d: i128, widths: &mut Widths) -> i128 {
    let common = gcd(a.unsigned_abs(), d as u128) as i128;
    widths.observe(common);
    common
}

fn ensure(condition: bool, message: &'static str) -> Checked<()> {
    if condition {
        Ok(())
    } else {
        Err(Failure::Invalid(message))
    }
}

fn integer(text: &str) -> Checked<i128> {
    text.parse::<i128>().map_err(|error| match error.kind() {
        IntErrorKind::PosOverflow | IntErrorKind::NegOverflow => {
            Failure::Capacity(Operation::Input)
        }
        _ => Failure::Invalid("invalid integer"),
    })
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Rat {
    n: i128,
    d: i128,
}

impl Rat {
    const ZERO: Self = Self { n: 0, d: 1 };

    fn reduced(n: i128, d: i128, widths: &mut Widths) -> Checked<Self> {
        ensure(d > 0, "nonpositive denominator")?;
        let common = denominator_gcd(n, d, widths);
        Ok(widths.retain(Self {
            n: n / common,
            d: d / common,
        }))
    }

    fn parse(text: &str, widths: &mut Widths) -> Checked<Self> {
        let (n, d) = text.split_once('/').unwrap_or((text, "1"));
        let value = Self::reduced(integer(n)?, integer(d)?, widths)?;
        ensure(value.to_string() == text, "noncanonical rational")?;
        Ok(value)
    }

    fn add_sub(self, other: Self, subtract: bool, widths: &mut Widths) -> Checked<Self> {
        let common = denominator_gcd(self.d, other.d, widths);
        let lhs_scale = other.d / common;
        let rhs_scale = self.d / common;
        let lhs = widths.checked(self.n.checked_mul(lhs_scale), Operation::Product)?;
        let rhs = widths.checked(other.n.checked_mul(rhs_scale), Operation::Product)?;
        let sum = if subtract {
            widths.checked(lhs.checked_sub(rhs), Operation::Difference)?
        } else {
            widths.checked(lhs.checked_add(rhs), Operation::Sum)?
        };
        let remaining_factor = denominator_gcd(sum, common, widths);
        let denominator = widths.checked(
            rhs_scale.checked_mul(other.d / remaining_factor),
            Operation::Product,
        )?;
        Ok(widths.retain(Self {
            n: sum / remaining_factor,
            d: denominator,
        }))
    }

    fn mul(self, other: Self, widths: &mut Widths) -> Checked<Self> {
        let lhs_common = denominator_gcd(self.n, other.d, widths);
        let rhs_common = denominator_gcd(other.n, self.d, widths);
        let numerator = widths.checked(
            (self.n / lhs_common).checked_mul(other.n / rhs_common),
            Operation::Product,
        )?;
        let denominator = widths.checked(
            (self.d / rhs_common).checked_mul(other.d / lhs_common),
            Operation::Product,
        )?;
        Ok(widths.retain(Self {
            n: numerator,
            d: denominator,
        }))
    }

    fn strict_less(self, other: Self, widths: &mut Widths) -> Checked<bool> {
        ensure(self.n >= 0 && other.n >= 0, "negative squared quantity")?;
        let left = self.n.checked_mul(other.d);
        let right = other.n.checked_mul(self.d);
        for value in [left, right].into_iter().flatten() {
            widths.observe(value);
        }
        Ok(match (left, right) {
            (Some(left), Some(right)) => left < right,
            (Some(_), None) => true,
            (None, Some(_)) => false,
            (None, None) => less_by_quotients(self, other),
        })
    }
}

fn less_by_quotients(mut lhs: Rat, mut rhs: Rat) -> bool {
    let mut reversed = false;
    loop {
        let lhs_whole = lhs.n / lhs.d;
        let rhs_whole = rhs.n / rhs.d;
        if lhs_whole != rhs_whole {
            return (lhs_whole < rhs_whole) ^ reversed;
        }
        let lhs_remainder = lhs.n % lhs.d;
        let rhs_remainder = rhs.n % rhs.d;
        if lhs_remainder == 0 || rhs_remainder == 0 {
            return lhs_remainder != rhs_remainder && ((lhs_remainder == 0) ^ reversed);
        }
        lhs = Rat {
            n: lhs.d,
            d: lhs_remainder,
        };
        rhs = Rat {
            n: rhs.d,
            d: rhs_remainder,
        };
        reversed = !reversed;
    }
}

impl std::fmt::Display for Rat {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        if self.d == 1 {
            write!(out, "{}", self.n)
        } else {
            write!(out, "{}/{}", self.n, self.d)
        }
    }
}

fn squared_residual(
    order: usize,
    factor_cols: usize,
    a: impl Fn(usize, usize) -> Rat,
    r: impl Fn(usize, usize) -> Rat,
    tau: Rat,
    widths: &mut Widths,
) -> Checked<Rat> {
    let mut total = Rat::ZERO;
    for row in 0..order {
        for column in 0..order {
            let mut residual = a(row, column);
            if row == column {
                residual = residual.add_sub(tau, true, widths)?;
            }
            for k in 0..factor_cols {
                let product = r(row, k).mul(r(column, k), widths)?;
                residual = residual.add_sub(product, true, widths)?;
            }
            let square = widths.retain(residual).mul(residual, widths)?;
            total = total.add_sub(square, false, widths)?;
        }
    }
    Ok(total)
}

fn hilbert(denominator: i128, widths: &mut Widths) -> Checked<(Rat, Rat)> {
    let tau = Rat {
        n: 1,
        d: denominator,
    };
    let norm = squared_residual(
        13,
        0,
        |row, col| Rat {
            n: 1,
            d: (row + col + 1) as i128,
        },
        |_, _| Rat::ZERO,
        tau,
        widths,
    )?;
    let bound = tau.mul(tau, widths)?;
    Ok((norm, bound))
}

fn scalar_rows() -> Checked<Vec<SmallRow>> {
    let mut rows = Vec::new();
    for (id, denominator) in [
        ("h13-residual-shift-1", 1),
        ("h13-residual-shift-1-2", 2),
        ("h13-residual-shift-1-13", 13),
    ] {
        let mut widths = Widths::default();
        let (norm, bound) = hilbert(denominator, &mut widths)?;
        ensure(
            !norm.strict_less(bound, &mut Widths::default())?,
            "unexpected H13 certificate acceptance",
        )?;
        rows.push(widths.row(id, norm, bound, Outcome::Exact));
    }

    let mut widths = Widths::default();
    let minimum = Rat::parse(&i128::MIN.to_string(), &mut widths)?;
    let zero = minimum.add_sub(minimum, true, &mut widths)?;
    ensure(zero == Rat::ZERO, "minimum minus itself must be zero")?;
    rows.push(widths.row("i128-min-subtract-self", zero, 0, Outcome::Exact));

    let mut widths = Widths::default();
    let negate = widths.checked(minimum.n.checked_neg(), Operation::Negate);
    ensure(
        negate == Err(Failure::Capacity(Operation::Negate)),
        "minimum negation must exceed capacity",
    )?;
    rows.push(widths.row(
        "i128-min-negation",
        "-",
        "-",
        Outcome::Capacity(Operation::Negate),
    ));

    let mut widths = Widths::default();
    let half_minimum = Rat::reduced(i128::MIN, 2, &mut widths)?;
    let half = Rat::reduced(1, 2, &mut widths)?;
    let multiplied = minimum.mul(half, &mut widths)?;
    ensure(
        multiplied == half_minimum,
        "minimum times a half must be representable",
    )?;
    rows.push(widths.row(
        "i128-min-multiply-half",
        multiplied,
        half_minimum,
        Outcome::Exact,
    ));

    let mut widths = Widths::default();
    let max = i128::MAX;
    let larger = Rat::reduced(max - 1, max, &mut widths)?;
    let smaller = Rat::reduced(max - 2, max - 1, &mut widths)?;
    ensure(
        larger.n.checked_mul(smaller.d).is_none()
            && smaller.n.checked_mul(larger.d).is_none()
            && smaller.strict_less(larger, &mut widths)?,
        "overflow-free strict comparison failed",
    )?;
    rows.push(widths.row(
        "i128-compare-without-cross-products",
        smaller,
        larger,
        Outcome::Exact,
    ));
    Ok(rows)
}

pub fn run() -> Result<Vec<SmallRow>, String> {
    scalar_rows().map_err(|error| format!("i128 scalar: {error:?}"))
}

const HEADER: &str = "id\torder\tfactor_cols\ta\tr\ttau\tscale\tscaled_a\tscaled_r\tscaled_tau\tresidual_squared\tthreshold_squared\tverdict";

#[derive(Clone, Copy)]
struct Shape {
    order: usize,
    factor_cols: usize,
}

struct Certificate {
    shape: Shape,
    a: Vec<Rat>,
    r: Vec<Rat>,
    tau: Rat,
}

impl Certificate {
    fn parse(shape: Shape, a: &str, r: &str, tau: &str, widths: &mut Widths) -> Checked<Self> {
        let order = shape.order;
        let a = parse_values(a, order.checked_mul(order), widths)?;
        let r = parse_values(r, order.checked_mul(shape.factor_cols), widths)?;
        let tau = Rat::parse(tau, widths)?;
        ensure(tau.n > 0, "nonpositive shift")?;
        ensure(
            (0..order).all(|row| (0..row).all(|col| a[row * order + col] == a[col * order + row])),
            "asymmetric certificate matrix",
        )?;
        Ok(Self { shape, a, r, tau })
    }

    fn norm_and_bound(&self, widths: &mut Widths) -> Checked<(Rat, Rat)> {
        let Shape { order, factor_cols } = self.shape;
        let norm = squared_residual(
            order,
            factor_cols,
            |row, col| self.a[row * order + col],
            |row, k| self.r[row * factor_cols + k],
            self.tau,
            widths,
        )?;
        let bound = self.tau.mul(self.tau, widths)?;
        Ok((norm, bound))
    }
}

fn parse_values(text: &str, count: Option<usize>, widths: &mut Widths) -> Checked<Vec<Rat>> {
    let count = count.ok_or(Failure::Invalid("certificate shape overflow"))?;
    if count == 0 {
        ensure(text == "-", "expected empty matrix")?;
        return Ok(Vec::new());
    }
    let values = text
        .split(',')
        .map(|value| Rat::parse(value, widths))
        .collect::<Checked<Vec<_>>>()?;
    ensure(values.len() == count, "invalid certificate matrix length")?;
    Ok(values)
}

fn check_scaled(
    original: &Certificate,
    scaled: &Certificate,
    scale: Rat,
    widths: &mut Widths,
) -> Checked<Rat> {
    ensure(
        scale.n > 0 && scale.d == 1,
        "invalid positive integer clearing scale",
    )?;
    let squared_scale = scale.mul(scale, widths)?;
    let a_and_tau = original.a.iter().chain(std::iter::once(&original.tau));
    let scaled_a_and_tau = scaled.a.iter().chain(std::iter::once(&scaled.tau));
    for (&value, &claimed) in a_and_tau.zip(scaled_a_and_tau) {
        ensure(
            claimed.d == 1 && value.mul(squared_scale, widths)? == claimed,
            "incorrect A or shift scaling",
        )?;
    }
    for (&value, &claimed) in original.r.iter().zip(&scaled.r) {
        ensure(
            claimed.d == 1 && value.mul(scale, widths)? == claimed,
            "incorrect factor scaling",
        )?;
    }
    Ok(squared_scale)
}

fn certificate_row(line: &str) -> Checked<SmallRow> {
    let [id, order, factor_cols, a, r, tau, scale, scaled_a, scaled_r, scaled_tau, norm, bound, verdict] =
        line.split('\t')
            .collect::<Vec<_>>()
            .try_into()
            .map_err(|_| Failure::Invalid("invalid certificate fields"))?;
    let order = order
        .parse()
        .map_err(|_| Failure::Invalid("invalid certificate order"))?;
    ensure(order != 0, "empty certificate")?;
    let factor_cols = factor_cols
        .parse()
        .map_err(|_| Failure::Invalid("invalid factor columns"))?;
    let shape = Shape { order, factor_cols };
    let mut widths = Widths::default();
    let original = Certificate::parse(shape, a, r, tau, &mut widths)?;
    let scaled = Certificate::parse(shape, scaled_a, scaled_r, scaled_tau, &mut widths)?;
    let scale = Rat::parse(scale, &mut widths)?;
    let squared_scale = check_scaled(&original, &scaled, scale, &mut widths)?;
    let (observed_norm, observed_bound) = original.norm_and_bound(&mut widths)?;
    ensure(
        observed_norm == Rat::parse(norm, &mut widths)?
            && observed_bound == Rat::parse(bound, &mut widths)?,
        "original norm or bound mismatch",
    )?;
    let accepted = observed_norm.strict_less(observed_bound, &mut widths)?;
    ensure(
        verdict
            == if accepted {
                "Certified"
            } else {
                "Inconclusive"
            },
        "original verdict mismatch",
    )?;

    // The verified entry relations give E' = scale² E and tau' = scale² tau.
    // Hence the original strict comparison settles the scaled conclusion even
    // when the checked direct route cannot materialize the scaled squared norm.
    let mut direct = || -> Checked<()> {
        let (scaled_norm, scaled_bound) = scaled.norm_and_bound(&mut widths)?;
        let expected_norm = observed_norm
            .mul(squared_scale, &mut widths)?
            .mul(squared_scale, &mut widths)?;
        let expected_bound = observed_bound
            .mul(squared_scale, &mut widths)?
            .mul(squared_scale, &mut widths)?;
        ensure(
            scaled_norm == expected_norm && scaled_bound == expected_bound,
            "scaled norm or bound mismatch",
        )?;
        ensure(
            scaled_norm.strict_less(scaled_bound, &mut widths)? == accepted,
            "scaled verdict mismatch",
        )
    };
    let outcome = match direct() {
        Ok(()) => Outcome::Exact,
        Err(Failure::Capacity(operation)) => Outcome::ExactByScalingIdentity(operation),
        Err(other) => return Err(other),
    };
    Ok(widths.row(
        format!("certificate-{id}"),
        observed_norm,
        observed_bound,
        outcome,
    ))
}

pub fn check_certificates(input: &str) -> Result<Vec<SmallRow>, String> {
    let mut lines = input.lines();
    if lines.next() != Some(HEADER) {
        return Err("unexpected i128 certificate header".into());
    }
    let mut ids = BTreeSet::new();
    let mut rows = Vec::new();
    for line in lines {
        let id = line.split('\t').next().unwrap_or_default();
        if id.is_empty() || !ids.insert(id) {
            return Err(format!("missing or repeated i128 certificate ID {id:?}"));
        }
        rows.push(certificate_row(line).map_err(|error| format!("i128 {id}: {error:?}"))?);
    }
    if rows.is_empty() {
        return Err("missing i128 certificate fixtures".into());
    }
    Ok(rows)
}
