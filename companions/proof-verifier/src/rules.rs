use crate::arithmetic::{
    indices, integer, write_matrix, write_vector, Arithmetic, Matrix, Scalar, Vector,
};
use crate::extensions::{polynomial, singular_schur, sum_of_squares, System, Tree};
use crate::filter;
use crate::wire::{array, fields, string, Policy};
use crate::{require, Result, Status, VerificationError, PROOF_FORMAT};
use num_traits::{Signed, Zero};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};

const QUADRATIC: &str = "quadraticProblem";
const FEASIBLE: &str = "affineFeasibility";
const KERNEL: &str = "kernelBasis";
const POSITIVE_KERNEL: &str = "positiveOnKernel";
const STATIONARY: &str = "stationaryOnKernel";
const VECTOR: &str = "rationalVector";
const SCALAR: &str = "rationalScalar";
const MATRIX: &str = "rationalSymmetricMatrix";
const GRAM: &str = "signedGramBlock";
const GRAM_WITNESS: &str = "explicitGramWitness";
const CORE: &str = "orthogonalCore";
const LEAK: &str = "wholeComplementLeakage";
pub(crate) const COMPLEMENT_BUDGET: &str = "wholeComplementBudgetShift";
const CORE_PSD: &str = "shiftedCorePsd";
const LP: &str = "linearProgramProblem";
const SYSTEM: &str = "rationalLinearSystem";
const POLYNOMIAL: &str = "rationalPolynomial";
const TREE: &str = "stoppingTreeProblem";

pub(crate) const RULES: &[(&str, &[&str])] = &[
    (filter::PROBLEM, &[]),
    (filter::OPTIMUM, &[filter::PROBLEM]),
    (filter::BOUNDS, &[filter::PROBLEM]),
    (QUADRATIC, &[]),
    (VECTOR, &[]),
    (SCALAR, &[]),
    (MATRIX, &[]),
    ("positiveByLdl", &[MATRIX]),
    ("positiveByShiftedFactor", &[MATRIX]),
    (FEASIBLE, &[QUADRATIC]),
    (KERNEL, &[QUADRATIC]),
    (POSITIVE_KERNEL, &[KERNEL]),
    (STATIONARY, &[FEASIBLE, KERNEL]),
    (
        "uniqueGlobalMinimum",
        &[FEASIBLE, POSITIVE_KERNEL, STATIONARY],
    ),
    (GRAM, &[VECTOR, VECTOR, SCALAR]),
    (GRAM_WITNESS, &[GRAM]),
    ("negativeGramCoordinate", &[GRAM]),
    ("negativeQuadraticForm", &[GRAM, GRAM_WITNESS]),
    (CORE, &[MATRIX]),
    (LEAK, &[CORE, SCALAR]),
    (CORE_PSD, &[CORE, SCALAR]),
    ("spectralCoreShift", &[LEAK, CORE_PSD]),
    (COMPLEMENT_BUDGET, &[MATRIX, SCALAR]),
    (LP, &[]),
    ("linearProgramCertificate", &[LP]),
    (SYSTEM, &[]),
    (POLYNOMIAL, &[]),
    ("linearInconsistency", &[SYSTEM]),
    ("sumOfSquares", &[POLYNOMIAL]),
    ("singularSchurWitness", &[MATRIX]),
    (TREE, &[]),
    ("stoppingCover", &[TREE]),
    ("strictHighPath", &[TREE]),
];

pub(crate) fn rule(name: &str) -> Option<&'static [&'static str]> {
    RULES
        .iter()
        .find(|(candidate, _)| *candidate == name)
        .map(|(_, inputs)| *inputs)
}

pub(crate) fn registry() -> Value {
    let rows: BTreeMap<_, _> = RULES.iter().copied().collect();
    json!({"format": "riemann-encabulator/rust-proof-registry-v1", "proofFormat": PROOF_FORMAT, "rules": rows})
}

#[derive(Debug)]
struct Linear {
    objective: Vector,
    constraints: Matrix,
    rhs: Vector,
}

impl Linear {
    fn parse(value: &Value, quadratic: bool, a: &mut Arithmetic) -> Result<(Self, Option<Matrix>)> {
        let (objective, constraints, rhs, hessian) = if quadratic {
            let [hessian, linear, constraints, rhs] =
                fields(value, ["hessian", "linear", "constraints", "rhs"])?;
            (linear, constraints, rhs, Some(a.symmetric(hessian)?))
        } else {
            let [objective, constraints, rhs] = fields(value, ["objective", "constraints", "rhs"])?;
            (objective, constraints, rhs, None)
        };
        let columns = a.dimension(objective, 1)?;
        if let Some(matrix) = &hessian {
            require(
                matrix.len() == columns,
                Status::InvalidInput,
                "quadratic linear term has the wrong dimension",
            )?;
        }
        let rows = a.dimension(constraints, 0)?;
        Ok((
            Self {
                objective: a.vector(objective, columns)?,
                constraints: a.matrix(constraints, rows, columns)?,
                rhs: a.vector(rhs, rows)?,
            },
            hessian,
        ))
    }
}

