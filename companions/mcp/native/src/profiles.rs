//! Bounded JSON adapters for the six separately packaged mathematical profiles.
//! Wide numbers are returned as decimal strings, including inside certificates.

use enc_arbitrary::{ratio::discover_ratio, Arithmetic};
use enc_complex::{
    linear, matrix::ComplexMatrix, GaussianRational as G, HermitianMatrix, Rational128 as Q,
};
use enc_core::elimination::RankWorkspace;
use enc_finite::{
    mobius::SignedPrefixPlan,
    sphere::{SphereBudget, SpherePlan},
};
use enc_lattice as lattice;
use enc_multivariate::{residue, sparse};
use enc_real::Interval;
use serde_json::{json, Value};
use std::fmt::Debug;

type Result<T> = std::result::Result<T, super::Failure>;

// Some profile errors implement Debug only. Preserve concrete causes here,
// before formatting the legacy diagnostic. Size and work limits are distinct.
fn classify(error: &dyn std::any::Any) -> Option<&'static str> {
    use super::core_ops::classify as core_kind;
    use enc_arbitrary::{ArithmeticError, MeteredArithmeticError};
    use linear::ComplexLinearError;

    if let Some(e) = error.downcast_ref::<std::num::ParseIntError>() {
        return core_kind(e);
    }
    if let Some(e) = error.downcast_ref::<enc_core::wide::WideError>() {
        return core_kind(e);
    }
    if let Some(e) = error.downcast_ref::<enc_core::inertia::InertiaError>() {
        return core_kind(e);
    }
    if let Some(e) = error.downcast_ref::<ComplexLinearError>() {
        return match e {
            ComplexLinearError::Arithmetic(e) => core_kind(e),
            ComplexLinearError::Elimination(e) => core_kind(e),
            ComplexLinearError::Solve(e) => core_kind(e),
        };
    }
    match error.downcast_ref::<MeteredArithmeticError>()? {
        MeteredArithmeticError::Arithmetic(ArithmeticError::Capacity) => {
            Some("capacity_arithmetic")
        }
        MeteredArithmeticError::WorkLimitExceeded => Some("resource_limit"),
        _ => Some("invalid_input"),
    }
}

trait Checked<T> {
    fn checked(self) -> Result<T>;
}

impl<T, E: Debug + 'static> Checked<T> for std::result::Result<T, E> {
    fn checked(self) -> Result<T> {
        self.map_err(|err| super::Failure {
            kind: classify(&err),
            message: format!("{err:?}"),
        })
    }
}

fn string(value: &Value) -> Result<&str> {
    value.as_str().ok_or_else(|| "expected a string".into())
}

fn decimal(value: &Value) -> Result<String> {
    match value.as_str() {
        Some(s) if s.len() <= 8194 => Ok(s.to_owned()),
        _ => value
            .as_i64()
            .filter(|n| n.unsigned_abs() < (1 << 53))
            .map(|n| n.to_string())
            .ok_or_else(|| "expected a decimal string or safe JSON integer".into()),
    }
}

fn integer(value: &Value) -> Result<i128> {
    decimal(value)?.parse().checked()
}

fn natural(value: &Value) -> Result<u128> {
    decimal(value)?.parse().checked()
}

fn bounded(value: &Value, low: usize, high: usize) -> Result<usize> {
    value
        .as_u64()
        .and_then(|n| usize::try_from(n).ok())
        .filter(|n| (low..=high).contains(n))
        .ok_or_else(|| format!("expected an integer in {low}..={high}").into())
}

fn fraction(text: &str) -> (&str, &str) {
    text.split_once('/').unwrap_or((text, "1"))
}

fn rational(value: &Value) -> Result<Q> {
    let text = decimal(value)?;
    let (a, b) = fraction(&text);
    Q::new(a.parse().checked()?, b.parse().checked()?).checked()
}

fn show(q: Q) -> String {
    if q.denominator() == 1 {
        q.numerator().to_string()
    } else {
        format!("{}/{}", q.numerator(), q.denominator())
    }
}

fn array(value: &Value, low: usize, high: usize) -> Result<&[Value]> {
    value
        .as_array()
        .filter(|xs| (low..=high).contains(&xs.len()))
        .map(Vec::as_slice)
        .ok_or_else(|| format!("expected an array with {low}..={high} entries").into())
}

fn vector<T>(
    value: &Value,
    low: usize,
    high: usize,
    read: fn(&Value) -> Result<T>,
) -> Result<Vec<T>> {
    array(value, low, high)?.iter().map(read).collect()
}

const ORDER: usize = 12;

struct Matrix<T> {
    rows: usize,
    cols: usize,
    entries: Vec<T>,
}

fn matrix<T>(value: &Value, read: fn(&Value) -> Result<T>) -> Result<Matrix<T>> {
    let rows = array(value, 1, ORDER)?;
    let cols = array(&rows[0], 1, ORDER)?.len();
    let mut entries = Vec::with_capacity(rows.len() * cols);
    for row in rows {
        entries.extend(vector(row, cols, cols, read)?);
    }
    Ok(Matrix {
        rows: rows.len(),
        cols,
        entries,
    })
}

fn strings<T: ToString>(values: &[T]) -> Vec<String> {
    values.iter().map(ToString::to_string).collect()
}

fn rows<T: Copy, U>(values: &[T], cols: usize, encode: fn(T) -> U) -> Vec<Vec<U>> {
    values
        .chunks(cols)
        .map(|row| row.iter().copied().map(encode).collect())
        .collect()
}

fn ensure(valid: bool) -> Result<()> {
    if valid {
        Ok(())
    } else {
        Err(super::Failure {
            kind: Some("certificate_rejected"),
            message: "profile replay rejected its constructed result".into(),
        })
    }
}

