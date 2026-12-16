# Explicit exclusions from the 1.0 release candidate

This is the historical 1.x exclusion register. Several listed operations have implementations in the 2.0 core and optional companions. For a current consumer decision, check the [2.0 limitations](LIMITATIONS.md) and [implementation and scope matrix](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/EXPANSION_BUILD_STATUS.md).

The selected release-candidate scope is the existing 63 contracts, not the entire research program or a promise of future features. The [audited plan](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/BUILD_PLAN.md), especially sections 5, 8 and 9, controls the boundary. The eight entries in [release_scope.json](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/release_scope.json) are exclusions, not planned implementations or positive qualification results.

| Exclusion ID | Disposition |
| --- | --- |
| `analytic_number_theory_and_infinite_limit_claims` | Exclude analytic number-theory closure, complete zero sums, infinite/cofinal claims and arithmetic rate-transfer conclusions. Finite identities do not establish these results. |
| `source_specific_operators_and_application_adapters` | Exclude original source-specific normalization, operator constructions, source witnesses, arithmetic constraints and application adapters. The finite Rust operations have their own explicitly limited domains. |
| `automatic_solvers_and_factor_generation` | Exclude general matrix solvers, canonical singular responses, eigenvalue solvers, factor or witness search and automatic inversion. Supplied-data checkers retain their existing propositions. |
| `interval_matrix_certificates_and_persisted_verdicts` | Exclude interval-valued matrix certificates, automatically authenticated certificate files, and portable verdict formats. Closed scalar rational interval arithmetic remains selected. |
| `general_constrained_optimization_and_analytic_approximation` | Exclude general constrained fits, orthogonal projection claims, approximation rates for unknown analytic functions and analytic derivatives. Exact finite polynomial arithmetic and supplied constraints remain selected. |
| `arbitrary_precision_complex_and_float_arithmetic` | Exclude arbitrary precision, complex and floating-point numerical paths. Retain the existing bounded exact integer/rational representation and explicit overflow. |
| `optional_integer_charges_and_dag_or_adaptive_tree_extensions` | Exclude the optional integer Charges theorem, DAGs, generated cover/path witnesses and adaptive policies. The selected tree scope is supplied finite static mathematical trees. |
| `operational_signal_processing_and_hardware_certification` | Exclude application-specific signal-processing suites and hardware or operational performance/certification claims. The host benchmark measures fixed ordinary mathematical examples only. |

Any extension requires a separate specification, review and acceptance process. No omitted operation is marked qualified by completing the current inventory. No proposed stable API, authenticated release or publication is implied by this register.