enum Fact<'a> {
    Filter(filter::Problem<'a>),
    System(System<'a>),
    Polynomial(Vector),
    Tree(Tree<'a>),
    Quadratic {
        linear: Linear,
        hessian: Matrix,
        original: &'a Value,
    },
    Program {
        linear: Linear,
        original: &'a Value,
    },
    Vector(Vector),
    Scalar(Scalar),
    Matrix(Matrix),
    Feasibility {
        problem: usize,
        point: Vector,
    },
    Kernel {
        problem: usize,
        columns: Matrix,
    },
    PositiveKernel {
        basis: usize,
    },
    Stationary {
        feasible: usize,
        basis: usize,
    },
    Gram {
        matrix: Matrix,
        left: usize,
        right: usize,
        coefficient: usize,
    },
    GramWitness {
        block: usize,
        determinant: Scalar,
        vector: Vector,
    },
    Core {
        matrix: usize,
        columns: Matrix,
        coordinates: Matrix,
        projector: Matrix,
    },
    CoreCheck {
        core: usize,
        shift: usize,
    },
    Statement(Value),
}

struct Step<'a> {
    id: &'a str,
    rule: &'a str,
    parents: Vec<usize>,
}

struct Graph<'a> {
    steps: Vec<Step<'a>>,
    root: usize,
    declared: &'a Value,
}

fn fact<'a, 'b>(nodes: &'b [Fact<'a>], index: usize) -> &'b Fact<'a> {
    &nodes[index]
}

fn null(value: &Value) -> Result<()> {
    require(
        value.is_null(),
        Status::InvalidInput,
        "this rule has no witness fields",
    )
}

fn invalid_fact() -> VerificationError {
    VerificationError::new(
        Status::InvalidInput,
        "proof premise does not carry the required fact",
    )
}

pub(crate) fn check_goal(value: &Value, a: &mut Arithmetic) -> Result<()> {
    let kind = string(&value["type"])?;
    match kind {
        filter::OPTIMUM | filter::BOUNDS => filter::check_goal(value, a)?,
        "notPositiveSemidefinite" => {
            let [_, matrix, witness, energy] =
                fields(value, ["type", "matrix", "witness", "quadraticValue"])?;
            let size = a.symmetric(matrix)?.len();
            let witness = array(witness)?;
            require(
                witness.len() == size,
                Status::InvalidInput,
                "negative witness dimension mismatch",
            )?;
            for component in witness {
                a.parse_result(component)?;
            }
            a.parse_result(energy)?;
        }
        "positiveDefinite" => {
            let [_, matrix] = fields(value, ["type", "matrix"])?;
            a.symmetric(matrix)?;
        }
        "matrixLowerBound" => {
            let [_, matrix, lower] = fields(value, ["type", "matrix", "lowerBound"])?;
            a.symmetric(matrix)?;
            a.parse_scalar(lower)?;
        }
        "uniqueGlobalMinimum" | "linearProgramOptimal" => {
            let [_, problem, point, minimum] =
                fields(value, ["type", "problem", "point", "value"])?;
            let (program, _) = Linear::parse(problem, kind == "uniqueGlobalMinimum", a)?;
            a.vector(point, program.objective.len())?;
            a.parse_result(minimum)?;
        }
        "linearProgramInfeasible" | "linearProgramUnbounded" => {
            let [_, problem] = fields(value, ["type", "problem"])?;
            Linear::parse(problem, false, a)?;
        }
        "linearSystemInconsistent" => {
            let [_, system] = fields(value, ["type", "system"])?;
            System::parse(system, a)?;
        }
        "polynomialNonnegative" => {
            let [_, coefficients] = fields(value, ["type", "coefficients"])?;
            polynomial(coefficients, a)?;
        }
        "stoppingCoverExists" | "strictHighPathExists" => {
            let [_, problem] = fields(value, ["type", "problem"])?;
            Tree::parse(problem, a)?;
        }
        _ => {
            return Err(VerificationError::new(
                Status::Unsupported,
                "unknown goal proposition",
            ))
        }
    }
    Ok(())
}

