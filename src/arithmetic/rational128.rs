//! Checked rational arithmetic extracted from the D1 native-width path.

use core::{cmp::Ordering, fmt};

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
    NonPositiveDenominator,
    DivisionByZero,
    Invalid(&'static str),
}

pub type Checked<T> = Result<T, Failure>;

/// Observed successful value widths in magnitude bits. This is logical
/// arithmetic evidence, independent of physical storage and stack extents.
#[derive(Default)]
pub struct Widths {
    pub(super) retained: u32,
    pub(super) scratch: u32,
}

impl Widths {
    pub const fn retained_bits(&self) -> u32 {
        self.retained
    }

    pub const fn scratch_bits(&self) -> u32 {
        self.scratch
    }

    fn checked(&mut self, value: Option<i128>, operation: Operation) -> Checked<i128> {
        let value = value.ok_or(Failure::Capacity(operation))?;
        self.observe(value);
        Ok(value)
    }

    fn observe(&mut self, value: i128) {
        self.observe_magnitude(value.unsigned_abs());
    }

    fn observe_magnitude(&mut self, value: u128) {
        self.scratch = self.scratch.max(magnitude_bits(value));
    }

    pub(super) fn retain(&mut self, value: Rational128) -> Rational128 {
        self.retained = self.retained.max(value.bits());
        value
    }
}

fn magnitude_bits(value: u128) -> u32 {
    u128::BITS - value.leading_zeros()
}

pub(super) fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Every second operand is a strictly positive i128. The gcd cannot exceed it.
fn denominator_gcd(a: i128, d: i128, widths: &mut Widths) -> Checked<i128> {
    let common = i128::try_from(gcd(a.unsigned_abs(), d.unsigned_abs()))
        .map_err(|_| Failure::Capacity(Operation::Product))?;
    widths.observe(common);
    Ok(common)
}

fn signed_magnitude(value: u128, negative: bool) -> Option<i128> {
    if negative && value == i128::MIN.unsigned_abs() {
        return Some(i128::MIN);
    }
    let value = i128::try_from(value).ok()?;
    Some(if negative { -value } else { value })
}

/// A reduced signed i128 numerator and strictly positive i128 denominator.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Rational128 {
    pub(super) n: i128,
    pub(super) d: i128,
}

impl Rational128 {
    pub const ZERO: Self = Self { n: 0, d: 1 };

    pub fn new(n: i128, d: i128, widths: &mut Widths) -> Checked<Self> {
        if d <= 0 {
            return Err(Failure::NonPositiveDenominator);
        }
        let common = denominator_gcd(n, d, widths)?;
        Ok(widths.retain(Self {
            n: n / common,
            d: d / common,
        }))
    }

    pub const fn numerator(self) -> i128 {
        self.n
    }

    pub const fn denominator(self) -> i128 {
        self.d
    }

    pub fn bits(self) -> u32 {
        magnitude_bits(self.n.unsigned_abs()).max(magnitude_bits(self.d.unsigned_abs()))
    }

    pub fn neg(self, widths: &mut Widths) -> Checked<Self> {
        let n = widths.checked(self.n.checked_neg(), Operation::Negate)?;
        Ok(widths.retain(Self { n, d: self.d }))
    }

    pub fn add(self, other: Self, widths: &mut Widths) -> Checked<Self> {
        self.add_sub(other, false, widths)
    }

    pub fn sub(self, other: Self, widths: &mut Widths) -> Checked<Self> {
        self.add_sub(other, true, widths)
    }

    fn add_sub(self, other: Self, subtract: bool, widths: &mut Widths) -> Checked<Self> {
        if self.d == 1 && other.d == 1 {
            widths.observe(1);
            widths.observe(self.n);
            widths.observe(other.n);
            let numerator = if subtract {
                widths.checked(self.n.checked_sub(other.n), Operation::Difference)?
            } else {
                widths.checked(self.n.checked_add(other.n), Operation::Sum)?
            };
            return Ok(widths.retain(Self { n: numerator, d: 1 }));
        }
        let common = denominator_gcd(self.d, other.d, widths)?;
        let lhs_scale = other.d / common;
        let rhs_scale = self.d / common;
        let lhs = widths.checked(self.n.checked_mul(lhs_scale), Operation::Product)?;
        let rhs = widths.checked(other.n.checked_mul(rhs_scale), Operation::Product)?;
        let sum = if subtract {
            widths.checked(lhs.checked_sub(rhs), Operation::Difference)?
        } else {
            widths.checked(lhs.checked_add(rhs), Operation::Sum)?
        };
        let remaining_factor = denominator_gcd(sum, common, widths)?;
        let denominator = widths.checked(
            rhs_scale.checked_mul(other.d / remaining_factor),
            Operation::Product,
        )?;
        Ok(widths.retain(Self {
            n: sum / remaining_factor,
            d: denominator,
        }))
    }

