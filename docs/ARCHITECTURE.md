# Architecture

The bounded Rust core supplies exact arithmetic, finite mathematical constructions and certificate checks. Applications can use the core alone, select additional arithmetic profiles, or exchange proofs through the separate proof tools. [Build and replay an exact proof](END_TO_END.md)

## Runtime library

| Layer | Entry points | What the caller supplies or receives |
| --- | --- | --- |
| Bounded Rust core | [Crate modules](../src/lib.rs), [worked recipes](COOKBOOK.md) | Exact scalars or borrowed arrays, caller-owned output and scratch. Supported operations include arithmetic, rank and linear systems, Gram and Schur witnesses, finite moment and spectral certificates, and stopping trees. |
| Optional Rust profiles | [Profile packages](OPTIONAL_PROFILE_PACKAGES.md) | Select one or more separate crates for arbitrary precision, Gaussian rationals, validated intervals, sparse multivariate polynomials, integer lattices or finite combinatorics. Each profile has its own bounds and errors. |
| Proof construction and inspection | [Node proof runtime](../companions/proof-runtime/README.md) | Supply a problem or typed goal. The bounded planner can produce a candidate proof or report an open obligation. |
| Proof verification | [Rust verifier](../companions/proof-verifier/README.md), [Python SDK](../companions/python-sdk/README.md) | Provide the proof, a separately chosen goal and the caller's policy. Native Rust and WASI check the portable rules. The SDK invokes a supplied verifier binary. Conditional spectral receipts also identify the hypotheses used. |

The core has no external Rust dependencies, forbids unsafe code, and uses `no_std` without heap allocation. Its matrix views borrow caller-owned data. The arithmetic representation and workspace depend on the operation. [Numerical contracts](NUMERICS.md) · [Errors and workspace](guide/08-errors-and-resources.md)

## Host-only tooling

The current production proposal combines the imported 1.x registries with selected additive contract fragments. It records source references, exact cases, controls, recipes and the implementation each contract covers. The qualification tools build and replay packages, exercise independent oracles and reconcile the three hosts' archives. [Production selection](../verification/epochs/production-selection.json) · [Qualification procedure](../verification/epochs/README.md)

To inspect contract-to-Lean mappings in a Git checkout with Python 3.11 or later, run the following from the repository root. The first command checks the registry and prints its coverage summary. The second writes the detailed records.

```sh
python3 -B verification/lean_registry.py
python3 -B verification/lean_registry.py --output target/lean-registry.json
```

A source anchor identifies a mathematical declaration. Its checked premises, connection to the Rust operation and replay evidence determine what it supports. The portable Lean workflow separately checks concrete proof instances and soundness theorems. [Lean evidence registry](LEAN_CHECKS.md)

REKG-Lite is the structural graph for the inherited 1.x epoch. That revision's build plan, graph commands and evidence belong to its own checkout. [Historical architecture](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/ARCHITECTURE.md)

## Distribution boundary

The core Cargo archive includes its source, tests, examples, selected consumer guides, and attribution files. Each optional Rust profile and proof tool has its own package and consumer instructions. Hosted qualification scripts, evidence registries and research-source checks run from the development checkout. [Cargo package manifest](../Cargo.toml) · [Release status](RELEASE_STATUS.md)
