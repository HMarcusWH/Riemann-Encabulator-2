//! Exact scalar workloads for the host-only D1 experiment.

use std::collections::BTreeSet;

use super::integer::{Error, Int};

pub struct ScalarRow {
    pub id: String,
    pub value: String,
    pub bound: String,
    pub retained_bits: usize,
    pub scratch_bits: usize,
}

#[derive(Default)]
struct Widths {
    retained: usize,
    scratch: usize,
}

impl Widths {
    fn intermediate(&mut self, value: Result<Int, Error>) -> Result<Int, String> {
        let value = value.map_err(|error| format!("scalar arithmetic: {error:?}"))?;
        self.scratch = self.scratch.max(value.bits());
        Ok(value)
    }

    fn retain(&mut self, value: &Rat) {
        self.retained = self
            .retained
            .max(value.numerator.bits())
            .max(value.denominator.bits());
    }

    fn row(self, id: impl Into<String>, value: impl ToString, bound: impl ToString) -> ScalarRow {
        ScalarRow {
            id: id.into(),
            value: value.to_string(),
            bound: bound.to_string(),
            retained_bits: self.retained,
            scratch_bits: self.scratch,
        }
    }
}

#[derive(Clone, Eq, PartialEq)]
struct Rat {
    numerator: Int,
    denominator: Int,
}

impl Rat {
    // All callers construct a strictly positive denominator.
    fn reduced(numerator: Int, denominator: Int, widths: &mut Widths) -> Result<Self, String> {
        let divisor = widths.intermediate(numerator.gcd(&denominator))?;
        let result = Self {
            numerator: widths.intermediate(numerator.div_exact(&divisor))?,
            denominator: widths.intermediate(denominator.div_exact(&divisor))?,
        };
        widths.retain(&result);
        Ok(result)
    }

    fn from_small(numerator: i64, denominator: u64) -> Result<Self, String> {
        Self::reduced(
            parse(&numerator.to_string())?,
            parse(&denominator.to_string())?,
            &mut Widths::default(),
        )
    }

    fn parse(text: &str, widths: &mut Widths) -> Result<Self, String> {
        let (numerator, denominator) = text.split_once('/').unwrap_or((text, "1"));
        let numerator = parse(numerator)?;
        let denominator = parse(denominator)?;
        require(
            !denominator.is_negative() && !denominator.is_zero(),
            "nonpositive rational denominator",
        )?;
        let value = Self::reduced(numerator, denominator, widths)?;
        require(value.to_string() == text, "noncanonical rational")?;
        Ok(value)
    }

    fn is_positive(&self) -> bool {
        !self.numerator.is_zero() && !self.numerator.is_negative()
    }

    fn less_nonnegative(&self, rhs: &Self, widths: &mut Widths) -> Result<bool, String> {
        require(
            !self.numerator.is_negative() && !rhs.numerator.is_negative(),
            "negative squared quantity",
        )?;
        let left = widths.intermediate(self.numerator.mul(&rhs.denominator))?;
        let right = widths.intermediate(rhs.numerator.mul(&self.denominator))?;
        Ok(left.cmp_abs(&right).is_lt())
    }

    fn zero() -> Self {
        Self {
            numerator: Int::zero(),
            denominator: Int::one(),
        }
    }

    fn neg(&self) -> Self {
        Self {
            numerator: self.numerator.neg(),
            denominator: self.denominator.clone(),
        }
    }

    fn add(&self, rhs: &Self, widths: &mut Widths) -> Result<Self, String> {
        let common = widths.intermediate(self.denominator.gcd(&rhs.denominator))?;
        let lhs_scale = widths.intermediate(rhs.denominator.div_exact(&common))?;
        let rhs_scale = widths.intermediate(self.denominator.div_exact(&common))?;
        let lhs_term = widths.intermediate(self.numerator.mul(&lhs_scale))?;
        let rhs_term = widths.intermediate(rhs.numerator.mul(&rhs_scale))?;
        let sum = widths.intermediate(lhs_term.add(&rhs_term))?;
        let remainder_factor = widths.intermediate(sum.gcd(&common))?;
        let numerator = widths.intermediate(sum.div_exact(&remainder_factor))?;
        let denominator_factor =
            widths.intermediate(rhs.denominator.div_exact(&remainder_factor))?;
        let denominator = widths.intermediate(rhs_scale.mul(&denominator_factor))?;
        let result = Self {
            numerator,
            denominator,
        };
        widths.retain(&result);
        Ok(result)
    }

