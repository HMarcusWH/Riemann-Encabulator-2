//! Bounded adapters to the finite Rust core. All arithmetic and certificate
//! checks are delegated to enc_core. This file owns the caller workspaces.
use enc_core::{
    canonical_response::{canonical_response_into, canonical_workspace_size, CanonicalWorkspace},
    charpoly::{
        characteristic_polynomial_into, characteristic_workspace_size, CharacteristicWorkspace,
        ShiftedForm,
    },
    core_certificate::{
        core_shift_certificate, core_shift_workspace_size, CoreShiftInput, CoreShiftRejection,
        CoreShiftVerdict, CoreShiftWorkspace,
    },
    dirichlet,
    elimination::{
        check_rank_certificate, rank_with_certificate, rank_workspace_size, EliminationError,
        RankCertificate, RankVerdict, RankWorkspace, RankWorkspaceSize,
    },
    energy,
    gram::{rational_ordered_minors, rational_weighted_gram},
    gram_witness::SignedBlock,
    hermite,
    inertia::{
        congruence_workspace_size, symmetric_congruence_into, CongruenceOutput,
        CongruenceWorkspaceSize, InertiaError, PivotBlock,
    },
    laplace_gram::{
        check_laplace_gram, confluent_laplace_determinant, laplace_gram_into, Convention,
        LaplaceNodes,
    },
    metric::prepare_metric,
    mobius, moment_jets, moment_kernel, moments,
    pencil::check_generalized_pair,
    piecewise::{integrate_product, IntegralWorkspace, PolynomialCells},
    rational::Rational,
    residual_iteration::{prepare_metric_adjoint, residual_step, ResidualWorkspace, StepSize},
    schur_construct,
    solve::{self, LinearSystem, SolveOutcome},
    spectral_bounds::{
        bracket_eigenvalue, spectral_workspace_size, SpectralPencil, SpectralWorkspace,
    },
    tree::{self, Node},
    tree_construct,
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError},
};
use serde_json::{json, Value};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const DIM: usize = 24;
const TERMS: usize = 256;
const TREE: usize = 1023;

#[derive(Debug)]
struct InvalidInput(&'static str);

impl std::fmt::Display for InvalidInput {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        out.write_str(self.0)
    }
}

impl std::error::Error for InvalidInput {}

// Inspect concrete causes before Display erases them. Never treat a generic
// "overflow" message, workspace shortage or rejected witness as capacity.
pub(super) fn classify(error: &(dyn std::error::Error + 'static)) -> Option<&'static str> {
    use enc_core::{
        atomic_spectral::AtomicError, gram_witness::GramWitnessError, metric::MetricError,
        signed_spectral::SpectralError, spectral_bounds::SpectralBoundError,
    };
    use std::num::{IntErrorKind, ParseIntError};
    if error.is::<InputCapacity>() {
        return Some("capacity_input");
    }
    if error.is::<Rejected>() {
        return Some("certificate_rejected");
    }
    if error.is::<InvalidInput>() {
        return Some("invalid_input");
    }
    if let Some(parse) = error.downcast_ref::<ParseIntError>() {
        return match parse.kind() {
            IntErrorKind::PosOverflow | IntErrorKind::NegOverflow => Some("capacity_input"),
            _ => Some("invalid_input"),
        };
    }
    if let Some(GramWitnessError::Arithmetic(e)) = error.downcast_ref::<GramWitnessError>() {
        return classify(e);
    }
    if let Some(err) = error.downcast_ref::<AtomicError>() {
        return match err {
            AtomicError::Arithmetic(e) | AtomicError::Spectral(SpectralError::Arithmetic(e)) => {
                classify(e)
            }
            AtomicError::Inertia(e) => classify(e),
            _ => None,
        };
    }
    if let Some(err) = error.downcast_ref::<MetricError>() {
        return match err {
            MetricError::Arithmetic(e) => classify(e),
            MetricError::Inertia(e) => classify(e),
            MetricError::NotPositiveDefinite => Some("invalid_input"),
            MetricError::AdjointVerification => Some("certificate_rejected"),
        };
    }
    if let Some(err) = error.downcast_ref::<SpectralBoundError>() {
        return match err {
            SpectralBoundError::Arithmetic(e) => classify(e),
            SpectralBoundError::Inertia(e) => classify(e),
            SpectralBoundError::Elimination(e) => classify(e),
            _ => None,
        };
    }
    if let Some(err) = error.downcast_ref::<solve::SolveError>() {
        return match err {
            solve::SolveError::Arithmetic(e) => classify(e),
            solve::SolveError::Elimination(e) => classify(e),
            solve::SolveError::RankCertificateRejected => Some("certificate_rejected"),
            solve::SolveError::DimensionMismatch => Some("invalid_input"),
        };
    }
    if matches!(
        error.downcast_ref::<enc_core::Error>(),
        Some(enc_core::Error::Overflow)
    ) || matches!(error.downcast_ref::<WideError>(), Some(WideError::Overflow))
    {
        return Some("capacity_arithmetic");
    }
    if matches!(
        error.downcast_ref::<EliminationError>(),
        Some(EliminationError::Capacity(_))
    ) {
        return Some("capacity_elimination");
    }
    match error.downcast_ref::<InertiaError>()? {
        InertiaError::Arithmetic(WideError::Overflow) => Some("capacity_arithmetic"),
        InertiaError::IndependentRank(EliminationError::Capacity(_)) => {
            Some("capacity_independent_rank")
        }
        InertiaError::NotSquare | InertiaError::NotSymmetric => Some("invalid_input"),
        InertiaError::Rejected(_) => Some("certificate_rejected"),
        _ => None,
    }
}

pub(super) fn run(op: &str, a: &Value) -> std::result::Result<Value, super::Failure> {
    let dispatch = match op {
        "cookbook" => cookbook::run,
        "polynomial" => polynomial,
        "laguerre" => laguerre,
        "laurent" => laurent,
        "sparse_frequency" => sparse_frequency,
        "atoms" => atoms,
        "pick" => pick,
        "jensen" => jensen,
        "characteristic" => characteristic,
        "inertia" => inertia,
        "residual" => residual,
        "kernel_energy" => kernel_energy,
        "weighted_gram" => weighted_gram,
        "linear" => linear,
        "rank_check" => rank_check,
        "witness_check" => witness_check,
        "schur" => schur,
        "gram" => gram,
        "tree" => stopping,
        "hermite" => interpolate,
        "laplace" => laplace,
        "moments" => projection,
        "moment_jet" => moment_jet,
        "integral" => integral,
        "dirichlet" => convolution,
        "hyperbola" => hyperbola,
        "eigenvalue" => eigenvalue,
        "shift" => shift,
        _ => return Err("Unknown finite core operation".into()),
    };
    dispatch(a).map_err(|error| super::Failure {
        message: format!("{op}: {error}"),
        kind: classify(error.as_ref()),
    })
}

fn scalar(v: &Value) -> Result<Q> {
    if let Some(i) = v.as_i64().filter(|x| x.unsigned_abs() < (1u64 << 53)) {
        return Ok(Q::from_i128(i.into()));
    }
    let raw = v
        .as_str()
        .ok_or("expected safe integer or reduced rational string")?;
    let (n, d) = raw.split_once('/').unwrap_or((raw, "1"));
    let q = Q::new(n.parse()?, d.parse()?)?;
    if q.to_string() != raw {
        return Err(InvalidInput("expected reduced rational string").into());
    }
    Ok(q)
}

fn count(v: &Value, max: usize) -> Result<usize> {
    let n = v.as_u64().ok_or("expected nonnegative integer")?;
    if n > max as u64 {
        return Err(format!("integer exceeds {max}").into());
    }
    Ok(n as usize)
}

fn list(v: &Value, max: usize) -> Result<&[Value]> {
    let items = v.as_array().ok_or("expected list")?;
    if items.len() > max {
        return Err(format!("list exceeds {max} entries").into());
    }
    Ok(items)
}

fn scalars(v: &Value, max: usize) -> Result<Vec<Q>> {
    list(v, max)?.iter().map(scalar).collect()
}

fn vector(v: &Value, max: usize) -> Result<Vec<Q>> {
    let x = scalars(v, max)?;
    if x.is_empty() {
        return Err("empty vector".into());
    }
    Ok(x)
}

fn strings(v: &[Q]) -> Vec<String> {
    v.iter().map(ToString::to_string).collect()
}

fn rows(v: &[Q], r: usize, c: usize) -> Vec<Vec<String>> {
    (0..r).map(|i| strings(&v[i * c..(i + 1) * c])).collect()
}

#[derive(Debug)]
struct Rejected;

impl std::fmt::Display for Rejected {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        out.write_str("generated certificate failed verification")
    }
}

impl std::error::Error for Rejected {}

fn checked(valid: bool) -> Result<()> {
    if !valid {
        return Err("generated certificate failed verification".into());
    }
    Ok(())
}

struct Dense {
    row_count: usize,
    col_count: usize,
    entries: Vec<Q>,
}

impl Dense {
    fn parse(v: &Value) -> Result<Self> {
        let data = list(v, DIM)?;
        let first = data.first().ok_or(InvalidInput("empty matrix"))?;
        let cols = list(first, DIM)?.len();
        if cols == 0 {
            return Err(InvalidInput("empty row").into());
        }
        let mut entries = Vec::with_capacity(data.len() * cols);
        for row in data {
            let input = list(row, DIM)?;
            if input.len() != cols {
                return Err(InvalidInput("ragged matrix").into());
            }
            for x in input {
                entries.push(scalar(x)?);
            }
        }
        Ok(Self {
            row_count: data.len(),
            col_count: cols,
            entries,
        })
    }

    fn matrix(&self) -> Result<Matrix<'_>> {
        Ok(Matrix::new(self.row_count, self.col_count, &self.entries)?)
    }
}

