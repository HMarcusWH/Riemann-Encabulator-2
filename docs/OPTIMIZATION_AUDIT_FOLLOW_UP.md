# Encabulator 2 optimization audit follow-up

[PR #19](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/19) merged the alpha.2 source at [7203ed0](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/7203ed0854b973b7bfe84da8b6a1031a8e55c7c3). This register preserves the earlier measurements. The audit evaluated `3a790f9`. The first follow-up started from `3a2f78a`, after ten optimization commits. The remaining work extended `4a988a5`. Each observation belongs to its stated workload and revision.

## How to check a change

Start with the exact answer or expected refusal on the original input. Then compare work, capacity and elapsed time separately. A charged operation is a unit of a particular algorithm's budget. Its elapsed cost varies with operand width and host conditions. Python allocation traces, worker peak resident memory and caller-owned Rust buffers also measure different resources.

| Question | Evidence and scope |
| --- | --- |
| Did the kernel preserve exact results? | [Gram controls](../tests/gram_schedule.rs) compare the fused traversal with three separate inner products, including signed weights and overflow. The [API guide](API.md#current-gram-evaluation) explains the accumulation order. |
| Did more searches fit a fixed allowance? | The [41 additional changes and campaign](EXACT_UPGRADES.md) report successes, losses and time spent on open attempts. The [three-way comparison](../companions/discovery/ABLATION.md) separates direct arithmetic savings from routing. |
| Did a new pivot choice preserve existing successes? | On 133 stress inputs, the [integer trace experiment](../verification/PIVOT_POLICIES.md) simulated 45 signed 128-bit completions for first-row selection and 50 for width scoring. Width scoring gained six and lost one. The native default remains first-row selection. |
| Did fewer solves give equally tight bounds? | In the [scalar Laplace example](../companions/discovery/analysis/LAPLACE.md#optional-dyadic-search-for-uncertain-jets), the dyadic proposal used two dense solves instead of 24. The certified squared-energy gap increased from about $1.25 \times 10^{-33}$ to $2.11 \times 10^{-20}$. |
| Did wall time improve for the same work? | The [benchmark protocol](PERFORMANCE.md) records checked batches and capacity probes. The [paired Linux observations](#pr-19-log-review-and-additional-optimizations) below describe separate experiments. The standard harness covers only its own fixed cases. |

Use the [integrated build](../INTEGRATED-BUILD.md) for the analytical companion, finite canonical Weil source, portable replay and optional Rust packages. The [Lean guide](LEAN_CHECKS.md) distinguishes archived receipt checks from fresh kernel replay. The [release status](RELEASE_STATUS.md) tracks qualification separately.

## Implementation order

| Stage | Work | Acceptance |
| --- | --- | --- |
| 1 | Repair work accounting, discovery routing, capacity reporting, and validation entry points | Failed work consumes its budget. Narrow budgets still reach viable paths. Historical examples, package inventory, and fresh formal replay have explicit checks. |
| 2 | Batch Git, Cargo, native cross-check, and receipt work | Compare canonical payloads or receipt results against independent runs. Record timing and memory separately from qualification. |
| 3 | Tighten mathematical construction and reuse verified inputs | Replay any new witness against the unchanged goal. Preserve legacy receipts and refusal behavior. |
| 4 | Reduce exact kernel and planner costs | Check difficult, degenerate, malformed, and capacity-limited cases. Preserve the finite core's released API. |
| 5 | Evaluate workload-dependent candidates | Require representative workload and checker evidence before promoting a new default. Retain the general algorithm for uncovered regimes. |

## Discovery, canonical Weil source, and analytical replay

| ID | Follow-up |
| --- | --- |
| D01 | Debit spent verification work and propagate peak bit width across success and refusal. Retries inherit the remaining budget. |
| D02 | Screen structured systems before expensive decompositions and protect a feasible fallback under tight budgets. Keep explicit comparison mode. |
| D03 | Try strict diagonal dominance before modular invertibility where available. Keep the modular and determinant fallbacks. |
| D04 | Reuse the exact closure coordinates recorded during elimination. The pinned branch already implemented this path. |
| D05 | Check elementary source contradictions before word expansion and batch same-minor solves for multiple right-hand sides. |
| D06 | Keep coefficient maps sparse through construction and replay. |
| D07 | Share replay within one admission and independently recheck the complete terminal proof. |
| D08 | Stream commutator rows and grow relations incrementally. A held-out sparse six-map case used 127,546 units instead of 252,760 at the same peak width. Dense pivot rows switched to compact storage at the measured density threshold. Row-container memory dropped 68–73% with a 2–5% elapsed-time increase in those dense probes. |
| D09 | Remove duplicate interpolation candidates before they consume search slots. Index equivalent candidate colours. |
| D10 | Share exact powers and projections within the tangent request. |
| D11 | Construct elimination duals on demand, while preserving isolation of proof witnesses and width accounting. |
| D12 | Offer an explicit stop after first independent spectral admission. Use the exact norm identity to score candidates. |
| W01 | Try exact bracket refinement at the same precision before raising precision. |
| W02 | Verify an immutable source once in a bounded batch, including interval and directional queries. |
| W03 | Reuse prime-channel terms shared across the moment calculation. |
| W04 | Split the shifted midpoint using reversal symmetry and validate the smaller factors against the checked matrix. In the canonical probe, factors used 8,018 bytes versus 23,322. |
| W05 | Stream audited prime events without retaining the event-key set. The same 18,855 events used 3.02 MB peak traced Python allocations versus 10.52 MB in the paired Linux probe. |
| W06 | Carry row-specific uncertainty as a checked diagonal perturbation and export the corresponding bound. Both independent portable checkers accepted the canonical row-diagonal output. |
| W07 | Digest each immutable request identity once and check a generated per-rule transitive dependency manifest. Bind active source files, relevant environment settings, the caller's target, and parent proof identities. Unknown or unaudited dependencies use broad invalidation. Every stored candidate still passes exact replay. |
| W08 | Preserve separate Archimedean head lengths and the independent split audit. |
| A01 | Distinguish construction and replay width exhaustion from rejected mathematical evidence. |
| A02 | Replay spectral characteristic polynomials on the triangular interpolation grid, retaining monicity, shape, degree, root, and interval checks. |
| A03 | Check lower-width signed-comb candidates first with the complete original checker. |
| A04 | Use guarded bracketed Newton proposals near positive Laplace contact with the exact bracket fallback. |
| A05 | Fold repeated prime contributions once per requested ramp window. |
| A06 | Compute the hidden-rank bound directly and replay feasibility and minimality through the independent verifier. |
| A07 | Prepare shared spectral pencil and metric factors once per construction or replay phase. |
| A08 | Cache endpoint signs, Sturm counts and characteristic polynomial checks within a request. |
| A09 | Reuse checked Schur/Taylor factorizations for nonsingular cases and retain the general singular case. |
| A10 | Add an optional versioned semidefinite LDL receipt alongside principal-minor evidence. |
| A11 | Contract diagonal and off-diagonal symmetric terms once while checking the same quadratic form. |

The paired Linux replay matched all 34 public sample receipt bytes, the default canonical Weil bracket and the dense portable proof. Cold, cached, cross-process, and independent Python/Node graph checks passed.

## Rust kernels and optional profiles

| ID | Follow-up |
| --- | --- |
| R01 | Recognize already sorted signed atoms before doing general canonicalization. |
| R02 | Use checked integral dot products when the inputs are integral and retry through the exact general path on width exhaustion. |
| R03 | Reuse Laplace moments by combined order when the workspace permits. |
| R04 | Check one triangle of the symmetric integer residual after validating shape and symmetry. |
| R05 | Reuse the checked core projection for leakage and compression. |
| R06 | Support Krylov verification with storage sized to a discovered rank cap. Return the existing workspace refusal if an additional independent iterate exceeds the cap. |
| R07 | Expose caller-owned prepared canonical-response, minimum-norm recovery, and eigenspace projection factors. Check every new right-hand side in the original coordinates. In 16-request release probes including preparation, canonical response took 0.829 ms versus 1.082 ms, and recovery took 1.199 ms versus 1.544 ms. |
| R08 | Share one exact inertia evaluation per occupied interval and refinement round through `bracket_eigenvalues_into`. In the six-rank probe, the batch took 0.523 ms versus 2.405 ms for scalar runs and returned identical brackets. |
| R09 | Intersect finite supports before evaluating half-aperture forms. |
| R10 | Prune zero-weight minors and halve symmetric moment contractions. |
| R11 | Expose reusable divisor-pair replay and verified prime table factorization. Extend floor events to rational families when conservative bounds preserve the original arithmetic behavior. In one paired period-99,702 probe, rational event accumulation took 10.60 ms versus 50.17 ms for the direct fold. |
| R12 | Expose bounded compact certificate discovery and independent replay against two checked physical pencils and the original Sylvester residual. In the 5×5 probe compact discovery took 76.2 µs versus 160.2 µs for dense discovery. The 2×2 probe favored dense discovery. The dense route also handles collisions and compact capacity failures. |
| R13 | Use indexed frequency lookup for 64–256 keys under the logical pair budget. Use normalized 64-bit limb division for wider quotients, with single-word and short-quotient paths. The implementation matched 41,244 independent quotient and signed-remainder cases. A paired release run on the tracked Hilbert-32 determinant took 5.668 ms versus 63.274 ms with identical output. |
| P01 | Check a substitution on the total-degree simplex with the original characteristic-zero hypotheses. |
| P02 | Merge sufficiently large overlapping rows with caller-owned scratch in `multiply_with_scratch_into` and reuse substitution scratch when both live and incoming supports have at least 64 terms. Preserve live capacity, logical work and addition order within each exponent. Use ordered insertion for short expansions or insufficient scratch and prune exponents above a requested coefficient. The paired 64×64 interleaved probe took 0.438 ms versus 2.455 ms with exact output. |
| P03 | Use metered factorial prefixes for a verified prime power in the bounded preparation path. |
| P04 | Stop unit-pivot scans early and use bounded short transform logs where their replay applies. |
| P05 | Reuse exact-complex pole powers with the general fallback. |
| P06 | Restrict sphere dynamic programming to reachable support. |
| P07 | Normalize the equal-denominator result once. In the 4,096-bit probe, peak live allocation dropped from 3,664 to 2,088 bytes and elapsed time rose from 48.7 to 53.2 µs. Smaller measured cases improved on both metrics. |
| P08 | Share repeated powers, derivative factors and integration terms in validated interval recurrences. |
| P09 | Use validated triangular factors when the checked structure permits it. |
| P10 | Reuse the reduction argument to avoid a second rational GCD in the analytical kernel. |
| P11 | Check 96 positive inputs in one bounded native batch and retain ordinary CLI startup and typed refusal checks. The optional individual comparison matched every batch result. |

## Proof planners, runtime, and SDK

| ID | Follow-up |
| --- | --- |
| V01 | Skip dependent basis prefixes and reuse exact square-system factors for primal and transposed solves. |
| V02 | Seed active-set search from violated constraints and preserve exact KKT replay with the general fallback. |
| V03 | Retain the existing blocking-flow implementation. Replay conservation and the cut certificate separately. |
| V04 | Route graph queries through structure-aware DAG, nonnegative, or signed-weight algorithms while retaining the terminal witness checks. |
| V05 | Derive projector and compression identities from checked factors. Evaluate the remaining leakage obligations against the original matrix. |
| V06 | Add opt-in whole-complement budget transport to portable replay. The stricter audit example established the bound `−199/200` in Node, Rust, and the independent Fraction checker. |
| V07 | Retain shared Markov reachability and the single-factorization solve. |
| V08 | Prune redundant polynomial critical pairs while preserving exact ideal identity replay. |
| V09 | Reuse spectral polynomial work in the bounded small-domain path. Compare exact characteristic data with the general construction. |
| V10 | Reduce temporary arithmetic and wire allocations while retaining canonical byte, size, and exact rational checks. |
| V11 | Reuse bounded native verifier processes in an explicit SDK session. The paired 100-request probe took 47.18 ms versus 392.09 ms in the one-shot process path. |
| V12 | Cache compiled WASI modules while giving each request fresh verifier state and applying its own ceilings. |
| V13 | Add an opt-in compact Lean spectral consumer and recheck it against the pinned original goal. At order 24 the generated sources used 5,548 bytes instead of 27,008. The compact kernel check finished in 7.39 s, while the established renderer exceeded the 100 s probe cap. The audited declarations used only the standard Mathlib axioms. |

## Build, CI, formal replay, and distribution

| ID | Follow-up |
| --- | --- |
| B01 | Replay both documented Rust dependency examples in external consumers using the correct package names and exact dependency locks. |
| B02 | Ground the candidate package replay in a nine-crate release manifest. Check isolated archive consumers, including the analytical crate’s library and binary. |
| B03 | Rebuild discovery proof bodies and independent targets with the pinned Lean and Mathlib source closure in the kernel workflow. Keep the archived receipt audit as its own check. |
| B04 | Verify Git blob frames in 64 KiB chunks, binding object type, length, Git SHA-1 and SHA-256. Retain the parsed source subset under an 8 MiB per-tree cache and cap an individual parsed input at 16 MiB. The pinned original PR tree produced identical 4,725,399-byte scope proposals with the old and new implementations. |
| B05 | Check each available repository and commit once per inspection. Batch literal paths and deduplicate verified blob reads. Emit each original authority row, including those awaiting their source clone. |
| B06 | Build selected tests and recipes in batches. Collect each separate executable’s result from the correct checkout or staged consumer. The Linux preview replayed the same 65 inherited controls in every lane as the earlier per-target Cargo path. |
| B07 | Collect Cargo unit timings separately from warmed aggregate test execution, isolated controls, staged recipes, and doctests. The optional native link observer records the selected linker command, each linker subprocess duration, and each measured compiler invocation's remaining wall time. Time totals across concurrent processes are distinct from Cargo wall time. |
| B08 | Cancel superseded PR runs by workflow and PR. Validate candidates before expensive matrices and repair the duplicate concurrency key in the scope-draft workflow. |
| B09 | Fetch locked verifier dependencies and prepare wheel tools once for each job, then reuse the verified inputs in offline checkout, archive, and consumer replay. |
| B10 | Run two Linux receipt workers with an 8 GiB sampled RSS ceiling and isolated output directories. The local serial and two-worker runs passed 13 instances and the signed Gram checker in approximately 193 s and 135 s, respectively. The two-worker run peaked at 5.94 GiB sampled RSS. |
| B11 | Bind the 31 historical goal, proof and result triplets by digest. Replay three current goals and negative controls, covering all 19 analytical kinds. |
| B12 | Reuse parsed, duplicate-key-checked registries after digest validation. Bound Rustdoc file reads at the configured limit plus one byte. Keep the raw compiler evidence audit. |
| B13 | Report archive footprints separately from qualification and keep verification materials outside normal crate dependencies. Scope-wide hashing streams the bulk evidence while keeping its identities in the proposal. |

## PR 19 log review and additional optimizations

On `07e9682`, nine workflows passed. The [Linux verifier job](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/48959242793/job/150603302608) exited 127 in documentation replay. Cargo used the checkout target set by the job while Bash and the SDK looked in the default directory. The native, conditional, WASI, comparison and SDK examples now use the same selected target for the build and execution. CI replays the guides offline after fetching the locked dependencies. Linux testing included the default path, a custom checkout directory, a path containing a space, and installed Python 3.10 and 3.12 consumers.

The PR workflows use pinned Node 24 actions for checkout, setup and artifact transfer. The proof runtime still runs on Node 22 in CI. The Lean exporter reserves a new destination and copies each child into it. This preserves overwrite refusal and avoids a Node 24 copy error on the newly created root. Node 22 and 24 produced byte-identical bundles for the 13 instances and the signed Gram checker.

The paired Linux measurements below use [07e9682](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/07e9682d531acf60820eb02aa31dbf42d2fb1d69) as the baseline. The [follow-up change](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/c6a46534b1efe313e4332a634b14a7d696f3fc22) records the results. The rows have different workloads, sample counts and timing boundaries. Compare the two columns within a row only.

| Workload | Before | After | Checks retained |
| --- | ---: | ---: | --- |
| Native verifier harness, 38 independent Fraction cases in both Python modes, five pairs | 12.35 s | 1.70 s | Preserve the proof and goal bytes, a CLI success and a wrong-goal refusal in each mode. Only a typed replay rejection counts as negative evidence. Python launches fell from 76 to 6. |
| 100 alternating affine and conditional verifications in a release worker, 31 pairs | 23.24 ms | 11.21 ms | Reuse only compiled source and rule-table hashes. Recompute all request hashes and retain the original arithmetic work charges, including zero products. The SDK retains the exact closed goal bytes after statement comparison. |
| Node spectral core, dimension 24 with a mixed rational matrix and identity basis, seven pairs | 79.95 ms | 46.92 ms | Compute one Gram triangle and reuse it during planning. The checker recomputes its own Gram matrix. A separate comparison matched 646 proof encodings and 154 refusals. |
| Python observable, dimension 24 and 128 cyclic shifts, ten pairs | 134.04 ms | 20.29 ms | Check each product and partial sum in order. The metered variant retained 149,808 operations. |
| Rational periodic cells for moduli 313 and 319 | 6.08 ms | 0.25 ms | Check all 99,847 values against the direct formula. Skip empty or exactly cancelled events. |
| Characteristic Bézout check with two length-4,096 multipliers on scalar pencils | 12.73 ms | 0.70 ms | Restrict convolution to overlapping indices in order. Check the highest coefficient and reject a malformed tail. |
| Normalized transpose pairing with a dense 4×4 all-ones matrix and exponents (3,3,3,3) on each side | 909 µs | 95 µs | Compute both weighted coefficients independently. Terms past the requested exponents cannot contribute. The live-term cap now applies to reachable partial sums. |

Two controls took longer. The metered dense all-1/24 discovery case rose from 238.2 to 246.4 ms. A two-term Bézout example rose from 0.34 to 0.37 µs. The 149,808-unit observable example above kept the same work charge while its measured time fell. None of these timings sets a performance threshold.

The Linux preview gives the P17, P20a and P24 checks one fresh Cargo target directory for that step. Seven locked build invocations now compile the library twice, once in each profile. Each probe still builds in private scratch space. Separate invocations without `ENCABULATOR_PROBE_TARGET` remain isolated.
