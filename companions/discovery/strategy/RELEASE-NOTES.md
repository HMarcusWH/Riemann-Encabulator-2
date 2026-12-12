# Local continuation toward Encabulator 2.0 alpha.2

This source package continues the local discovery candidate based on public commit 488b503371d1d573824d6c4b9493afd468dec7fa, Git tree 24cbf774bccb938875b2f7c09977b2480762d5e1. The source archive includes the previous companion. With the cumulative patch start from pristine public source. The lab carries the incremental patch from the earlier local alpha.2 candidate. To preserve committed evidence bytes on Windows, check and apply with git -c core.autocrlf=false apply.

## Added

- Exact nonlinear polynomial quotient discovery, minimality proofs and independent section or expanded verification.
- Rational metric commutant decomposition and full nonlinear product checks.
- Exact shifted, reordered and rank-two reciprocal structured representation discovery with native-free rational solves.
- Typed strategy search, recursive subgoal generation, exact lift checking, explicit knowledge retention and bounded fallback.
- A separately qualified cheap-first scheduling policy. The `comparison` policy retains the previous search ordering. The default `qualified` policy screens likely inexpensive shifts and protects an exact fallback at tight caps.
- New mathematical and engineering acceptance tests, ten Lean theorems with independent replay receipts and an expanded machine-readable contract registry.
- Standalone native verifier qualification against the unchanged portable proof rules, and reproducible dependency checksum evidence.

## Compatibility and qualification

The Rust crate's published package version, Cargo.lock, core source, portable verifier code and existing proof format are unchanged. The new paths are opt-in, finite exact and independently checked. The standalone Rust proof verifier remains a separate proof format. New route evidence does not grant itself validity through portable proof-v1.

The updated source is a local review candidate. Fresh package resolution with the yanked locked serde family needs maintainer review. No hosted tests or public release were initiated. The [qualification report](QUALIFICATION.md) describes the measured discovery gains, matched controls and failed attempts. The source does not contain held input or planted answer indexes. Those remain in the separate evaluator.
