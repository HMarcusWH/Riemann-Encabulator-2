//! Opt-in rational certificates for the finite positive-real hinge minimum.
//! The problem commits to the row order as well as the entries and allowed signs.
//! Each matrix row is parsed once. There is no user-supplied triangular factor.

use crate::arithmetic::{integer, Arithmetic, Matrix, Scalar, Vector};
use crate::wire::{array, fields, index, string};
use crate::{canonical_bytes, digest, require, Result, Status, VerificationError};
use num_traits::{One, Signed, Zero};
use serde_json::{json, Value};

pub(crate) const PROBLEM: &str = "positiveRealFilterProblem";
pub(crate) const OPTIMUM: &str = "positiveRealFilterOptimum";
pub(crate) const BOUNDS: &str = "positiveRealFilterBoundsV1";
const MAX_ROWS: usize = 4096;
const MAX_DEPTH: usize = 18;

pub(crate) fn is_rule(name: &str) -> bool {
    matches!(name, PROBLEM | OPTIMUM | BOUNDS)
}

pub(crate) fn check_goal(value: &Value, a: &mut Arithmetic) -> Result<()> {
    let (hash, q, upper) = if value["type"] == BOUNDS {
        let [_, hash, q, upper] = fields(value, ["type", "problemSha256", "lower", "upper"])?;
        (hash, q, Some(upper))
    } else {
        let [_, hash, q] = fields(value, ["type", "problemSha256", "value"])?;
        (hash, q, None)
    };
    let hash = string(hash)?;
    require(
        hash.len() == 64 && hash.bytes().all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f')),
        Status::InvalidInput,
        "expected lowercase SHA-256 digest",
    )?;
    let q = a.parse_scalar(q)?;
    if let Some(upper) = upper {
        let upper = a.parse_scalar(upper)?;
        require(
            !q.is_negative() && q <= upper,
            Status::Rejected,
            "invalid target interval",
        )?;
    }
    Ok(())
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Sign {
    Minus,
    Plus,
}

impl Sign {
    fn parse(value: &Value) -> Result<Self> {
        match string(value)? {
            "-1" => Ok(Self::Minus),
            "1" => Ok(Self::Plus),
            _ => Err(VerificationError::new(Status::InvalidInput, "invalid sign")),
        }
    }

    fn apply(self, x: Scalar) -> Scalar {
        match self {
            Self::Minus => -x,
            Self::Plus => x,
        }
    }
}

pub(crate) struct Problem<'a> {
    original: &'a Value,
    rows: usize,
    columns: usize,
    entries: &'a [Value],
    signs: Vec<Sign>,
}

impl<'a> Problem<'a> {
    pub(crate) fn parse(value: &'a Value, a: &Arithmetic) -> Result<Self> {
        let [kind, rows, columns, entries, signs] =
            fields(value, ["kind", "rows", "columns", "rowMajor", "signs"])?;
        require(
            string(kind)? == "positiveRealHingeV1",
            Status::InvalidInput,
            "invalid filter problem kind",
        )?;
        let rows = index(rows)?;
        let columns = a.explicit_dimension(columns)?;
        require(
            rows > 0 && columns > 0,
            Status::InvalidInput,
            "filter needs a nonempty matrix",
        )?;
        require(
            rows <= MAX_ROWS,
            Status::ResourceLimit,
            "filter row limit exceeded",
        )?;
        let entries = array(entries)?;
        require(
            rows.checked_mul(columns) == Some(entries.len()),
            Status::InvalidInput,
            "filter matrix shape mismatch",
        )?;
        let signs = array(signs)?;
        require(
            matches!(signs.len(), 1 | 2),
            Status::InvalidInput,
            "empty or oversized sign set",
        )?;
        let signs = signs.iter().map(Sign::parse).collect::<Result<Vec<_>>>()?;
        require(
            signs.windows(2).all(|pair| pair[0] < pair[1]),
            Status::InvalidInput,
            "expected unique increasing signs",
        )?;
        Ok(Self {
            original: value,
            rows,
            columns,
            entries,
            signs,
        })
    }

