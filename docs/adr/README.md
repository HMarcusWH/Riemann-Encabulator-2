# Mathematical contracts and design decisions

[Documentation](../README.md) · [Architecture](../ARCHITECTURE.md) · [Source audits](../../verification/README.md) · [Core examples](../COOKBOOK.md)

Use the topic to find an operation's assumptions, implementation choices and evidence. The identifiers also appear in the [extraction map](../RESEARCH_EXTRACTION_MAP.md) and [release scope](../../verification/epochs/production-selection.json). A proposal records the intended contract. Check the [API](../API.md) and [qualification record](../RELEASE_STATUS.md) for what shipped.

## Arithmetic and capacity

| Question | Records |
| --- | --- |
| Which arithmetic backend and benchmark? | [D1 workload](exact-arithmetic-backend.md) · [Exact solves](d1-timing.md) · [Residual timing](d1-scalar-timing.md) |
| What fits in the bounded core? | [P16b.2 arithmetic](p16b2-arithmetic-contract.md) · [P18 scope](p18-production-scope.md) · [P24 capacity](p24-production-capacity.md) |
| Which finite arithmetic claims are checked? | [P23c and X16](p23c-x16-contracts.md) · [S04 symbolic weights](s04-symbolic-prime-weights-contract.md) · [X12 sparse frequencies](x12-sparse-frequency-contract.md) |

## Linear algebra and certificates

| Topic | Records |
| --- | --- |
| Gram witnesses | [P17 and X01 scope](p17-x01-production-contracts.md) · [P17a construction](p17a-gram-contract.md) · [P17b completion](p17b-completion-contract.md) · [X01 two translates](x01-gram-and-two-translate.md) |
| Elimination | [P20a determinant and rank](p20a-contract.md) · [P20b exact systems](p20b-solve-contract.md) · [X08 observability](x08-recovery-observability-contract.md) |
| Schur response | [P21 overview](p21-contracts.md) · [P21a canonical response](p21a-canonical-response.md) · [P21b inertia](p21b-inertia-contract.md) · [P21c classification](p21c-classification.md) |
| Graded and filtered complexes | [Bounded core operations](solver-bounded-core.md) · [Host solver and integral compression](../INTEGRAL-COMPRESSION.md) |
| Metrics and projection | [P22a moment slices](p22a-moment-metric-contract.md) · [X06 least squares](x06-projection-contract.md) · [S01 residual iteration](s01-metric-residual-contract.md) · [X07 residual bounds](x07-residual-bounds-contract.md) |
| Pencils and shifts | [P22b Sylvester separation](p22b-sylvester-contract.md) · [P22c complement shift](p22c-core-certificate-contract.md) · [X12 characteristic coefficients](x12-shift-characteristic-contract.md) |

## Moments, spectra and finite populations

| Topic | Records |
| --- | --- |
| Jets and series | [P19 interpolation](p19-contracts.md) · [X02 filtration](x02-moment-filtration.md) · [X03 jets](x03-moment-jets-contract.md) · [X05 Laurent coefficients](x05-laurent-contract.md) · [P22c Schur series](p22c-schur-series-contract.md) |
| Spectral structure | [S06 bounds](s06-source-bounds.md) · [S07 higher poles](s07-higher-poles-contract.md) · [S08 Krylov span](s08-krylov-span-contract.md) · [X10 ground levels](x10-ground-and-bounds.md) · [X11 transport](x11-ranked-spectral-transport-contract.md) · [X13 stationary contact](x13-stationary-contact-contract.md) |
| Forms and signed sums | [P23b Abel response](p23b-signed-spectral-contract.md) · [X14 filtered forms](x14-filtered-forms.md) · [X04, X15 and X19 weights](x04-x15-x19-contracts.md) |
| Energy budgets | [S02 window exchange](s02-energy-exchange.md) · [S03, X09 and X20 Laplace forms](s03-x09-x20-contracts.md) · [X20 and S05 budgets](x20-s05-finite-budgets.md) |
| Trees and populations | [P18 transfer](p18-selector-transfer-contract.md) · [P23a stopping witnesses](p23a-tree-witnesses.md) · [S09 ledgers](s09-complete-population.md) |

## Portable proofs and Lean

Read the [adapter contract](proof-v1-lean-adapter.md) first. Check the [Lean registry](../LEAN_CHECKS.md) to see which statements are general results and which cover specific instances.

| Claim | Replay and refinement |
| --- | --- |
| Feasibility and optimality | [Linear inconsistency](proof-v1-lean-linear-inconsistency.md) · [LP bounds](proof-v1-lean-lp-bounds.md) · [LP infeasibility](proof-v1-lean-lp-infeasibility.md) · [Affine quadratic optimum](proof-v1-lean-affine-quadratic.md) |
| Matrix witnesses | [Signed Gram premises](proof-v1-lean-signed-gram-checker.md) · [Native scalar refinement](native-signed-gram-refinement.md) · [Singular Schur](proof-v1-lean-singular-schur.md) · [Spectral core](proof-v1-lean-spectral-core.md) |
| Finite stopping | [Tree witness](proof-v1-lean-stopping-tree.md) |

## Proposals

A proposal records an intended contract before any implementation. Check the [API](../API.md) and [qualification record](../RELEASE_STATUS.md) for what shipped.

| Proposal | Intended contracts |
| --- | --- |
| Factor-free modular algebra | [B-series extraction plan](b-binary-field-extraction-plan.md) |