    fn mul(&self, rhs: &Self, widths: &mut Widths) -> Result<Self, String> {
        let lhs_common = widths.intermediate(self.numerator.gcd(&rhs.denominator))?;
        let rhs_common = widths.intermediate(rhs.numerator.gcd(&self.denominator))?;
        let lhs_numerator = widths.intermediate(self.numerator.div_exact(&lhs_common))?;
        let rhs_numerator = widths.intermediate(rhs.numerator.div_exact(&rhs_common))?;
        let lhs_denominator = widths.intermediate(self.denominator.div_exact(&rhs_common))?;
        let rhs_denominator = widths.intermediate(rhs.denominator.div_exact(&lhs_common))?;
        let result = Self {
            numerator: widths.intermediate(lhs_numerator.mul(&rhs_numerator))?,
            denominator: widths.intermediate(lhs_denominator.mul(&rhs_denominator))?,
        };
        widths.retain(&result);
        Ok(result)
    }
}

impl std::fmt::Display for Rat {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(formatter, "{}", self.numerator)?;
        if self.denominator != Int::one() {
            write!(formatter, "/{}", self.denominator)?;
        }
        Ok(())
    }
}

fn parse(text: &str) -> Result<Int, String> {
    Int::parse(text).map_err(|error| format!("scalar input {text}: {error:?}"))
}

fn require(condition: bool, message: &str) -> Result<(), String> {
    if condition {
        Ok(())
    } else {
        Err(message.into())
    }
}

fn hilbert_pairwise(order: u64, shift: &Rat, widths: &mut Widths) -> Result<Rat, String> {
    let mut total = Rat::zero();
    let negative_shift = shift.neg();
    for row in 0..order {
        for column in 0..order {
            let entry = Rat::from_small(1, row + column + 1)?;
            let residual = if row == column {
                entry.add(&negative_shift, widths)?
            } else {
                entry
            };
            widths.retain(&residual);
            let square = residual.mul(&residual, widths)?;
            total = total.add(&square, widths)?;
        }
    }
    Ok(total)
}

fn hilbert_shared(order: u64, shift: &Rat, widths: &mut Widths) -> Result<Rat, String> {
    let mut denominator = shift.denominator.clone();
    let divisors = (1..2 * order)
        .map(|value| parse(&value.to_string()))
        .collect::<Result<Vec<_>, _>>()?;
    for divisor in &divisors {
        let common = widths.intermediate(denominator.gcd(divisor))?;
        let factor = widths.intermediate(divisor.div_exact(&common))?;
        denominator = widths.intermediate(denominator.mul(&factor))?;
        widths.retained = widths.retained.max(denominator.bits());
    }

    let shift_scale = widths.intermediate(denominator.div_exact(&shift.denominator))?;
    let shifted_diagonal = widths.intermediate(shift.numerator.mul(&shift_scale))?;
    let mut accumulated = Int::zero();
    for row in 0..order {
        for column in 0..order {
            let entry =
                widths.intermediate(denominator.div_exact(&divisors[(row + column) as usize]))?;
            let residual = if row == column {
                widths.intermediate(entry.sub(&shifted_diagonal))?
            } else {
                entry
            };
            let square = widths.intermediate(residual.mul(&residual))?;
            accumulated = widths.intermediate(accumulated.add(&square))?;
            widths.retained = widths.retained.max(accumulated.bits());
        }
    }
    let square_denominator = widths.intermediate(denominator.mul(&denominator))?;
    Rat::reduced(accumulated, square_denominator, widths)
}

fn hilbert_rows(rows: &mut Vec<ScalarRow>) -> Result<(), String> {
    for (pairwise_id, shared_id, denominator) in [
        ("h13-residual-shift-1", "h13-residual-shift-1-shared", 1),
        ("h13-residual-shift-1-2", "h13-residual-shift-1-2-shared", 2),
        (
            "h13-residual-shift-1-13",
            "h13-residual-shift-1-13-shared",
            13,
        ),
    ] {
        let shift = Rat::from_small(1, denominator)?;
        let mut pairwise_widths = Widths::default();
        let mut shared_widths = Widths::default();
        let pairwise = hilbert_pairwise(13, &shift, &mut pairwise_widths)?;
        let shared = hilbert_shared(13, &shift, &mut shared_widths)?;
        require(
            pairwise == shared,
            "shared Hilbert denominator changed the sum",
        )?;
        let bound = shift.mul(&shift, &mut Widths::default())?;
        rows.push(pairwise_widths.row(pairwise_id, pairwise, &bound));
        rows.push(shared_widths.row(shared_id, shared, bound));
    }
    Ok(())
}

