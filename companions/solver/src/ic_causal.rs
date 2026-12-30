//! Causal Schur elimination over integral sequences, indexed by nonnegative periods.
//!
//! Each period concatenates one copy of each listed cell. Its coordinates use
//! pivot-first order in each degree. D(z) = Σ D_j z^j, with z the right shift
//! inserting zero in the first position. F^s imposes zero on periods below s.
//! All four submatrices have nonnegative powers, so each output coefficient
//! depends on a finite prefix. The proof describes every prefix simultaneously.
//!
//! If d = det A and H = adj A, then A⁻¹ = H/d and S = (d F − C H B)/d.
//! For products and completions, d must have unit constant coefficient. On
//! finite support it must be a polynomial unit, since the inverse of A on
//! the free `Z[z]`-module would also commute with z. Both tests concern this
//! choice of pivot, not all possible changes of basis.
use num_bigint::BigInt as Z;
use num_traits::{One, Signed, Zero};
use serde_json::{json, Value};

mod nonseparation;
mod pivot;
mod projection;
mod shear;

type Result<T> = std::result::Result<T, String>;

fn require(ok: bool, why: &str) -> Result<()> {
    ok.then_some(()).ok_or_else(|| why.to_owned())
}

fn array(v: &Value) -> Result<&[Value]> {
    v.as_array()
        .map(Vec::as_slice)
        .ok_or_else(|| "expected causal array".to_owned())
}

fn integer(v: &Value) -> Result<Z> {
    let s = v.as_str().ok_or("expected decimal coefficient")?;
    require(s.len() <= 21, "causal coefficient exceeds 64 bits")?;
    let z = s.parse::<Z>().map_err(|_| "invalid causal integer")?;
    require(
        z.to_string() == s && z.bits() <= 64,
        "invalid causal coefficient",
    )?;
    Ok(z)
}

#[derive(Clone, Debug, Default)]
struct Polynomial(Vec<Z>); // zero has an empty coefficient vector internally

impl Polynomial {
    fn trim(&mut self) {
        while self.0.last().is_some_and(Z::is_zero) {
            self.0.pop();
        }
    }

    fn set(&mut self, lag: usize, z: Z) {
        if !z.is_zero() {
            self.0.resize_with(lag + 1, Z::zero);
            self.0[lag] = z;
        }
    }

    fn one() -> Self {
        Self(vec![Z::one()])
    }

    fn coefficient(&self, n: usize) -> Z {
        self.0.get(n).cloned().unwrap_or_default()
    }

    fn negate(&mut self) {
        for z in &mut self.0 {
            *z = -std::mem::take(z);
        }
    }

    fn add_product(&mut self, a: &Self, b: &Self, minus: bool) {
        if a.0.is_empty() || b.0.is_empty() {
            return;
        }
        let length = a.0.len() + b.0.len() - 1;
        if length > self.0.len() {
            self.0.resize_with(length, Z::zero);
        }
        for (i, x) in a.0.iter().enumerate().filter(|(_, x)| !x.is_zero()) {
            for (j, y) in b.0.iter().enumerate().filter(|(_, y)| !y.is_zero()) {
                if minus {
                    self.0[i + j] -= x * y;
                } else {
                    self.0[i + j] += x * y;
                }
            }
        }
        self.trim();
    }

    // Coefficient n of q is the unique solution of d[0] q[n] =
    // numerator[n] - Σ_{j=1..n} d[j] q[n-j]. Increasing the truncation
    // length cannot change any earlier coefficient.
    fn quotient(&self, d: &Self, levels: usize) -> Result<Self> {
        let mut q = Vec::with_capacity(levels);
        for n in 0..levels {
            let mut r = self.coefficient(n);
            for j in 1..=n.min(d.0.len() - 1) {
                r -= &d.0[j] * &q[n - j];
                require(r.bits() <= 4096, "budget")?;
            }
            q.push(r * &d.0[0]); // 1 / d[0] = d[0]
        }
        let mut result = Self(q);
        result.trim();
        Ok(result)
    }
}

#[derive(Clone, Debug)]
struct Matrix {
    rows: Vec<Vec<Polynomial>>,
    width: usize,
}

impl Matrix {
    fn zero(height: usize, width: usize) -> Self {
        Self {
            rows: vec![vec![Polynomial::default(); width]; height],
            width,
        }
    }

