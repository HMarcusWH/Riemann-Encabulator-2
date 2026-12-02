# P23a finite stopping witnesses and signed charge branches

The observation operations adapt real threshold predicates to supplied finite trees with exact rational costs. The charge operations adapt the source integer theorem to supplied finite trees with checked signed 128-bit subtree totals. Both use the existing root-zero, parent-before-child binary topology. The checked source is `StoppingAlgebra.lean`, Git blob `8cdd39daf327bf7b7e1f04df09d9c5e0c59710d2` at archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf`. Paper XXIX §§9.1–9.3 states the signed branch theorem, the finite bottleneck duality and the additive example. [Lean source][lean] · [Paper XXIX][xxix] · [Source replay](../../verification/source_audits/p23a/README.md)

## Observation thresholds

For an eligible fork, the finite value is the minimum of its cost and the maximum child value. At a delayed fork it is the maximum child value. Every leaf retains its cost at every delay. The source equivalences are `Observations.value_le_iff_cover`, `Observations.lt_value_iff_highPath` and `Observations.no_cover_iff_highPath`.

A stopping cover starts with the root uncovered and stops at the first eligible cost at most the limit on each branch. If a leaf is reached while open and its cost exceeds the limit, every preceding eligible cost on the same path also exceeds the limit. That path prevents any valid cover. If the pass reaches the end, every path has precisely one selected node. The checker marks the supplied eligible nodes and summarizes descendant coverage in reverse index order. A selected node must have no selected descendant. An unselected fork is completely covered exactly when both children are covered. This gives independent checks for membership, completeness and absence of ancestor–descendant overlap.

For a strict high path, the constructor checks that the original root value exceeds the limit. Each eligible fork whose value exceeds the limit has cost above the limit, and at least one child value exceeds the limit. The constructor chooses the greatest child value, with left preference on equality. At a delayed fork the child comparison suffices. Induction follows the chosen edges to a leaf above the limit. The checker follows the supplied indices from the root to a mandatory leaf and independently tests every eligible cost.

## Signed integer charges

Each fork total is the exact sum of its children. The source `Charges.branch_of_total` starts with threshold `b <= 2^k * total` at the root and advances the exponent by one per edge. A child with greatest total satisfies `2 * child_total >= parent_total` even with signed totals. Multiplication by the positive mathematical scale preserves the comparison, so the selected child meets the next inequality. The constructor chooses the left child on a total tie. The checker recomputes subtree totals and tests the actual sequence at each depth.

For both functions the exact machine comparison is `total >= ceil(b / 2^(k+d))`. With unsigned magnitude `m = |b|` and exponent `e`, positive `b` uses the quotient `m >> e` and adds one for nonzero discarded bits. Negative `b` uses the negative of that quotient. If `e` meets or exceeds the bit length of `m`, the result is 1 for positive `b` and 0 otherwise. Test saturation before adding `k+d`. At exponent zero the result is `b`, including `i128::MIN`. With a nonzero shift the quotient fits in signed 128 bits. The root premise and the representation limit on subtree totals have separate errors in the constructor.

## Storage and verification

| API | Caller scratch | Result |
|---|---|---|
| `stopping_cover_into` | `n` indices | Written count or absence |
| `high_path_into` | `n` indices and `n` rational values | Written count or absence |
| `check_stopping_cover`, `check_high_path` | `n` indices | Verified Boolean |
| `charge_branch_into`, `check_charge_branch` | `n` indices and `n` signed totals | Written count or verified Boolean |

Constructors write only the accepted output prefix. On an error or observation-witness absence they leave the output intact. Scratch may contain intermediate data. Constructors use linear work, constant auxiliary storage and a constant stack. The exact verifiers use O(n + m) work for `n` tree nodes and `m` supplied indices. The charge comparison uses primitive integer shifts and comparisons, with work independent of the exponent magnitude.

The integration suite enumerates every possible stopping subset and each path on three small shapes over 6,825 combinations of costs, delays and limits. It checks every charge path and constructor result against direct integer arithmetic for 52,500 combinations of four signed leaves, exponents and thresholds. The signed ceiling unit test compares 40,817 small products and checks 15 saturation cases. The controls include malformed topology, incomplete and overlapping cuts, signed extrema, representational overflow, atomic output and long trees. The public module examples run as Rust doctests.

```bash
cargo test --locked --lib --test p23a_tree_witnesses --test tree
cargo test --locked --doc
```

[lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound6/PrimeFactorPaths/StoppingAlgebra.lean
[xxix]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/Paper_XXIX_Signed_Mobius_Survivor_Energies_Opposed_Parity_Stopping_Covers_v0_2_PROOFREAD.pdf