fn arbitrary(a: &Value) -> Result<Value> {
    let mut meter = Arithmetic::new(bounded(&a["bits"], 1, 16384)? as u64)
        .checked()?
        .with_work_limit(100_000);
    let operation = string(&a["operation"])?;
    if matches!(operation, "gcd" | "div_rem") {
        let left = meter.parse_integer(&decimal(&a["left"])?).checked()?;
        let right = meter.parse_integer(&decimal(&a["right"])?).checked()?;
        if operation == "gcd" {
            let value = meter.gcd(&left, &right).checked()?;
            return Ok(json!({"value":value.to_string(),"remaining_work":meter.remaining_work()}));
        }
        let (q, r) = meter.div_rem_integer(&left, &right).checked()?;
        return Ok(
            json!({"quotient":q.to_string(),"remainder":r.to_string(),"remaining_work":meter.remaining_work()}),
        );
    }
    let mut parse = |value: &Value| {
        let s = decimal(value)?;
        let (n, d) = fraction(&s);
        let num = meter.parse_integer(n).checked()?;
        let den = meter.parse_integer(d).checked()?;
        meter.rational(num, den).checked()
    };
    let left = parse(&a["left"])?;
    let right = parse(&a["right"])?;
    let value = match operation {
        "add" => meter.add_rational(&left, &right),
        "subtract" => meter.subtract_rational(&left, &right),
        "multiply" => meter.multiply_rational(&left, &right),
        "divide" => meter.divide_rational(&left, &right),
        "compare" => {
            let order = meter.compare_rational(&left, &right).checked()?;
            return Ok(json!({"value":order as i8,"remaining_work":meter.remaining_work()}));
        }
        _ => return Err("unknown arithmetic operation".into()),
    }
    .checked()?;
    Ok(json!({"value":value.to_string(),"remaining_work":meter.remaining_work()}))
}

fn ratio(a: &Value) -> Result<Value> {
    let mut meter = Arithmetic::new(bounded(&a["bits"], 1, 16384)? as u64)
        .checked()?
        .with_work_limit(100_000);
    let samples = array(&a["samples"], 2, 128)?
        .iter()
        .map(|x| meter.parse_integer(&decimal(x)?).checked())
        .collect::<Result<Vec<_>>>()?;
    let Some(law) = discover_ratio(&samples, &mut meter).checked()? else {
        return Ok(json!({"status":"no_match","remaining_work":meter.remaining_work()}));
    };
    let n = samples.len() - 1;
    let next = law.next(n, &samples[n], &mut meter).checked()?;
    Ok(
        json!({"status":"candidate","numerator":strings(law.numerator()),"denominator":strings(law.denominator()),
           "next":next.to_string(),"remaining_work":meter.remaining_work()}),
    )
}

fn sphere(a: &Value) -> Result<Value> {
    let dim = bounded(&a["dimension"], 1, 128)?;
    let budget = SphereBudget {
        table_entries: 500_000,
        transition_checks: 5_000_000,
        count_bits: 128,
    };
    let plan = SpherePlan::new_packed(
        dim,
        bounded(&a["alphabet"], 1, 256)?,
        natural(&a["max_ratio"])?,
        natural(&a["modulus"])?,
        budget,
    )
    .checked()?;
    let mut table = vec![0; plan.cost().table_entries];
    plan.construct(&mut table).checked()?;
    let sphere = plan
        .verify_counts(&table)
        .checked()?
        .ok_or("sphere count replay failed")?;
    let mut digits = vec![0; dim];
    let member = sphere
        .member_into(natural(&a["rank"])?, &mut digits)
        .checked()?;
    Ok(
        json!({"squared_norm":sphere.squared_norm(),"cardinality":sphere.cardinality().to_string(),
        "lower_bound":plan.pigeonhole_lower_bound().to_string(),"digits":digits,"member":member.to_string(),
        "table_entries":plan.cost().table_entries,"transition_checks":plan.cost().transition_checks,"verified":true}),
    )
}

fn mobius(a: &Value) -> Result<Value> {
    let h = bounded(&a["height"], 4, 4096)?;
    let plan = SignedPrefixPlan::new(
        h,
        natural(&a["p"])?.try_into().checked()?,
        natural(&a["q"])?.try_into().checked()?,
    )
    .checked()?;
    let mut cells = vec![0; h];
    plan.fill(&mut vec![0; plan.sieve_len()], &mut cells)
        .checked()?;
    Ok(
        json!({"cells":cells,"sieve_length":plan.sieve_len(),"payload_bytes":plan.payload_bytes(),"work_bound":plan.work_bound()}),
    )
}

fn gaussian(value: &Value) -> Result<G> {
    let pair = array(value, 2, 2)?;
    Ok(G::new(rational(&pair[0])?, rational(&pair[1])?))
}

fn show_gaussian(value: G) -> [String; 2] {
    [show(value.real()), show(value.imaginary())]
}

fn complex(a: &Value) -> Result<Value> {
    let left = gaussian(&a["left"])?;
    let operation = string(&a["operation"])?;
    if !a["right"].is_null() && matches!(operation, "conjugate" | "reciprocal" | "norm_squared") {
        return Err("unary operation takes only a left operand".into());
    }
    let value = match operation {
        "add" => left.checked_add(gaussian(&a["right"])?),
        "subtract" => left.checked_sub(gaussian(&a["right"])?),
        "multiply" => left.checked_mul(gaussian(&a["right"])?),
        "divide" => left.checked_div(gaussian(&a["right"])?),
        "conjugate" => left.checked_conj(),
        "reciprocal" => left.checked_recip(),
        "norm_squared" => return Ok(json!({"value":show(left.checked_norm_squared().checked()?)})),
        _ => return Err("unknown Gaussian operation".into()),
    }
    .checked()?;
    Ok(json!({"value":show_gaussian(value)}))
}