fn arithmetic_rows(rows: &mut Vec<ScalarRow>) -> Result<(), String> {
    let large_fixed = 1_i128 << 126;
    let small_fixed = 5;
    require(
        large_fixed.checked_mul(large_fixed).is_none()
            && (large_fixed - 1).checked_mul(small_fixed).is_none(),
        "i128 raw-product controls did not overflow",
    )?;
    let large = parse(&large_fixed.to_string())?;
    let one = Int::one();
    let mut preparation = Widths::default();
    let large_minus_one = preparation.intermediate(large.sub(&one))?;
    let lhs = Rat::reduced(one.clone(), large.clone(), &mut preparation)?;
    let rhs = Rat::reduced(large_minus_one.clone(), large, &mut preparation)?;
    let small = parse(&small_fixed.to_string())?;
    let multiplier_lhs = Rat::reduced(large_minus_one.clone(), small.clone(), &mut preparation)?;
    let multiplier_rhs = Rat::reduced(small, large_minus_one, &mut preparation)?;

    let mut efficient = Widths::default();
    let mut immediate = Widths::default();
    let gcd_sum = lhs.add(&rhs, &mut efficient)?;
    let immediate_lhs = immediate.intermediate(lhs.numerator.mul(&rhs.denominator))?;
    let immediate_rhs = immediate.intermediate(rhs.numerator.mul(&lhs.denominator))?;
    let immediate_sum = immediate.intermediate(immediate_lhs.add(&immediate_rhs))?;
    let immediate_denominator = immediate.intermediate(lhs.denominator.mul(&rhs.denominator))?;
    let immediate_sum = Rat::reduced(immediate_sum, immediate_denominator, &mut immediate)?;
    require(
        gcd_sum == immediate_sum,
        "gcd-aware addition changed the sum",
    )?;
    rows.push(efficient.row("scalar-gcd-add", gcd_sum, 1));
    rows.push(immediate.row("scalar-gcd-add-naive", immediate_sum, 1));

    let mut efficient = Widths::default();
    let mut immediate = Widths::default();
    let gcd_product = multiplier_lhs.mul(&multiplier_rhs, &mut efficient)?;
    let immediate_numerator =
        immediate.intermediate(multiplier_lhs.numerator.mul(&multiplier_rhs.numerator))?;
    let immediate_denominator =
        immediate.intermediate(multiplier_lhs.denominator.mul(&multiplier_rhs.denominator))?;
    let immediate_product =
        Rat::reduced(immediate_numerator, immediate_denominator, &mut immediate)?;
    require(
        gcd_product == immediate_product,
        "cross-cancellation changed the product",
    )?;
    rows.push(efficient.row("scalar-cross-cancel", gcd_product, 1));
    rows.push(immediate.row("scalar-cross-cancel-naive", immediate_product, 1));

    let minimum = parse(&i64::MIN.to_string())?;
    let positive_minimum = minimum.neg();
    require(
        positive_minimum.neg() == minimum,
        "signed minimum failed to round-trip",
    )?;
    rows.push(
        Widths {
            retained: positive_minimum.bits(),
            scratch: 0,
        }
        .row("scalar-signed-min", positive_minimum, "9223372036854775808"),
    );

    let maximum = parse(&i64::MAX.to_string())?;
    let mut widths = Widths::default();
    let temporary = widths.intermediate(maximum.add(&one))?;
    let result = widths.intermediate(temporary.sub(&one))?;
    require(
        result == maximum && i64::MAX.checked_add(1).is_none(),
        "i64 temporary control failed",
    )?;
    widths.retained = result.bits();
    rows.push(widths.row("scalar-i64-temporary", result, temporary));

    let mut widths = Widths::default();
    let three = parse("3")?;
    let quotient = widths.intermediate(parse("-21")?.div_exact(&three))?;
    widths.retained = quotient.bits();
    rows.push(widths.row("scalar-exact-division", quotient, -7));
    require(
        matches!(
            parse("-22")?.div_exact(&three),
            Err(Error::NonExactDivision)
        ),
        "inexact division did not return NonExactDivision",
    )?;
    rows.push(Widths::default().row(
        "scalar-inexact-division",
        "NonExactDivision",
        "NonExactDivision",
    ));
    require(
        matches!(
            Int::zero().div_exact(&Int::zero()),
            Err(Error::DivisionByZero)
        ),
        "zero division did not return DivisionByZero",
    )?;
    rows.push(Widths::default().row("scalar-zero-division", "DivisionByZero", "DivisionByZero"));
    Ok(())
}