fn parse_graph<'a>(
    value: &'a Value,
    policy: &Policy,
    a: &mut Arithmetic,
    mut visit: impl FnMut(&str, &[usize], &'a Value, &mut Arithmetic) -> Result<()>,
) -> Result<Graph<'a>> {
    let [format, conclusion, steps, declared] =
        fields(value, ["format", "conclusion", "steps", "statement"])?;
    require(
        format.as_str() == Some(PROOF_FORMAT),
        Status::Unsupported,
        "unknown proof format",
    )?;
    let steps = array(steps)?;
    require(!steps.is_empty(), Status::InvalidInput, "empty proof")?;
    require(
        steps.len() <= policy.limits.steps,
        Status::ResourceLimit,
        "proof step budget exceeded",
    )?;

    let mut ids = BTreeMap::<&str, usize>::new();
    let mut nodes: Vec<Step<'_>> = Vec::with_capacity(steps.len());
    for step in steps {
        a.tick()?;
        let [id, name, parents, witness] = fields(step, ["id", "rule", "premises", "witness"])?;
        let id = string(id)?;
        require(
            id.len() <= 48
                && id.as_bytes().first().is_some_and(u8::is_ascii_alphabetic)
                && id
                    .bytes()
                    .all(|byte| byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'_'))
                && !ids.contains_key(id),
            Status::InvalidInput,
            "invalid or duplicate step ID",
        )?;
        let name = string(name)?;
        let input_rules = rule(name)
            .ok_or_else(|| VerificationError::new(Status::Unsupported, "unknown proof rule"))?;
        require(
            policy.rules.contains(name),
            Status::Rejected,
            "proof rule is disabled by the supplied policy",
        )?;
        let parents = array(parents)?;
        require(
            parents.len() == input_rules.len(),
            Status::InvalidInput,
            "wrong number of premises",
        )?;
        let mut positions = Vec::with_capacity(parents.len());
        for (parent, expected_rule) in parents.iter().zip(input_rules) {
            let position = *ids.get(string(parent)?).ok_or_else(|| {
                VerificationError::new(Status::InvalidInput, "premise is missing or forward")
            })?;
            require(
                nodes[position].rule == *expected_rule,
                Status::InvalidInput,
                "premise rule has the wrong type",
            )?;
            positions.push(position);
        }
        a.select(policy.limits.for_rule(name));
        visit(name, &positions, witness, a)?;
        ids.insert(id, nodes.len());
        nodes.push(Step {
            id,
            rule: name,
            parents: positions,
        });
    }

    let root = *ids.get(string(conclusion)?).ok_or_else(|| {
        VerificationError::new(Status::InvalidInput, "conclusion does not name a step")
    })?;
    let mut visited = BTreeSet::new();
    let mut pending = vec![root];
    while let Some(index) = pending.pop() {
        if visited.insert(index) {
            pending.extend(nodes[index].parents.iter().copied());
        }
    }
    require(
        visited.len() == nodes.len(),
        Status::Rejected,
        "proof contains steps outside the conclusion",
    )?;
    Ok(Graph {
        steps: nodes,
        root,
        declared,
    })
}

pub(crate) fn inspect(value: &Value, policy: &Policy, a: &mut Arithmetic) -> Result<Value> {
    let graph = parse_graph(value, policy, a, |_, _, _, _| Ok(()))?;
    a.select(policy.limits.for_goal(graph.declared));
    check_goal(graph.declared, a)?;
    let steps: Vec<_> = graph
        .steps
        .iter()
        .map(|step| {
            let premises: Vec<_> = step.parents.iter().map(|&i| graph.steps[i].id).collect();
            json!({"id": step.id, "rule": step.rule, "premises": premises})
        })
        .collect();
    Ok(json!({
        "conclusion": graph.steps[graph.root].id,
        "declaredStatement": graph.declared,
        "steps": steps,
    }))
}

pub(crate) fn replay(value: &Value, policy: &Policy, a: &mut Arithmetic) -> Result<Value> {
    let mut facts = Vec::new();
    let graph = parse_graph(value, policy, a, |rule, parents, witness, work| {
        let output = evaluate(rule, parents, witness, &facts, work)?;
        facts.push(output);
        Ok(())
    })?;
    let Fact::Statement(statement) = &facts[graph.root] else {
        return Err(VerificationError::new(
            Status::Rejected,
            "conclusion is not a checked proposition",
        ));
    };
    require(
        statement == graph.declared,
        Status::Rejected,
        "declared statement differs from the checked result",
    )?;
    Ok(statement.clone())
}