fn gram(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], gaussian)?;
    let input = ComplexMatrix::new(m.rows, m.cols, &m.entries).checked()?;
    let mut gram = vec![G::ZERO; m.cols * m.cols];
    let mut adjoint = vec![G::ZERO; m.rows * m.cols];
    let mut real = vec![Q::ZERO; 4 * m.cols * m.cols];
    input.adjoint_into(&mut adjoint).checked()?;
    let h = input.gram_into(&mut gram).checked()?;
    ensure(input.check_gram(h).checked()?)?;
    let block = h.realification_into(&mut real).checked()?;
    ensure(h.is_realification(block).checked()?)?;
    Ok(
        json!({"adjoint":rows(&adjoint,m.rows,show_gaussian),"gram":rows(&gram,m.cols,show_gaussian),
       "gram_realification":rows(&real,2*m.cols,show),"verified":true}),
    )
}

fn complex_solve(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], gaussian)?;
    let batch = !a["rhs_batch"].is_null();
    if batch != a["rhs"].is_null() {
        return Err("give exactly one of rhs or rhs_batch".into());
    }
    let targets = if batch {
        array(&a["rhs_batch"], 1, 64)?
    } else {
        std::slice::from_ref(&a["rhs"])
    };
    let targets = targets
        .iter()
        .map(|t| vector(t, m.rows, m.rows, gaussian))
        .collect::<Result<Vec<_>>>()?;
    let input = ComplexMatrix::new(m.rows, m.cols, &m.entries).checked()?;
    let size = linear::solve_workspace_size(m.rows, m.cols).checked()?;
    let mut x = vec![G::ZERO; m.cols];
    let mut y = vec![G::ZERO; m.rows];
    let work = RankWorkspace {
        integers: &mut vec![0; size.integers],
        indices: &mut vec![0; size.indices],
        rationals: &mut vec![Q::ZERO; size.rationals],
    };
    let mut system = linear::prepare_solve(input, work).checked()?;
    let mut results = Vec::with_capacity(targets.len());
    for rhs in targets {
        let answer = match system.solve_into(&rhs, &mut x, &mut y).checked()? {
            linear::SolveOutcome::Consistent => {
                ensure(linear::check_solution(input, &rhs, &x).checked()?)?;
                let solution: Vec<_> = x.iter().copied().map(show_gaussian).collect();
                json!({"status":"solved","solution":solution,"verified":true})
            }
            linear::SolveOutcome::Inconsistent => {
                ensure(linear::check_inconsistency(input, &rhs, &y).checked()?)?;
                let witness: Vec<_> = y.iter().copied().map(show_gaussian).collect();
                json!({"status":"incompatible","witness":witness,"verified":true})
            }
        };
        if !batch {
            return Ok(answer);
        }
        results.push(answer);
    }
    Ok(json!({"status":"checked","verified":true,"results":results}))
}

fn complex_inertia(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], gaussian)?;
    let h = HermitianMatrix::new(m.rows, &m.entries).checked()?;
    hermitian_inertia(h)
}