struct RankBuffers {
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Q>,
}

impl RankBuffers {
    fn new(size: RankWorkspaceSize) -> Self {
        Self {
            integers: vec![0; size.integers],
            indices: vec![0; size.indices],
            rationals: vec![Q::ZERO; size.rationals],
        }
    }

    fn workspace(&mut self) -> RankWorkspace<'_> {
        RankWorkspace {
            integers: &mut self.integers,
            indices: &mut self.indices,
            rationals: &mut self.rationals,
        }
    }
}

struct Factors {
    permutation: Vec<usize>,
    lower: Vec<Q>,
    pivots: Vec<PivotBlock>,
}

impl Factors {
    fn new(size: CongruenceWorkspaceSize) -> Self {
        Self {
            permutation: vec![0; size.permutation],
            lower: vec![Q::ZERO; size.lower],
            pivots: vec![PivotBlock::Zero; size.pivots],
        }
    }

    fn output(&mut self) -> CongruenceOutput<'_> {
        CongruenceOutput {
            permutation: &mut self.permutation,
            lower: &mut self.lower,
            pivots: &mut self.pivots,
        }
    }
}

fn with_system(
    a: &Value,
    f: impl FnOnce(&Dense, &LinearSystem<'_>, RankCertificate<'_>) -> Result<Value>,
) -> Result<Value> {
    let data = Dense::parse(&a["matrix"])?;
    let m = data.matrix()?;
    let mut work = RankBuffers::new(rank_workspace_size(m.rows(), m.cols())?);
    let rank = rank_with_certificate(m, work.workspace())?;
    let r = rank.rank();
    let mut lu = vec![Q::ZERO; r * r];
    checked(check_rank_certificate(m, rank, &mut lu)? == RankVerdict::Verified)?;
    let mut permutation = vec![0; r];
    let system = solve::prepare_linear_system(m, rank, &mut lu, &mut permutation)?;
    f(&data, &system, rank)
}

fn linear(a: &Value) -> Result<Value> {
    with_system(a, |source, system, rank| {
        let m = source.matrix()?;
        let (r, n) = (rank.rank(), m.cols());
        let d = n - r;
        let mut kernel = vec![Q::ZERO; n * d];
        solve::nullspace_basis_into(system, &mut kernel)?;
        checked(solve::check_kernel_basis(
            system,
            Matrix::new(n, d, &kernel)?,
            &mut vec![Q::ZERO; d * d],
            &mut vec![0; d],
        )?)?;
        let mut result = json!({
            "rank":r,
            "certificate":{"row_indices":rank.row_indices,"column_indices":rank.column_indices,"coefficients":strings(rank.coefficients)},
            "kernel":rows(&kernel,n,d),
            "verified":true
        });
        if !a["rhs"].is_null() {
            let b = vector(&a["rhs"], DIM)?;
            let mut x = vec![Q::ZERO; n];
            let mut y = vec![Q::ZERO; m.rows()];
            match solve::solve_into(system, &b, &mut x, &mut y, &mut vec![Q::ZERO; r])? {
                SolveOutcome::Consistent => {
                    checked(solve::check_solution(m, &b, &x)?)?;
                    result["solution"] = json!(strings(&x));
                }
                SolveOutcome::Inconsistent => {
                    checked(solve::check_inconsistency_witness(m, &b, &y)?)?;
                    result["obstruction"] = json!(strings(&y));
                }
            }
        }
        Ok(result)
    })
}