    fn block(&self, i: usize, j: usize, height: usize, width: usize) -> Self {
        Self {
            rows: self.rows[i..i + height]
                .iter()
                .map(|r| r[j..j + width].to_owned())
                .collect(),
            width,
        }
    }

    fn product(&self, right: &Self) -> Self {
        let mut out = Self::zero(self.rows.len(), right.width);
        for (row, result) in self.rows.iter().zip(&mut out.rows) {
            for (a, rhs) in row.iter().zip(&right.rows) {
                if a.0.is_empty() {
                    continue;
                }
                for (value, b) in result.iter_mut().zip(rhs) {
                    value.add_product(a, b, false);
                }
            }
        }
        out
    }

    fn sub_from_scaled(&self, scale: &Polynomial, other: &Self) -> Self {
        let mut result = self.clone();
        for (t, a) in result
            .rows
            .iter_mut()
            .flatten()
            .zip(other.rows.iter().flatten())
        {
            t.negate();
            t.add_product(scale, a, false);
        }
        result
    }

    // Alternating subset expansion. For each column subset, the selected
    // rows are the first |subset| rows in the minor. Sign counts inversions
    // contributed by the final column. Includes the 0-by-0 determinant.
    fn minor(&self, row_mask: usize, col_mask: usize) -> Polynomial {
        let positions = |mask: usize| {
            (0..self.width.max(self.rows.len())).filter(move |i| mask & (1 << i) != 0)
        };
        let rows: Vec<_> = positions(row_mask).collect();
        let cols: Vec<_> = positions(col_mask).collect();
        let mut dp = vec![Polynomial::default(); 1 << cols.len()];
        dp[0] = Polynomial::one();
        for mask in 1..dp.len() {
            let row = &self.rows[rows[mask.count_ones() as usize - 1]];
            let mut det = Polynomial::default();
            for (j, &c) in cols.iter().enumerate() {
                if mask & (1 << j) != 0 {
                    let negative = (mask >> (j + 1)).count_ones() % 2 == 1;
                    det.add_product(&dp[mask ^ (1 << j)], &row[c], negative);
                }
            }
            dp[mask] = det;
        }
        dp.pop().expect("nonempty subset table")
    }

    fn det_adj(&self) -> (Polynomial, Self) {
        let n = self.width;
        // Newton identities over Z[t]. Each division is exact coefficient by
        // coefficient, including at a singular pivot. Keep only the previous
        // iterate. In particular a supplied block never enumerates minors.
        if n >= 4 {
            let mut b = Self::zero(n, n);
            for (i, row) in b.rows.iter_mut().enumerate() {
                row[i] = Polynomial::one();
            }
            for k in 1..=n {
                let mut t = self.product(&b);
                let mut ck = Polynomial::default();
                for (i, row) in t.rows.iter().enumerate() {
                    ck.add_product(&row[i], &Polynomial::one(), true);
                }
                for z in &mut ck.0 {
                    debug_assert!((&*z % k).is_zero());
                    *z /= k;
                }
                if k == n {
                    if n % 2 == 1 {
                        ck.negate();
                    } else {
                        for entry in b.rows.iter_mut().flatten() {
                            entry.negate();
                        }
                    }
                    return (ck, b);
                }
                for (i, row) in t.rows.iter_mut().enumerate() {
                    row[i].add_product(&ck, &Polynomial::one(), false);
                }
                b = t;
            }
        }
        let mask = (1 << n) - 1;
        let mut adj = Self::zero(n, n);
        for (i, row) in adj.rows.iter_mut().enumerate() {
            for (j, value) in row.iter_mut().enumerate() {
                *value = self.minor(mask ^ (1 << j), mask ^ (1 << i));
                if (i + j) % 2 == 1 {
                    value.negate();
                }
            }
        }
        (self.minor(mask, mask), adj)
    }

    fn length(&self) -> usize {
        self.rows
            .iter()
            .flatten()
            .map(|p| p.0.len())
            .max()
            .unwrap_or(0)
            .max(1)
    }

    fn series(&self, count: usize) -> Value {
        let mut coefficients = Vec::with_capacity(count);
        for n in 0..count {
            let matrix = self
                .rows
                .iter()
                .map(|row| {
                    row.iter()
                        .map(|p| p.coefficient(n).to_string())
                        .collect::<Vec<_>>()
                })
                .collect::<Vec<_>>();
            coefficients.push(matrix);
        }
        json!(coefficients)
    }