fn factor_scaling_rows(rows: &mut Vec<ScalarRow>) -> Result<(), String> {
    let a = Rat::from_small(5, 2)?;
    let r = Rat::from_small(1, 1)?;
    let tau = Rat::from_small(1, 2)?;
    let d = Rat::from_small(2, 1)?;
    let unit = Rat::from_small(1, 1)?;
    let d_squared = d.mul(&d, &mut Widths::default())?;
    for (id, a_scale, factor_scale) in [
        ("factor-scale-original", &unit, &unit),
        ("factor-scale-correct", &d_squared, &d),
        ("factor-scale-uniform", &d, &d),
    ] {
        let mut widths = Widths::default();
        let scaled_a = a.mul(a_scale, &mut widths)?;
        let scaled_r = r.mul(factor_scale, &mut widths)?;
        let scaled_tau = tau.mul(a_scale, &mut widths)?;
        let factor_square = scaled_r.mul(&scaled_r, &mut widths)?;
        let diagonal = scaled_a.add(&scaled_tau.neg(), &mut widths)?;
        let residual = diagonal.add(&factor_square.neg(), &mut widths)?;
        let squared_residual = residual.mul(&residual, &mut widths)?;
        let squared_bound = scaled_tau.mul(&scaled_tau, &mut widths)?;
        rows.push(widths.row(id, squared_residual, squared_bound));
    }
    Ok(())
}

pub fn run() -> Result<Vec<ScalarRow>, String> {
    let mut rows = Vec::new();
    hilbert_rows(&mut rows)?;
    arithmetic_rows(&mut rows)?;
    factor_scaling_rows(&mut rows)?;
    Ok(rows)
}

const CERTIFICATE_HEADER: &str = "id\torder\tfactor_cols\ta\tr\ttau\tscale\tscaled_a\tscaled_r\tscaled_tau\tresidual_squared\tthreshold_squared\tverdict";

struct Certificate {
    order: usize,
    factor_cols: usize,
    matrix: Vec<Rat>,
    factor: Vec<Rat>,
    shift: Rat,
}

impl Certificate {
    fn scale(
        &self,
        matrix_scale: &Rat,
        factor_scale: &Rat,
        widths: &mut Widths,
    ) -> Result<Self, String> {
        let matrix = self
            .matrix
            .iter()
            .map(|value| value.mul(matrix_scale, widths))
            .collect::<Result<Vec<_>, _>>()?;
        let factor = self
            .factor
            .iter()
            .map(|value| value.mul(factor_scale, widths))
            .collect::<Result<Vec<_>, _>>()?;
        Ok(Self {
            order: self.order,
            factor_cols: self.factor_cols,
            matrix,
            factor,
            shift: self.shift.mul(matrix_scale, widths)?,
        })
    }

    fn residual_squared(&self, widths: &mut Widths) -> Result<Rat, String> {
        let negative_shift = self.shift.neg();
        let mut total = Rat::zero();
        for row in 0..self.order {
            for column in 0..self.order {
                let entry = &self.matrix[row * self.order + column];
                let mut residual = if row == column {
                    entry.add(&negative_shift, widths)?
                } else {
                    entry.clone()
                };
                for k in 0..self.factor_cols {
                    let lhs = &self.factor[row * self.factor_cols + k];
                    let rhs = &self.factor[column * self.factor_cols + k];
                    let product = lhs.mul(rhs, widths)?;
                    residual = residual.add(&product.neg(), widths)?;
                }
                let square = residual.mul(&residual, widths)?;
                total = total.add(&square, widths)?;
            }
        }
        Ok(total)
    }
}

fn parse_dimension(text: &str) -> Result<usize, String> {
    let value: usize = text
        .parse()
        .map_err(|_| "invalid certificate dimension".to_string())?;
    require(
        value.to_string() == text,
        "noncanonical certificate dimension",
    )?;
    Ok(value)
}

fn parse_values(text: &str, count: usize, widths: &mut Widths) -> Result<Vec<Rat>, String> {
    if count == 0 {
        require(text == "-", "expected empty certificate matrix")?;
        return Ok(Vec::new());
    }
    let values = text
        .split(',')
        .map(|value| Rat::parse(value, widths))
        .collect::<Result<Vec<_>, _>>()?;
    require(values.len() == count, "wrong certificate matrix length")?;
    Ok(values)
}

