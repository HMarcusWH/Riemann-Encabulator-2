use crate::arithmetic::{
    indices, integer, write_matrix, write_vector, Arithmetic, Matrix, Scalar, Vector,
};
use crate::wire::{array, fields, index, string};
use crate::{require, Result, Status, VerificationError};
use num_traits::{Signed, Zero};
use serde_json::{json, Value};

pub(crate) struct System<'a> {
    original: &'a Value,
    variables: usize,
    matrix: Matrix,
    rhs: Vector,
}

impl<'a> System<'a> {
    pub fn parse(original: &'a Value, arithmetic: &mut Arithmetic) -> Result<Self> {
        let [variables, matrix, rhs] = fields(original, ["variables", "matrix", "rhs"])?;
        let variables = arithmetic.explicit_dimension(variables)?;
        let rows = arithmetic.dimension(matrix, 0)?;
        Ok(Self {
            original,
            variables,
            matrix: arithmetic.matrix(matrix, rows, variables)?,
            rhs: arithmetic.vector(rhs, rows)?,
        })
    }

    pub fn check_inconsistency(
        &self,
        witness: &Value,
        arithmetic: &mut Arithmetic,
    ) -> Result<Value> {
        let [left] = fields(witness, ["left"])?;
        let left = arithmetic.vector(left, self.rhs.len())?;
        let adjoint = arithmetic.transpose_apply(&self.matrix, &left, self.variables)?;
        require(
            adjoint.iter().all(Zero::is_zero) && !arithmetic.dot(&self.rhs, &left)?.is_zero(),
            Status::Rejected,
            "left witness does not contradict the original system",
        )?;
        Ok(json!({"type": "linearSystemInconsistent", "system": self.original}))
    }
}

pub(crate) fn polynomial(coefficients: &Value, arithmetic: &mut Arithmetic) -> Result<Vector> {
    let length = arithmetic.dimension(coefficients, 1)?;
    let coefficients = arithmetic.vector(coefficients, length)?;
    require(
        length == 1 || coefficients.last().is_some_and(|term| !term.is_zero()),
        Status::InvalidInput,
        "target polynomial has a redundant leading zero",
    )?;
    Ok(coefficients)
}

pub(crate) fn sum_of_squares(
    polynomial: &[Scalar],
    witness: &Value,
    arithmetic: &mut Arithmetic,
) -> Result<Value> {
    let [squares] = fields(witness, ["squares"])?;
    arithmetic.dimension(squares, 0)?;
    let mut total = vec![Scalar::zero(); polynomial.len()];
    for square in array(squares)? {
        let length = arithmetic.dimension(square, 1)?;
        let factor = arithmetic.vector(square, length)?;
        let active = factor.iter().rposition(|term| !term.is_zero());
        let Some(degree) = active else { continue };
        require(
            degree * 2 < polynomial.len(),
            Status::Rejected,
            "square exceeds the target polynomial degree",
        )?;
        for (i, left) in factor[..=degree].iter().enumerate() {
            for (j, right) in factor[..=degree].iter().enumerate() {
                let product = arithmetic.mul(left, right)?;
                total[i + j] = arithmetic.add(&total[i + j], &product)?;
            }
        }
    }
    require(
        total == polynomial,
        Status::Rejected,
        "squares do not reproduce the target polynomial",
    )?;
    Ok(json!({"type": "polynomialNonnegative", "coefficients": write_vector(polynomial)}))
}

pub(crate) fn singular_schur(
    matrix: &[Vector],
    witness: &Value,
    arithmetic: &mut Arithmetic,
) -> Result<Value> {
    let [predecessor_ldl, kernel, scale] = fields(witness, ["predecessorLdl", "kernel", "scale"])?;
    require(
        matrix.len() >= 2,
        Status::InvalidInput,
        "the Schur shell needs a nonempty predecessor",
    )?;
    let last = matrix.len() - 1;
    let predecessor: Matrix = matrix[..last]
        .iter()
        .map(|row| row[..last].to_vec())
        .collect();
    arithmetic.ldl(&predecessor, predecessor_ldl, true)?;
    let kernel = arithmetic.vector(kernel, last)?;
    let scale = arithmetic.parse_scalar(scale)?;
    require(
        arithmetic
            .apply(&predecessor, &kernel)?
            .iter()
            .all(Zero::is_zero),
        Status::Rejected,
        "direction is outside the predecessor kernel",
    )?;
    require(
        !arithmetic.dot(&matrix[last][..last], &kernel)?.is_zero(),
        Status::Rejected,
        "shell has zero coupling to the claimed kernel direction",
    )?;
    let mut full: Vector = kernel
        .iter()
        .map(|entry| arithmetic.mul(&scale, entry))
        .collect::<Result<_>>()?;
    full.push(integer(1));
    let product = arithmetic.apply(matrix, &full)?;
    let energy = arithmetic.dot(&full, &product)?;
    require(
        energy.is_negative(),
        Status::Rejected,
        "Schur witness has no strict negative energy",
    )?;
    Ok(
        json!({"type": "notPositiveSemidefinite", "matrix": write_matrix(matrix),
        "witness": write_vector(&full), "quadraticValue": energy.to_string()}),
    )
}