fn evaluate<'a>(
    name: &str,
    p: &[usize],
    w: &'a Value,
    nodes: &[Fact<'a>],
    a: &mut Arithmetic,
) -> Result<Fact<'a>> {
    let inputs: Vec<_> = p.iter().map(|&index| fact(nodes, index)).collect();
    let output = match (name, inputs.as_slice()) {
        (filter::PROBLEM, []) => Fact::Filter(filter::Problem::parse(w, a)?),
        (filter::OPTIMUM, [Fact::Filter(problem)]) => Fact::Statement(problem.verify(w, a)?),
        (filter::BOUNDS, [Fact::Filter(problem)]) => Fact::Statement(problem.verify_bounds(w, a)?),
        (SYSTEM, []) => Fact::System(System::parse(w, a)?),
        (POLYNOMIAL, []) => Fact::Polynomial(polynomial(w, a)?),
        ("linearInconsistency", [Fact::System(system)]) => {
            Fact::Statement(system.check_inconsistency(w, a)?)
        }
        ("sumOfSquares", [Fact::Polynomial(coefficients)]) => {
            Fact::Statement(sum_of_squares(coefficients, w, a)?)
        }
        ("singularSchurWitness", [Fact::Matrix(matrix)]) => {
            Fact::Statement(singular_schur(matrix, w, a)?)
        }
        (TREE, []) => Fact::Tree(Tree::parse(w, a)?),
        ("stoppingCover", [Fact::Tree(tree)]) => Fact::Statement(tree.check_cover(w, a)?),
        ("strictHighPath", [Fact::Tree(tree)]) => Fact::Statement(tree.check_high_path(w, a)?),
        (QUADRATIC, []) => {
            let (linear, hessian) = Linear::parse(w, true, a)?;
            Fact::Quadratic {
                linear,
                hessian: hessian.ok_or_else(invalid_fact)?,
                original: w,
            }
        }
        (LP, []) => {
            let (linear, _) = Linear::parse(w, false, a)?;
            Fact::Program {
                linear,
                original: w,
            }
        }
        (VECTOR, []) => Fact::Vector(a.vector(w, a.dimension(w, 1)?)?),
        (SCALAR, []) => Fact::Scalar(a.parse_scalar(w)?),
        (MATRIX, []) => Fact::Matrix(a.symmetric(w)?),
        ("positiveByLdl" | "positiveByShiftedFactor", [Fact::Matrix(matrix)]) => {
            if name == "positiveByLdl" {
                a.ldl(matrix, w, false)?;
            } else {
                shifted_factor(matrix, w, a)?;
            }
            Fact::Statement(json!({"type": "positiveDefinite", "matrix": write_matrix(matrix)}))
        }
        (FEASIBLE, [Fact::Quadratic { linear, .. }]) => {
            let [point] = fields(w, ["point"])?;
            let point = a.vector(point, linear.objective.len())?;
            require(
                a.apply(&linear.constraints, &point)? == linear.rhs,
                Status::Rejected,
                "original affine constraints are not satisfied",
            )?;
            Fact::Feasibility {
                problem: p[0],
                point,
            }
        }
        (KERNEL, [Fact::Quadratic { linear, .. }]) => Fact::Kernel {
            problem: p[0],
            columns: kernel_basis(linear, w, a)?,
        },
        (POSITIVE_KERNEL, [Fact::Kernel { problem, columns }]) => {
            let Fact::Quadratic { hessian, .. } = fact(nodes, *problem) else {
                return Err(invalid_fact());
            };
            let restricted = a.restriction(hessian, columns)?;
            a.ldl(&restricted, w, false)?;
            Fact::PositiveKernel { basis: p[0] }
        }
        (
            STATIONARY,
            [Fact::Feasibility { problem, point }, Fact::Kernel {
                problem: basis_problem,
                columns,
            }],
        ) => {
            null(w)?;
            require(
                problem == basis_problem,
                Status::Rejected,
                "stationarity premises name different problems",
            )?;
            let Fact::Quadratic {
                hessian, linear, ..
            } = fact(nodes, *problem)
            else {
                return Err(invalid_fact());
            };
            let hx = a.apply(hessian, point)?;
            let gradient: Vector = hx
                .iter()
                .zip(&linear.objective)
                .map(|(x, y)| a.add(x, y))
                .collect::<Result<_>>()?;
            for direction in columns {
                require(
                    a.dot(direction, &gradient)?.is_zero(),
                    Status::Rejected,
                    "point is not stationary on the kernel",
                )?;
            }
            Fact::Stationary {
                feasible: p[0],
                basis: p[1],
            }
        }
        (
            "uniqueGlobalMinimum",
            [Fact::Feasibility { problem, point }, Fact::PositiveKernel { basis }, Fact::Stationary {
                feasible,
                basis: tested,
            }],
        ) => {
            null(w)?;
            require(
                *feasible == p[0] && basis == tested,
                Status::Rejected,
                "minimum premises use different points or kernels",
            )?;
            let Fact::Quadratic {
                hessian,
                linear,
                original,
            } = fact(nodes, *problem)
            else {
                return Err(invalid_fact());
            };
            let hx = a.apply(hessian, point)?;
            let energy = a.dot(point, &hx)?;
            let half = a.div(&energy, &integer(2))?;
            let linear_term = a.dot(&linear.objective, point)?;
            let value = a.add(&half, &linear_term)?;
            Fact::Statement(json!({"type": "uniqueGlobalMinimum", "problem": original,
                "point": write_vector(point), "value": value.to_string()}))
        }
        (GRAM, [Fact::Vector(left), Fact::Vector(right), Fact::Scalar(coefficient)]) => {
            let matrix = gram_block(left, right, coefficient, w, a)?;
            Fact::Gram {
                matrix,
                left: p[0],
                right: p[1],
                coefficient: p[2],
            }
        }
        ("negativeGramCoordinate", [Fact::Gram { matrix, .. }]) => {
            null(w)?;
            // The signed block was recomputed from all three premises.
            // For a unit vector e_i, the full energy is exactly M[i,i].
            let i = (0..matrix.len())
                .find(|&j| matrix[j][j].is_negative())
                .ok_or_else(|| {
                    VerificationError::new(Status::Rejected, "no negative Gram diagonal")
                })?;
            let mut witness = vec!["0"; matrix.len()];
            witness[i] = "1";
            Fact::Statement(json!({"type": "notPositiveSemidefinite",
                "matrix": write_matrix(matrix), "witness": witness,
                "quadraticValue": matrix[i][i].to_string()}))
        }
        (GRAM_WITNESS, [Fact::Gram { left, right, .. }]) => {
            let (Fact::Vector(left), Fact::Vector(right)) =
                (fact(nodes, *left), fact(nodes, *right))
            else {
                return Err(invalid_fact());
            };
            let (determinant, vector) = gram_witness(left, right, w, a)?;
            Fact::GramWitness {
                block: p[0],
                determinant,
                vector,
            }
        }
        (
            "negativeQuadraticForm",
            [Fact::Gram {
                matrix,
                coefficient,
                ..
            }, Fact::GramWitness {
                block,
                determinant,
                vector,
            }],
        ) => {
            null(w)?;
            require(
                *block == p[0],
                Status::Rejected,
                "negative form premises name different Gram blocks",
            )?;
            let Fact::Scalar(coefficient) = fact(nodes, *coefficient) else {
                return Err(invalid_fact());
            };
            let product = a.apply(matrix, vector)?;
            let energy = a.dot(vector, &product)?;
            let square = a.mul(determinant, determinant)?;
            let magnitude = a.mul(coefficient, &square)?;
            require(
                crate::gram_energy::accepts(&energy, &magnitude),
                Status::Rejected,
                "Gram energy is not the claimed strict negative value",
            )?;
            Fact::Statement(
                json!({"type": "notPositiveSemidefinite", "matrix": write_matrix(matrix),
                "witness": write_vector(vector), "quadraticValue": energy.to_string()}),
            )
        }
        (CORE, [Fact::Matrix(matrix)]) => {
            let (columns, coordinates, projector) = projector(matrix.len(), w, a)?;
            Fact::Core {
                matrix: p[0],
                columns,
                coordinates,
                projector,
            }
        }
        (
            LEAK | CORE_PSD,
            [Fact::Core {
                matrix,
                columns,
                coordinates,
                projector,
            }, Fact::Scalar(shift)],
        ) => {
            let Fact::Matrix(matrix) = fact(nodes, *matrix) else {
                return Err(invalid_fact());
            };
            require(
                !shift.is_negative(),
                Status::Rejected,
                "spectral shift must be nonnegative",
            )?;
            if name == LEAK {
                leakage(matrix, columns, coordinates, projector, shift, w, a)?;
            } else {
                let restricted = shifted_restriction(matrix, columns, shift, a)?;
                a.ldl(&restricted, w, true)?;
            }
            Fact::CoreCheck {
                core: p[0],
                shift: p[1],
            }
        }
        (COMPLEMENT_BUDGET, [Fact::Matrix(matrix), Fact::Scalar(shift)]) => {
            complement_budget(matrix, shift, w, a)?;
            Fact::Statement(
                json!({"type": "matrixLowerBound", "matrix": write_matrix(matrix), "lowerBound": (-shift).to_string()}),
            )
        }
        (
            "spectralCoreShift",
            [Fact::CoreCheck { core, shift }, Fact::CoreCheck {
                core: psd,
                shift: psd_shift,
            }],
        ) => {
            null(w)?;
            require(
                core == psd && shift == psd_shift,
                Status::Rejected,
                "spectral premises use different projectors or shifts",
            )?;
            let Fact::Core { matrix, .. } = fact(nodes, *core) else {
                return Err(invalid_fact());
            };
            let (Fact::Matrix(matrix), Fact::Scalar(shift)) =
                (fact(nodes, *matrix), fact(nodes, *shift))
            else {
                return Err(invalid_fact());
            };
            Fact::Statement(
                json!({"type": "matrixLowerBound", "matrix": write_matrix(matrix), "lowerBound": (-shift).to_string()}),
            )
        }
        ("linearProgramCertificate", [Fact::Program { linear, original }]) => {
            Fact::Statement(linear_program(linear, original, w, a)?)
        }
        _ => return Err(invalid_fact()),
    };
    Ok(output)
}

