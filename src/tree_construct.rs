//! Construct and verify exact threshold witnesses on finite observation trees.
//!
//! A complete stopping cover meets each root-to-leaf path exactly once with an
//! eligible cost at most the limit. A strict high path ends at a leaf and has
//! cost strictly above the limit at every eligible node. Fork eligibility
//! begins at the supplied root-relative delay. Leaves are always eligible.
//!
//! ```
//! use riemann_encabulator::{
//!     rational::Rational as Q, tree::Node,
//!     tree_construct::{check_high_path, check_stopping_cover, high_path_into, stopping_cover_into},
//! };
//!
//! let four = Q::from_integer(4);
//! let tree = [
//!     Node::Fork { cost: Q::from_integer(5), left: 1, right: 2 },
//!     Node::Leaf(four),
//!     Node::Leaf(four),
//! ];
//! let mut scratch = [0; 3];
//! let mut out = [0; 3];
//! let cut = stopping_cover_into(&tree, four, 0, &mut scratch, &mut out)?
//!     .expect("both leaves are usable");
//! assert_eq!(&out[..cut], &[1, 2]);
//! assert!(check_stopping_cover(&tree, four, 0, &out[..cut], &mut scratch)?);
//!
//! let three = Q::from_integer(3);
//! let mut values = [Q::ZERO; 3];
//! let path = high_path_into(&tree, three, 0, &mut scratch, &mut values, &mut out)?
//!     .expect("all nodes are strictly above the limit");
//! assert_eq!(&out[..path], &[0, 1]);
//! assert!(check_high_path(&tree, three, 0, &out[..path], &mut scratch)?);
//! # Ok::<(), riemann_encabulator::Error>(())
//! ```

use crate::{
    rational::Rational,
    tree::{self, Node},
    Error,
};

/// Write a complete low-cost stopping cover in increasing node-index order.
///
/// The constructor stops at the first eligible low-cost node encountered on
/// each path. The stopping set has no ancestor/descendant pairs. The
/// `scratch` slice must have exactly one entry per node. A return value of
/// `Ok(Some(count))` certifies `out[..count]`. `Ok(None)` means no cover
/// exists at this threshold. The unused suffix is unchanged on success.
/// On `None` or error the entire output is unchanged.
/// A short output for an existing cover returns [`Error::DimensionMismatch`].
/// Scratch is working storage and its contents have no result semantics.
///
/// Work and caller storage are linear in the number of nodes. Additional
/// storage and stack depth are constant.
pub fn stopping_cover_into(
    nodes: &[Node],
    limit: Rational,
    delay: usize,
    scratch: &mut [usize],
    out: &mut [usize],
) -> Result<Option<usize>, Error> {
    tree::validate(nodes, scratch)?;
    let mut count = 0;
    for (index, node) in nodes.iter().enumerate() {
        let depth = scratch[index];
        let open = depth != usize::MAX;
        let selected = open && node.eligible_cost(depth, delay).is_some_and(|v| v <= limit);
        if let Some([left, right]) = node.children() {
            if selected || !open {
                scratch[left] = usize::MAX;
                scratch[right] = usize::MAX;
            }
        } else if open && !selected {
            return Ok(None);
        }
        count += usize::from(selected);
        scratch[index] = usize::from(selected);
    }

    let prefix = out.get_mut(..count).ok_or(Error::DimensionMismatch)?;
    for (slot, (index, _)) in prefix
        .iter_mut()
        .zip(scratch.iter().enumerate().filter(|(_, mark)| **mark != 0))
    {
        *slot = index;
    }
    Ok(Some(count))
}

/// Verify a supplied set of eligible nodes of cost at most the limit.
///
/// Indices may be in any order. The set must meet every root-to-leaf path
/// exactly once. Out-of-range indices, duplicates, ancestors of selected
/// descendants, ineligible or expensive nodes, and gaps return `Ok(false)`.
/// The topology and the exact-length depth workspace are validated first.
/// Scratch contents have no result semantics. Work is O(n + m) for n tree
/// nodes and m supplied indices, with n scratch slots and constant stack.
pub fn check_stopping_cover(
    nodes: &[Node],
    limit: Rational,
    delay: usize,
    cover: &[usize],
    scratch: &mut [usize],
) -> Result<bool, Error> {
    const EMPTY: usize = 0;
    const PARTIAL: usize = 1;
    const COMPLETE: usize = 2;
    const SELECTED: usize = usize::MAX;

    tree::validate(nodes, scratch)?;
    if cover.len() > nodes.len() {
        return Ok(false);
    }
    for &index in cover {
        let Some(depth) = scratch.get_mut(index) else {
            return Ok(false);
        };
        if *depth == SELECTED
            || nodes[index]
                .eligible_cost(*depth, delay)
                .is_none_or(|cost| cost > limit)
        {
            return Ok(false);
        }
        *depth = SELECTED;
    }

    // Summarize actual coverage by the supplied set, from leaves to root.
    for (index, node) in nodes.iter().enumerate().rev() {
        let selected = scratch[index] == SELECTED;
        let descendants = match node.children() {
            None => EMPTY,
            Some([left, right]) => match (scratch[left], scratch[right]) {
                (COMPLETE, COMPLETE) => COMPLETE,
                (EMPTY, EMPTY) => EMPTY,
                _ => PARTIAL,
            },
        };
        scratch[index] = if selected {
            if descendants != EMPTY {
                return Ok(false);
            }
            COMPLETE
        } else {
            descendants
        };
    }
    Ok(scratch[0] == COMPLETE)
}

/// Write a strict high path as a sequence of indices from root to leaf.
///
/// At each fork follow the larger of the two child values from [`tree::value`],
/// choosing the left child when the values are equal. Both workspaces must
/// have exactly one entry per node. `Ok(Some(count))` certifies `out[..count]`.
/// `Ok(None)` means no strict high path exists. The unused suffix is unchanged
/// on success. On `None` or error the entire output is unchanged.
/// A short output for an existing path returns
/// [`Error::DimensionMismatch`]. Scratch and values are working storage.
///
/// Work and caller storage are linear in the number of nodes, with constant
/// additional storage and stack depth.
pub fn high_path_into(
    nodes: &[Node],
    limit: Rational,
    delay: usize,
    scratch: &mut [usize],
    values: &mut [Rational],
    out: &mut [usize],
) -> Result<Option<usize>, Error> {
    if tree::value(nodes, delay, scratch, values)? <= limit {
        return Ok(None);
    }
    tree::greatest_path_into(nodes, values, scratch, out, Node::children).map(Some)
}

/// Verify a supplied root-to-leaf path and every eligible strict comparison.
///
/// A truncated, extended, out-of-range or otherwise invalid path returns
/// `Ok(false)`. The topology and exact-length depth workspace are validated
/// first. Scratch contents have no result semantics. Work is O(n + m) for
/// n tree nodes and m supplied indices, with n scratch slots and constant stack.
pub fn check_high_path(
    nodes: &[Node],
    limit: Rational,
    delay: usize,
    path: &[usize],
    scratch: &mut [usize],
) -> Result<bool, Error> {
    tree::validate(nodes, scratch)?;
    Ok(tree::check_path(
        nodes,
        path,
        Node::children,
        |depth, _, node| {
            node.eligible_cost(depth, delay)
                .is_none_or(|cost| limit < cost)
        },
    ))
}