    fn expand(&self, d: &Polynomial, levels: usize, negative: bool) -> Result<Value> {
        let mut out = self.clone();
        for p in out.rows.iter_mut().flatten() {
            *p = p.quotient(d, levels)?;
            if negative {
                p.negate();
            }
        }
        Ok(out.series(levels))
    }

    // Recognize a single delay by comparing polynomials EXACTLY. A long
    // run of zero coefficients does not imply a finite or monomial tail.
    fn monomial_quotient(&self, d: &Polynomial) -> Option<(usize, Self)> {
        let delay = self
            .rows
            .iter()
            .flatten()
            .filter_map(|p| p.0.iter().position(|v| !v.is_zero()))
            .min()
            .unwrap_or(0);
        let mut matrix = self.clone();
        for p in matrix.rows.iter_mut().flatten() {
            if p.0.is_empty() {
                continue;
            }
            let m = &p.0[delay] * &d.0[0];
            if p.0.len() != d.0.len() + delay
                || d.0
                    .iter()
                    .enumerate()
                    .any(|(i, a)| &m * a != p.0[i + delay])
            {
                return None;
            }
            *p = Polynomial(vec![m]);
        }
        Some((delay, matrix))
    }

    // Determinantal divisors of the constant matrix M. All entries of M
    // are coefficients of the numerator up to sign. With rank ≤ 6 and
    // 64-bit inputs, even a full minor has fewer than 4096 bits.
    fn smith(&self) -> Vec<Z> {
        let mut previous = Z::one();
        let mut factors = vec![];
        for size in 1..=self.width.min(self.rows.len()) {
            let subsets =
                |n: usize| (1usize..1usize << n).filter(|mask| mask.count_ones() as usize == size);
            let mut gcd = Z::zero();
            'rows: for rows in subsets(self.rows.len()) {
                for cols in subsets(self.width) {
                    let mut b = self.minor(rows, cols).coefficient(0).abs();
                    while !b.is_zero() {
                        let rem = &gcd % &b;
                        gcd = b;
                        b = rem;
                    }
                    if gcd.is_one() {
                        break 'rows;
                    }
                }
            }
            if gcd.is_zero() {
                break;
            }
            factors.push(&gcd / previous);
            previous = gcd;
        }
        factors
    }
}

pub(super) struct Input {
    d: Matrix,
    p: usize,
    finite_support: bool,
    require_strong: bool,
}

struct Problem {
    a: Matrix,
    b: Matrix,
    c: Matrix,
    f: Matrix,
    finite_support: bool,
    require_strong: bool,
}

impl Input {
    pub(super) fn parse(subject: &Value, allow_automatic: bool) -> Result<Self> {
        let keys = ["kind", "assembly", "cells", "bands", "objective"];
        let obj = subject.as_object().ok_or("expected causal object")?;
        require(
            obj.len() == keys.len() && keys.iter().all(|k| obj.contains_key(*k)),
            "unexpected or missing causal field",
        )?;
        require(subject["kind"] == "causal_complex", "invalid causal kind")?;
        let finite_support = match subject["assembly"].as_str() {
            Some("product" | "completion") => false,
            Some("direct_sum") => true,
            _ => return Err("unsupported assembly".to_owned()),
        };
        let require_strong = match subject["objective"].as_str() {
            Some("compression") => false,
            Some("strong") => true,
            _ => return Err("unsupported causal objective".to_owned()),
        };
        let cells = array(&subject["cells"])?;
        require((1..=8).contains(&cells.len()), "invalid cell count")?;
        let mut dimensions = [0usize; 3];
        for cell in cells {
            let shape = array(cell)?;
            require(shape.len() == 3, "expected [pivot,source,target]")?;
            let mut total = 0;
            for (width, field) in dimensions.iter_mut().zip(shape) {
                let v = field
                    .as_u64()
                    .filter(|k| *k <= 42)
                    .ok_or("invalid cell width")? as usize;
                *width += v;
                total += v;
            }
            require(total > 0, "empty cell")?;
        }
        let [p, x, y] = dimensions;
        require(
            if p == 0 && allow_automatic {
                (1..=7).contains(&x) && (1..=7).contains(&y)
            } else {
                p > 0 && p <= 42 && x <= 6 && y <= 6
            },
            "invalid aggregate widths",
        )?;
        let bands = array(&subject["bands"])?;
        require(
            (1..=7).contains(&bands.len()),
            "expected one to seven causal bands",
        )?;
        // Bound convolution work before allocating the large-block iteration.
        require(
            p.pow(4) * bands.len().pow(2) <= 3_211_264,
            "causal block work",
        )?;
        // Each bordered minor is a sum of at most ((p+1)*bands)^(p+1)
        // products. Bound witness bits before the determinant iteration.
        let mut max_bits = 0;
        let mut d = Matrix::zero(p + y, p + x);
        for (lag, band) in bands.iter().enumerate() {
            let rows = array(band)?;
            require(rows.len() == p + y, "wrong number of rows")?;
            for (row, src) in d.rows.iter_mut().zip(rows) {
                let entries = array(src)?;
                require(entries.len() == p + x, "wrong number of columns")?;
                for (coeff, v) in row.iter_mut().zip(entries) {
                    let z = integer(v)?;
                    max_bits = max_bits.max(z.bits() as usize);
                    coeff.set(lag, z);
                }
            }
        }
        let choices = ((p + 1) * bands.len()).ilog2() as usize + 1;
        require(
            (p + 1) * (max_bits + choices) <= 2048,
            "causal witness bits",
        )?;
        Ok(Self {
            d,
            p,
            finite_support,
            require_strong,
        })
    }