fn rank_check(a: &Value) -> Result<Value> {
    let data = Dense::parse(&a["matrix"])?;
    let indices = |v: &Value| -> Result<Vec<usize>> {
        list(v, DIM)?.iter().map(|i| count(i, DIM - 1)).collect()
    };
    let rows = indices(&a["row_indices"])?;
    let cols = indices(&a["column_indices"])?;
    let coeff = scalars(&a["coefficients"], DIM * DIM)?;
    let rank = RankCertificate {
        row_indices: &rows,
        column_indices: &cols,
        coefficients: &coeff,
    };
    match check_rank_certificate(
        data.matrix()?,
        rank,
        &mut vec![Q::ZERO; rows.len() * rows.len()],
    )? {
        RankVerdict::Verified => Ok(json!({"verified":true,"rank":rank.rank()})),
        RankVerdict::Rejected(reason) => {
            Ok(json!({"verified":false,"reason":format!("{reason:?}")}))
        }
    }
}

fn witness_check(a: &Value) -> Result<Value> {
    let data = Dense::parse(&a["matrix"])?;
    let m = data.matrix()?;
    let w = vector(&a["witness"], DIM)?;
    let verified = match a["kind"].as_str() {
        Some("solution") => solve::check_solution(m, &vector(&a["rhs"], DIM)?, &w)?,
        Some("obstruction") => solve::check_inconsistency_witness(m, &vector(&a["rhs"], DIM)?, &w)?,
        Some("negative") if a["rhs"].is_null() => schur_construct::check_negative_witness(m, &w)?,
        _ => {
            return Err("expected solution or obstruction with rhs, or negative without rhs".into())
        }
    };
    Ok(json!({"verified":verified}))
}

fn schur(a: &Value) -> Result<Value> {
    with_system(a, |source, system, rank| {
        let m = source.matrix()?;
        let n = m.cols();
        let b = vector(&a["coupling"], DIM - 1)?;
        if !m.is_symmetric() || n != b.len() {
            return Err("expected symmetric matrix matching coupling".into());
        }
        let mut data = Vec::with_capacity((n + 1) * (n + 1));
        for (row, &bi) in source.entries.chunks_exact(n).zip(&b) {
            data.extend_from_slice(row);
            data.push(bi);
        }
        data.extend_from_slice(&b);
        data.push(scalar(&a["corner"])?);
        let full = Matrix::new(n + 1, n + 1, &data)?;
        let r = rank.rank();
        let mut x = vec![Q::ZERO; n];
        let mut alpha = vec![Q::ZERO; r];
        let mut y = vec![Q::ZERO; n];
        let mut direction = vec![Q::ZERO; n + 1];
        let (rq, iq) = canonical_workspace_size(n, r)?;
        let outcome = canonical_response_into(
            system,
            &b,
            &mut x,
            &mut alpha,
            &mut y,
            CanonicalWorkspace {
                rationals: &mut vec![Q::ZERO; rq],
                indices: &mut vec![0; iq],
            },
        )?;
        let mut result = json!({"rank":r,"verified":true});
        let energy = match outcome {
            SolveOutcome::Consistent => {
                let s = schur_construct::schur_scalar(system, full, &b, &x, &alpha)?;
                result["case"] = json!("regular");
                result["response"] = json!(strings(&x));
                result["range_coordinates"] = json!(strings(&alpha));
                result["scalar"] = json!(s.to_string());
                schur_construct::regular_witness_into(system, full, &b, &x, &alpha, &mut direction)?
            }
            SolveOutcome::Inconsistent => {
                result["case"] = json!("resonant");
                result["obstruction"] = json!(strings(&y));
                Some(schur_construct::resonant_witness_into(
                    system,
                    full,
                    &b,
                    &y,
                    &mut direction,
                )?)
            }
        };
        if let Some(e) = energy {
            checked(schur_construct::check_negative_witness(full, &direction)?)?;
            result["energy"] = json!(e.to_string());
            result["witness"] = json!(strings(&direction));
        }
        Ok(result)
    })
}

fn gram(a: &Value) -> Result<Value> {
    let x = vector(&a["x"], TERMS)?;
    let y = vector(&a["y"], TERMS)?;
    let block = SignedBlock::new(&x, &y, scalar(&a["weight"])?)?;
    let mut direction = vec![Q::ZERO; x.len()];
    let w = block.witness_into(&mut direction)?;
    block.check_witness(w, &direction)?;
    checked(block.energy(&direction)? == w.energy)?;
    Ok(json!({
        "gram":{"aa":w.gram.aa.to_string(),"ab":w.gram.ab.to_string(),"bb":w.gram.bb.to_string()},
        "direction":strings(&direction),"determinant":w.determinant.to_string(),
        "energy":w.energy.to_string(),"strict_negative":w.strict_negative,"verified":true
    }))
}

#[derive(Debug)]
struct InputCapacity;

impl std::fmt::Display for InputCapacity {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        out.write_str("rational component outside signed 64-bit range")
    }
}

impl std::error::Error for InputCapacity {}

fn cost(v: &Value) -> Result<Rational> {
    let q = scalar(v)?;
    Ok(Rational::new(
        q.numerator().try_into().map_err(|_| InputCapacity)?,
        q.denominator().try_into().map_err(|_| InputCapacity)?,
    )?)
}

