# Integrated finite shtuka build

This is the implementation index for the 48-item audit. The candidate wheel is 0.10.0. Build it and the Rust worker from the same commit. The tree-bound CI artifact records the checkout used for testing. The alpha.11 download remains historical. After the solver coverage gate, the Actions artifact contains `paired-build.tar.gz` with the wheel, Linux executables, revision, coverage and checksums. Extract it and run `sha256sum -c SHA256SUMS`. Python dependencies and Lean still come from the normal installation process.

## Running a joined calculation

Use the installed `shtuka` tool in the full, solver or solver-composition profile. Begin with `{"action":"catalogue","operation":"block_window"}` and retain the returned example separately. The example uses blocks −3, 2 and 2. A repeated block shares its local witness. Each result still has its own index.

| Action | Inputs in addition to the retained operation and data | Meaning |
| --- | --- | --- |
| `plan` | None | Input size, route and suggested chunk width. This is advisory. |
| `solve` | None | Rust constructs finite evidence. The independent Python checker replays it. |
| `check` | Finite evidence | Reviewer-only replay. Read the mathematical conclusion even when replay succeeds. |
| `compose` | None | Constructs finite evidence and the applicable child proofs. The pinned Lean compiler checks each supported schedule. |
| `review` | Composed evidence | Rebuilds the child requests, checks the proofs and recompiles the schedule checks without a native producer. |
| `evaluate` | Finite or composed evidence plus an array of objectives | Reviews retained facts and returns individual reasons and a Pareto frontier. Formal bundles require Lean. |

For a compound query supply `"objectives":[{"stable_by":4,"chain_at_most":1,"integral_member":true,"survivors_at_least":0},{"formal_schedule":true}]`. Unknown evidence stays unresolved. Requesting a second objective leaves the first proof unchanged. For the default compressed tower the original and reduced schedules stabilize at page 4, while the integral right-hand side fails membership. Both translated towers retain theorem 8.2 as an outstanding premise.

For `select_candidates`, add `"partial":true,"start":0,"limit":8` to the input data for bounded search. Retain the source list and advance to `next`. A partial selection admits up to 256 listed candidates and returns at most 16 per chunk. For `block_window`, the maximum chunk is 32 and a zero step omits tower construction. Check each chunk independently. Review `unresolved` rows even if the cursor reached the end. Only covered entries supply mathematical facts. Batch retries use original indices from `retry_batches`.

## Proof boundary

The Lean modules [Advanced](../research/kits/shtuka/Advanced.lean) and [Integrated](../research/kits/shtuka/Integrated.lean) contain model-specific results and the bounded chart implication. The indexed family path instantiates the head events, strict delay and degree injectivity on both rays. The translated path checks the event of each pair and invariance under translation. The sparse path checks the least stable page. The indexed Boardman child is computational. Source parsing, rational elimination, chart construction and the join are checked by explicit programs. The kernel checks the schedule implication for the supplied chart. A finite result alone leaves assembly convergence open. Read the scope and formal flag for each premise, the outstanding obligations, and the mathematical decision separately.

## Implementation index