fn shifted_factor(matrix: &[Vector], witness: &Value, a: &mut Arithmetic) -> Result<()> {
    let [shift, factor] = fields(witness, ["shift", "factor"])?;
    let shift = a.parse_scalar(shift)?;
    require(
        shift.is_positive(),
        Status::Rejected,
        "shift must be positive",
    )?;
    let rows = array(factor)?;
    require(
        rows.len() == matrix.len(),
        Status::InvalidInput,
        "shifted factor row count mismatch",
    )?;
    let columns = a.dimension(&rows[0], 0)?;
    let factor = a.matrix(factor, matrix.len(), columns)?;
    // Store each upper-triangle dot in its future row, in column order.
    // Keep the original order of all residuals and unreduced partial sums.
    let mut pairs = (matrix.len() >= 8 && columns >= 4).then(|| {
        (0..matrix.len())
            .map(Vec::with_capacity)
            .collect::<Matrix>()
    });
    let mut norm = Scalar::zero();
    for (i, row) in matrix.iter().enumerate() {
        for (j, entry) in row.iter().enumerate() {
            let gram = match &mut pairs {
                Some(rows) if i > j => {
                    // The reversed dot has identical products and partial sums.
                    a.charge_skipped(2 * columns)?;
                    &rows[i][j]
                }
                Some(rows) if i < j => {
                    rows[j].push(a.dot(&factor[i], &factor[j])?);
                    &rows[j][i]
                }
                _ => &a.dot(&factor[i], &factor[j])?,
            };
            let shifted = if i == j { &a.add(gram, &shift)? } else { gram };
            let difference = a.sub(entry, shifted)?;
            let square = a.mul(&difference, &difference)?;
            norm = a.add(&norm, &square)?;
        }
    }
    let square = a.mul(&shift, &shift)?;
    require(
        a.sub(&square, &norm)?.is_positive(),
        Status::Rejected,
        "shifted-factor residual violates the strict bound",
    )
}

