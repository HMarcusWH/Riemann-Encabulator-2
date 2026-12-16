# 7. Finite trees

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

## Flat tree representation

A Node is either Leaf(cost) or Fork { cost, left, right }, with exact Rational costs. Supply a nonempty flat slice rooted at index zero. Every child index must be greater than its parent, both children must be valid indices, and every nonroot node must have exactly one parent and be reachable. This deliberately excludes DAGs, cycles and disconnected nodes.

```text
          [0] cost 2
             / \
     [1] cost 1  [2] cost 3
```

The delay is measured from the root (depth zero). Leaves are eligible at all delays. At an eligible fork, take min(cost, max(left value, right value)); before eligibility take only the maximum of the children. The implementation evaluates the validated nodes in reverse order, without recursive stack growth.

### Evaluate values and threshold predicates

For this tree, delay 0 gives min(2,max(1,3))=2. At delay 1 the root is not eligible, so the value is 3. A cover accepts equality while a strict high path does not.

<!-- recipe: finite-tree -->
```rust
use riemann_encabulator::{rational::Rational as Q, tree::{self, Node}, Error};

fn main() -> Result<(), Error> {
    let nodes = [
        Node::Fork { cost: Q::from_integer(2), left: 1, right: 2 },
        Node::Leaf(Q::ONE),
        Node::Leaf(Q::from_integer(3)),
    ];
    let mut depths = [0_usize; 3];
    let mut values = [Q::ZERO; 3];
    tree::validate(&nodes, &mut depths)?;
    assert_eq!(depths, [0, 1, 1]);
    let v0 = tree::value(&nodes, 0, &mut depths, &mut values)?;
    assert_eq!(v0, Q::from_integer(2));
    assert_eq!(values[0], v0);
    let v1 = tree::value(&nodes, 1, &mut depths, &mut values)?;
    assert_eq!(v1, Q::from_integer(3));
    let limit = Q::from_integer(2);
    let cover = tree::can_cover(&nodes, limit, 0, &mut depths, &mut values)?;
    let high = tree::has_high_path(&nodes, limit, 0, &mut depths, &mut values)?;
    assert!(cover && !high);
    assert!(!tree::can_cover(&nodes, limit, 1, &mut depths, &mut values)?);
    assert!(tree::has_high_path(&nodes, limit, 1, &mut depths, &mut values)?);
    let invalid = [
        Node::Fork { cost: Q::ONE, left: 1, right: 1 },
        Node::Leaf(Q::ONE), Node::Leaf(Q::ONE),
    ];
    assert_eq!(tree::validate(&invalid, &mut depths), Err(Error::InvalidDomain));
    println!("delay 0: {v0}; delay 1: {v1}");
    println!("at limit 2, delay 0: cover={cover}; high path={high}");
    Ok(())
}
```

Expected output:

```text
delay 0: 2/1; delay 1: 3/1
at limit 2, delay 0: cover=true; high path=false
```

Validation requires n usize depth slots. Evaluation and both threshold predicates additionally require n Rational value slots. On topology rejection the depth workspace may have been modified; neither workspace is an accepted result after an error.

## Cost and scope

Validation and evaluation take linear work with caller storage proportional to node count and constant additional stack depth. The work bound is independent of delay.

## Construct and check stopping witnesses

The `tree_construct` API uses the same nodes, limit and delay. Call `stopping_cover_into` for a complete set of eligible nodes of cost at most the limit. The result meets every root-to-leaf path exactly once. Call `high_path_into` for an actual root-to-leaf sequence whose eligible costs all strictly exceed the limit. A tie between equal child values goes to the left child.

`Ok(Some(length))` identifies the written output prefix. `Ok(None)` reports that the requested witness does not exist. An error reports invalid data or insufficient storage. Pass the written prefix to `check_stopping_cover` or `check_high_path` to validate the actual indices. A checker returns `Ok(false)` when the witness fails its mathematical conditions.

For a root of cost 5 with two leaves of cost 4, limit 4 selects both leaves. The cut has maximum cost 4 and sum 8. The root alone has sum 5. The stopping threshold applies to the maximum cost of the selected nodes.

## Check signed leaf charges

The `charges` module takes signed integer charges on the leaves of a `ChargeNode` tree. It computes the total of every subtree with checked integer addition. For a threshold `b`, initial exponent `k` and depth `d`, `charge_branch_into` constructs a root-to-leaf path whose subtree totals satisfy `b <= 2^(k + d) * total`. Use `check_charge_branch` to verify every edge and inequality in the output prefix. Large exponents use exact bounded comparisons without creating powers of two.

A root with leaf charges −5 and −1 has total −6. With threshold −6 and initial exponent zero, the branch to the right leaf satisfies both comparisons. A subtree total outside the signed 128-bit range returns `ChargeError::TotalOverflow`. A failed constructor premise returns `ChargeError::InitialPremise`.

[Previous · Blocks and Schur complements](06-blocks-and-schur.md) · Chapter 7 of 16 · [Next · Errors, resources and integration](08-errors-and-resources.md)
