# Local candidate toward v2.0.0-alpha.2

Baseline commit 488b503371d1d573824d6c4b9493afd468dec7fa. Baseline Git tree 24cbf774bccb938875b2f7c09977b2480762d5e1. Repository https://github.com/HMarcusWH/Riemann-Encabulator-2.

## Added

- Optional discovery companion for minimal common observable quotients, finite word targets, forced values and exact witnesses of ambiguity or inconsistency.
- Original-coordinate verifier, mathematical specification, independent tests and runnable synthetic examples.
- Optional helper using the existing native rank and exact-system contracts.
- Adapter packaging inconsistent linear systems as existing portable proof-v1 evidence.
- Raw symmetric matrix discovery by exact residual columns with whole-complement certification and conventional LDL control.
- Formal arguments and audited Lean replay. Source map and earlier contract inventory. A separate evaluator contains the comparison materials and seeds.

## Compatibility

This reviewed change set adds a companion and a navigation note. Existing Rust, profiles, JavaScript proof rules, portable verifier, Cargo dependency graph, version fields and package files are inherited from the pinned baseline. Linux and macOS workflows still need local reproduction. Interpreter and optional toolchain requirements are in the companion README. The lack of a full offline Rust portable-verifier build is recorded in qualification.

The version remains alpha.1 in the base crate manifest until maintainers review the interface and release packaging. The companion is an opt-in source artifact. The Cargo package includes only its existing selected files, so distributing the companion through any future package requires an explicit packaging decision. No automatic theorem promotion or verification-policy change is part of the change set.

## Reproduce the main gates

Run the Python, Node and optional native test commands in README.md. At the repository root run cargo test --locked --offline. Recreate the standalone proof runtime tests from companions/proof-runtime with node --test. The separate evidence package documents rerun commands, benchmark commitment and confirmation limits. To apply the patch with original LF bytes even on Windows, run git -c core.autocrlf=false apply --check PATH first, then git -c core.autocrlf=false apply PATH. This preserves the Lean receipt hashes. No build products belong in the repository.
