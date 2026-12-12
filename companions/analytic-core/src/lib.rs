//! Exact finite decisions and conditional inequalities. The caller owns the matrix premises.
#![forbid(unsafe_code)]

use std::cmp::Ordering;
use std::str::FromStr;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    InvalidInput,
    ArithmeticLimit,
}

use Error::{ArithmeticLimit, InvalidInput};

/// Reduced fractions with positive denominators. The minimum i128 is excluded
/// so both negation and absolute value are always defined.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Rational {
    num: i128,
    den: i128,
}

fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn parse_int(token: &str) -> Result<i128, Error> {
    let digits = token.strip_prefix('-').unwrap_or(token);
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) {
        return Err(InvalidInput);
    }
    if digits.len() > 39 {
        return Err(ArithmeticLimit);
    }
    if (digits.starts_with('0') && digits.len() != 1) || token == "-0" {
        return Err(InvalidInput);
    }
    let value = token.parse::<i128>().map_err(|_| ArithmeticLimit)?;
    if value == i128::MIN {
        return Err(ArithmeticLimit);
    }
    Ok(value)
}

impl FromStr for Rational {
    type Err = Error;

    fn from_str(text: &str) -> Result<Self, Error> {
        if text.len() > 80 {
            return Err(ArithmeticLimit);
        }
        match text.split_once('/') {
            Some((a, b)) => {
                let num = parse_int(a)?;
                let den = parse_int(b)?;
                if den <= 1 || gcd(num.abs(), den) != 1 {
                    return Err(InvalidInput);
                }
                Ok(Self { num, den })
            }
            None => Ok(Self::integer(parse_int(text)?)),
        }
    }
}

impl Rational {
    /// Parse a canonical decimal integer with the same limits as a rational component.
    pub fn parse_integer(text: &str) -> Result<i128, Error> {
        parse_int(text)
    }

    fn integer(num: i128) -> Self {
        Self { num, den: 1 }
    }

    fn reduced(num: i128, den: i128) -> Result<Self, Error> {
        if num == i128::MIN {
            return Err(ArithmeticLimit);
        }
        let factor = gcd(num.abs(), den);
        Ok(Self {
            num: num / factor,
            den: den / factor,
        })
    }

    fn plus(self, other: Self) -> Result<Self, Error> {
        let g = gcd(self.den, other.den);
        let left = self.num.checked_mul(other.den / g).ok_or(ArithmeticLimit)?;
        let right = other.num.checked_mul(self.den / g).ok_or(ArithmeticLimit)?;
        let num = left.checked_add(right).ok_or(ArithmeticLimit)?;
        let den = self.den.checked_mul(other.den / g).ok_or(ArithmeticLimit)?;
        Self::reduced(num, den)
    }

    fn minus(self, other: Self) -> Result<Self, Error> {
        self.plus(Self {
            num: -other.num,
            den: other.den,
        })
    }

    fn times(self, other: Self) -> Result<Self, Error> {
        let g = gcd(self.num.abs(), other.den);
        let h = gcd(other.num.abs(), self.den);
        let num = (self.num / g)
            .checked_mul(other.num / h)
            .ok_or(ArithmeticLimit)?;
        let den = (self.den / h)
            .checked_mul(other.den / g)
            .ok_or(ArithmeticLimit)?;
        // Canonical inputs and cross-cancellation leave coprime components.
        if num == i128::MIN {
            return Err(ArithmeticLimit);
        }
        Ok(Self { num, den })
    }

    fn squared(self) -> Result<Self, Error> {
        let num = self.num.checked_mul(self.num).ok_or(ArithmeticLimit)?;
        let den = self.den.checked_mul(self.den).ok_or(ArithmeticLimit)?;
        Ok(Self { num, den })
    }