    pub(crate) fn verify(&self, witness: &Value, a: &mut Arithmetic) -> Result<Value> {
        let [sign, coeffs, boundary, value, lower] =
            fields(witness, ["sign", "a", "boundary", "value", "lower"])?;
        let sign = Sign::parse(sign)?;
        require(
            self.signs.contains(&sign),
            Status::Rejected,
            "infeasible global sign",
        )?;
        let q = a.parse_scalar(value)?;
        let coeffs = a.vector(coeffs, self.columns)?;
        check_boundary(&coeffs, string(boundary)?, a)?;
        let lower = array(lower)?;
        require(
            lower.len() == self.signs.len(),
            Status::Rejected,
            "one dual per allowed sign required",
        )?;
        let mut duals = Vec::new();
        for (box_data, &expected) in lower.iter().zip(&self.signs) {
            let [s, weights] = fields(box_data, ["sign", "box"])?;
            require(
                Sign::parse(s)? == expected,
                Status::Rejected,
                "dual signs differ from the ordered problem signs",
            )?;
            duals.push(Dual::parse(expected, array(weights)?, self, a)?);
        }

        self.hinge(sign, &coeffs, &q, &mut duals, a)?;
        for dual in duals {
            dual.check(&q, a)?;
        }
        Ok(json!({
            "type": OPTIMUM,
            "problemSha256": digest(&canonical_bytes(self.original)?),
            "value": value,
        }))
    }

    pub(crate) fn verify_bounds(&self, witness: &Value, a: &mut Arithmetic) -> Result<Value> {
        let [sign, coeffs, boundary, value, upper, lower] = fields(
            witness,
            ["sign", "a", "boundary", "value", "upper", "lower"],
        )?;
        let sign = Sign::parse(sign)?;
        require(
            self.signs.contains(&sign),
            Status::Rejected,
            "infeasible global sign",
        )?;
        let q = a.parse_scalar(value)?;
        let cost = a.parse_scalar(upper)?;
        require(
            !q.is_negative() && q <= cost,
            Status::Rejected,
            "invalid claimed interval",
        )?;
        let coeffs = a.vector(coeffs, self.columns)?;
        crate::bernstein::check(&coeffs, boundary, a)?;

        let lower = array(lower)?;
        require(
            lower.len() == self.signs.len(),
            Status::Rejected,
            "one dual per allowed sign required",
        )?;
        let mut duals = Vec::with_capacity(lower.len());
        let mut moments = Vec::with_capacity(lower.len());
        let mut attained = false;
        for (box_data, &expected) in lower.iter().zip(&self.signs) {
            let [s, weights, bound, contacts] =
                fields(box_data, ["sign", "box", "value", "contacts"])?;
            require(
                Sign::parse(s)? == expected,
                Status::Rejected,
                "dual signs differ from the ordered problem signs",
            )?;
            duals.push(Dual::parse(expected, array(weights)?, self, a)?);
            let bound = a.parse_scalar(bound)?;
            require(
                bound >= q,
                Status::Rejected,
                "sign bound below claimed minimum",
            )?;
            attained |= bound == q;
            moments.push(contact_moments(bound, array(contacts)?, self.columns, a)?);
        }
        require(
            attained,
            Status::Rejected,
            "lower endpoint differs from minimum sign bound",
        )?;
        self.hinge(sign, &coeffs, &cost, &mut duals, a)?;
        for (expected, dual) in moments.iter().zip(duals) {
            require(
                dual.moments == *expected,
                Status::Rejected,
                "contact moments do not match signed box",
            )?;
        }
        Ok(json!({
            "type": BOUNDS,
            "problemSha256": digest(&canonical_bytes(self.original)?),
            "lower": value,
            "upper": upper,
        }))
    }