    fn problem(self) -> Problem {
        let Self {
            d,
            p,
            finite_support,
            require_strong,
        } = self;
        let (x, y) = (d.width - p, d.rows.len() - p);
        Problem {
            a: d.block(0, 0, p, p),
            b: d.block(0, p, p, x),
            c: d.block(p, 0, y, p),
            f: d.block(p, p, y, x),
            finite_support,
            require_strong,
        }
    }

    pub(super) fn solve(mut self) -> Result<Value> {
        if self.p != 0 {
            return solve_problem(self.problem());
        }
        let Some(selected) = self.select() else {
            return Ok(
                json!({"witness":{"selected":null},"conclusion":{"status":"unknown","compression":false,
                        "obstruction":null,"convergence":null,"selected":null}}),
            );
        };
        let mut answer = solve_problem(self.problem())?;
        answer["witness"]["selected"] = selected.clone();
        answer["conclusion"]["selected"] = selected;
        Ok(answer)
    }

    pub(super) fn truncation(mut self, levels: usize) -> Result<Value> {
        require((1..=64).contains(&levels), "invalid truncation level")?;
        if self.p != 0 {
            return truncate(self.problem(), levels);
        }
        let selected = self.select().ok_or("no admissible coordinate pivot")?;
        let mut answer = truncate(self.problem(), levels)?;
        answer["selected"] = selected;
        Ok(answer)
    }
}

impl Problem {
    fn reduce(&self) -> Reduction {
        let (det, adj) = self.a.det_adj();
        let numerator = self
            .c
            .product(&adj)
            .product(&self.b)
            .sub_from_scaled(&det, &self.f);
        Reduction {
            det,
            adj,
            numerator,
        }
    }
}

struct Reduction {
    det: Polynomial,
    adj: Matrix,
    numerator: Matrix,
}

impl Reduction {
    fn obstruction(&self, direct_sum: bool) -> Option<&'static str> {
        if !self.det.coefficient(0).abs().is_one() {
            Some("pivot_at_zero")
        } else if direct_sum && self.det.0.len() > 1 {
            Some("infinite_inverse")
        } else {
            None
        }
    }

    fn witness(&self) -> Value {
        let det: Vec<_> = (0..self.det.0.len().max(1))
            .map(|k| self.det.coefficient(k).to_string())
            .collect();
        json!({"det":det,"adj":self.adj.series(self.adj.length()),"numerator":self.numerator.series(self.numerator.length())})
    }
}

// For S = z^k M, cohomology in degrees zero and one is respectively the
// repeated kernel, and k free head layers followed by the repeated cokernel.
// Cycles stabilize by k and the Double subgroups are zero by k. Thus RE and W
// vanish even when the direct-sum target itself fails the completeness test.
// A nonzero repeated class gives compatible finite partial sums with no
// finite-support lift. With no repeated classes the target has finite length.
fn convergence(delay: usize, m: &Matrix, finite_support: bool) -> (Value, bool) {
    let smith = m.smith();
    let kernel = m.width - smith.len();
    let cokernel = m.rows.len() - smith.len();
    let torsion: Vec<_> = smith
        .iter()
        .filter(|x| !x.is_one())
        .map(Z::to_string)
        .collect();
    let complete = !finite_support || (kernel == 0 && cokernel == 0 && torsion.is_empty());
    let factors: Vec<_> = smith.iter().map(Z::to_string).collect();
    (
        json!({"delay":delay,"smith":factors,"kernel_free":kernel,"cokernel_free":cokernel,"torsion":torsion,
             "head_free":delay*m.rows.len(),"complete":complete,"re_zero":true,"w_zero":true,"strong":complete}),
        complete,
    )
}