    pub fn mul(self, other: Self, widths: &mut Widths) -> Checked<Self> {
        if self.d == 1 && other.d == 1 {
            widths.observe(1);
            let numerator = widths.checked(self.n.checked_mul(other.n), Operation::Product)?;
            return Ok(widths.retain(Self { n: numerator, d: 1 }));
        }
        let lhs_common = denominator_gcd(self.n, other.d, widths)?;
        let rhs_common = denominator_gcd(other.n, self.d, widths)?;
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

    pub fn div(self, other: Self, widths: &mut Widths) -> Checked<Self> {
        if other.n == 0 {
            return Err(Failure::DivisionByZero);
        }
        if self.n == 0 {
            return Ok(widths.retain(Self::ZERO));
        }
        let a = self.n.unsigned_abs();
        let b = self.d.unsigned_abs();
        let c = other.n.unsigned_abs();
        let d = other.d.unsigned_abs();
        // The numerator gcd may itself equal 2^127, so keep it unsigned.
        let numerators = gcd(a, c);
        let denominators = gcd(b, d);
        widths.observe_magnitude(numerators);
        widths.observe_magnitude(denominators);
        let n = (a / numerators)
            .checked_mul(d / denominators)
            .ok_or(Failure::Capacity(Operation::Product))?;
        let d = (b / denominators)
            .checked_mul(c / numerators)
            .ok_or(Failure::Capacity(Operation::Product))?;
        widths.observe_magnitude(n);
        widths.observe_magnitude(d);
        let negative = (self.n < 0) != (other.n < 0);
        let n = widths.checked(signed_magnitude(n, negative), Operation::Product)?;
        let d = widths.checked(i128::try_from(d).ok(), Operation::Product)?;
        Ok(widths.retain(Self { n, d }))
    }

    pub fn cmp(self, other: Self, widths: &mut Widths) -> Ordering {
        let left_negative = self.n < 0;
        let right_negative = other.n < 0;
        if left_negative != right_negative {
            return if left_negative {
                Ordering::Less
            } else {
                Ordering::Greater
            };
        }
        let a = self.n.unsigned_abs();
        let b = self.d.unsigned_abs();
        let c = other.n.unsigned_abs();
        let d = other.d.unsigned_abs();
        let left = a
            .checked_mul(d)
            .and_then(|value| i128::try_from(value).ok());
        let right = c
            .checked_mul(b)
            .and_then(|value| i128::try_from(value).ok());
        for value in [left, right].into_iter().flatten() {
            widths.observe(value);
        }
        let magnitude_order = match (left, right) {
            (Some(left), Some(right)) => left.cmp(&right),
            (Some(_), None) => Ordering::Less,
            (None, Some(_)) => Ordering::Greater,
            (None, None) => cmp_by_quotients(a, b, c, d),
        };
        if left_negative {
            magnitude_order.reverse()
        } else {
            magnitude_order
        }
    }
}

fn cmp_by_quotients(mut a: u128, mut b: u128, mut c: u128, mut d: u128) -> Ordering {
    let mut reversed = false;
    loop {
        let order = (a / b).cmp(&(c / d));
        if order != Ordering::Equal {
            return if reversed { order.reverse() } else { order };
        }
        let left = a % b;
        let right = c % d;
        if left == 0 || right == 0 {
            let order = left.cmp(&right);
            return if reversed { order.reverse() } else { order };
        }
        (a, b) = (b, left);
        (c, d) = (d, right);
        reversed = !reversed;
    }
}

impl fmt::Display for Rational128 {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        if self.d == 1 {
            write!(out, "{}", self.n)
        } else {
            write!(out, "{}/{}", self.n, self.d)
        }
    }
}