    fn hinge(
        &self,
        sign: Sign,
        coeffs: &[Scalar],
        target: &Scalar,
        duals: &mut [Dual],
        a: &mut Arithmetic,
    ) -> Result<()> {
        // All rows pass through the same arithmetic meter and the same polynomial.
        // Streaming a single row keeps the working vector dimension bounded.
        let mut cost = Scalar::zero();
        for (i, row) in self.entries.chunks_exact(self.columns).enumerate() {
            a.tick()?;
            let row = row
                .iter()
                .map(|x| a.parse_scalar(x))
                .collect::<Result<Vector>>()?;
            let result = sign.apply(a.dot(&row, coeffs)?);
            cost = a.add(&cost, &result.max(Scalar::zero()))?;
            for dual in duals.iter_mut() {
                if let Some(weight) = &dual.weights[i] {
                    for (moment, entry) in dual.moments.iter_mut().zip(&row) {
                        let term = a.mul(weight, entry)?;
                        *moment = a.add(moment, &term)?;
                    }
                }
            }
        }
        require(
            cost == *target,
            Status::Rejected,
            "incorrect hinge objective",
        )?;
        Ok(())
    }
}

// For any feasible b, the hinge dominates the signed box pairing.
// If the moments equal q e_0 + sum t_k (T_j(x_k))_j, this pairing is
// q + sum t_k P_b(x_k) >= q because b_0 = 1 and P_b is nonnegative.
fn contact_moments(
    bound: Scalar,
    contacts: &[Value],
    columns: usize,
    a: &mut Arithmetic,
) -> Result<Vector> {
    require(
        contacts.len() <= columns,
        Status::InvalidInput,
        "too many contacts",
    )?;
    let mut expected = vec![Scalar::zero(); columns];
    expected[0] = bound;
    let mut last = None;
    for pair in contacts {
        let [x, mass] = array(pair)? else {
            return Err(VerificationError::new(
                Status::InvalidInput,
                "expected a contact point and mass",
            ));
        };
        let x = a.parse_scalar(x)?;
        let mass = a.parse_scalar(mass)?;
        require(
            mass.is_positive() && x.abs() <= Scalar::one() && last.as_ref().is_none_or(|t| t < &x),
            Status::Rejected,
            "contacts need increasing points in [-1,1] and positive masses",
        )?;
        let (mut prev, mut cur) = (Scalar::one(), x.clone());
        for (j, moment) in expected.iter_mut().enumerate() {
            if j >= 2 {
                let twice = a.mul(&integer(2), &x)?;
                let term = a.mul(&twice, &cur)?;
                (prev, cur) = (cur, a.sub(&term, &prev)?);
            }
            let term = a.mul(&mass, if j == 0 { &prev } else { &cur })?;
            *moment = a.add(moment, &term)?;
        }
        last = Some(x);
    }
    Ok(expected)
}

struct Dual {
    weights: Vec<Option<Scalar>>,
    moments: Vector,
}

impl Dual {
    fn parse(
        sign: Sign,
        pairs: &[Value],
        problem: &Problem<'_>,
        a: &mut Arithmetic,
    ) -> Result<Self> {
        require(
            pairs.len() <= problem.rows,
            Status::InvalidInput,
            "too many box coefficients",
        )?;
        let mut weights = vec![None; problem.rows];
        let mut previous = None;
        for pair in pairs {
            let [row, value] = array(pair)? else {
                return Err(VerificationError::new(
                    Status::InvalidInput,
                    "expected an index and a box coefficient",
                ));
            };
            a.tick()?;
            let row = index(row)?;
            require(
                row < problem.rows && previous.is_none_or(|last| last < row),
                Status::InvalidInput,
                "box indices must be distinct, increasing and in range",
            )?;
            let weight = a.parse_scalar(value)?;
            require(
                weight.is_positive() && weight <= Scalar::one(),
                Status::Rejected,
                "sparse box coefficients must be in (0,1]",
            )?;
            weights[row] = Some(sign.apply(weight));
            previous = Some(row);
        }
        Ok(Self {
            weights,
            moments: vec![Scalar::zero(); problem.columns],
        })
    }