fn hermitian_inertia(h: HermitianMatrix<'_>) -> Result<Value> {
    use enc_core::inertia::{
        congruence_workspace_size, symmetric_congruence_into, CongruenceOutput, PivotBlock,
    };
    let (n, cells) = h.realification_size().checked()?;
    let mut entries = vec![Q::ZERO; cells];
    let real = h.realification_into(&mut entries).checked()?;
    let size = congruence_workspace_size(n).checked()?;
    let output = CongruenceOutput {
        permutation: &mut vec![0; size.permutation],
        lower: &mut vec![Q::ZERO; size.lower],
        pivots: &mut vec![PivotBlock::Zero; size.pivots],
    };
    let scratch = size.scratch;
    let mut integers = vec![0; scratch.integers];
    let mut indices = vec![0; scratch.indices];
    let mut rationals = vec![Q::ZERO; scratch.rationals];
    let certificate = symmetric_congruence_into(
        real,
        output,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .checked()?
    .certificate();
    let inertia = enc_complex::inertia::check_hermitian_inertia(
        h,
        real,
        certificate,
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .checked()?
    .ok_or("Hermitian inertia replay failed")?;
    Ok(
        json!({"positive":inertia.positive,"negative":inertia.negative,"zero":inertia.zero,
        "realification":rows(&entries,n,show),"verified":true}),
    )
}

fn sparse_polynomial<const N: usize>(a: &Value) -> Result<Value> {
    use sparse::{Limits, Polynomial, Term};
    let limits = Limits {
        degree: 256,
        terms: 128,
        work: 100_000,
    };
    let point: [Q; N] = vector(&a["point"], N, N, rational)?.try_into().checked()?;
    let coefficients = vector(&a["coefficients"], 0, limits.terms, rational)?;
    let powers = array(&a["exponents"], coefficients.len(), coefficients.len())?;
    let mut terms = Vec::with_capacity(coefficients.len());
    for (coefficient, powers) in coefficients.into_iter().zip(powers) {
        let exponents: [u32; N] = vector(powers, N, N, |v| Ok(bounded(v, 0, 256)? as u32))?
            .try_into()
            .checked()?;
        terms.push(Term {
            coefficient,
            exponents,
        });
    }
    let mut poly = Polynomial::new(&terms, limits).checked()?;
    let mut combined;
    if !a["right"].is_null() {
        combined = vec![Term::ZERO; limits.terms];
        let rhs = vector(&a["right"], 0, limits.terms, |t| {
            Ok(Term::<N> {
                exponents: vector(&t["exponents"], N, N, |v| Ok(bounded(v, 0, 256)? as u32))?
                    .try_into()
                    .checked()?,
                coefficient: rational(&t["coefficient"])?,
            })
        })?;
        let right = Polynomial::new(&rhs, limits).checked()?;
        let len = match string(&a["operation"])? {
            "add" => sparse::add_into(poly, right, &mut combined, limits),
            "multiply" => sparse::multiply_into(poly, right, &mut combined, limits),
            _ => return Err("select add or multiply with a right polynomial".into()),
        }
        .checked()?;
        poly = Polynomial::new(&combined[..len], limits).checked()?;
    } else if !a["operation"].is_null() {
        return Err("a polynomial operation requires right".into());
    }
    let mut transformed;
    if !a["substitution"].is_null() {
        transformed = vec![Term::ZERO; limits.terms];
        let mut matrix = [[Q::ZERO; N]; N];
        for (row, v) in matrix.iter_mut().zip(array(&a["substitution"], N, N)?) {
            *row = vector(v, N, N, rational)?.try_into().checked()?;
        }
        let scratch = sparse::SubstitutionScratch {
            first: &mut vec![Term::ZERO; limits.terms],
            second: &mut vec![Term::ZERO; limits.terms],
        };
        let len = sparse::linear_substitute_into(poly, &matrix, &mut transformed, scratch, limits)
            .checked()?;
        let candidate = Polynomial::new(&transformed[..len], limits).checked()?;
        ensure(sparse::verify_linear_substitution(poly, &matrix, candidate, limits).checked()?)?;
        poly = candidate;
    }
    let value = sparse::evaluate_at(poly, &point, limits).checked()?;
    let mut derivatives = Vec::new();
    let mut scratch = vec![Term::ZERO; poly.terms().len()];
    for var in 0..N {
        let n = sparse::differentiate_into(poly, var, &mut scratch, limits).checked()?;
        let derivative = Polynomial::new(&scratch[..n], limits).checked()?;
        let result = sparse::evaluate_at(derivative, &point, limits).checked()?;
        let exponents: Vec<_> = scratch[..n]
            .iter()
            .map(|t| t.exponents.as_slice())
            .collect();
        let coefficients: Vec<_> = scratch[..n].iter().map(|t| show(t.coefficient)).collect();
        derivatives
            .push(json!({"value":show(result),"exponents":exponents,"coefficients":coefficients}));
    }
    let coefficients: Vec<_> = poly.terms().iter().map(|t| show(t.coefficient)).collect();
    let exponents: Vec<_> = poly
        .terms()
        .iter()
        .map(|t| t.exponents.as_slice())
        .collect();
    Ok(
        json!({"degree":poly.degree(),"value":show(value),"partials":derivatives,
        "coefficients":coefficients,"exponents":exponents}),
    )
}

fn residue_polynomial(a: &Value) -> Result<Value> {
    fn coefficient(v: &Value) -> Result<u64> {
        natural(v)?.try_into().checked()
    }
    let left = vector(&a["left"], 0, 256, coefficient)?;
    let right = vector(&a["right"], 0, 256, coefficient)?;
    let modulus = coefficient(&a["modulus"])?;
    let mut out = vec![0; left.len() + right.len()];
    let op = match string(&a["operation"])? {
        "add" => residue::add_into,
        "multiply" => residue::multiply_into,
        _ => return Err("unknown residue operation".into()),
    };
    let n = op(&left, &right, modulus, &mut out, 510, 100_000).checked()?;
    Ok(json!({"coefficients":strings(&out[..n]),"modulus":modulus.to_string()}))
}

fn interval(v: &Value) -> Result<Interval> {
    let pair = array(v, 2, 2)?;
    Interval::new(rational(&pair[0])?, rational(&pair[1])?).checked()
}

fn show_interval(v: Interval) -> [String; 2] {
    let (a, b) = v.endpoints();
    [show(a), show(b)]
}

fn elementary(a: &Value) -> Result<Value> {
    let arg = interval(&a["interval"])?;
    let steps = bounded(&a["steps"], 1, 64)? as u16;
    let value = match string(&a["operation"])? {
        "sqrt" => arg.sqrt(steps),
        "exp" => arg.exp(steps),
        "ln" => arg.ln(steps),
        "sin" => arg.sin_small(steps),
        "cos" => arg.cos_small(steps),
        "square" => arg.checked_square(),
        "reciprocal" => Ok(arg
            .checked_reciprocal()
            .checked()?
            .ok_or("interval contains zero")?),
        _ => return Err("unknown interval operation".into()),
    }
    .checked()?;
    Ok(json!({"enclosure":show_interval(value)}))
}

fn enclose(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], interval)?;
    let p = matrix(&a["preconditioner"], rational)?;
    let n = m.rows;
    if m.cols != n || p.rows != n || p.cols != n {
        return Err("expected two square matrices of the same order".into());
    }
    let rhs = vector(&a["rhs"], n, n, interval)?;
    let trial = vector(&a["trial"], n, n, rational)?;
    let weights = if a["weights"].is_null() {
        None
    } else {
        Some(vector(&a["weights"], n, n, rational)?)
    };
    let mut work = vec![Interval::point(Q::ZERO); n];
    let Some(bound) = enc_real::enclose_preconditioned(
        &m.entries,
        &rhs,
        &p.entries,
        &trial,
        weights.as_deref(),
        &mut work,
    )
    .checked()?
    else {
        return Ok(json!({"status":"inconclusive"}));
    };
    let solution = (0..n)
        .map(|i| bound.coordinate(i).checked().map(show_interval))
        .collect::<Result<Vec<_>>>()?;
    Ok(
        json!({"status":"enclosed","coordinates":solution,"contraction":show(bound.contraction()),
        "residual":show(bound.residual()),"radius":show(bound.radius())}),
    )
}

