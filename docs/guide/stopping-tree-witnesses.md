# Check a finite stopping cover and a signed charge branch

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 16](16-construct-and-check.md)

A complete cover selects one eligible node on each root-to-leaf path.
Delay counts edges from the root. Leaf observations are always eligible.
A charge branch uses checked signed subtree totals and a root scaling
exponent. Both operations take the exact tree and caller-owned workspace.

### Verify witnesses from the original tree

<!-- recipe: finite-stopping-cover-and-charge-branch -->
```rust
use riemann_encabulator::{
    charges::{charge_branch_into, check_charge_branch, ChargeNode},
    rational::Rational as Q,
    tree::Node,
    tree_construct::{check_stopping_cover, stopping_cover_into},
    Error,
};

fn main() -> Result<(), Error> {
    let nodes = [
        Node::Fork { cost: Q::from_integer(2), left: 1, right: 2 },
        Node::Leaf(Q::from_integer(1)),
        Node::Leaf(Q::from_integer(3)),
    ];
    let mut scratch = [0; 3];
    let mut out = [0; 3];
    let limit = Q::from_integer(2);
    let len = stopping_cover_into(&nodes, limit, 0, &mut scratch, &mut out)?
        .expect("the root covers both branches");
    assert!(check_stopping_cover(&nodes, limit, 0, &out[..len], &mut scratch)?);
    println!("cover = {:?}", &out[..len]);

    let charges = [
        ChargeNode::Fork { left: 1, right: 2 },
        ChargeNode::Leaf(-5),
        ChargeNode::Leaf(2),
    ];
    let mut totals = [0; 3];
    let len = charge_branch_into(&charges, -6, 0, &mut scratch, &mut totals, &mut out)
        .expect("the scaled root premise holds");
    assert!(check_charge_branch(&charges, -6, 0, &out[..len], &mut scratch, &mut totals)
        .expect("the checked subtree totals fit"));
    println!("charge branch = {:?}", &out[..len]);
    Ok(())
}
```

Expected output:

```text
cover = [0]
charge branch = [0, 2]
```