fn stopping(a: &Value) -> Result<Value> {
    let mut nodes = Vec::new();
    for row in list(&a["nodes"], TREE)? {
        nodes.push(match list(row, 3)? {
            [leaf] => Node::Leaf(cost(leaf)?),
            [price, left, right] => Node::Fork {
                cost: cost(price)?,
                left: count(left, TREE - 1)?,
                right: count(right, TREE - 1)?,
            },
            _ => return Err("expected [cost] or [cost, left, right]".into()),
        });
    }
    let limit = cost(&a["limit"])?;
    let delay = count(&a["delay"], TREE)?;
    let mut depths = vec![0; nodes.len()];
    let mut values = vec![Rational::ZERO; nodes.len()];
    let mut out = vec![0; nodes.len()];
    let value = tree::value(&nodes, delay, &mut depths, &mut values)?;
    let value = Q::new(value.numerator().into(), value.denominator().into())?;
    let (kind, n) = if let Some(len) =
        tree_construct::stopping_cover_into(&nodes, limit, delay, &mut depths, &mut out)?
    {
        checked(tree_construct::check_stopping_cover(
            &nodes,
            limit,
            delay,
            &out[..len],
            &mut depths,
        )?)?;
        ("cover", len)
    } else {
        let len = tree_construct::high_path_into(
            &nodes,
            limit,
            delay,
            &mut depths,
            &mut values,
            &mut out,
        )?
        .ok_or("missing path above threshold")?;
        checked(tree_construct::check_high_path(
            &nodes,
            limit,
            delay,
            &out[..len],
            &mut depths,
        )?)?;
        ("high_path", len)
    };
    Ok(json!({"value":value.to_string(),"kind":kind,"indices":&out[..n],"verified":true}))
}

fn groups(a: &Value) -> Result<(Vec<Q>, Vec<usize>, usize)> {
    let nodes = vector(&a["nodes"], DIM)?;
    let mult = list(&a["multiplicities"], DIM)?
        .iter()
        .map(|x| count(x, DIM))
        .collect::<Result<Vec<_>>>()?;
    let n: usize = mult.iter().sum();
    if n > DIM {
        return Err("sum of multiplicities exceeds 24".into());
    }
    Ok((nodes, mult, n))
}

fn interpolate(a: &Value) -> Result<Value> {
    let (nodes, mult, n) = groups(a)?;
    let values = vector(&a["values"], DIM)?;
    let mut polynomial = vec![Q::ZERO; n];
    let mut scratch = vec![Q::ZERO; 2 * n];
    hermite::hermite_interpolate_into(&nodes, &mult, &values, &mut polynomial, &mut scratch)?;
    checked(hermite::check_hermite_interpolation(
        &nodes,
        &mult,
        &values,
        &polynomial,
        &mut scratch,
    )?)?;
    let det = hermite::normalized_confluent_det(&nodes, &mult)?;
    Ok(json!({"coefficients":strings(&polynomial),"determinant":det.to_string(),"verified":true}))
}

fn laplace(a: &Value) -> Result<Value> {
    let (nodes, mult, n) = groups(a)?;
    let family = LaplaceNodes::new(&nodes, &mult)?;
    let convention = match a["convention"].as_str() {
        Some("power") => Convention::PowerBasis,
        Some("derivative") => Convention::OrdinaryDerivatives,
        _ => return Err("unknown Laplace convention".into()),
    };
    let mut data = vec![Q::ZERO; n * n];
    laplace_gram_into(&family, convention, &mut data)?;
    checked(check_laplace_gram(
        &family,
        convention,
        Matrix::new(n, n, &data)?,
    )?)?;
    let det = confluent_laplace_determinant(&family)?;
    Ok(json!({"gram":rows(&data,n,n),"determinant":det.to_string(),"verified":true}))
}

fn projection(a: &Value) -> Result<Value> {
    let source = vector(&a["coefficients"], TERMS - 1)?;
    let n = count(&a["count"], DIM)?;
    if n == 0 {
        return Err("at least one moment is required".into());
    }
    let mut projected = vec![Q::ZERO; source.len()];
    moments::boundary_flat_project_into(&source, &mut projected)?;
    checked(moments::check_projection_result(&source, &projected)?)?;
    let mut before = vec![Q::ZERO; n];
    let mut after = vec![Q::ZERO; n];
    moments::moments_into(&source, &mut before)?;
    moments::moments_into(&projected, &mut after)?;
    Ok(
        json!({"moments":strings(&before),"projected":strings(&projected),
        "projected_moments":strings(&after),"verified":true}),
    )
}

fn moment_jet(a: &Value) -> Result<Value> {
    let source = vector(&a["coefficients"], TERMS - 1)?;
    let r = count(&a["moment_order"], DIM)?;
    let jet = moment_jets::scaled_ordinary_moment_jet(&source, r, &mut vec![Q::ZERO; r + 1])?;
    Ok(
        json!({"order":jet.order(),"ordinary":jet.ordinary().to_string(),"taylor":jet.taylor()?.to_string()}),
    )
}

// Each factor may have a different mesh on the common integration domain.
struct Mesh {
    knots: Vec<Q>,
    cells: Vec<Vec<Q>>,
}

impl Mesh {
    fn parse(v: &Value) -> Result<Self> {
        let knots = vector(&v["knots"], DIM + 1)?;
        let cells = list(&v["cells"], DIM)?
            .iter()
            .map(|c| vector(c, DIM))
            .collect::<Result<_>>()?;
        Ok(Self { knots, cells })
    }

    fn slices(&self) -> Vec<&[Q]> {
        self.cells.iter().map(Vec::as_slice).collect()
    }
}

fn integral(a: &Value) -> Result<Value> {
    let left = Mesh::parse(&a["left"])?;
    let right = Mesh::parse(&a["right"])?;
    let weight = if a["weight"].is_null() {
        None
    } else {
        Some(Mesh::parse(&a["weight"])?)
    };
    let ls = left.slices();
    let rs = right.slices();
    let ws = weight.as_ref().map(Mesh::slices).unwrap_or_default();
    let w = weight
        .as_ref()
        .map(|m| PolynomialCells::new(&m.knots, &ws))
        .transpose()?;
    let value = integrate_product(
        &PolynomialCells::new(&left.knots, &ls)?,
        &PolynomialCells::new(&right.knots, &rs)?,
        w.as_ref(),
        IntegralWorkspace {
            left: &mut [Q::ZERO; DIM],
            right: &mut [Q::ZERO; DIM],
            product: &mut [Q::ZERO; 2 * DIM - 1],
            weight: &mut [Q::ZERO; DIM],
        },
    )?;
    Ok(json!({"integral":value.to_string()}))
}