fn positive_definite(a: &Value) -> Result<Value> {
    let factor = matrix(&a["factor"], rational)?;
    let n = factor.rows;
    if factor.cols != n {
        return Err("expected a square factor".into());
    }
    let entries = n * (n + 1) / 2;
    let lower = vector(&a["lower_triangle"], entries, entries, interval)?;
    let shift = rational(&a["shift"])?;
    match enc_real::certify_positive_definite(n, &lower, &factor.entries, shift).checked()? {
        Some(bound) => Ok(json!({"status":"certified","squared_error_bound":show(bound)})),
        None => Ok(json!({"status":"inconclusive"})),
    }
}

// Retain the transforms and their inverses so callers can replay the
// normal form in the original coordinates, including for rectangular input.
const TRANSFORMS: usize = 10_000;

impl Matrix<i128> {
    fn integer_matrix(&self) -> Result<lattice::IntegerMatrix<'_>> {
        lattice::IntegerMatrix::new(self.rows, self.cols, &self.entries).checked()
    }
}

fn table(values: &[i128], cols: usize) -> Vec<Vec<String>> {
    values.chunks(cols).map(strings).collect()
}

fn certificate_matrix(value: &Value, rows: usize, cols: usize) -> Result<Vec<i128>> {
    let m = matrix(value, integer)?;
    if m.rows != rows || m.cols != cols {
        return Err("wrong certificate matrix shape".into());
    }
    Ok(m.entries)
}

struct Transform {
    n: usize,
    forward: Vec<i128>,
    inverse: Vec<i128>,
}

impl Transform {
    fn read(n: usize, forward: &Value, inverse: &Value) -> Result<Self> {
        Ok(Self {
            n,
            forward: certificate_matrix(forward, n, n)?,
            inverse: certificate_matrix(inverse, n, n)?,
        })
    }

    fn new(n: usize) -> Self {
        Self {
            n,
            forward: vec![0; n * n],
            inverse: vec![0; n * n],
        }
    }

    fn output(&mut self) -> lattice::TransformOutput<'_> {
        lattice::TransformOutput {
            forward: &mut self.forward,
            inverse: &mut self.inverse,
        }
    }

    fn forward(&self) -> Result<lattice::IntegerMatrix<'_>> {
        lattice::IntegerMatrix::new(self.n, self.n, &self.forward).checked()
    }

    fn inverse(&self) -> Result<lattice::IntegerMatrix<'_>> {
        lattice::IntegerMatrix::new(self.n, self.n, &self.inverse).checked()
    }
}

struct Smith {
    left: Transform,
    right: Transform,
    diagonal: Vec<i128>,
}

impl Smith {
    fn read(m: &Matrix<i128>, cert: &Value) -> Result<Self> {
        let n = m.rows.min(m.cols);
        Ok(Self {
            left: Transform::read(m.rows, &cert["left"], &cert["left_inverse"])?,
            right: Transform::read(m.cols, &cert["right"], &cert["right_inverse"])?,
            diagonal: vector(&cert["diagonal"], n, n, integer)?,
        })
    }

    fn new(m: &Matrix<i128>) -> Self {
        Self {
            left: Transform::new(m.rows),
            right: Transform::new(m.cols),
            diagonal: vec![0; m.rows.min(m.cols)],
        }
    }

    fn output(&mut self) -> lattice::SmithOutput<'_> {
        lattice::SmithOutput {
            left: self.left.output(),
            right: self.right.output(),
            diagonal: &mut self.diagonal,
        }
    }

    fn certificate(&self) -> Result<lattice::SmithCertificate<'_>> {
        Ok(lattice::SmithCertificate {
            left: self.left.forward()?,
            left_inverse: self.left.inverse()?,
            right: self.right.forward()?,
            right_inverse: self.right.inverse()?,
            diagonal: &self.diagonal,
        })
    }

    fn export(&self) -> Value {
        json!({"left":table(&self.left.forward,self.left.n),"left_inverse":table(&self.left.inverse,self.left.n),
            "right":table(&self.right.forward,self.right.n),"right_inverse":table(&self.right.inverse,self.right.n),
            "diagonal":strings(&self.diagonal)})
    }
}

fn hermite(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], integer)?;
    let input = m.integer_matrix()?;
    let supplied = &a["certificate"];
    let (left, form) = if supplied.is_null() {
        let mut left = Transform::new(m.rows);
        let mut form = vec![0; m.entries.len()];
        lattice::construct_hermite(input, left.output(), &mut form, TRANSFORMS).checked()?;
        (left, form)
    } else {
        (
            Transform::read(m.rows, &supplied["left"], &supplied["left_inverse"])?,
            certificate_matrix(&supplied["form"], m.rows, m.cols)?,
        )
    };
    let cert = lattice::HermiteCertificate {
        left: left.forward()?,
        left_inverse: left.inverse()?,
        form: lattice::IntegerMatrix::new(m.rows, m.cols, &form).checked()?,
    };
    let Some(rank) = lattice::verify_hermite(input, cert).checked()? else {
        if supplied.is_null() {
            return Err("Hermite replay failed".into());
        }
        return Ok(json!({"verified":false}));
    };
    Ok(
        json!({"rank":rank,"verified":true,"certificate":{"form":table(&form,m.cols),
        "left":table(&left.forward,m.rows), "left_inverse":table(&left.inverse,m.rows)}}),
    )
}

