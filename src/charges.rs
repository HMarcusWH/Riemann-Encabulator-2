//! Finite branch certificates for trees with signed integer leaf charges.
//!
//! Every internal total is the sum of its descendant leaf charges. At depth
//! `d` measured from the root, the branch condition is
//! `threshold <= 2^(initial_exponent + d) * subtree_total`.
//!
//! ```
//! use riemann_encabulator::charges::{charge_branch_into, check_charge_branch, ChargeNode};
//!
//! let tree = [
//!     ChargeNode::Fork { left: 1, right: 2 },
//!     ChargeNode::Leaf(-5),
//!     ChargeNode::Leaf(-1),
//! ];
//! let mut scratch = [0; 3];
//! let mut totals = [0; 3];
//! let mut path = [0; 3];
//! let length = charge_branch_into(&tree, -6, 0, &mut scratch, &mut totals, &mut path)?;
//! assert_eq!(&path[..length], &[0, 2]);
//! assert!(check_charge_branch(&tree, -6, 0, &path[..length], &mut scratch, &mut totals)?);
//! # Ok::<(), riemann_encabulator::charges::ChargeError>(())
//! ```

use core::fmt;

use crate::{tree, Error};

/// A signed leaf charge or a fork with two child indices.
///
/// The same flat indexing rules as [`tree::validate`] apply.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ChargeNode {
    /// A signed integer carried by a leaf.
    Leaf(i128),
    /// A fork whose total is the checked sum of the child totals.
    Fork {
        /// Index of the left child.
        left: usize,
        /// Index of the right child.
        right: usize,
    },
}

impl ChargeNode {
    fn children(&self) -> Option<[usize; 2]> {
        match *self {
            Self::Leaf(_) => None,
            Self::Fork { left, right } => Some([left, right]),
        }
    }
}

/// An error while constructing or checking a signed charge branch.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ChargeError {
    /// Topology validation, workspace or output capacity failed.
    Tree(Error),
    /// A subtree total cannot be represented as a signed 128-bit integer.
    TotalOverflow,
    /// The original inequality at the root does not hold.
    InitialPremise,
}

impl fmt::Display for ChargeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Tree(error) => error.fmt(f),
            Self::TotalOverflow => f.write_str("signed subtree charge total overflows i128"),
            Self::InitialPremise => f.write_str("initial charge inequality does not hold"),
        }
    }
}

impl core::error::Error for ChargeError {
    fn source(&self) -> Option<&(dyn core::error::Error + 'static)> {
        match self {
            Self::Tree(error) => Some(error),
            Self::TotalOverflow | Self::InitialPremise => None,
        }
    }
}

impl From<Error> for ChargeError {
    fn from(error: Error) -> Self {
        Self::Tree(error)
    }
}

fn subtree_totals(
    nodes: &[ChargeNode],
    scratch: &mut [usize],
    totals: &mut [i128],
) -> Result<(), ChargeError> {
    if totals.len() != nodes.len() {
        return Err(Error::DimensionMismatch.into());
    }
    tree::validate_flat(nodes, scratch, ChargeNode::children)?;
    for (index, node) in nodes.iter().enumerate().rev() {
        totals[index] = match *node {
            ChargeNode::Leaf(charge) => charge,
            ChargeNode::Fork { left, right } => totals[left]
                .checked_add(totals[right])
                .ok_or(ChargeError::TotalOverflow)?,
        };
    }
    Ok(())
}

// Return ceil(b / 2^(initial_exponent + depth)). Cap the exponent before
// adding so even two maximal usize inputs work. In the nonzero shift branch
// the unsigned quotient of either signed extreme fits in i128.
fn ceiling(threshold: i128, initial_exponent: usize, depth: usize) -> i128 {
    let magnitude = threshold.unsigned_abs();
    let bits = (u128::BITS - magnitude.leading_zeros()) as usize;
    if initial_exponent >= bits || depth >= bits - initial_exponent {
        return i128::from(threshold > 0);
    }
    let exponent = initial_exponent + depth;
    if exponent == 0 {
        return threshold;
    }
    let quotient = magnitude >> exponent;
    if threshold < 0 {
        -(quotient as i128)
    } else {
        quotient as i128 + i128::from((quotient << exponent) != magnitude)
    }
}

/// Write a branch satisfying the signed charge inequality at every node.
///
/// The constructor checks the inequality at the root and follows the child
/// with the larger total, choosing the left child on ties. Both workspaces
/// must have exactly one entry per node. The return value is the length of
/// the written prefix. The unused suffix is unchanged on success.
/// On error the entire output is unchanged. Insufficient
/// output capacity returns [`Error::DimensionMismatch`] wrapped in
/// [`ChargeError::Tree`]. Scratch and totals are working storage.
///
/// Work and caller storage are linear in the tree size, with a constant stack.
/// The availability of a bounded exact comparison is independent of the
/// initial exponent.
pub fn charge_branch_into(
    nodes: &[ChargeNode],
    threshold: i128,
    initial_exponent: usize,
    scratch: &mut [usize],
    totals: &mut [i128],
    out: &mut [usize],
) -> Result<usize, ChargeError> {
    subtree_totals(nodes, scratch, totals)?;
    if totals[0] < ceiling(threshold, initial_exponent, 0) {
        return Err(ChargeError::InitialPremise);
    }
    Ok(tree::greatest_path_into(
        nodes,
        totals,
        scratch,
        out,
        ChargeNode::children,
    )?)
}

/// Verify the actual root-to-leaf sequence and every signed comparison.
///
/// `Ok(false)` means the supplied sequence fails a shape or inequality
/// check. An invalid topology, incorrect workspace length or overflowing
/// subtree total returns an error. Both workspaces must have exactly one
/// entry per node. Scratch and totals are working storage. Work is O(n + m)
/// for n tree nodes and m supplied indices, with O(n) scratch and constant
/// stack depth.
pub fn check_charge_branch(
    nodes: &[ChargeNode],
    threshold: i128,
    initial_exponent: usize,
    path: &[usize],
    scratch: &mut [usize],
    totals: &mut [i128],
) -> Result<bool, ChargeError> {
    subtree_totals(nodes, scratch, totals)?;
    Ok(tree::check_path(
        nodes,
        path,
        ChargeNode::children,
        |depth, index, _| totals[index] >= ceiling(threshold, initial_exponent, depth),
    ))
}

#[cfg(test)]
mod tests {
    use super::ceiling;

    #[test]
    fn signed_ceiling_agrees_with_direct_small_scaled_products() {
        for threshold in -24..=24 {
            for total in -8..=8 {
                for exponent in 0..=6 {
                    for depth in 0..=6 {
                        assert_eq!(
                            total >= ceiling(threshold, exponent, depth),
                            threshold <= (1_i128 << (exponent + depth)) * total,
                            "threshold {threshold}, total {total}, initial {exponent}, depth {depth}"
                        );
                    }
                }
            }
        }
        for threshold in [i128::MIN, -1, 0, 1, i128::MAX] {
            for (exponent, depth) in [(usize::MAX, usize::MAX), (usize::MAX, 0), (0, usize::MAX)] {
                assert_eq!(
                    ceiling(threshold, exponent, depth),
                    i128::from(threshold > 0),
                );
            }
        }
    }
}