fn convolution(a: &Value) -> Result<Value> {
    let left = vector(&a["left"], TERMS)?;
    let mut out = vec![Q::ZERO; left.len()];
    if a["right"].is_null() {
        if !a["weights"].is_null() {
            return Err("weights require a convolution".into());
        }
        dirichlet::dirichlet_inverse(&left, &mut out)?;
        checked(dirichlet::verify_inverse(&left, &out)?)?;
        Ok(json!({"inverse":strings(&out),"verified":true}))
    } else {
        let right = vector(&a["right"], TERMS)?;
        dirichlet::convolve_into(&left, &right, &mut out)?;
        let mut result = json!({"convolution":strings(&out)});
        if !a["weights"].is_null() {
            let weights = vector(&a["weights"], TERMS)?;
            let sum = dirichlet::weighted_convolution(&left, &right, &weights)?;
            result["weighted_sum"] = json!(sum.to_string());
        }
        Ok(result)
    }
}

fn hyperbola(a: &Value) -> Result<Value> {
    let weights = vector(&a["weights"], TERMS)?;
    let mut mu = vec![0; weights.len()];
    let terms = mobius::hyperbola_terms(&weights, &mut mu)?;
    checked(terms.e.checked_mul(Q::from_i128(2))?.checked_sub(terms.t)? == terms.u)?;
    Ok(
        json!({"mu":mu,"cutoff":terms.cutoff,"u":terms.u.to_string(),
        "e":terms.e.to_string(),"t":terms.t.to_string(),"verified":true}),
    )
}

fn eigenvalue(a: &Value) -> Result<Value> {
    let form = Dense::parse(&a["form"])?;
    let metric = Dense::parse(&a["metric"])?;
    let size = spectral_workspace_size(metric.row_count)?;
    let mut rank = RankBuffers::new(size.congruence.scratch);
    let mut factors = Factors::new(size.congruence);
    let metric = prepare_metric(metric.matrix()?, factors.output(), rank.workspace())?;
    let pencil = SpectralPencil::new(form.matrix()?, metric)?;
    let mut scratch = Factors::new(size.congruence);
    let bracket = bracket_eigenvalue(
        pencil,
        count(&a["index"], DIM)?,
        scalar(&a["lower"])?,
        scalar(&a["upper"])?,
        count(&a["steps"], 64)?,
        &mut SpectralWorkspace {
            shifted: &mut vec![Q::ZERO; size.shifted],
            factors: scratch.output(),
            rank: rank.workspace(),
        },
    )?;
    Ok(
        json!({"lower":bracket.lower.to_string(),"upper":bracket.upper.to_string(),
        "iterations":bracket.iterations,"tie":bracket.tie.map(|t|[t.first,t.last])}),
    )
}

fn shift(a: &Value) -> Result<Value> {
    let form = Dense::parse(&a["form"])?;
    let basis = Dense::parse(&a["basis"])?;
    let coordinates = Dense::parse(&a["coordinates"])?;
    let size = core_shift_workspace_size(form.row_count, basis.col_count)?;
    let mut rank = RankBuffers::new(size.congruence.scratch);
    let mut factors = Factors::new(size.congruence);
    let input = CoreShiftInput {
        form: form.matrix()?,
        basis: basis.matrix()?,
        coordinates: coordinates.matrix()?,
        leakage_bound: scalar(&a["leakage_bound"])?,
        shift: scalar(&a["shift"])?,
    };
    let outcome = core_shift_certificate(
        input,
        CoreShiftWorkspace {
            core: &mut vec![Q::ZERO; size.core],
            products: &mut vec![Q::ZERO; size.products],
            factors: factors.output(),
            rank: rank.workspace(),
        },
    )?;
    match outcome {
        CoreShiftVerdict::Verified(evidence) => {
            let inertia = evidence.core_inertia();
            Ok(
                json!({"verified":true,"leakage_squared":evidence.leakage_squared().to_string(),
                "core_inertia":{"positive":inertia.positive,"negative":inertia.negative,"zero":inertia.zero}}),
            )
        }
        CoreShiftVerdict::Rejected(CoreShiftRejection::LeakageExceeded { squared }) => Ok(
            json!({"verified":false, "reason":"LeakageExceeded","leakage_squared":squared.to_string()}),
        ),
        CoreShiftVerdict::Rejected(CoreShiftRejection::NegativeCore(inertia)) => Ok(
            json!({"verified":false, "reason":"NegativeCore","core_inertia":{
                "positive":inertia.positive,"negative":inertia.negative,"zero":inertia.zero}}),
        ),
        CoreShiftVerdict::Rejected(reason) => {
            Ok(json!({"verified":false,"reason":format!("{reason:?}")}))
        }
    }
}

// The cookbook programs retain the style of the original public examples.
mod cookbook {
    use serde_json::{json, Value};

    struct Recipe {
        id: &'static str,
        section: &'static str,
        task: &'static str,
        path: &'static str,
        source: &'static str,
        expected: &'static str,
        replay: fn() -> Result<String, String>,
    }

    include!(concat!(env!("OUT_DIR"), "/cookbook.rs"));

    pub(super) fn run(a: &Value) -> super::Result<Value> {
        let summary =
            |r: &Recipe| json!({"recipe":r.id,"section":r.section,"task":r.task,"path":r.path});
        if a["recipe"].is_null() {
            return Ok(json!({"recipes":RECIPES.iter().map(summary).collect::<Vec<_>>()}));
        }
        let entry = RECIPES
            .iter()
            .find(|r| Some(r.id) == a["recipe"].as_str())
            .ok_or("unknown recipe, omit recipe to list available IDs")?;
        let actual = (entry.replay)()?;
        let mut result = summary(entry);
        result["verified"] = json!(actual == entry.expected);
        result["stdout"] = json!(actual);
        result["expected"] = json!(entry.expected);
        result["source"] = json!(entry.source);
        Ok(result)
    }
}