/// Check the bounded syntax and dimensions without doing elimination.
pub fn validate(subject: &Value) -> Result<()> {
    Input::parse(subject, false).map(|_| ())
}

/// Construct the exact rational-series witness. An obstruction to the
/// selected pivot does not rule out a different contraction of the complex.
pub fn solve(subject: &Value) -> Result<Value> {
    Input::parse(subject, false)?.solve()
}

/// A one-way quotient needs a polynomial row correction, not an inverse.
/// These are proposals only. The caller meters each attempted reduction.
/// Truncation and the ordinary automatic compression policy stay unchanged.
pub(crate) fn quotient_pivots(
    subject: &Value,
    deep: bool,
    meter: &mut crate::Meter,
) -> Result<Vec<Value>> {
    let input = Input::parse(subject, true)?;
    let mut picks = vec![];
    if deep
        && input.p == 1
        && input.finite_support
        && input.require_strong
        && input.d.rows[0][0].0.len() == 2
    {
        // The prescribed pivot is the only permitted coordinate.
        picks.push(Value::Null);
    }
    if input.finite_support && input.require_strong && input.p == 0 {
        // Scalar projections and the linear shear both require every entry
        // in this column to be divisible by the chosen pivot. Charge a
        // prefix division and multiply-back for each candidate and row.
        let y = input.d.rows.len();
        let b = array(&subject["bands"])?.len();
        meter.charge(2 * input.d.width * y * y * b * b)?;
        for (i, row) in input.d.rows.iter().enumerate() {
            for (j, f) in row.iter().enumerate() {
                if f.0.len() > 1
                    && (!deep || f.0.len() == 2)
                    && f.coefficient(0).abs().is_one()
                    && input
                        .d
                        .rows
                        .iter()
                        .all(|other| projection::divide(&other[j], f).is_some())
                {
                    picks.push(json!([i, j]));
                }
            }
        }
    }
    Ok(picks)
}

pub(crate) fn deep_class_at(subject: &Value, pick: &Value) -> Result<Option<Value>> {
    let mut input = Input::parse(subject, true)?;
    let automatic = input.p == 0;
    if automatic {
        require(pick.is_array(), "expected scalar pivot")?;
        input.choose(pick)?;
    } else {
        require(input.p == 1 && pick.is_null(), "unexpected class pivot")?;
    }
    let problem = input.problem();
    let r = problem.reduce();
    let Some(proof) = nonseparation::detect(&problem, &r) else {
        return Ok(None);
    };
    let mut w = r.witness();
    w["nonseparation"] = proof;
    let mut claim = json!({"status":"obstructed","compression":false,"convergence":null,
                           "obstruction":"nonseparated_target","pivot_obstruction":"infinite_inverse"});
    if automatic {
        w["selected"] = pick.clone();
        claim["selected"] = pick.clone();
    }
    Ok(Some(json!({"witness":w,"conclusion":claim})))
}

pub(crate) fn quotient_at(subject: &Value, pick: &Value) -> Result<Option<Value>> {
    let mut input = Input::parse(subject, true)?;
    require(
        input.p == 0 && input.finite_support && input.require_strong,
        "unexpected projected pivot",
    )?;
    input.choose(pick)?;
    let mut answer = solve_problem(input.problem())?;
    if answer["witness"].get("projection").is_none() {
        return Ok(None);
    }
    answer["witness"]["selected"] = pick.clone();
    answer["conclusion"]["selected"] = pick.clone();
    Ok(Some(answer))
}

/// A contracted proof claims the stated pivot works. It makes no claim
/// of lexicographic minimality. Replay that pivot without searching minors.
pub(crate) fn replay_choice(subject: &Value, selected: &Value) -> Result<Value> {
    let mut input = Input::parse(subject, true)?;
    if input.p != 0 {
        require(selected.is_null(), "unexpected pivot")?;
        return solve_problem(input.problem());
    }
    if selected.is_null() {
        // An open checkpoint has no mathematical verdict.
        return input.solve();
    }
    input.choose(selected)?;
    let mut answer = solve_problem(input.problem())?;
    require(
        answer["conclusion"]["compression"] == true,
        "inadmissible pivot",
    )?;
    answer["witness"]["selected"] = selected.clone();
    answer["conclusion"]["selected"] = selected.clone();
    Ok(answer)
}