    fn check(mut self, q: &Scalar, a: &mut Arithmetic) -> Result<()> {
        // For each permitted sign the hinge dominates the box pairing. A
        // nonnegative circle polynomial has a trace-one PSD Gram representation
        // (Fejér–Riesz), so the pairing with T is at least q when T - qI is PSD.
        self.moments[0] = a.sub(&self.moments[0], q)?;
        let lower: Matrix = (0..self.moments.len())
            .map(|i| self.moments[..=i].iter().rev().cloned().collect())
            .collect();
        check_psd(lower, a)
    }
}

// Exact Schur complements on the lower triangle. A zero diagonal of a
// semidefinite matrix forces the corresponding off-diagonal entries to vanish.
fn check_psd(mut lower: Matrix, a: &mut Arithmetic) -> Result<()> {
    for i in 0..lower.len() {
        a.tick()?;
        let pivot = lower[i][i].clone();
        require(
            !pivot.is_negative(),
            Status::Rejected,
            "negative shifted Toeplitz pivot",
        )?;
        if pivot.is_zero() {
            require(
                lower[i + 1..].iter().all(|row| row[i].is_zero()),
                Status::Rejected,
                "nonzero entry at zero Toeplitz pivot",
            )?;
            continue;
        }
        for j in i + 1..lower.len() {
            let ratio = a.div(&lower[j][i], &pivot)?;
            for row in &mut lower[j..] {
                let term = a.mul(&ratio, &row[i])?;
                row[j] = a.sub(&row[j], &term)?;
            }
        }
    }
    Ok(())
}

fn check_boundary(coeffs: &[Scalar], method: &str, a: &mut Arithmetic) -> Result<()> {
    require(
        coeffs[0].is_one(),
        Status::Rejected,
        "constant coefficient must equal one",
    )?;
    match method {
        "l1" => {
            let mut norm = Scalar::zero();
            for x in &coeffs[1..] {
                norm = a.add(&norm, &x.abs())?;
            }
            require(norm <= Scalar::one(), Status::Rejected, "l1 bound failed")
        }
        "chebyshev" => chebyshev(coeffs, a),
        _ => Err(VerificationError::new(
            Status::Unsupported,
            "unknown boundary proof",
        )),
    }
}

fn chebyshev(coeffs: &[Scalar], a: &mut Arithmetic) -> Result<()> {
    // |T_j'(x)| <= j^2 on [-1,1]. Bound the variation of the real part from
    // each midpoint. A failed enclosure at maximum depth leaves the case open.
    let mut slope = Scalar::zero();
    for (j, x) in coeffs.iter().enumerate().skip(1) {
        let term = a.mul(&integer((j * j) as i32), &x.abs())?;
        slope = a.add(&slope, &term)?;
    }
    let two = integer(2);
    let mut cells = vec![(integer(-1), integer(1), 0)];
    while let Some((lo, hi, depth)) = cells.pop() {
        a.tick()?;
        let sum = a.add(&lo, &hi)?;
        let center = a.div(&sum, &two)?;
        let width = a.sub(&hi, &lo)?;
        let radius = a.div(&width, &two)?;
        let (mut y, mut z) = (Scalar::one(), center.clone());
        let mut value = Scalar::one();
        for coeff in &coeffs[1..] {
            let term = a.mul(coeff, &z)?;
            value = a.add(&value, &term)?;
            let double = a.mul(&two, &center)?;
            let product = a.mul(&double, &z)?;
            (y, z) = (z, a.sub(&product, &y)?);
        }
        require(
            !value.is_negative(),
            Status::Rejected,
            "negative real part on the unit circle",
        )?;
        if value < a.mul(&slope, &radius)? {
            require(
                depth < MAX_DEPTH,
                Status::ResourceLimit,
                "Chebyshev subdivision depth exhausted",
            )?;
            cells.push((center.clone(), hi, depth + 1));
            cells.push((lo, center, depth + 1));
        }
    }
    Ok(())
}