| ID | Area | Implementation and boundary |
| --- | --- | --- |
| 01 | [Linear algebra](../companions/mcp/native/src/linear.rs) | Empty kernel bases survive the native and independent round trip, including zero columns. |
| 02 | [Resource limits](../profiles/arbitrary-precision/src/linear/affine_support.rs) | Checked dense allocation sizes and result preflights reject oversized kernel requests. The 256 MiB array guard excludes separately allocated integer limbs. |
| 03 | [Case reporting](../companions/discovery/research_case.py) | Case objectives, conclusions and unresolved premises have separate fields in the replay report. |
| 04 | [Delivery](../pyproject.toml) | The 0.10.0 wheel and release-mode worker are built from the same tree. Historical downloads retain their version. Public distribution is a separate release action. |
| 05 | [Workflow lookup](../companions/mcp/src/encabulator_mcp/workflow_search.py) | Exact operation names and task aliases route to examples, including checker-only use. |
| 06 | [Case replay](../verification/check_case_contract.py) | The generic shtuka case adapter binds goals, parentage, requested metrics and hypotheses across all 50 operations. |
| 07 | [Composition](../companions/mcp/src/encabulator_mcp/shtuka_pipeline.py) | Compose regenerates the parent requests, binds each proof to the selected source and keeps unresolved tower premises. |
| 08 | [Lifts](../verification/check_composition_pilots.py) | The finite rational page target checks adjacent transitions and surviving representatives with a named basis. |
| 09 | [Compression](../companions/solver/src/shtuka/bridges.rs) | transport_page computes projection, inclusion and inverse checks at a chosen active page and its successor. |
| 10 | [Discovery](../companions/solver/src/shtuka/discovery.rs) | Rational support normalization cancels excess positive content before narrowing. The Smith input retains the original coefficients. |
| 11 | [Condition scope](../companions/mcp/tests/test_shtuka_integrated.py) | Support bounds refer to the displayed basis. Activation and stabilization come from the page chart. Two presentations exercise the distinction. |
| 12 | [Selection](../companions/mcp/src/encabulator_mcp/shtuka_pipeline.py) | evaluate combines page, survivor, support, integral membership and formal schedule tests on retained evidence. Missing facts stay unresolved. |
| 13 | [Search coverage](../verification/check_shtuka_discovery.py) | Strict selection is the default. Partial selection records indices, covered count, unresolved attempts and the next chunk. |
| 14 | [Multi-block reuse](../companions/solver/src/shtuka/integrated.rs) | block_window shares the contraction and support laws and stores each distinct block witness once. |
| 15 | [Repeated queries](../companions/mcp/src/encabulator_mcp/shtuka_pipeline.py) | Multiple objective lists reuse one reviewed result. The finite Pareto frontier includes equal scores. |
| 16 | [Formal throughput](../companions/mcp/src/encabulator_mcp/shtuka_pipeline.py) | Repeated premises share proof construction within an isolated request. Each join rechecks retained evidence. Schedule instances compile together. |
| 17 | [Erasure recovery](../companions/solver/src/flags/jets.rs) | Selected jet export omits unused panels while retaining common recovery and separators. |
| 18 | [Flags](../companions/solver/src/flags/rees.rs) | Repeated grades reuse spaces at change points and expand back to the requested grade sequence. |
| 19 | [Exact elimination](../companions/solver/src/homological/flag_ranks.rs) | Incremental bases update mixed ranks. A separate direct verifier checks the expanded chart. |
| 20 | [Page engine](../companions/solver/src/homological/pages.rs) | Prepared spaces are scoped to a filtered calculation. Explicit map and target queries retain lift witnesses. |
| 21 | [Shared reduction](../profiles/arbitrary-precision/src/linear/reduce.rs) | Column indexes and prepared inputs support repeated right-hand sides. External data still crosses the checked boundary. |
| 22 | [Performance tests](../companions/mcp/tests/benchmark_integrated.py) | The benchmark compares cold workers, resident calls, construction, independent checking, memory and wire sizes on identical problems. |
| 23 | [Replay budgets](../companions/mcp/src/encabulator_mcp/batches.py) | Individual byte headroom and exact replay sizes accompany results. Heterogeneous batches defer whole items by original index when needed. |
| 24 | [Compatibility](../companions/mcp/src/encabulator_mcp/shtuka.py) | The compatibility check compares protocol and operation shape, then runs a defect probe. Example, checker, adapter and executable hashes report provenance separately. |
| 25 | [Boardman](../companions/solver/src/shtuka/advanced/intervals.rs) | translated_couple derives interval data and checks the supported translation and target premises. |
| 26 | [Integral pages](../companions/solver/src/shtuka/advanced/integral.rs) | integral_pages links Smith data, finite presented transitions and contraction transport for two-term blocks. Assembly convergence is separate. |
| 27 | [Symbolic discovery](../verification/check_shtuka_advanced.py) | symbolic_conditions records the supported parameter law, quantifier, implication and specialization. |
| 28 | [Nonuniform pages](../research/kits/shtuka/Advanced.lean) | sparse_family_pages evaluates the translated event law through absolute index one million. Lean proves the first stable page and absence of a common bound for this model. |
| 29 | [General families](../companions/solver/src/shtuka/advanced/intervals.rs) | indexed_family_pages admits a finite head and affine tails of split blocks with direct and crossing routes. |
| 30 | [Causal systems](../companions/solver/src/shtuka/advanced.rs) | causal_pages separates finite-prefix discovery from the contracted convergence proof for the actual source. |
| 31 | [Pivot planning](../companions/solver/src/shtuka/advanced.rs) | pivot_plan compares admissible supplied pools with a direct fallback using recorded residual and cost measurements. |
| 32 | [Arbitrary precision](../profiles/arbitrary-precision/src/linear/echelon.rs) | Arbitrary-precision elimination retains a useful modular pass and distinguishes unlucky-prime retries. |
| 33 | [Complex profile](../profiles/exact-complex/src/linear.rs) | Prepared exact complex systems and rhs_batch reuse realification across targets. |
| 34 | [Design selection](../companions/solver/src/shtuka/integrated/observations.rs) | recovery_design enumerates all masks over at most eight observations and zero or one loss. Every listed target generator needs a decoder or a separator. |
| 35 | [Noise tolerance](../verification/check_shtuka_integrated.py) | The reviewer checks minimum-norm coordinates and the squared error bound for each declared generator at the stated Euclidean radius. |
| 36 | [Trace and recurrence](../verification/check_recurrence_route.py) | Trace recurrence goals retain generator order, observation, basis and initial-state quantifier. |
| 37 | [Reusable methods](../companions/discovery/trace_recurrence.py) | Trace memory supplies candidate factors with source and domain checks. The new law is independently replayed and the direct fallback remains available. |
| 38 | [Elliptic geometry](../research/kits/shtuka/checks/check_elliptic.py) | Signed elliptic frames preserve the labels and outer membership witness before flag replay. |
| 39 | [Analytical replay](../companions/discovery/analysis/proof_graph.py) | Literal energy comparisons bind source, level, quantity and window. The comparison retains cofinal hypotheses. |
| 40 | [Observation model](../verification/check_shtuka_integrated.py) | moment_observations checks the centered rational row spans and rank gains grade by grade. |
| 41 | [Division and transport](../companions/solver/src/shtuka/integrated/observations.rs) | map_transfer binds division, action or transport parents to a filtered defect and a relation image. |
| 42 | [Studies](../companions/mcp/src/encabulator_mcp/studies.py) | Shtuka study registration distinguishes development replays and new construction. Historical disagreements stay visible. |
| 43 | [Proof portability](../companions/python-sdk/src/encabulator_proof/manifest.py) | Versioned proof manifests bind the request, objective, checker identities and dependencies and dispatch to supported reviewers. |
| 44 | [Formal scope](../research/kits/shtuka/Integrated.lean) | A pinned Lean checker proves schedule soundness given the reviewed mixed-rank chart. Independent code verifies the chart and source binding. |
| 45 | [Adaptive planning](../companions/solver/src/composition/search/adaptive.rs) | Opt-in adaptive rational panels use a certified minor, density, coefficient growth and budgets. The paired corpus records gains, regressions, refusals and costs. |
| 46 | [Finite charges](../companions/solver/src/shtuka/integrated/observations.rs) | charge_branch checks signed balanced-tree inequalities. Minimum design cost comes from the separate exhaustive feasibility table. |
| 47 | [Routing benchmarks](../verification/measurements/trace-routing/README.md) | The routing benchmark stratifies complete models and short prefixes. Direct fitting has priority when data suffice. |
| 48 | [Integration gates](../verification/integration_manifest.py) | Coverage binds the checkout, installed worker, examples, mutations, suite records and platform states. An independent pass rejects changed inputs. |