fn solve_problem(problem: Problem) -> Result<Value> {
    let reduction = problem.reduce();
    let mut obstruction = reduction.obstruction(problem.finite_support);
    let compressed = obstruction.is_none();
    let mut status = if compressed {
        "certified"
    } else if problem.require_strong {
        // A failed pivot cannot refute convergence of the original complex.
        "unknown"
    } else {
        "obstructed"
    };
    let mut witness = reduction.witness();
    let mut target = Value::Null;
    if compressed {
        if let Some((delay, m, ops)) = shear::normalize(&reduction.numerator, &reduction.det) {
            if ops.as_array().is_some_and(|ops| !ops.is_empty()) {
                witness["shears"] = ops;
            }
            let (claim, strong) = convergence(delay, &m, problem.finite_support);
            target = claim;
            if problem.require_strong && !strong {
                status = "obstructed";
                obstruction = Some("incomplete_target");
            }
        } else if problem.require_strong {
            status = "unknown";
        }
    } else if problem.require_strong && obstruction == Some("infinite_inverse") {
        if let Some((projected, proof)) = projection::detect(&problem, &reduction) {
            witness["projection"] = proof;
            return Ok(json!({
                "conclusion":{"status":"obstructed","compression":false,"convergence":null,
                    "obstruction":"incomplete_target","pivot_obstruction":obstruction,
                    "projected_target":projected},
                "witness":witness
            }));
        }
    }
    Ok(json!({
        "conclusion":{"status":status,"compression":compressed,"obstruction":obstruction,"convergence":target},
        "witness":witness
    }))
}

/// Realize the contraction modulo z^levels. A⁻¹ is the nonzero block of
/// h. The inclusion inserts −A⁻¹B above the identity in degree zero and
/// zero above it in degree one. Projection drops the pivot in degree zero
/// and adds −CA⁻¹ times the pivot component in degree one.
pub fn truncation(subject: &Value, levels: usize) -> Result<Value> {
    require((1..=64).contains(&levels), "invalid truncation level")?;
    Input::parse(subject, false)?.truncation(levels)
}