    fn compare(self, other: Self) -> Ordering {
        // Positive denominators make Euclidean quotients floors even for
        // negative inputs. Inverting the two proper remainders reverses
        // order and strictly decreases both denominators.
        let (mut a, mut b) = (self.num, self.den);
        let (mut c, mut d) = (other.num, other.den);
        loop {
            let order = a.div_euclid(b).cmp(&c.div_euclid(d));
            if order != Ordering::Equal {
                return order;
            }
            let (left, right) = (a.rem_euclid(b), c.rem_euclid(d));
            if left == 0 || right == 0 {
                return left.cmp(&right);
            }
            // Swap sides as we invert, so the comparison direction is fixed.
            (a, b, c, d) = (d, right, b, left);
        }
    }
}

/// For exact tr(A), tr(B), ||A+B||_F^2 and an upper bound on n_+(B),
/// certify a rank floor on A for the chosen relative weight >= 1.
/// Requires positive semidefinite A and Hermitian B in the same metric.
pub fn trace_rank(
    a: Rational,
    b: Rational,
    energy: Rational,
    cap: i128,
    weight: Rational,
) -> Result<i128, Error> {
    if a.num < 0 || energy.num < 0 || cap < 0 || weight.num < weight.den {
        return Err(InvalidInput);
    }
    let p = Rational::integer(cap);
    if energy.num == 0 {
        if a.plus(b)?.num != 0 {
            return Err(InvalidInput);
        }
        return Ok(0);
    }
    if b.num > 0 {
        let order = p.times(energy)?.compare(b.squared()?);
        if order == Ordering::Less || (order == Ordering::Equal && a.num != 0) {
            return Err(InvalidInput);
        }
    }
    let moment = a.plus(weight.times(b)?)?;
    if moment.num <= 0 {
        return Ok(0);
    }
    let inverse_energy = Rational {
        num: energy.den,
        den: energy.num,
    };
    let score = moment
        .squared()?
        .times(inverse_energy)?
        .minus(weight.squared()?.times(p)?)?;
    if score.num <= 0 {
        return Ok(0);
    }
    (score.num / score.den)
        .checked_add(i128::from(score.num % score.den != 0))
        .ok_or(ArithmeticLimit)
}

/// Sufficient test for H + epsilon I positive semidefinite. Requires a
/// self-adjoint H, an orthogonal projector P, a core floor gamma on the
/// shifted form and a whole-complement bound ||(I-P)H|| <= eta.
pub fn psd_budget(epsilon: Rational, eta: Rational, gamma: Rational) -> Result<bool, Error> {
    if epsilon.num <= 0 || eta.num < 0 || gamma.num < 0 || eta.compare(epsilon) != Ordering::Less {
        return Err(InvalidInput);
    }
    if gamma.compare(epsilon.times(Rational::integer(2))?) != Ordering::Less {
        return Ok(true);
    }
    let allowance = gamma.times(epsilon.minus(gamma.times(Rational { num: 1, den: 4 })?)?)?;
    Ok(eta.squared()?.compare(allowance) != Ordering::Greater)
}

/// Decide existence in the finite signed-comb profile for inverse spacing
/// `m = 4, 8` and an open gap of radius `gap / m`. This is a decision about
/// the period-m² Fourier vector, with no conclusion about continuous measures.
///
/// A polynomial of degree at most m² − 2 gap must vanish at 2 gap − 1
/// frequencies. At gap = m²/4, the reciprocal endpoint product given in the
/// crate guide realizes the positive Fourier eigenvalue and both signs.
pub fn signed_comb_feasible(m: i128, gap: i128) -> Result<bool, Error> {
    if !matches!(m, 4 | 8) || !(m..=m * m / 2).contains(&gap) {
        return Err(InvalidInput);
    }
    Ok(gap <= m * m / 4)
}