## Reproduction

Follow [the build guide](../INTEGRATED-BUILD.md) and set the native worker and Lean paths as in the solver workflow. Use temporary output paths outside the source checkout. The installed coverage probe reads tracked files and unignored new files at both ends of the run.

```sh
python -IB -m encabulator_mcp --check-full
python -IB -m unittest discover -s companions/mcp/tests -v
python -IB verification/integration_manifest.py --suite --self-test --out /tmp/coverage.json
python -IBS verification/integration_manifest.py --check /tmp/coverage.json
python -IB companions/mcp/tests/benchmark_integrated.py --rounds 3 --output /tmp/measurements.json
python -IBS companions/solver/tests/adaptive_holdout.py "$CARGO_TARGET_DIR/release/encabulator-solver"
```

The opt-in `composition_solve` action `adaptive` is limited to version 2 rational panels. On the [frozen 72-case comparison](../companions/solver/tests/adaptive_holdout.json) the adaptive route solved 45 versus 36. It gained nine decisions, lost none and shared 27 refusals. Total replay work rose from 8,264 to 10,070 units. On common decisions replay increased by 213 units while proof size fell by 1,697 bytes. The [trace routing measurements](../verification/measurements/trace-routing/README.md) likewise show the cost of unsuccessful hints. These experiments do not establish a general speed advantage.

## Local comparison

The [MCP 0.10.0 run](../verification/measurements/alpha12/integrated.json) at `5fc2ce38` repeated the [development panel](../verification/measurements/integrated-48.json). All four workloads, three routes and three rounds reproduced the earlier expanded witness digests. These are isolated worker medians on one shared Linux host. Response sizes include replay information.

| 24-block route | Response bytes | Isolated worker time |
| --- | ---: | ---: |
| Separate requests | 402,120 | 3,179 ms |
| Ordinary batches | 404,643 | 779 ms |
| Shared block windows | 293,105 | 635 ms |

The window reduced bytes by 27.1% against separate calls. Selection had the lowest median on the other three workloads in this run. The earlier ordering differed. Compare coverage and output requirements before choosing a route. [All workloads and reproduction](../verification/measurements/alpha12/README.md)