fn check_certificate_line(line: &str) -> Result<ScalarRow, String> {
    let [id, order, factor_cols, a, r, tau, scale, scaled_a, scaled_r, scaled_tau, norm, bound, verdict] =
        line.split('\t')
            .collect::<Vec<_>>()
            .try_into()
            .map_err(|_| "wrong certificate row width".to_string())?;
    let order = parse_dimension(order)?;
    let factor_cols = parse_dimension(factor_cols)?;
    require(order > 0, "empty certificate")?;
    let matrix_entries = order
        .checked_mul(order)
        .ok_or("certificate matrix size overflow")?;
    let factor_entries = order
        .checked_mul(factor_cols)
        .ok_or("certificate factor size overflow")?;
    let mut widths = Widths::default();
    let original = Certificate {
        order,
        factor_cols,
        matrix: parse_values(a, matrix_entries, &mut widths)?,
        factor: parse_values(r, factor_entries, &mut widths)?,
        shift: Rat::parse(tau, &mut widths)?,
    };
    require(
        original.shift.is_positive(),
        "nonpositive certificate shift",
    )?;
    require(
        (0..order).all(|row| {
            (0..row)
                .all(|col| original.matrix[row * order + col] == original.matrix[col * order + row])
        }),
        "asymmetric certificate matrix",
    )?;
    let scale = Rat::parse(scale, &mut widths)?;
    require(
        scale.is_positive() && scale.denominator == Int::one(),
        "invalid certificate clearing scale",
    )?;
    let expected_norm = Rat::parse(norm, &mut widths)?;
    let expected_bound = Rat::parse(bound, &mut widths)?;
    let original_norm = original.residual_squared(&mut widths)?;
    let original_bound = original.shift.mul(&original.shift, &mut widths)?;
    require(
        original_norm == expected_norm && original_bound == expected_bound,
        "original certificate norm or bound mismatch",
    )?;
    let accepted = original_norm.less_nonnegative(&original_bound, &mut widths)?;
    require(
        verdict
            == if accepted {
                "Certified"
            } else {
                "Inconclusive"
            },
        "original certificate verdict mismatch",
    )?;

    let scale_squared = scale.mul(&scale, &mut widths)?;
    let scaled = original.scale(&scale_squared, &scale, &mut widths)?;
    let scaled_matrix = parse_values(scaled_a, matrix_entries, &mut widths)?;
    let scaled_factor = parse_values(scaled_r, factor_entries, &mut widths)?;
    let scaled_shift = Rat::parse(scaled_tau, &mut widths)?;
    require(
        scaled_matrix
            .iter()
            .chain(&scaled_factor)
            .chain(std::iter::once(&scaled_shift))
            .all(|value| value.denominator == Int::one()),
        "certificate was not cleared to integers",
    )?;
    require(
        scaled.matrix == scaled_matrix
            && scaled.factor == scaled_factor
            && scaled.shift == scaled_shift,
        "incorrect certificate scaling",
    )?;
    let scaled_norm = scaled.residual_squared(&mut widths)?;
    let scaled_bound = scaled.shift.mul(&scaled.shift, &mut widths)?;
    let scale_fourth = scale_squared.mul(&scale_squared, &mut widths)?;
    require(
        scaled_norm == original_norm.mul(&scale_fourth, &mut widths)?
            && scaled_bound == original_bound.mul(&scale_fourth, &mut widths)?,
        "scaled certificate norm or bound mismatch",
    )?;
    require(
        accepted == scaled_norm.less_nonnegative(&scaled_bound, &mut widths)?,
        "scaled certificate verdict mismatch",
    )?;

    if id == "uniform-scaling-control" {
        let uniform = original.scale(&scale, &scale, &mut widths)?;
        let uniform_norm = uniform.residual_squared(&mut widths)?;
        let uniform_bound = uniform.shift.mul(&uniform.shift, &mut widths)?;
        require(
            !accepted && uniform_norm.less_nonnegative(&uniform_bound, &mut widths)?,
            "uniform scaling failed to demonstrate false acceptance",
        )?;
    }

    Ok(widths.row(format!("certificate-{id}"), original_norm, original_bound))
}

pub fn check_certificates(input: &str) -> Result<Vec<ScalarRow>, String> {
    let mut lines = input.lines();
    require(
        lines.next() == Some(CERTIFICATE_HEADER),
        "unexpected certificate header",
    )?;
    let mut ids = BTreeSet::new();
    let mut rows = Vec::new();
    for line in lines {
        let id = line.split('\t').next().unwrap_or_default();
        require(
            !id.is_empty()
                && id
                    .bytes()
                    .all(|byte| byte.is_ascii_lowercase() || byte.is_ascii_digit() || byte == b'-'),
            "invalid certificate fixture ID",
        )?;
        require(ids.insert(id), "duplicate certificate fixture ID")?;
        rows.push(check_certificate_line(line).map_err(|message| format!("{id}: {message}"))?);
    }
    require(!rows.is_empty(), "empty certificate fixture set")?;
    Ok(rows)
}
