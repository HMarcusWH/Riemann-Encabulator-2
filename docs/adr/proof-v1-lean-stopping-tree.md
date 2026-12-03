# Lean replay of finite stopping-tree witnesses

The adapter translates the independently supplied tree into the pinned
`StoppingAlgebra.Observations` datatype. Each node keeps its exact rational
cost as a real literal, both ordered children, and the original index in its
generated definition. The root statement uses the supplied natural-number
delay and exact limit.

| Portable witness | Checked Lean conclusion |
| --- | --- |
| `stoppingCover` | A complete eligible cover exists, and the stopping value is at most the limit. |
| `strictHighPath` | A root-to-leaf path has cost strictly above the limit at every eligible node, and the stopping value exceeds the limit. |

The generated proof follows the submitted cover or path. It checks each relevant
leaf comparison and each eligible fork where the witness stops or passes. At an
ineligible fork the remaining delay decreases. A cover that continues checks
both children, while a path selects its submitted child. A terminal leaf is
always eligible. Lean applies the source equivalence to the resulting witness
to prove the bound on the stopping value.

The [source audit](../../verification/source_audits/p23a/README.md) records the
upstream commit, file blob, compiler, Mathlib and axiom pins. In the
[pinned replay environment](proof-v1-lean-adapter.md), use a fresh output directory
for each instance.

```sh
node verification/replay_lean_adapter.mjs --stopping-cover /path/to/pinned-zeta /path/to/new-cover
node verification/replay_lean_adapter.mjs --strict-high-path /path/to/pinned-zeta /path/to/new-path
node verification/check_lean_instance_receipts.mjs
```

The two checked instances share a seven-node tree and delay one. One cover stops
at an eligible fork and two leaves, including a leaf exactly on the threshold.
The high-path witness traverses a root below its threshold while the root is
ineligible. The formal scope covers these mathematical targets and their
submitted witnesses. General implementation refinement has its own evidence.