fn smith(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], integer)?;
    let input = m.integer_matrix()?;
    let mut scratch = vec![0; m.entries.len()];
    let supplied = &a["certificate"];
    let form = if supplied.is_null() {
        let mut form = Smith::new(&m);
        lattice::construct_smith(input, form.output(), &mut scratch, TRANSFORMS).checked()?;
        form
    } else {
        Smith::read(&m, supplied)?
    };
    let Some(verified) =
        lattice::verify_smith(input, form.certificate()?, &mut scratch).checked()?
    else {
        if supplied.is_null() {
            return Err("Smith replay failed".into());
        }
        return Ok(json!({"verified":false}));
    };
    let rank = verified.rank();
    let nullity = m.cols - rank;
    let mut kernel = vec![0; m.cols * nullity];
    verified.kernel_basis_into(&mut kernel).checked()?;
    let basis = if nullity == 0 {
        vec![Vec::<String>::new(); m.cols]
    } else {
        table(&kernel, nullity)
    };
    let mut result =
        json!({"certificate":form.export(),"rank":rank,"kernel_basis":basis,"verified":true});
    if a["rhs"].is_null() {
        if !a["modulus"].is_null() {
            return Err("modulus requires a right-hand side".into());
        }
        return Ok(result);
    }
    let rhs = vector(&a["rhs"], m.rows, m.rows, integer)?;
    if a["modulus"].is_null() {
        let mut x = vec![0; m.cols];
        result["solve"] = match verified
            .solve_integral_into(&rhs, &mut x, &mut vec![0; rank])
            .checked()?
        {
            lattice::IntegralSolve::Solved => json!({"status":"solved","solution":strings(&x)}),
            lattice::IntegralSolve::Incompatible {
                row,
                transformed_rhs,
                divisor,
            } => {
                let witness = verified.left_transform_row(row).ok_or("missing witness")?;
                ensure(
                    lattice::verify_integral_obstruction(input, &rhs, witness, divisor)
                        .checked()?,
                )?;
                json!({"status":"incompatible","row":row,"transformed_rhs":transformed_rhs.to_string(),
                       "divisor":divisor.to_string(),"witness":strings(witness),"verified":true})
            }
        };
    } else {
        let modulus = natural(&a["modulus"])?;
        let mut coords = vec![lattice::ModularCoordinate::default(); m.cols];
        result["solve"] = match verified
            .solve_modular_into(&rhs, modulus, &mut coords)
            .checked()?
        {
            lattice::ModularSolve::Solved => {
                let mut x = vec![0; m.cols];
                let residues: Vec<_> = coords.iter().map(|c| c.residue).collect();
                ensure(
                    verified
                        .lift_modular_coordinates_into(&residues, modulus, &mut x)
                        .checked()?,
                )?;
                let family: Vec<_> = coords
                    .iter()
                    .map(|c| {
                        json!({"residue":c.residue.to_string(),
                    "step":c.step.to_string(),"count":c.count.to_string()})
                    })
                    .collect();
                json!({"status":"solved","solution":strings(&x),"smith_coordinates":family})
            }
            lattice::ModularSolve::Incompatible {
                row,
                transformed_rhs,
                divisor,
            } => {
                let witness = verified.left_transform_row(row).ok_or("missing witness")?;
                ensure(
                    lattice::verify_modular_obstruction(input, &rhs, modulus, witness, divisor)
                        .checked()?,
                )?;
                json!({"status":"incompatible","row":row,"transformed_rhs":transformed_rhs.to_string(),
                       "divisor":divisor.to_string(),"witness":strings(witness),"verified":true})
            }
        };
    }
    Ok(result)
}

fn homology(a: &Value) -> Result<Value> {
    let outgoing = matrix(&a["outgoing"], integer)?;
    let incoming = matrix(&a["incoming"], integer)?;
    let mut scratch = vec![0; outgoing.entries.len().max(incoming.entries.len())];
    let supplied = &a["certificate"];
    let (mut out, mut inc) = if supplied.is_null() {
        (Smith::new(&outgoing), Smith::new(&incoming))
    } else {
        (
            Smith::read(&outgoing, &supplied["outgoing"])?,
            Smith::read(&incoming, &supplied["incoming"])?,
        )
    };
    let h = if supplied.is_null() {
        lattice::construct_homology(
            outgoing.integer_matrix()?,
            incoming.integer_matrix()?,
            lattice::HomologyOutput {
                outgoing: out.output(),
                incoming: inc.output(),
            },
            &mut scratch,
            TRANSFORMS,
        )
        .checked()?
    } else {
        let cert = lattice::HomologyCertificate {
            outgoing: out.certificate()?,
            incoming: inc.certificate()?,
        };
        let Some(verified) = lattice::verify_homology(
            outgoing.integer_matrix()?,
            incoming.integer_matrix()?,
            cert,
            &mut scratch,
        )
        .checked()?
        else {
            return Ok(json!({"verified":false}));
        };
        verified
    };
    let mut result = json!({"cycle_rank":h.cycle_rank(),"boundary_rank":h.boundary_rank(),"free_rank":h.free_rank(),
        "torsion":strings(h.torsion_invariants()),"verified":true});
    result["certificate"] = json!({"outgoing":out.export(),"incoming":inc.export()});
    Ok(result)
}

fn module(a: &Value) -> Result<Value> {
    let m = matrix(&a["matrix"], natural)?;
    let modulus = natural(&a["modulus"])?;
    let mut scratch = vec![0; lattice::module_elimination_workspace_size(m.cols).checked()?];
    let mut basis = lattice::SolutionModule::new(&mut scratch, m.cols, modulus).checked()?;
    let mut indices = Vec::new();
    for row in m.entries.chunks(m.cols) {
        indices.push(basis.push_row(row).checked()?.to_string());
    }
    for row in m.entries.chunks(m.cols) {
        ensure(basis.check_row_soundness(row).checked()?)?;
    }
    let columns: Vec<_> = basis.columns().chunks(m.cols).map(strings).collect();
    let mut result = json!({"indices":indices,"columns":columns,"row_soundness":true});
    if !a["projection"].is_null() {
        let projection = array(&a["projection"], 1, m.cols)?
            .iter()
            .map(|x| bounded(x, 0, m.cols - 1))
            .collect::<Result<Vec<_>>>()?;
        let mut witness = vec![0; m.cols];
        result["primitive"] = if basis
            .extract_primitive_into(&projection, &mut witness)
            .checked()?
        {
            ensure(
                lattice::check_primitive_certificate(&witness, &projection, modulus).checked()?,
            )?;
            json!(strings(&witness))
        } else {
            Value::Null
        };
    }
    Ok(result)
}