fn characteristic(a: &Value) -> Result<Value> {
    let source = Dense::parse(&a["form"])?;
    let matrix = source.matrix()?;
    let metric;
    let input = if a["metric"].is_null() {
        ShiftedForm::Identity(matrix)
    } else {
        metric = Dense::parse(&a["metric"])?;
        let size = congruence_workspace_size(matrix.rows())?;
        let pair = check_generalized_pair(
            matrix,
            metric.matrix()?,
            Factors::new(size).output(),
            RankBuffers::new(size.scratch).workspace(),
        )?;
        ShiftedForm::PhysicalMetric(pair)
    };
    let points = vector(&a["points"], DIM + 1)?;
    let size = characteristic_workspace_size(matrix.rows())?;
    let mut coefficients = vec![Q::ZERO; size.coefficients];
    let poly = characteristic_polynomial_into(
        input,
        &points,
        &mut coefficients,
        CharacteristicWorkspace {
            matrix: &mut vec![Q::ZERO; size.matrix],
            integers: &mut vec![0; size.integers],
            indices: &mut vec![0; size.indices],
            interpolation: &mut vec![Q::ZERO; size.interpolation],
        },
    )?;
    Ok(json!({"coefficients":strings(poly.coefficients()),"verified":true}))
}

fn inertia(a: &Value) -> Result<Value> {
    let source = Dense::parse(&a["matrix"])?;
    let matrix = source.matrix()?;
    let n = matrix.rows();
    let size = congruence_workspace_size(n)?;
    let mut factors = Factors::new(size);
    let result = symmetric_congruence_into(
        matrix,
        factors.output(),
        RankBuffers::new(size.scratch).workspace(),
    )?;
    let inertia = result.inertia();
    let certificate = result.certificate();
    let mut diagonal = vec![Q::ZERO; n * n];
    for (i, pivot) in certificate.pivots.iter().enumerate() {
        match *pivot {
            PivotBlock::Scalar(q) => diagonal[i * n + i] = q,
            PivotBlock::ZeroDiagonalPair(q) => {
                diagonal[i * n + i + 1] = q;
                diagonal[(i + 1) * n + i] = q;
            }
            PivotBlock::PairContinuation | PivotBlock::Zero => (),
        }
    }
    Ok(
        json!({"positive":inertia.positive,"negative":inertia.negative,"zero":inertia.zero,
        "permutation":certificate.permutation,"lower":rows(certificate.lower,n,n),
        "block_diagonal":rows(&diagonal,n,n),"verified":true}),
    )
}

fn residual(a: &Value) -> Result<Value> {
    let op = Dense::parse(&a["operator"])?;
    let input = Dense::parse(&a["domain_metric"])?;
    let output = Dense::parse(&a["codomain_metric"])?;
    let (m, n) = (op.row_count, op.col_count);
    let d = congruence_workspace_size(input.row_count)?;
    let c = congruence_workspace_size(output.row_count)?;
    let mut df = Factors::new(d);
    let mut cf = Factors::new(c);
    let domain = prepare_metric(
        input.matrix()?,
        df.output(),
        RankBuffers::new(d.scratch).workspace(),
    )?;
    let codomain = prepare_metric(
        output.matrix()?,
        cf.output(),
        RankBuffers::new(c.scratch).workspace(),
    )?;
    let map = prepare_metric_adjoint(op.matrix()?, domain, codomain)?;
    let choice = if a["step"].is_null() {
        StepSize::Adaptive
    } else {
        StepSize::Fixed(scalar(&a["step"])?)
    };
    let mut next = vec![Q::ZERO; m];
    let result = residual_step(
        &map,
        &vector(&a["residual"], DIM)?,
        choice,
        &mut next,
        ResidualWorkspace {
            weighted_residual: &mut vec![Q::ZERO; m],
            transpose_rhs: &mut vec![Q::ZERO; n],
            direction: &mut vec![Q::ZERO; n],
            image: &mut vec![Q::ZERO; m],
            solve: &mut vec![Q::ZERO; n],
        },
    )?;
    match result {
        Some(record) => Ok(
            json!({"verified":true, "residual":strings(&next), "step":record.step.to_string(),
            "before":record.before.to_string(),"after":record.after.to_string(),
            "descent":record.descent.to_string(),"stationary":record.stationary}),
        ),
        None => Ok(json!({"verified":false,"reason":"fixed step failed descent check"})),
    }
}

fn kernel_energy(a: &Value) -> Result<Value> {
    if a["kernel"].is_null() != a["delta"].is_null() {
        return Err("supply kernel and delta together".into());
    }
    let nodes = vector(&a["nodes"], DIM)?;
    let weights = vector(&a["weights"], DIM)?;
    let coefficients = vector(&a["coefficients"], DIM)?;
    let energy = moment_kernel::polynomial_kernel_energy(
        &nodes,
        &weights,
        &coefficients,
        &mut vec![Q::ZERO; coefficients.len()],
    )?;
    if a["kernel"].is_null() && a["delta"].is_null() {
        return Ok(json!({"energy":energy.to_string()}));
    }
    let kernel = Dense::parse(&a["kernel"])?;
    let bound = moment_kernel::check_kernel_error(
        &nodes,
        &weights,
        &coefficients,
        kernel.matrix()?,
        scalar(&a["delta"])?,
    )?;
    Ok(
        json!({"energy":energy.to_string(),"verified":bound.is_some(),
        "error_budget":bound.map(|q|q.to_string())}),
    )
}

fn narrow(v: &Value) -> Result<Vec<Rational>> {
    let input = list(v, TERMS)?;
    if input.is_empty() {
        return Err("empty vector".into());
    }
    input.iter().map(cost).collect()
}

fn reduced(q: Rational) -> String {
    if q.denominator() == 1 {
        q.numerator().to_string()
    } else {
        q.to_string()
    }
}

fn weighted_gram(a: &Value) -> Result<Value> {
    let weights = narrow(&a["weights"])?;
    let x = narrow(&a["x"])?;
    let y = narrow(&a["y"])?;
    let gram = rational_weighted_gram(&weights, &x, &y)?;
    let det = gram.determinant()?;
    let minors = rational_ordered_minors(&weights, &x, &y)?;
    checked(det.checked_add(det)? == minors)?;
    let energy = energy::rational_signed_energy(&weights, &x, &y, cost(&a["scale"])?)?;
    Ok(
        json!({"gram":{"aa":reduced(gram.aa),"ab":reduced(gram.ab),"bb":reduced(gram.bb)},
        "determinant":reduced(det),"ordered_minors":reduced(minors),"energy":reduced(energy),"verified":true}),
    )
}

