//! Exact costs of supplied finite rooted binary mathematical trees.
//!
//! Only static finite scalar identities are evaluated. No recursive stack,
//! hidden allocation, or construction of application-specific trees is used.

use crate::{rational::Rational, Error};

/// A leaf or a binary fork in a flat, parent-before-child tree.
/// A node alone does not establish a valid topology.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Node {
    Leaf(Rational),
    Fork {
        cost: Rational,
        left: usize,
        right: usize,
    },
}

impl Node {
    pub(crate) fn children(&self) -> Option<[usize; 2]> {
        match *self {
            Self::Leaf(_) => None,
            Self::Fork { left, right, .. } => Some([left, right]),
        }
    }

    pub(crate) fn eligible_cost(&self, depth: usize, delay: usize) -> Option<Rational> {
        match *self {
            Self::Leaf(cost) => Some(cost),
            Self::Fork { cost, .. } if depth >= delay => Some(cost),
            Self::Fork { .. } => None,
        }
    }
}

/// Validate a nonempty tree rooted at index zero, and write node depths.
/// Every child must have a strictly greater index than its parent, and every
/// nonroot node must have exactly one parent. `depths.len()` must equal
/// `nodes.len()`. A length error leaves the workspace unchanged; on other
/// errors discard its contents. Successful validation is O(n) with O(n)
/// caller workspace and O(1) auxiliary storage.
pub fn validate(nodes: &[Node], depths: &mut [usize]) -> Result<(), Error> {
    validate_flat(nodes, depths, Node::children)
}

pub(crate) fn validate_flat<T>(
    nodes: &[T],
    depths: &mut [usize],
    children: impl Fn(&T) -> Option<[usize; 2]>,
) -> Result<(), Error> {
    if depths.len() != nodes.len() {
        return Err(Error::DimensionMismatch);
    }
    if nodes.is_empty() {
        return Err(Error::InvalidDomain);
    }
    depths.fill(usize::MAX);
    depths[0] = 0;
    for (i, node) in nodes.iter().enumerate() {
        let depth = depths[i];
        if depth == usize::MAX {
            return Err(Error::InvalidDomain);
        }
        if let Some(children) = children(node) {
            let child_depth = depth.checked_add(1).ok_or(Error::Overflow)?;
            if child_depth == usize::MAX {
                return Err(Error::Overflow);
            }
            for child in children {
                if child <= i || child >= nodes.len() || depths[child] != usize::MAX {
                    return Err(Error::InvalidDomain);
                }
                depths[child] = child_depth;
            }
        }
    }
    Ok(())
}

// All three slices used for indexing have already been validated. Reuse the
// depth workspace to stage the branch so short output never gets a prefix.
pub(crate) fn greatest_path_into<T, V: Ord>(
    nodes: &[T],
    values: &[V],
    scratch: &mut [usize],
    out: &mut [usize],
    children: impl Fn(&T) -> Option<[usize; 2]>,
) -> Result<usize, Error> {
    let mut node = 0;
    let mut count = 0;
    loop {
        scratch[count] = node;
        count += 1;
        let Some([left, right]) = children(&nodes[node]) else {
            break;
        };
        node = if values[left] >= values[right] {
            left
        } else {
            right
        };
    }
    out.get_mut(..count)
        .ok_or(Error::DimensionMismatch)?
        .copy_from_slice(&scratch[..count]);
    Ok(count)
}

// Starting at the validated root, every subsequent index is safe once its
// predecessor establishes that it is an actual edge.
pub(crate) fn check_path<T>(
    nodes: &[T],
    path: &[usize],
    children: impl Fn(&T) -> Option<[usize; 2]>,
    condition: impl Fn(usize, usize, &T) -> bool,
) -> bool {
    if path.first() != Some(&0) {
        return false;
    }
    for (depth, &index) in path.iter().enumerate() {
        let node = &nodes[index];
        if !condition(depth, index, node) {
            return false;
        }
        let next = path.get(depth + 1);
        match children(node) {
            None => return next.is_none(),
            Some(child) if next.is_some_and(|x| child.contains(x)) => {}
            Some(_) => return false,
        }
    }
    false
}

/// Evaluate the exact finite tree value with an eligibility delay measured
/// from the root. Leaves are eligible at every delay. At a fork before the
/// delay, take the maximum of its two child values; at an eligible fork take
/// the minimum of its cost and that maximum.
///
/// Both workspaces must have exactly one entry per node. Length errors leave
/// both unchanged; a topology error can modify depths but not values. On any
/// error neither workspace is an accepted result. On success `values[0]`
/// equals the return value. No recursion or delay-sized allocation is needed.
pub fn value(
    nodes: &[Node],
    delay: usize,
    depths: &mut [usize],
    values: &mut [Rational],
) -> Result<Rational, Error> {
    if depths.len() != nodes.len() || values.len() != nodes.len() {
        return Err(Error::DimensionMismatch);
    }
    validate(nodes, depths)?;
    for (i, node) in nodes.iter().enumerate().rev() {
        let v = match *node {
            Node::Leaf(cost) => cost,
            Node::Fork { cost, left, right } => {
                let children = values[left].max(values[right]);
                if depths[i] >= delay {
                    cost.min(children)
                } else {
                    children
                }
            }
        };
        values[i] = v;
    }
    Ok(values[0])
}

/// Exact Boolean complete-cover predicate, including equality at the limit.
/// The workspace and error contracts are those of [`value`].
pub fn can_cover(
    nodes: &[Node],
    limit: Rational,
    delay: usize,
    depths: &mut [usize],
    values: &mut [Rational],
) -> Result<bool, Error> {
    Ok(value(nodes, delay, depths, values)? <= limit)
}

/// Exact Boolean strict high-path predicate. A cost equal to the limit is
/// not strictly high. The workspace and error contracts are those of [`value`].
pub fn has_high_path(
    nodes: &[Node],
    limit: Rational,
    delay: usize,
    depths: &mut [usize],
    values: &mut [Rational],
) -> Result<bool, Error> {
    Ok(limit < value(nodes, delay, depths, values)?)
}