fn kernel_basis(problem: &Linear, witness: &Value, a: &mut Arithmetic) -> Result<Matrix> {
    let [columns, constraint_rows, constraint_columns, basis_rows] = fields(
        witness,
        [
            "columns",
            "constraintRows",
            "constraintColumns",
            "basisRows",
        ],
    )?;
    let size = a.dimension(columns, 0)?;
    let n = problem.objective.len();
    require(
        size <= n,
        Status::Rejected,
        "kernel dimension exceeds ambient dimension",
    )?;
    let rank = n - size;
    let columns = a.matrix(columns, size, n)?;
    let constraint_rows = indices(constraint_rows, rank, problem.constraints.len())?;
    let constraint_columns = indices(constraint_columns, rank, n)?;
    let basis_rows = indices(basis_rows, size, n)?;
    for column in &columns {
        require(
            a.apply(&problem.constraints, column)?
                .iter()
                .all(Zero::is_zero),
            Status::Rejected,
            "kernel column is outside the constraint kernel",
        )?;
    }
    require(
        a.nonsingular_minor(&problem.constraints, &constraint_rows, &constraint_columns)?,
        Status::Rejected,
        "constraint rank minor is singular",
    )?;
    let transposed: Matrix = (0..n)
        .map(|row| columns.iter().map(|column| column[row].clone()).collect())
        .collect();
    let all: Vec<_> = (0..size).collect();
    require(
        a.nonsingular_minor(&transposed, &basis_rows, &all)?,
        Status::Rejected,
        "kernel independence minor is singular",
    )?;
    Ok(columns)
}

fn gram_block(
    left: &[Scalar],
    right: &[Scalar],
    coefficient: &Scalar,
    witness: &Value,
    a: &mut Arithmetic,
) -> Result<Matrix> {
    let [matrix] = fields(witness, ["matrix"])?;
    let size = left.len();
    require(
        size == right.len(),
        Status::InvalidInput,
        "Gram vectors have different dimensions",
    )?;
    require(
        coefficient.is_positive(),
        Status::Rejected,
        "Gram coefficient must be positive",
    )?;
    let actual = a.matrix(matrix, size, size)?;
    for (i, row) in actual.iter().enumerate() {
        for (j, entry) in row.iter().enumerate() {
            let u = a.mul(&left[i], &left[j])?;
            let v = a.mul(&right[i], &right[j])?;
            let difference = a.sub(&u, &v)?;
            require(
                a.mul(coefficient, &difference)? == *entry,
                Status::Rejected,
                "Gram matrix does not match the indicated vectors",
            )?;
        }
    }
    Ok(actual)
}

fn gram_witness(
    left: &[Scalar],
    right: &[Scalar],
    witness: &Value,
    a: &mut Arithmetic,
) -> Result<(Scalar, Vector)> {
    let [determinant, vector] = fields(witness, ["gramDeterminant", "vector"])?;
    let determinant = a.parse_scalar(determinant)?;
    let vector = a.vector(vector, left.len())?;
    let ll = a.dot(left, left)?;
    let rr = a.dot(right, right)?;
    let lr = a.dot(left, right)?;
    let llrr = a.mul(&ll, &rr)?;
    let lrlr = a.mul(&lr, &lr)?;
    require(
        determinant.is_positive() && a.sub(&llrr, &lrlr)? == determinant,
        Status::Rejected,
        "Gram determinant is not the claimed positive determinant",
    )?;
    for ((l, r), entry) in left.iter().zip(right).zip(&vector) {
        let u = a.mul(&ll, r)?;
        let v = a.mul(&lr, l)?;
        require(
            a.sub(&u, &v)? == *entry,
            Status::Rejected,
            "Gram witness vector does not match the inputs",
        )?;
    }
    Ok((determinant, vector))
}