pub fn run(op: &str, a: &Value) -> Result<Value> {
    match op {
        "arbitrary_arithmetic" => arbitrary(a),
        "arbitrary_ratio" => ratio(a),
        "finite_threshold" => {
            let x = vector(&a["x"], 0, 512, rational)?;
            let y = vector(&a["y"], 0, 512, rational)?;
            Ok(json!({"determinant":enc_finite::threshold_determinant(&x,&y).checked()?}))
        }
        "finite_mobius" => mobius(a),
        "finite_sphere" => sphere(a),
        "complex_arithmetic" => complex(a),
        "complex_gram" => gram(a),
        "complex_inertia" => complex_inertia(a),
        "complex_solve" => complex_solve(a),
        "multivariate_polynomial" => match array(&a["point"], 1, 4)?.len() {
            1 => sparse_polynomial::<1>(a),
            2 => sparse_polynomial::<2>(a),
            3 => sparse_polynomial::<3>(a),
            _ => sparse_polynomial::<4>(a),
        },
        "multivariate_residue" => residue_polynomial(a),
        "validated_interval" => elementary(a),
        "validated_system" => enclose(a),
        "validated_positive_definite" => positive_definite(a),
        "lattice_hermite" => hermite(a),
        "lattice_smith" => smith(a),
        "lattice_homology" => homology(a),
        "lattice_module" => module(a),
        "complex_laplace" => laplace(a),
        "complex_poles" => poles(a),
        "complex_pick" => pick(a),
        "validated_rectangle" => rectangle(a),
        "validated_integral" => integral(a),
        "validated_dynamics" => dynamics(a),
        "multivariate_roots" => roots(a),
        "multivariate_weight" => weight(a),
        _ => Err("unknown mathematical profile operation".into()),
    }
}

fn laplace(a: &Value) -> Result<Value> {
    use enc_complex::laplace::{LaplaceBasis, LaplaceNode, LaplaceNodes};
    let nodes = vector(&a["nodes"], 1, ORDER, |x| {
        Ok(LaplaceNode {
            frequency: gaussian(&x["frequency"])?,
            multiplicity: bounded(&x["multiplicity"], 1, ORDER)?,
        })
    })?;
    let nodes = LaplaceNodes::new(&nodes).checked()?;
    let n = nodes.order();
    if n > ORDER {
        return Err("sum of multiplicities exceeds 12".into());
    }
    let basis = match string(&a["basis"])? {
        "monomial" => LaplaceBasis::Monomial,
        "factorial" => LaplaceBasis::FactorialNormalized,
        _ => return Err("unknown Laplace basis".into()),
    };
    let mut gram = vec![G::ZERO; n * n];
    let h = nodes.gram_into(basis, &mut gram).checked()?;
    ensure(nodes.check_gram(basis, h).checked()?)?;
    Ok(
        json!({"gram":rows(&gram,n,show_gaussian),"determinant":show(nodes.determinant(basis).checked()?),"verified":true}),
    )
}

fn poles(a: &Value) -> Result<Value> {
    use enc_complex::poles::*;
    let center = gaussian(&a["center"])?;
    let terms = vector(&a["terms"], 1, 128, |x| {
        Ok(ComplexPoleTerm {
            pole: gaussian(&x["pole"])?,
            coefficient: gaussian(&x["coefficient"])?,
            order: bounded(&x["order"], 1, 64)? as u32,
        })
    })?;
    let n = bounded(&a["count"], 1, 64)?;
    let mut out = terms.clone();
    let grouped =
        group_complex_poles_indexed_into(&terms, &mut out, &mut vec![0; terms.len()]).checked()?;
    let mut jet = vec![G::ZERO; n];
    complex_pole_jets_into(grouped, center, &mut jet).checked()?;
    ensure(check_complex_pole_jets(grouped, center, &jet, &mut vec![G::ZERO; n]).checked()?)?;
    let coeffs: Vec<_> = jet.into_iter().map(show_gaussian).collect();
    let groups:Vec<_>=grouped.terms().iter().map(|t|json!({"pole":show_gaussian(t.pole),"order":t.order,"coefficient":show_gaussian(t.coefficient)})).collect();
    Ok(json!({"grouped":groups,"coefficients":coeffs,"verified":true}))
}

fn pick(a: &Value) -> Result<Value> {
    use enc_complex::signed_pick::*;
    use enc_core::signed_spectral::SpectralAtom;
    let atoms = vector(&a["atoms"], 1, 128, |x| {
        Ok(SpectralAtom {
            pole: rational(&x["pole"])?,
            residue: rational(&x["residue"])?,
        })
    })?;
    let table = RealPoleTable::new(&atoms).checked()?;
    let samples = vector(&a["samples"], 1, ORDER, gaussian)?;
    let n = samples.len();
    let mut gram = vec![G::ZERO; n * n];
    let h = signed_pick_gram_into(
        &table,
        &samples,
        &mut gram,
        &mut vec![G::ZERO; atoms.len() * n],
    )
    .checked()?;
    ensure(check_signed_pick_gram(&table, &samples, h).checked()?)?;
    let mut result = hermitian_inertia(h)?;
    result["gram"] = json!(rows(&gram, n, show_gaussian));
    Ok(result)
}