fn polynomial(a: &Value) -> Result<Value> {
    use enc_core::polynomial as p;
    let x = narrow(&a["values"])?;
    let len = |v: &[Rational]| p::degree(v).map_or(0, |d| d + 1);
    let operation = a["operation"].as_str().ok_or("missing operation")?;
    if operation == "evaluate" {
        if !a["other"].is_null() {
            return Err("evaluation takes a point and order".into());
        }
        let point = cost(&a["point"])?;
        let order = count(&a["order"], TERMS)?;
        return Ok(
            json!({"degree":p::degree(&x),"value":reduced(p::evaluate(&x,point)?),
            "derivative":reduced(p::evaluate_derivative(&x,order,point)?)}),
        );
    }
    if !a["point"].is_null() || a["order"].as_u64() != Some(1) {
        return Err("point and order apply to evaluation only".into());
    }
    let mut result;
    if operation == "differentiate" {
        if !a["other"].is_null() {
            return Err("differentiation takes one polynomial".into());
        }
        result = vec![Rational::ZERO; len(&x).saturating_sub(1)];
        p::derivative_into(&x, &mut result)?;
    } else {
        let y = narrow(&a["other"])?;
        let (m, n) = (len(&x), len(&y));
        match operation {
            "add" => {
                result = vec![Rational::ZERO; m.max(n)];
                p::add_into(&x, &y, &mut result)?;
            }
            "multiply" => {
                result = vec![Rational::ZERO; if m == 0 || n == 0 { 0 } else { m + n - 1 }];
                p::multiply_into(&x, &y, &mut result)?;
            }
            "interpolate" => {
                result = vec![Rational::ZERO; x.len()];
                p::interpolate_into(&x, &y, &mut result, &mut vec![Rational::ZERO; x.len()])?;
                for (&node, &sample) in x.iter().zip(&y) {
                    checked(p::evaluate(&result, node)? == sample)?;
                }
            }
            _ => return Err("unknown polynomial operation".into()),
        }
    }
    let degree = p::degree(&result);
    result.resize(len(&result).max(1), Rational::ZERO);
    Ok(json!({"degree":degree,"coefficients":result.into_iter().map(reduced).collect::<Vec<_>>()}))
}

fn laguerre(a: &Value) -> Result<Value> {
    use enc_core::orthogonal_poly as p;
    let n = count(&a["degree"], DIM)?;
    let mut polynomial = vec![Q::ZERO; n + 1];
    p::monic_laguerre_into(&mut polynomial, &mut vec![Q::ZERO; n + 1])?;
    checked(p::check_monic_laguerre(&polynomial)?)?;
    let norm = p::scaled_monic_norm_squared(n, scalar(&a["delta"])?)?;
    Ok(
        json!({"coefficients":strings(&polynomial),"scaled_norm_squared":norm.to_string(),"verified":true}),
    )
}

fn laurent(a: &Value) -> Result<Value> {
    use enc_core::laurent::{self, Laurent};
    fn exponent(v: &Value) -> Result<i64> {
        Ok(v.as_i64()
            .filter(|n| n.unsigned_abs() <= 128)
            .ok_or("expected exponent in [-128,128]")?)
    }
    fn series<'a>(v: &Value, data: &'a [Q]) -> Result<Laurent<'a>> {
        let lower = exponent(&v["lower"])?;
        let exact = v["exact"].as_bool().ok_or("supply exact for each series")?;
        let input = if exact {
            Laurent::exact(lower, data)?
        } else {
            Laurent::truncated(lower, data)?
        };
        // A returned prefix can be used as input, but its precision must
        // follow from the coefficients and exact flag, never from metadata.
        if let Some(claim) = v.get("known_below") {
            let agrees = match input.known_below() {
                Some(limit) => claim.as_i64() == Some(limit),
                None => claim.is_null(),
            };
            if !agrees {
                return Err("known_below conflicts with the supplied Laurent series".into());
            }
        }
        Ok(input)
    }
    let cutoff = exponent(&a["cutoff"])?;
    let x = scalars(&a["left"]["coefficients"], 128)?;
    let left = series(&a["left"], &x)?;
    let mut out = vec![Q::ZERO; 512];
    let operation = a["operation"].as_str().ok_or("missing operation")?;
    let result = if operation == "invert" {
        if !a["right"].is_null() {
            return Err("inversion takes one series".into());
        }
        laurent::invert_into(left, cutoff, &mut out)?
    } else {
        let y = scalars(&a["right"]["coefficients"], 128)?;
        let right = series(&a["right"], &y)?;
        match operation {
            "add" => laurent::add_into(left, right, cutoff, &mut out)?,
            "subtract" => laurent::subtract_into(left, right, cutoff, &mut out)?,
            "multiply" => laurent::multiply_into(left, right, cutoff, &mut out)?,
            _ => return Err("unknown Laurent operation".into()),
        }
    };
    Ok(
        json!({"lower":result.lower(),"coefficients":strings(result.coefficients()),
        "exact":result.known_below().is_none(),"known_below":result.known_below()}),
    )
}

fn sparse_frequency(a: &Value) -> Result<Value> {
    use enc_core::sparse_frequency::{
        check_sparse_frequency, find_duplicate_frequency, multiply_frequencies_into, PrimeExponent,
        SparseFrequency,
    };
    // Product keys retain the primality and canonical-order checks of their
    // inputs. Alternate two workspaces down a tree of depth at most six.
    fn product<'a>(
        keys: &[SparseFrequency<'a>],
        out: &'a mut [PrimeExponent],
        work: &mut [PrimeExponent],
    ) -> Result<SparseFrequency<'a>> {
        if let [key] = keys {
            return Ok(*key);
        }
        let (left, right) = keys.split_at(keys.len() / 2);
        let split = left.iter().map(|key| key.terms().len()).sum();
        let (lo, ro) = out.split_at_mut(split);
        let (lw, rw) = work.split_at_mut(split);
        let x = product(left, lw, lo)?;
        let y = product(right, rw, ro)?;
        Ok(multiply_frequencies_into(x, y, out.len(), out)?)
    }
    let mut keys = Vec::new();
    for key in list(&a["keys"], 64)? {
        let mut terms = Vec::new();
        for term in list(key, 32)? {
            let [base, exp] = list(term, 2)? else {
                return Err("expected [prime,exponent]".into());
            };
            let prime = count(base, 65535)? as u64;
            let exponent = exp
                .as_i64()
                .filter(|n| n.unsigned_abs() <= 1_000_000)
                .ok_or("invalid signed exponent")?;
            terms.push(PrimeExponent { prime, exponent });
        }
        keys.push(terms);
    }
    if keys.is_empty() {
        return Err("expected frequency keys".into());
    }
    let mut budget = 64 * 32 * 128;
    let keys = keys
        .iter()
        .map(|k| check_sparse_frequency(k, 32, &mut budget))
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let duplicate = find_duplicate_frequency(&keys, 64 * 64)?;
    let size = keys.iter().map(|key| key.terms().len()).sum();
    let mut out = vec![
        PrimeExponent {
            prime: 0,
            exponent: 0
        };
        size
    ];
    let mut work = out.clone();
    let pairs = product(&keys, &mut out, &mut work)?
        .terms()
        .iter()
        .map(|p| (p.prime, p.exponent))
        .collect::<Vec<_>>();
    Ok(json!({"product":pairs,"duplicate":duplicate}))
}