fn truncate(problem: Problem, levels: usize) -> Result<Value> {
    let r = problem.reduce();
    require(
        r.obstruction(problem.finite_support).is_none(),
        "selected pivot not invertible",
    )?;
    Ok(json!({
        "inverse":r.adj.expand(&r.det,levels,false)?,
        "reduced":r.numerator.expand(&r.det,levels,false)?,
        "inclusion_correction":r.adj.product(&problem.b).expand(&r.det,levels,true)?,
        "projection_correction":problem.c.product(&r.adj).expand(&r.det,levels,true)?
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn problem(cells: Value, bands: Value) -> Value {
        json!({"kind":"causal_complex","objective":"strong","assembly":"completion",
               "cells":cells,"bands":bands})
    }
    fn claim(q: &Value) -> Value {
        solve(q).unwrap()["conclusion"].take()
    }
    fn coefficient(series: &Value, n: usize, i: usize, j: usize) -> i128 {
        if n >= series.as_array().unwrap().len() {
            return 0;
        }
        series[n][i][j].as_str().unwrap().parse().unwrap()
    }

    #[test]
    fn both_inverse_identities_and_both_chain_maps_at_every_prefix() {
        // Unimodular A(0) with determinant -1. Neither the shifted pivot
        // coefficients nor their products with the inverse commute.
        let q = problem(
            json!([[1, 0, 1], [1, 1, 1]]),
            json!([
                [
                    ["1", "2", "3"],
                    ["1", "1", "1"],
                    ["2", "0", "4"],
                    ["1", "3", "4"]
                ],
                [
                    ["0", "1", "-1"],
                    ["1", "0", "2"],
                    ["0", "1", "2"],
                    ["0", "1", "3"]
                ],
                [
                    ["0", "1", "0"],
                    ["0", "0", "1"],
                    ["3", "0", "1"],
                    ["0", "1", "-2"]
                ]
            ]),
        );
        assert_eq!(claim(&q)["status"], "unknown");
        assert_eq!(claim(&q)["compression"], true);
        let longest = truncation(&q, 14).unwrap();
        for n in 0..14 {
            let prefix = truncation(&q, n + 1).unwrap();
            for key in [
                "inverse",
                "reduced",
                "inclusion_correction",
                "projection_correction",
            ] {
                assert_eq!(
                    prefix[key].as_array().unwrap(),
                    &longest[key].as_array().unwrap()[..=n]
                );
            }
            let d = |t, i, j| coefficient(&q["bands"], t, i, j);
            let inv = |t, i, j| coefficient(&prefix["inverse"], t, i, j);
            let incl = |t, i| coefficient(&prefix["inclusion_correction"], t, i, 0);
            let proj = |t, i, j| coefficient(&prefix["projection_correction"], t, i, j);
            let residual = |i| coefficient(&prefix["reduced"], n, i, 0);
            for i in 0..2 {
                let mut top = d(n, i, 2);
                let mut from_left = d(n, i + 2, 2);
                let mut from_right = from_left;
                for j in 0..2 {
                    let mut left = 0;
                    let mut right = 0;
                    let mut bottom = d(n, i + 2, j);
                    for t in 0..=n {
                        top += d(t, i, j) * incl(n - t, j);
                        from_left += proj(t, i, j) * d(n - t, j, 2);
                        from_right += d(t, i + 2, j) * incl(n - t, j);
                        for k in 0..2 {
                            left += inv(t, i, k) * d(n - t, k, j);
                            right += d(t, i, k) * inv(n - t, k, j);
                            bottom += proj(t, i, k) * d(n - t, k, j);
                        }
                    }
                    assert_eq!(left, i128::from(n == 0 && i == j));
                    assert_eq!(right, left);
                    assert_eq!(bottom, 0);
                }
                assert_eq!(top, 0);
                assert_eq!(from_left, residual(i));
                assert_eq!(from_right, residual(i));
            }
        }
    }

    #[test]
    fn cancellation_of_a_nonpolynomial_inverse_and_delayed_torsion() {
        // A=B=1-z, C=1, F=1+2z. Only A⁻¹ requires infinite support.
        let mut q = problem(
            json!([[1, 1, 1]]),
            json!([[["1", "1"], ["1", "1"]], [["-1", "-1"], ["0", "2"]]]),
        );
        let answer = solve(&q).unwrap();
        assert_eq!(answer["witness"]["det"], json!(["1", "-1"]));
        assert_eq!(answer["witness"]["adj"], json!([[["1"]]]));
        assert_eq!(
            answer["witness"]["numerator"],
            json!([[["0"]], [["2"]], [["-2"]]])
        );
        let target = &answer["conclusion"]["convergence"];
        assert_eq!(target["delay"], 1);
        assert_eq!(target["head_free"], 1);
        assert_eq!(target["torsion"], json!(["2"]));
        assert_eq!(target["strong"], true);
        let prefix = truncation(&q, 64).unwrap();
        assert_eq!(prefix["inverse"][63][0][0], "1");
        assert_eq!(prefix["reduced"][63][0][0], "0");
        q["assembly"] = json!("product");
        assert_eq!(solve(&q).unwrap(), answer);
        q["assembly"] = json!("direct_sum");
        assert_eq!(claim(&q)["obstruction"], "infinite_inverse");
        assert_eq!(claim(&q)["status"], "unknown");
        q["objective"] = json!("compression");
        assert_eq!(claim(&q)["status"], "obstructed");
        assert!(truncation(&q, 2).is_err());
    }

    #[test]
    fn direct_sum_incomplete_or_finite_head_only() {
        // A = I + z E12 has a polynomial inverse. The residual is [2z].
        let mut q = problem(
            json!([[1, 0, 1], [1, 1, 0]]),
            json!([
                [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "0"]],
                [["0", "1", "0"], ["0", "0", "0"], ["0", "0", "2"]]
            ]),
        );
        q["assembly"] = json!("direct_sum");
        let ans = claim(&q);
        assert_eq!(ans["status"], "obstructed");
        assert_eq!(ans["obstruction"], "incomplete_target");
        assert_eq!(ans["compression"], true);
        assert_eq!(ans["convergence"]["re_zero"], true);
        assert_eq!(ans["convergence"]["w_zero"], true);
        assert_eq!(ans["convergence"]["strong"], false);
        q["objective"] = json!("compression");
        assert_eq!(claim(&q)["status"], "certified");
        assert_eq!(truncation(&q, 3).unwrap()["inverse"][1][0][1], "-1");
        q["objective"] = json!("strong");
        q["bands"][1][2][2] = json!("-1");
        let target = &claim(&q)["convergence"];
        assert_eq!(target["strong"], true);
        assert_eq!(target["head_free"], 1);
        assert_eq!(target["torsion"], json!([]));
    }

    #[test]
    fn rectangular_map_and_missing_cochain_groups() {
        // 2 and 3 give invariant factors 1 and 6.
        let q = problem(
            json!([[1, 1, 2], [0, 2, 0]]),
            json!([[
                ["1", "0", "0", "0"],
                ["0", "2", "0", "0"],
                ["0", "0", "3", "0"]
            ]]),
        );
        let target = &claim(&q)["convergence"];
        assert_eq!(target["smith"], json!(["1", "6"]));
        assert_eq!(target["torsion"], json!(["6"]));
        assert_eq!(target["kernel_free"], 1);
        assert_eq!(target["cokernel_free"], 0);
        for (x, y) in [(0, 0), (2, 0), (0, 2), (2, 2)] {
            let mut rows = vec![vec!["0"; 1 + x]; 1 + y];
            rows[0][0] = "1";
            let q = problem(json!([[1, x, y]]), json!([rows]));
            let target = &claim(&q)["convergence"];
            assert_eq!(target["smith"], json!([]));
            assert_eq!(target["kernel_free"], x);
            assert_eq!(target["cokernel_free"], y);
            assert_eq!(target["delay"], 0);
            let r = truncation(&q, 1).unwrap();
            assert_eq!(r["reduced"][0], json!(vec![vec!["0"; x]; y]));
        }
    }

    #[test]
    fn singular_and_nonunit_pivots() {
        for d in ["0", "-2", "18446744073709551615"] {
            let mut q = problem(json!([[1, 0, 0]]), json!([[[d]]]));
            let result = solve(&q).unwrap();
            assert_eq!(result["witness"]["det"], json!([d]));
            assert_eq!(result["conclusion"]["obstruction"], "pivot_at_zero");
            assert_eq!(result["conclusion"]["status"], "unknown");
            assert!(result["conclusion"]["convergence"].is_null());
            q["objective"] = json!("compression");
            assert_eq!(claim(&q)["status"], "obstructed");
            assert!(truncation(&q, 1).is_err());
        }
    }

    #[test]
    fn late_term_refutes_single_delay_even_when_early_prefix_is_zero() {
        // The inverse of I - z^6 J, J the six-dimensional Jordan shift,
        // couples the first and last pivot with lag 30. A feedthrough
        // term at degree 6 makes S nonmonomial.
        let mut bands = vec![vec![vec!["0"; 7]; 7]; 7];
        for i in 0..6 {
            bands[0][i][i] = "1";
            if i < 5 {
                bands[6][i][i + 1] = "-1";
            }
        }
        bands[0][5][6] = "1";
        bands[0][6][0] = "1";
        bands[6][6][6] = "2";
        let mut q = problem(json!([[6, 1, 1]]), json!(bands));
        assert_eq!(claim(&q)["status"], "unknown");
        let s = &truncation(&q, 31).unwrap()["reduced"];
        assert_eq!(s[6][0][0], "2");
        assert_eq!(s[30][0][0], "-1");
        q["bands"][6][6][6] = json!("0");
        assert_eq!(claim(&q)["convergence"]["delay"], 30);
    }

    #[test]
    fn strict_schema_and_separate_prefix_budget() {
        let q = problem(json!([[1, 0, 0]]), json!([[["1"]]]));
        assert!(truncation(&q, 0).is_err());
        assert!(truncation(&q, 65).is_err());
        for v in [
            json!("00"),
            json!("+1"),
            json!("-0"),
            json!("18446744073709551616"),
            json!(" 1"),
            json!(1),
            json!(false),
        ] {
            let mut bad = q.clone();
            bad["bands"][0][0][0] = v;
            assert!(validate(&bad).is_err());
        }
        for cells in [
            json!([[0, 0, 0]]),
            json!([[true, 0, 0]]),
            json!([[1, 0]]),
            json!([[17, 0, 0]]),
            json!([[1.0, 0, 0]]),
        ] {
            let mut bad = q.clone();
            bad["cells"] = cells;
            assert!(validate(&bad).is_err());
        }
        let t = "18446744073709551615";
        let big = problem(
            json!([[2, 0, 0]]),
            json!([[["1", t], ["0", "1"]], [["0", "0"], [t, "0"]]]),
        );
        assert_eq!(claim(&big)["status"], "certified");
        assert_eq!(truncation(&big, 35).unwrap_err(), "budget");
    }
}