/// Least possible rank of positive semidefinite A over Hermitian pairs with
/// tr(A) <= a, tr(A+B) >= total, ||A+B||²_F <= energy, n_+(B) <= p.
/// Dimensions are in 1..=10^9. No eigenvalue multiplicity constraint is assumed.
///
/// `Ok(None)` means the budgets cannot be realized. Arithmetic exhaustion is
/// an error and never proves infeasibility. The scalar reduction and its
/// matrix premises are described in the crate guide.
pub fn minimum_rank(
    n: i128,
    p: i128,
    a: Rational,
    total: Rational,
    energy: Rational,
) -> Result<Option<i128>, Error> {
    if !(1..=1_000_000_000).contains(&n) || !(0..=n).contains(&p) || a.num < 0 || energy.num < 0 {
        return Err(InvalidInput);
    }
    if total.num <= 0 {
        return Ok(Some(0));
    }
    if energy.num == 0 || (p == 0 && total.compare(a) == Ordering::Greater) {
        return Ok(None);
    }

    // At rank cap r the minimum is attained at x = min(a, total*r/(r+p)).
    // Empty blocks can only carry zero trace. The minimum never increases
    // when the signal dimension grows, so at most 31 probes suffice.
    let fits = |r: i128| -> Result<bool, Error> {
        if r + p == 0 {
            return Ok(false);
        }
        let split = total.times(Rational::reduced(r, r + p)?)?;
        let cost = if split.compare(a) != Ordering::Greater {
            total.squared()?.times(Rational::reduced(1, r + p)?)?
        } else {
            // Here r > 0 and p > 0 by the trace check above.
            let signal = a.squared()?.times(Rational::reduced(1, r)?)?;
            let residual = total.minus(a)?.squared()?.times(Rational::reduced(1, p)?)?;
            signal.plus(residual)?
        };
        Ok(cost.compare(energy) != Ordering::Greater)
    };
    let (mut low, mut high) = (0, n - p);
    if !fits(high)? {
        return Ok(None);
    }
    while low < high {
        let middle = low + (high - low) / 2;
        if fits(middle)? {
            high = middle;
        } else {
            low = middle + 1;
        }
    }
    Ok(Some(low))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn q(value: &str) -> Rational {
        value.parse().unwrap()
    }

    #[test]
    fn exact_comb_domain_and_obstructions() {
        for m in [4, 8] {
            for gap in m..=m * m / 2 {
                let roots = 2 * gap - 1;
                let degree = m * m - 2 * gap;
                assert_eq!(signed_comb_feasible(m, gap), Ok(roots <= degree));
            }
        }
        for (m, gap) in [(0, 0), (i128::MAX, 1), (4, 3), (8, 33), (16, 16)] {
            assert_eq!(signed_comb_feasible(m, gap), Err(InvalidInput));
        }
    }

    #[test]
    fn hidden_rank_empty_blocks_and_boundaries() {
        for (n, p, a, total, energy, expected) in [
            (4, 1, "3", "12", "84", Some(3)),
            (4, 1, "3", "12", "83", None),
            (4, 1, "3", "12", "171/2", Some(2)),
            (4, 4, "0", "4", "4", Some(0)),
            (4, 4, "1", "4", "3", None),
            (4, 0, "0", "1", "4", None),
            (4, 0, "2", "2", "1", Some(4)),
            (1, 0, "0", "-1", "0", Some(0)),
            (1, 1, "0", "1", "0", None),
            (1_000_000_000, 100, "100", "100", "1/100", Some(999_900)),
        ] {
            assert_eq!(minimum_rank(n, p, q(a), q(total), q(energy)), Ok(expected));
        }
        for (n, p) in [(0, 0), (1, -1), (1, 2), (1_000_000_001, 1), (i128::MIN, 0)] {
            assert_eq!(
                minimum_rank(n, p, q("1"), q("0"), q("0")),
                Err(InvalidInput)
            );
        }
        let max = Rational::integer(i128::MAX);
        assert_eq!(minimum_rank(1, 0, max, max, max), Err(ArithmeticLimit));
        assert_eq!(
            minimum_rank(1, 0, q("-1"), q("0"), q("0")),
            Err(InvalidInput)
        );
        assert_eq!(
            minimum_rank(1, 0, q("1"), q("0"), q("-1")),
            Err(InvalidInput)
        );
    }

    #[test]
    fn reject_ambiguous_or_unrepresentable_inputs() {
        for token in [
            "", "-", "+2", "1/1", "2/4", "0/3", "-0", "00", "1/0", "1/-3", " 1",
        ] {
            assert_eq!(token.parse::<Rational>(), Err(InvalidInput));
        }
        assert_eq!(
            i128::MIN.to_string().parse::<Rational>(),
            Err(ArithmeticLimit)
        );
        assert_eq!(q(&i128::MAX.to_string()).squared(), Err(ArithmeticLimit));
    }

    #[test]
    fn compare_without_widening_or_relaxing_arithmetic() {
        let max = i128::MAX;
        let ordered = [
            Rational::integer(-max),
            Rational::reduced(-max, max - 1).unwrap(),
            q("-1"),
            q("-2/3"),
            q("-3/5"),
            q("0"),
            Rational::reduced(1, max).unwrap(),
            Rational::reduced(1, max - 1).unwrap(),
            q("3/5"),
            q("2/3"),
            q("1"),
            Rational::reduced(max, max - 1).unwrap(),
            Rational::integer(max),
        ];
        for (i, &left) in ordered.iter().enumerate() {
            for (j, &right) in ordered.iter().enumerate() {
                assert_eq!(left.compare(right), i.cmp(&j));
            }
        }
        let epsilon = q("1/100000000000000000000");
        let eta = q("1/100000000000000000001");
        assert_eq!(eta.minus(epsilon), Err(ArithmeticLimit));
        assert_eq!(
            psd_budget(epsilon, eta, q("1/50000000000000000000")),
            Ok(true)
        );
        assert_eq!(psd_budget(epsilon, eta, q("0")), Err(ArithmeticLimit));
    }

    #[test]
    fn rank_controls_and_rational_ceiling() {
        for (lambda, floor) in [("1", 1), ("2", 2), ("9", 3)] {
            assert_eq!(trace_rank(q("3"), q("9"), q("84"), 1, q(lambda)), Ok(floor));
        }
        assert_eq!(
            trace_rank(q("25/4"), q("-1/3"), q("2777/144"), 1, q("1")),
            Ok(1)
        );
        assert_eq!(trace_rank(q("2"), q("-2"), q("0"), 0, q("1")), Ok(0));
        assert_eq!(trace_rank(q("0"), q("9"), q("81"), 1, q("3/2")), Ok(0));
    }

    #[test]
    fn invalid_aggregate_and_overflow() {
        for (a, b, f, p, w) in [
            ("1", "1", "0", 1, "1"),
            ("1", "1", "1", 1, "1"),
            ("1", "1", "1", 0, "1"),
            ("-1", "0", "9", 0, "1"),
            ("1", "0", "9", -1, "1"),
            ("1", "0", "1", 0, "1/2"),
        ] {
            assert_eq!(trace_rank(q(a), q(b), q(f), p, q(w)), Err(InvalidInput));
        }
        let big = q(&i128::MAX.to_string());
        assert_eq!(
            trace_rank(big, q("0"), big, 0, q("1")),
            Err(ArithmeticLimit)
        );
    }

    #[test]
    fn sharp_budget_at_boundary_and_either_side() {
        assert_eq!(psd_budget(q("5"), q("3"), q("2")), Ok(true));
        assert_eq!(psd_budget(q("5"), q("3"), q("199/100")), Ok(false));
        assert_eq!(psd_budget(q("5"), q("3"), q("100")), Ok(true));
        assert_eq!(psd_budget(q("1"), q("0"), q("0")), Ok(true));
        assert_eq!(psd_budget(q("1"), q("1"), q("2")), Err(InvalidInput));
        assert_eq!(psd_budget(q("1"), q("0"), q("-1")), Err(InvalidInput));
    }
}