fn atoms(a: &Value) -> Result<Value> {
    use enc_core::signed_atoms::{canonical_atoms_into, check_canonical_atoms, jordan_mass, Atom};
    let x = vector(&a["coordinates"], TERMS)?;
    let w = vector(&a["masses"], TERMS)?;
    if x.len() != w.len() {
        return Err("coordinates and masses must match".into());
    }
    let input = x
        .into_iter()
        .zip(w)
        .map(|(coordinate, mass)| Atom { coordinate, mass })
        .collect::<Vec<_>>();
    let mut out = input.clone();
    let support = canonical_atoms_into(&input, &mut out)?;
    checked(check_canonical_atoms(&input, support.entries())?.is_some())?;
    let total = jordan_mass(&support)?;
    let entries = support
        .entries()
        .iter()
        .map(|t| (t.coordinate.to_string(), t.mass.to_string()))
        .collect::<Vec<_>>();
    Ok(
        json!({"atoms":entries,"positive":total.positive.to_string(),"negative":total.negative.to_string(),
        "variation":total.variation.to_string(),"verified":true}),
    )
}

fn pick(a: &Value) -> Result<Value> {
    use enc_core::{
        atomic_spectral::{check_signed_pick_gram, signed_pick_gram_into, RealPoleTable},
        signed_spectral::SpectralAtom,
    };
    let poles = vector(&a["poles"], DIM)?;
    let residues = vector(&a["residues"], DIM)?;
    let samples = vector(&a["samples"], DIM)?;
    if poles.len() != residues.len() {
        return Err("poles and residues must match".into());
    }
    let atoms = poles
        .into_iter()
        .zip(residues)
        .map(|(pole, residue)| SpectralAtom { pole, residue })
        .collect::<Vec<_>>();
    let table = RealPoleTable::new(&atoms)?;
    let n = samples.len();
    let mut gram = vec![Q::ZERO; n * n];
    signed_pick_gram_into(
        &table,
        &samples,
        &mut gram,
        &mut vec![Q::ZERO; n * atoms.len()],
    )?;
    checked(check_signed_pick_gram(
        &table,
        &samples,
        Matrix::new(n, n, &gram)?,
    )?)?;
    Ok(json!({"gram":rows(&gram,n,n),"verified":true}))
}

fn jensen(a: &Value) -> Result<Value> {
    use enc_core::energy_bounds::{weighted_jensen, SampleMode};
    let mode = match a["mode"].as_str() {
        Some("nonnegative") => SampleMode::Nonnegative,
        Some("positive_part") => SampleMode::PositivePart,
        Some("negative_part") => SampleMode::NegativePart,
        _ => return Err("unknown Jensen sample mode".into()),
    };
    let result = weighted_jensen(
        &vector(&a["weights"], TERMS)?,
        &vector(&a["samples"], TERMS)?,
        mode,
        count(&a["order"], 64)? as u64,
    )?;
    Ok(
        json!({"mass":result.mass.to_string(),"first_moment":result.first_moment.to_string(),
        "power_moment":result.power_moment.to_string(),"value":result.inequality.value.to_string(),
        "budget":result.inequality.budget.to_string(),"verified":result.inequality.within_budget}),
    )
}

#[cfg(test)]
mod failure_tests {
    use super::*;
    use enc_core::elimination::Stage;
    use enc_core::inertia::CongruenceRejection;

    #[test]
    fn only_typed_arithmetic_limits_are_capacity() {
        let rank = EliminationError::Capacity(Stage::MinorVerification);
        assert_eq!(classify(&rank), Some("capacity_elimination"));
        assert_eq!(
            classify(&InertiaError::IndependentRank(rank)),
            Some("capacity_independent_rank")
        );
        assert_eq!(
            classify(&InertiaError::Arithmetic(WideError::Overflow)),
            Some("capacity_arithmetic")
        );
        assert_eq!(
            classify(&InertiaError::Rejected(CongruenceRejection::RankMismatch)),
            Some("certificate_rejected")
        );
        assert_eq!(classify(&InertiaError::NotSymmetric), Some("invalid_input"));
        for other in [EliminationError::SizeOverflow, EliminationError::Invariant] {
            assert_eq!(classify(&InertiaError::IndependentRank(other)), None);
        }
        assert_eq!(
            classify(&InertiaError::Arithmetic(WideError::DivisionByZero)),
            None
        );
        assert_eq!(
            classify(&std::io::Error::other("wide arithmetic capacity exceeded")),
            None
        );
    }

    #[test]
    fn inertia_failure_envelope_preserves_stage_and_message() {
        let big = "100000000000000000000";
        for (matrix, kind) in [
            (json!([[i128::MAX.to_string() + "0"]]), "capacity_input"),
            (
                json!([["-170141183460469231731687303715884105729"]]),
                "capacity_input",
            ),
            (json!([[1, big], [big, 1]]), "capacity_arithmetic"),
            (json!([[big, 0], [0, big]]), "capacity_independent_rank"),
            (json!([["2/4"]]), "invalid_input"),
            (json!([[1, 2], [0]]), "invalid_input"),
            (json!([[1, 2], [0, 1]]), "invalid_input"),
        ] {
            let encoded = crate::encode_reply(run("inertia", &json!({"matrix":matrix})));
            let response: Value = serde_json::from_slice(&encoded).unwrap();
            assert_eq!(response["kind"], kind);
            assert!(response["error"].as_str().unwrap().starts_with("inertia: "));
            assert!(response.get("ok").is_none());
        }
    }
}