fn rectangle(a: &Value) -> Result<Value> {
    use enc_real::ComplexRectangle;
    fn read(v: &Value) -> Result<ComplexRectangle> {
        let pair = array(v, 2, 2)?;
        Ok(ComplexRectangle::new(
            interval(&pair[0])?,
            interval(&pair[1])?,
        ))
    }
    let left = read(&a["left"])?;
    let steps = bounded(&a["steps"], 1, 64)? as u16;
    let op = string(&a["operation"])?;
    if !a["right"].is_null() && !matches!(op, "add" | "multiply") {
        return Err("unary rectangle operation".into());
    }
    let result = match op {
        "add" => Some(left.checked_add(read(&a["right"])?).checked()?),
        "multiply" => Some(left.checked_mul(read(&a["right"])?).checked()?),
        "exp" => Some(left.exp_small_angle(steps).checked()?),
        "sqrt" => left.sqrt_principal(steps).checked()?,
        "reciprocal" => left.checked_reciprocal().checked()?,
        "norm_squared" => {
            return Ok(
                json!({"status":"enclosed","enclosure":show_interval(left.checked_norm_squared().checked()?)}),
            )
        }
        _ => return Err("unknown rectangle operation".into()),
    };
    let Some(rect) = result else {
        return Ok(json!({"status":"inconclusive"}));
    };
    let (x, y) = rect.coordinates();
    Ok(json!({"status":"enclosed","enclosure":[show_interval(x),show_interval(y)]}))
}

fn integral(a: &Value) -> Result<Value> {
    let degree = bounded(&a["degree"], 0, 64)? as u16;
    let rate = rational(&a["rate"])?;
    let window = interval(&a["window"])?;
    let steps = bounded(&a["steps"], 1, 64)? as u16;
    let mass = enc_real::factorial_kernel_mass(rate, degree).checked()?;
    let band = enc_real::factorial_kernel_window(rate, degree, window, steps).checked()?;
    let tail =
        enc_real::factorial_kernel_tail(rate, degree, window.endpoints().1, steps).checked()?;
    Ok(json!({"mass":show(mass),"window":show_interval(band),"right_tail":show_interval(tail)}))
}

fn dynamics(a: &Value) -> Result<Value> {
    use enc_real::{PolynomialMap, PolynomialTerm};
    let domain = vector(&a["domain"], 1, 4, interval)?;
    let n = domain.len();
    let mut data = Vec::new();
    for component in array(&a["components"], n, n)? {
        let mut terms = Vec::new();
        for t in array(component, 0, 128)? {
            let powers = vector(&t["exponents"], n, n, |v| Ok(bounded(v, 0, 256)? as u32))?;
            terms.push((rational(&t["coefficient"])?, powers));
        }
        data.push(terms);
    }
    let components: Vec<Vec<_>> = data
        .iter()
        .map(|c| {
            c.iter()
                .map(|(coefficient, exponents)| PolynomialTerm {
                    coefficient: *coefficient,
                    exponents,
                })
                .collect()
        })
        .collect();
    let parts: Vec<_> = components.iter().map(Vec::as_slice).collect();
    let map = PolynomialMap::new(n, &parts).checked()?;
    let mut image = vec![Interval::point(Q::ZERO); n];
    enc_real::enclose_polynomial_map(map, &domain, &mut image, 100_000).checked()?;
    // Reuse the same interval image as the profile's inclusion test.
    // Contraction certification itself requires enclosure in the domain.
    let invariant = image.iter().zip(&domain).all(|(inner, outer)| {
        let (lo, hi) = inner.endpoints();
        let (left, right) = outer.endpoints();
        left <= lo && hi <= right
    });
    let contraction = if invariant {
        enc_real::certify_polynomial_contraction(map, &domain, 100_000).checked()?
    } else {
        None
    };
    let image: Vec<_> = image.into_iter().map(show_interval).collect();
    let mut result = json!({"image":image,"invariant":invariant,"lipschitz":contraction.map(|c|show(c.lipschitz()))});
    if !a["trajectory"].is_null() {
        let mut boxes = vec![domain];
        for b in array(&a["trajectory"], 1, 64)? {
            boxes.push(vector(b, n, n, interval)?);
        }
        let refs: Vec<_> = boxes.iter().map(Vec::as_slice).collect();
        result["trajectory_verified"] =
            json!(enc_real::check_polynomial_trajectory(map, &refs, 100_000).checked()?);
    }
    Ok(result)
}

fn roots(a: &Value) -> Result<Value> {
    fn residue(v: &Value) -> Result<u64> {
        natural(v)?.try_into().checked()
    }
    let coeffs = vector(&a["coefficients"], 1, 256, residue)?;
    let roots = vector(&a["roots"], 1, 128, residue)?;
    let mult = bounded(&a["multiplicity"], 1, 256)?;
    let m = residue(&a["modulus"])?;
    let mut scratch = vec![0; coeffs.len()];
    let Some(bound) =
        residue::verify_root_multiplicities(&coeffs, &roots, mult, m, &mut scratch, 100_000)
            .checked()?
    else {
        return Ok(json!({"verified":false}));
    };
    let q = &scratch[..bound.quotient_len];
    ensure(
        residue::verify_root_quotient(
            &coeffs,
            &roots,
            mult,
            q,
            m,
            &mut vec![0; coeffs.len()],
            100_000,
        )
        .checked()?,
    )?;
    Ok(
        json!({"verified":true,"degree":bound.polynomial_degree,"total_multiplicity":bound.total_multiplicity,"quotient":strings(q)}),
    )
}

fn weight(a: &Value) -> Result<Value> {
    let p = bounded(&a["prime"], 2, 1_000_000)? as u64;
    let k = bounded(&a["power"], 1, 63)? as u32;
    let f = bounded(&a["f"], 1, 63)? as u32;
    let ring = residue::PrimePower::new(p, k, 100_000).checked()?;
    let alpha = vector(&a["exponents"], 1, 4, |v| Ok(bounded(v, 0, 256)? as u32))?;
    let w = residue::normalized_monomial_weight(&alpha, f, ring, 100_000).checked()?;
    Ok(json!({"weight":w.to_string(),"modulus":ring.modulus().to_string()}))
}