fn projector(n: usize, witness: &Value, a: &mut Arithmetic) -> Result<(Matrix, Matrix, Matrix)> {
    let [columns, coordinates, projection] =
        fields(witness, ["columns", "coordinates", "projector"])?;
    let width = a.dimension(columns, 0)?;
    require(
        width <= n,
        Status::Rejected,
        "core dimension exceeds ambient dimension",
    )?;
    let columns = a.matrix(columns, width, n)?;
    let coordinates = a.matrix(coordinates, width, n)?;
    let projection = a.symmetric(projection)?;
    require(
        projection.len() == n,
        Status::InvalidInput,
        "projector dimension mismatch",
    )?;
    for (i, row) in coordinates.iter().enumerate() {
        for (j, column) in columns.iter().enumerate() {
            let expected = integer(i32::from(i == j));
            require(
                a.dot(row, column)? == expected,
                Status::Rejected,
                "core coordinates are not a left inverse",
            )?;
        }
    }
    // Symmetry, P = CB and BC = I imply P^2 = P and PC = C.
    for (i, row) in projection.iter().enumerate() {
        for (j, entry) in row.iter().enumerate() {
            let pairs = columns
                .iter()
                .zip(&coordinates)
                .map(|(column, coordinate)| (&column[i], &coordinate[j]));
            require(
                a.dot_pairs(pairs)? == *entry,
                Status::Rejected,
                "core basis does not span the whole projector range",
            )?;
        }
    }
    Ok((columns, coordinates, projection))
}

fn leakage(
    matrix: &[Vector],
    columns: &[Vector],
    coordinates: &[Vector],
    projector: &[Vector],
    shift: &Scalar,
    witness: &Value,
    a: &mut Arithmetic,
) -> Result<()> {
    let [eta] = fields(witness, ["eta"])?;
    let eta = a.parse_scalar(eta)?;
    let quarter = a.div(shift, &integer(4))?;
    require(
        !eta.is_negative() && !a.sub(&quarter, &eta)?.is_negative(),
        Status::Rejected,
        "leakage tolerance is outside the declared range",
    )?;
    let restricted: Option<Matrix> = if 2 * columns.len() < matrix.len() {
        Some(
            coordinates
                .iter()
                .map(|row| a.apply(matrix, row))
                .collect::<Result<_>>()?,
        )
    } else {
        None
    };
    let mut total = Scalar::zero();
    for (i, row) in matrix.iter().enumerate() {
        for (j, entry) in row.iter().enumerate() {
            let projected = if let Some(restricted) = &restricted {
                a.dot_pairs(
                    columns
                        .iter()
                        .zip(restricted)
                        .map(|(col, image)| (&col[i], &image[j])),
                )?
            } else {
                a.dot(&projector[i], &matrix[j])?
            };
            let residue = a.sub(entry, &projected)?;
            let square = a.mul(&residue, &residue)?;
            total = a.add(&total, &square)?;
        }
    }
    let square = a.mul(&eta, &eta)?;
    require(
        !a.sub(&square, &total)?.is_negative(),
        Status::Rejected,
        "whole-complement leakage exceeds its tolerance",
    )
}

fn complement_budget(
    matrix: &[Vector],
    shift: &Scalar,
    witness: &Value,
    a: &mut Arithmetic,
) -> Result<()> {
    let [columns, complement, gamma, core_gram, complement_gram, core_margin, complement_budget] =
        fields(
            witness,
            [
                "columns",
                "complement",
                "gamma",
                "coreGram",
                "complementGram",
                "coreMargin",
                "complementBudget",
            ],
        )?;
    let width = a.dimension(columns, 0)?;
    let n = matrix.len();
    require(
        width <= n && !shift.is_negative(),
        Status::Rejected,
        "invalid core width or spectral shift",
    )?;
    let columns = a.matrix(columns, width, n)?;
    let complement = a.matrix(complement, n - width, n)?;
    let gamma = a.parse_scalar(gamma)?;
    require(
        gamma.is_positive(),
        Status::Rejected,
        "whole-complement gamma must be positive",
    )?;
    for column in &columns {
        for other in &complement {
            require(
                a.dot(column, other)?.is_zero(),
                Status::Rejected,
                "complement is not orthogonal to the core",
            )?;
        }
    }
    let core_gram_matrix = gram_matrix(&columns, a)?;
    let complement_gram_matrix = gram_matrix(&complement, a)?;
    a.ldl(&core_gram_matrix, core_gram, false)?;
    a.ldl(&complement_gram_matrix, complement_gram, false)?;

    let margin = a.sub(shift, &gamma)?;
    let mut restricted = a.restriction(matrix, &columns)?;
    for (row, gram) in restricted.iter_mut().zip(core_gram_matrix) {
        for (entry, gram) in row.iter_mut().zip(gram) {
            let adjusted = a.mul(&margin, &gram)?;
            *entry = a.add(entry, &adjusted)?;
        }
    }
    a.ldl(&restricted, core_margin, true)?;

    let quarter_gamma = a.div(&gamma, &integer(4))?;
    let allowance = a.sub(shift, &quarter_gamma)?;
    let allowance = a.mul(&gamma, &allowance)?;
    // ||H y||² = ||P H y||² + ||(I-P) H y||² on the checked complement.
    let image = complement
        .iter()
        .map(|column| a.apply(matrix, column))
        .collect::<Result<Matrix>>()?;
    let mut budget = gram_matrix(&image, a)?;
    for (row, gram) in budget.iter_mut().zip(complement_gram_matrix) {
        for (entry, gram) in row.iter_mut().zip(gram) {
            let adjusted = a.mul(&allowance, &gram)?;
            *entry = a.sub(&adjusted, entry)?;
        }
    }
    a.ldl(&budget, complement_budget, true)
}