struct TreeNode {
    cost: Scalar,
    depth: usize,
    parent: usize,
    children: Option<[usize; 2]>,
}

pub(crate) struct Tree<'a> {
    original: &'a Value,
    nodes: Vec<TreeNode>,
    delay: usize,
    limit: Scalar,
}

impl<'a> Tree<'a> {
    pub fn parse(original: &'a Value, arithmetic: &mut Arithmetic) -> Result<Self> {
        let [nodes, delay, limit] = fields(original, ["nodes", "delay", "limit"])?;
        let length = arithmetic.dimension(nodes, 1)?;
        let delay = index(delay)?;
        require(
            delay <= u32::MAX as usize,
            Status::InvalidInput,
            "tree delay exceeds the portable integer range",
        )?;
        let limit = arithmetic.parse_scalar(limit)?;
        let mut positions = vec![None; length];
        let mut checked = Vec::with_capacity(length);
        positions[0] = Some((0, 0));
        for (i, node) in array(nodes)?.iter().enumerate() {
            let (depth, parent) = positions[i].ok_or_else(|| {
                VerificationError::new(Status::InvalidInput, "tree node is disconnected")
            })?;
            let (cost, children) = match string(&node["kind"])? {
                "leaf" => {
                    let [_, cost] = fields(node, ["kind", "cost"])?;
                    (cost, None)
                }
                "fork" => {
                    let [_, cost, left, right] = fields(node, ["kind", "cost", "left", "right"])?;
                    let children = [index(left)?, index(right)?];
                    for child in children {
                        require(
                            child > i && child < length && positions[child].is_none(),
                            Status::InvalidInput,
                            "tree children must be distinct and follow their sole parent",
                        )?;
                        positions[child] = Some((depth + 1, i));
                    }
                    (cost, Some(children))
                }
                _ => {
                    return Err(VerificationError::new(
                        Status::InvalidInput,
                        "unknown tree node kind",
                    ))
                }
            };
            checked.push(TreeNode {
                cost: arithmetic.parse_scalar(cost)?,
                depth,
                parent,
                children,
            });
        }
        Ok(Self {
            original,
            nodes: checked,
            delay,
            limit,
        })
    }

    fn eligible(&self, node: &TreeNode) -> bool {
        node.children.is_none() || node.depth >= self.delay
    }

    pub fn check_cover(&self, witness: &Value, arithmetic: &mut Arithmetic) -> Result<Value> {
        let [cover] = fields(witness, ["cover"])?;
        let count = arithmetic.dimension(cover, 1)?;
        let members = indices(cover, count, self.nodes.len())?;
        let mut selected = vec![false; self.nodes.len()];
        for index in members {
            let node = &self.nodes[index];
            require(
                self.eligible(node) && !arithmetic.sub(&self.limit, &node.cost)?.is_negative(),
                Status::Rejected,
                "chosen cover node is delayed or above the limit",
            )?;
            selected[index] = true;
        }
        let mut covered = vec![false; self.nodes.len()];
        for (i, node) in self.nodes.iter().enumerate() {
            arithmetic.tick()?;
            let earlier = i != 0 && covered[node.parent];
            require(
                !earlier || !selected[i],
                Status::Rejected,
                "cover picks a node and its descendant",
            )?;
            covered[i] = earlier || selected[i];
            require(
                node.children.is_some() || covered[i],
                Status::Rejected,
                "cover leaves a root-to-leaf path uncovered",
            )?;
        }
        Ok(json!({"type": "stoppingCoverExists", "problem": self.original}))
    }

    pub fn check_high_path(&self, witness: &Value, arithmetic: &mut Arithmetic) -> Result<Value> {
        let [path] = fields(witness, ["path"])?;
        let count = arithmetic.dimension(path, 1)?;
        let path = indices(path, count, self.nodes.len())?;
        require(
            path[0] == 0,
            Status::Rejected,
            "high path must start at the root",
        )?;
        for (i, &position) in path.iter().enumerate() {
            arithmetic.tick()?;
            let node = &self.nodes[position];
            if self.eligible(node) {
                require(
                    arithmetic.sub(&node.cost, &self.limit)?.is_positive(),
                    Status::Rejected,
                    "eligible high-path node does not strictly exceed the limit",
                )?;
            }
            let next = path.get(i + 1);
            require(
                match node.children {
                    None => next.is_none(),
                    Some(children) => next.is_some_and(|next| children.contains(next)),
                },
                Status::Rejected,
                "high path does not follow complete root-to-leaf edges",
            )?;
        }
        Ok(json!({"type": "strictHighPathExists", "problem": self.original}))
    }
}