fn gram_matrix(columns: &[Vector], a: &mut Arithmetic) -> Result<Matrix> {
    columns
        .iter()
        .map(|column| columns.iter().map(|other| a.dot(column, other)).collect())
        .collect()
}

fn shifted_restriction(
    matrix: &[Vector],
    columns: &[Vector],
    shift: &Scalar,
    a: &mut Arithmetic,
) -> Result<Matrix> {
    let scale = a.div(&integer(11), &integer(12))?;
    let shift = a.mul(&scale, shift)?;
    let mut restricted = a.restriction(matrix, columns)?;
    for (i, row) in restricted.iter_mut().enumerate() {
        for (j, entry) in row.iter_mut().enumerate() {
            let physical = a.dot(&columns[i], &columns[j])?;
            let shifted = a.mul(&shift, &physical)?;
            *entry = a.add(entry, &shifted)?;
        }
    }
    Ok(restricted)
}

fn linear_program(
    problem: &Linear,
    original: &Value,
    witness: &Value,
    a: &mut Arithmetic,
) -> Result<Value> {
    let n = problem.objective.len();
    let m = problem.rhs.len();
    let kind = string(&witness["kind"])?;
    if kind == "infeasible" {
        let [_, dual] = fields(witness, ["kind", "dual"])?;
        let dual = a.vector(dual, m)?;
        let direction = a.transpose_apply(&problem.constraints, &dual, n)?;
        require(
            direction.iter().all(|x| !x.is_negative()) && a.dot(&problem.rhs, &dual)?.is_negative(),
            Status::Rejected,
            "Farkas multiplier does not separate the constraints",
        )?;
        return Ok(json!({"type": "linearProgramInfeasible", "problem": original}));
    }
    let (point, evidence) = match kind {
        "optimal" => {
            let [_, point, dual] = fields(witness, ["kind", "primal", "dual"])?;
            (point, dual)
        }
        "unbounded" => {
            let [_, point, ray] = fields(witness, ["kind", "primal", "ray"])?;
            (point, ray)
        }
        _ => {
            return Err(VerificationError::new(
                Status::Unsupported,
                "unknown linear-program certificate kind",
            ))
        }
    };
    let point = a.vector(point, n)?;
    require(
        point.iter().all(|x| !x.is_negative())
            && a.apply(&problem.constraints, &point)? == problem.rhs,
        Status::Rejected,
        "linear-program point is not feasible",
    )?;
    if kind == "unbounded" {
        let ray = a.vector(evidence, n)?;
        require(
            ray.iter().all(|x| !x.is_negative())
                && a.apply(&problem.constraints, &ray)?
                    .iter()
                    .all(Zero::is_zero)
                && a.dot(&problem.objective, &ray)?.is_negative(),
            Status::Rejected,
            "ray is not a feasible strict recession direction",
        )?;
        return Ok(json!({"type": "linearProgramUnbounded", "problem": original}));
    }
    let dual = a.vector(evidence, m)?;
    let adjoint = a.transpose_apply(&problem.constraints, &dual, n)?;
    for (cost, multiplier) in problem.objective.iter().zip(&adjoint) {
        require(
            !a.sub(cost, multiplier)?.is_negative(),
            Status::Rejected,
            "linear-program dual is not feasible",
        )?;
    }
    let objective = a.dot(&problem.objective, &point)?;
    require(
        objective == a.dot(&problem.rhs, &dual)?,
        Status::Rejected,
        "linear-program primal and dual values differ",
    )?;
    Ok(
        json!({"type": "linearProgramOptimal", "problem": original, "point": write_vector(&point),
        "value": objective.to_string()}),
    )
}
