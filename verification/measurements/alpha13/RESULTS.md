# Alpha 13 and MCP 0.11.0 measured results

[Methods and commands](README.md) · [Public interface coverage](SURFACE.md) · [Observation index](samples.json) · [Recheck the numbers](verify_results.py) · [Release audit](AUDIT.md) · [External software](../../../research/alpha13-comparisons/README.md)

**What changed on the same questions?** The external comparison led to a sharper infinite-tail estimate and a second Green calculation. RE2 matched the projected calculation at 24 levels. The specialized Python implementation ran faster on the large comparison cases. The advantage of the integrated system here is its checked handoff between operations, explicit resource limits and ability to continue independent review offline. The largest canonical run established a finite action. Complete spectral positivity remains open.

These are engineering observations from the commits in the [index](samples.json). Package qualification and distribution use the [release procedure](../../../docs/ALPHA13_RELEASE_CHECKLIST.md) at the protected main revision. A measurement made on a development branch cannot qualify a different build.

## External software

We reran the [external implementation](../../../research/alpha13-comparisons/) with SymPy 1.14.0, python-flint 0.9.0, Z3 4.13.3.0 and MCP SDK 1.29.0. Its [line audit](samples/hosted/peer/summary.json) counted 836 physical Python lines for the mathematics and Z3 interface, plus 35 for the server. The 1,780-line count includes focused tests and drivers in the original comparison. The [catalogue](../../../research/alpha13-comparisons/catalogue/software.csv) surveys 60 systems with 88 references. Only the implementations in the paired run below received these 17 matched questions.

The [Linux reproduction](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52734060553) covers the external tests, [certificates](samples/hosted/peer/peer.json), 44 deliberate substitutions, the [level sweep](samples/hosted/peer/sweep.json) and [two client sessions](samples/hosted/peer/wire.json). The [earlier controls](samples/anchors/) use Alpha 12 at `312cd70c`. We compared the external implementation directly with [Alpha 13](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/8794931e6e7a32cc062e136c8c0f55ab290df159) after the checker changes. The [first campaign](samples/competition/report.json) used `1127cd6f`. The two campaigns used byte-identical questions. Decisions, work charges, evidence sizes and online outcomes agree. The new checker identity changed each of RE2’s 15 nonempty proof hashes. The table uses the second campaign only.

### Seventeen matched questions

[Exact inputs](samples/competition/questions.json) · [Raw paired rounds](samples/competition-retest/report.json) · [Driver](../../../research/alpha13-comparisons/paired.py) · [All seven profiles](samples/competition/profiles.json)

We alternated the implementations on one shared Windows 11 machine with 12 logical CPUs, Python 3.12.14 and one numerical thread. One warmup preceded five measured rounds. For this comparison both installations used the same 1.29.0 client. The release installation also underwent separate tests with SDK 2.4.0. Values below are medians in milliseconds. “Build” measures certificate construction and “review” uses a fresh reviewer. The measured intervals exclude interpreter startup. The raw rounds separate encoding, same-process review and MCP calls. The two proof formats carry different obligations. RE2 runs a Lean child for B11.

RE2 returned 13 matching decisions, two strictly tighter bounds and two open results. Independent review rejected 60 RE2 mutations and the client rejected 44 substitutions. The external reviewer rejected 44. These are counts of distinct controls in the designated round. **Checked** includes a verified negative answer. **Offline** means the proof exceeded the standard online replay budget and the independent offline review ran. A dash indicates no proof review was available.

| Question | RE2 result | Delivery | Peer build | Peer review | RE2 build | RE2 review | RE2 proof bytes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| B07-product-0 | met | Checked | 101.21 | 21.89 | 309.63 | 80.16 | 6,915 |
| B07-product-1 | met | Checked | 5.38 | 12.97 | 270.98 | 40.96 | 6,915 |
| B07-product-2 | unmet | Checked | 4.37 | 13.60 | 265.49 | 44.09 | 6,921 |
| B07-product-3 | met | Checked | 3.78 | 13.12 | 264.19 | 50.85 | 6,915 |
| B07-sum-0 | met | Checked | 4.44 | 14.78 | 286.76 | 46.05 | 6,990 |
| B07-sum-1 | met | Checked | 3.88 | 14.91 | 297.23 | 42.76 | 6,990 |
| B07-sum-2 | unmet | Checked | 5.77 | 14.52 | 311.80 | 48.13 | 6,996 |
| B07-sum-3 | unmet | Checked | 4.66 | 13.05 | 325.31 | 45.28 | 6,992 |
| B11-default | tighter | Checked | 301.54 | 10.39 | 2,548.45 | 1,855.93 | 12,500 |
| B11-later | tighter | Checked | 32.14 | 8.02 | 669.00 | 144.98 | 12,502 |
| B11-missing | open | Open | 4.04 | 0.05 | 42.81 | — | — |
| C06-default | met | Offline | 66.01 | 73.38 | 1,312.23 | 256.35 | 28,862 |
| C06-left | unmet | Checked | 7.52 | 17.56 | 990.23 | 129.46 | 25,942 |
| C06-no-hit | open | Open | 0.05 | 0.06 | 77.64 | — | — |
| C06-right | unmet | Offline | 34.45 | 65.51 | 1,284.16 | 245.33 | 28,841 |
| C06-split | met | Offline | 4,066.27 | 4,076.23 | 22,569.55 | 8,047.13 | 55,726 |
| C06-upgrade | unmet | Offline | 76.02 | 75.89 | 1,356.59 | 257.79 | 28,862 |

B07 compares a support condition and an energy condition on the **same** parameter pair. B11 without an envelope cannot certify a uniform tail. For the empty C06 search the peer supplied a verified no-hit result while RE2 left the joint objective open. The C06 upgrade requested stronger certification than a synthetic source permits. A verified computational result can therefore have an unmet objective. These distinctions matter when comparing success counts.

### B11 and the uniform tail

The original sufficient upper bound is `1/72`. The peer chose signs attaining every termwise maximum, summed indices 8 through 63 exactly and bounded the rest. [RE2](samples/semantic/compositions.json) retains that calculation. It also bounds the feedback after index 63 using the monotone lag majorant in the [derivation](README.md#external-software). The independent reviewer expands the ancestry of the prefix. The default upper is **0.00781419402954**. That is **43.737803%** below the original sufficient bound. The interval width is about **1.09322 × 10⁻⁵⁵**. The peer and RE2 values agree at the displayed precision. Exact rational comparison distinguishes the two enclosures.

The [regression test](../../../companions/solver/tests/test_lag_tail.py) checks the prefix, two peer bounds, 864 parameter combinations and 256 sign patterns. A weighted estimate alone cannot establish unqualified convergence of every sequence.

### C06 and the Green horizon

[All RE2 levels](samples/semantic/projected.json) · [Independent sweep](samples/hosted/peer/sweep.json) · [Projection derivation](../../../research/alpha13-comparisons/c06/GREEN.md)

For each level 5 through 28 the projected residual, extra energy and quotient bound match at the peer’s grid of 10⁻¹². RE2’s finer full and positive energy intervals lie inside the respective peer intervals. The table gives upper endpoints rounded **outward** to the common grid. The spectral input here is synthetic.

| Level | K | Events | Full | Positive part | Extra | Quotient |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 108 | 42 | 0.107901518204 | 0.107901518204 | 0.495410464037 | 1.390489555118 |
| 8 | 300 | 117 | 0.046126658833 | 0.046126658833 | 0.204946364620 | 0.969204054663 |
| 12 | 611 | 298 | 0.021485936831 | 0.021485936831 | 0.085966711454 | 0.664979861503 |
| 16 | 946 | 604 | 0.012505307044 | 0.012505307044 | 0.043717521950 | 0.495575515638 |
| 20 | 1,289 | 1,056 | 0.008248889370 | 0.008248889370 | 0.025422932212 | 0.392466754503 |
| 24 | 1,633 | 1,690 | 0.005712065611 | 0.005712065611 | 0.016433277734 | 0.322577436110 |
| 28 | 1,973 | 2,526 | 0.004381728564 | 0.004381525359 | 0.010989153208 | 0.271897180877 |

Level 28 requires **0.010989153208** beyond the original full energy of **0.004381728564**. Replacing the full energy with the positive part and regenerating all dependent outputs would lower the quoted quotient to **0.271895422357**. The reviewers reject this substitution. The valid quotient is **0.271897180877**.

At level 5 the [shared layout](../../../companions/solver/tests/calculus_shared_window.py) uses 16 nodes and 84,169 replay units plus 411 structural units. The same calculation with separate providers takes 32 nodes and 279,817 plus 961 units. Both conclusions and negative controls agree. This lets the smaller proof fit an online allowance of 100,000 units. The level-8 default and level-28 split still need offline review, at 218,469 and 5,993,578 replay units before structural charges.

## Canonical level 307

[Source](samples/window/source.json) · [Block replay](samples/window/replay.json) · [Finite objective](samples/window/finite_action.json) · [Stronger objective](samples/window/complete_spectral_positivity.json)

The arithmetic window uses `Y = 94,249`, `X = 28,934,443` and `K = 17,211`. The independent computation covers 1,787,533 cells. Its full energy upper is 0.000453854788437, its positive-part upper is 0.000308107756579 and its Green quotient upper is approximately 0.193981175713 rounded upward. This satisfies the requested 97/500 threshold.

The separate canonical source has 9,195 prime powers including the endpoint and accounts for 158,255,145 positive-mode and event pairs. The finite action verified 34,423 coordinates in 135 ordered blocks, with 174,153,162 work units and 42,597,831 bytes of block evidence. The maximum coordinate radius is below 1.19 × 10⁻²⁰. The complete proof digest is `5a791f902243854902cf3524b7f9fdb3a78f7c58b7ba8f78c6f344ed5ed84831`. Serialization as one proof uses 42,435,100 bytes. Both reviews retain the open obligation `complete_physical_slices`. The stronger objective is explicitly unmet.

Elapsed times below come from one full campaign on a shared Windows host. The last two rows each include a fresh calculation. They cannot be added to the earlier phases as incremental costs. Memory comes from sampling summed resident sets across each process tree. Shared pages may appear twice and short peaks can be missed.

| Phase | Elapsed s | Sampled peak MiB | Samples |
| --- | ---: | ---: | ---: |
| [Source and action](samples/window/source-usage.json) | 28.0 | 202.11 | 523 |
| [Block export](samples/window/export-usage.json) | 4.7 | 185.73 | 86 |
| [Independent block replay](samples/window/replay-usage.json) | 421.9 | 150.67 | 7,892 |
| [Arithmetic window](samples/window/window-build-usage.json) | 43.5 | 35.17 | 822 |
| [Joined finite objective](samples/window/finite_action-usage.json) | 458.5 | 226.56 | 8,620 |
| [Joined positivity request](samples/window/complete_spectral_positivity-usage.json) | 399.7 | 222.07 | 7,547 |

## Synthetic action

[Timing and coordinate checks](samples/structured/summary.json) · [Heap counter](samples/structured/heap.json) · [Reference hashes](../../../qa/calculus/secant.json)

This separate polynomial control uses 128 fractional bits, a centered integer grid and two padded products. Every row matched a power-sum oracle. The checker also ran exact dense sums at 257 and 1,025 and rejected reversed kernel orientation. Each size has one cold action, 20 measured warm actions and a separately timed independent recomputation. The p95 is the nineteenth ordered warm timing. The counter measures successful requests from the Rust allocator in a separate executable. Live heap excludes pre-built input vectors. RSS measures the timed process.

| Rows | Cold ms | Warm p50 ms | Warm p95 ms | Recompute ms | RSS MiB | Live heap MiB | Work | Max width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 257 | 2.26 | 2.25 | 2.61 | 13.89 | 5.74 | 0.11 | 30,840 | 1.11e-28 |
| 1,025 | 14.61 | 13.60 | 14.87 | 111.96 | 6.73 | 0.49 | 172,200 | 2.75e-26 |
| 4,097 | 88.94 | 85.08 | 95.30 | 820.67 | 9.64 | 2.01 | 803,012 | 7.02e-24 |
| 34,423 | 1,800.55 | 1,707.46 | 1,894.56 | 21,252.36 | 36.96 | 17.88 | 9,363,056 | 3.49e-20 |

The largest isolated action made 2,892,375 allocations and 62,022 reallocations. It requested 1,450,891,570 bytes cumulatively, including each new reallocation size. The largest single request was 5,163,346 bytes. The peak additional live heap was 18,749,760 bytes. The two allocation runs were byte-identical. The canonical source and this synthetic example have different coefficients and costs.

### Centered operator recheck

The implementation limit increased from 40,000 to 42,001 coordinates to cover the full centered basis. The [first repeat](samples/centered/initial.json) ran alongside other tests. All four warm medians rose by more than 15% relative to the table above, so we rebuilt both versions and repeated the same panel twice on the same machine, reversing their order. Each cell below contains the median of 20 warm actions in milliseconds.

| Rows | First repeat | A [prior](samples/centered/a-prior.json) | A [revised](samples/centered/a-revised.json) | B [revised](samples/centered/b-revised.json) | B [prior](samples/centered/b-prior.json) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 257 | 3.45 | 3.23 | 1.88 | 2.00 | 2.10 |
| 1,025 | 18.07 | 17.88 | 12.63 | 15.10 | 15.02 |
| 4,097 | 131.76 | 115.72 | 110.65 | 95.41 | 103.68 |
| 34,423 | 2,679.08 | 2,912.05 | 2,201.38 | 2,075.91 | 1,858.13 |

At 34,423 coordinates the change was −24.4% in A and +11.7% in B. Both the size and direction varied with run order and load. These measurements do not establish a speedup or a repeatable slowdown. Every size retained its row digest, precision, maximum width, proof size, storage and work. The [new allocation probe](samples/centered/heap.json) matched the [earlier counts](samples/structured/heap.json) at every size. The [operator boundary controls](REVIEW.md) exercise the larger dimensions separately.

## Installed MCP and earlier workloads

The [interface campaign](samples/interfaces/run.json) completed **18,795 distinct observations**. It joined 18,268 wire observations to 527 additional handoffs, registry, workflow and offline observations. The [summary](samples/interfaces/summary.json) records 4,879 exchanges in each of four transport and protocol combinations, including setup and support traffic. Typed negative outcomes include 296 certificate rejections, 1,260 invalid inputs and 72 resource limits. A correct refusal counts as a passed control.

The [separate inventory](samples/compatibility/installed.json) found 160 tools across 280 profile memberships, 310 direct or optional choices, 62 nested or repeated choices and no generic output schemas. The [seven profile listings](samples/installed/listing-guide.md) record tool counts and prompt names. The [updated 533-file wheel](samples/revised-wheel/inventory.json) added private compiler diagnostics without changing the tool inventory, client schemas or provider identities. The full profile lists 157 tools. Its [typed reply](samples/installed/listing-typed.json) takes 518,449 bytes against 233,269 for an [unconstrained control](samples/installed/listing-unconstrained.json). The additional 285,180 bytes buy machine-readable outcomes, recovery fields and rejection of malformed results. Clients can request a smaller profile.

### Same inputs on Alpha 12 and Alpha 13

[Paired Linux job](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52742642996) · [First panel](samples/linux-pairs/pair-1.json) · [Repeat](samples/linux-pairs/pair-2.json) · [Alternating driver](paired_installs.py)

The baseline is `312cd70c`. The measured candidate is `1adb7b54`. The driver paired each installed wheel with its own native provider and ran four workloads through three routes on the same host. Each pass contains 5 rounds × 12 routes × 2 releases. Order alternates across the panel. Every request size, response size, worker call count, proposal count, replay count and expanded proof digest matched the control.

The times below are isolated-worker medians in milliseconds. “Calls” counts worker calls per workload. The last columns use the repeated Linux run. The two Linux passes share a runner and the same dependency versions.

| Workload | Route | 12 first | 13 first | 12 repeat | 13 repeat | Calls | Reply B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| two distinct | separate | 1,202.4 | 1,219.7 | 1,204.2 | 1,221.0 | 8 | 23,816 |
| two distinct | batch | 168.6 | 170.7 | 169.4 | 173.8 | 1 | 24,657 |
| two distinct | select candidates | 159.0 | 159.7 | 157.9 | 163.4 | 1 | 5,765 |
| eight distinct | separate | 1,203.1 | 1,217.4 | 1,203.3 | 1,220.3 | 8 | 23,898 |
| eight distinct | batch | 192.5 | 194.4 | 193.2 | 194.2 | 1 | 24,739 |
| eight distinct | select candidates | 167.4 | 179.3 | 177.0 | 180.0 | 1 | 20,533 |
| wide rationals | separate | 1,188.6 | 1,205.4 | 1,185.6 | 1,199.7 | 8 | 4,828 |
| wide rationals | batch | 178.5 | 181.2 | 179.8 | 180.1 | 1 | 5,669 |
| wide rationals | select candidates | 152.5 | 154.3 | 151.3 | 153.1 | 1 | 1,456 |
| blocks 24 | separate | 4,072.9 | 4,133.4 | 4,070.1 | 4,120.8 | 24 | 402,120 |
| blocks 24 | batch | 997.2 | 1,004.7 | 998.6 | 1,002.6 | 3 | 404,643 |
| blocks 24 | block window | 933.7 | 945.7 | 938.0 | 972.4 | 3 | 293,105 |

The review threshold is a median increase greater than 15% repeated on the same host. Only `eight_distinct/select_candidates` in the warm handler crossed it in the first Linux panel, from 27.72 to 36.98 ms. The repeat was 27.99 to 29.21 ms. No timing or memory increase crossed it twice on that runner. Across the 12 routes, the median of the isolated-worker ratios was 1.012 on the first pass and 1.013 on the repeat. For both controller and largest-child memory, the median of the 12 ratios changed by less than 1%. A narrow ratio is not a guarantee of future performance.

The [first paired Windows run](samples/windows-pairs/pair-1.json) used a shared workstation during other builds. It flagged four timing differences for the eight-distinct workload. The [repeat](samples/windows-pairs/pair-2.json) flagged five. Only the eight separate warm calls crossed 15% twice. The median rose from 445 to 599 ms and from 452 to 545 ms. The two median paired ratios were smaller, 1.110 and 1.087. The [24-pair follow-up](samples/windows-pairs/profile.json) compared the same eight requests in two loaded interpreters. Its medians were 487 and 510 ms, with 208 and 210 ms spent in the native calls. The extra time was mainly on the Python side. Windows lacks the Linux per-child RSS counters in this particular driver. Do not compare cold starts between the two machines.

### Linux repeat on the assembled checkout

[Run 52759510382](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52759510382) tested [1303772](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/1303772f6a00354ecd8839708681c8974f7b1d2b). Each panel ran the same twelve routes on Alpha 12 and Alpha 13 in five alternating rounds. All 240 observations matched the expected response fields. The table shows medians in milliseconds. “Change” compares the two medians in that panel.

| Operation and timed boundary | Panel | Alpha 12 | Alpha 13 | Change |
| --- | --- | ---: | ---: | ---: |
| Eight distinct requests, separate warm handlers | [First](samples/linux-repeat/pair-1.json) | 87.94 | 50.99 | −42.0% |
| Eight distinct requests, separate warm handlers | [Repeat](samples/linux-repeat/pair-2.json) | 87.04 | 50.83 | −41.6% |
| Wide rationals, native batch | First | 24.76 | 28.95 | +16.9% |
| Wide rationals, native batch | Repeat | 26.10 | 28.71 | +10.0% |

Only the first native batch crossed the 15% threshold. The median of its five within-round ratios was 1.095 on the first run and 1.098 on the repeat. A performance claim about that batch should include the slowdown. The warm-handler improvement is specific to the eight distinct requests on this host.

The [file comparison](samples/linux-repeat/join.json) pairs 71 files across six study groups with [run 52734060553](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52734060553). All 17 peer outcomes agree with the first study. The 24-level Green sweep is byte-identical. The historical wide panel gave geometric speed ratios of 1.115 and 1.209 across runs. Those ratios concern the original alpha.2 manifests. The [replay guide](README.md#supplementary-linux-runs) explains which results depend on historical engines.

### Finite checker startup

Profiling isolated repeated imports of the research planner on the finite shtuka path. The revised handler loads the same checker directly inside its existing batch boundary. Each of the two [matched](samples/handler/control-first.json) [controls](samples/handler/optimized-first.json) used one warm-up, 24 alternating pairs and one separate profile. Both 0.11.0 wheels used the same compiler output, catalogue, input and response bytes. Their only changed payload file was `shtuka.py`. In the second control the new handler is in the `a12` slot to reverse order.

All times are medians for eight different calls inside a loaded interpreter, in milliseconds. “Outside native” subtracts each invocation's native call time before taking the median.

| 0.11.0 pair | Control | Revised | Native before | Native after | Outside native before | Outside native after | Time saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| control-first | 570.95 | 335.26 | 229.80 | 236.37 | 334.35 | 94.71 | 41.3% |
| optimized-first | 576.03 | 331.81 | 236.48 | 238.41 | 342.82 | 95.85 | 42.4% |

The [Linux retest](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52750801213) compares the optimized build against **Alpha 12**, a different comparison from the matched 0.11.0 experiment above. Each panel reran 120 measurements. All proof identities and request counts agreed. Neither panel crossed the 15% review threshold on any of the twelve routes.

| Panel | Eight separate calls | Alpha 12 ms | Alpha 13 ms | 13 / 12 |
| --- | --- | ---: | ---: | ---: |
| [Linux 1](samples/linux-retest/pair-1.json) | warm handler | 101.89 | 56.90 | 0.558 |
| [Linux 1](samples/linux-retest/pair-1.json) | isolated worker | 1305.21 | 1190.28 | 0.912 |
| [Linux 2](samples/linux-retest/pair-2.json) | warm handler | 103.71 | 57.74 | 0.557 |
| [Linux 2](samples/linux-retest/pair-2.json) | isolated worker | 1257.48 | 1174.49 | 0.934 |

The [first Windows retest](samples/windows-retest/pair-1.json) and [repeat](samples/windows-retest/pair-2.json) also used Alpha 12 as the baseline. For eight separate calls their warm-handler medians fell from 591.69 to 380.53 ms and from 526.44 to 339.59 ms. One check-only median was higher by more than 15% in the first panel and two others were higher in the repeat. None crossed the threshold on the same task twice. The [thirteen installed panels](samples/installed-retest/index.json) and [seven profile listings](samples/installed-retest/listing-guide.md) were also repeated on `a70e07e3`.

### Workers, search and batching

The [thirteen installed panels](samples/installed/index.json) also include raw stages, checks, [retrieval](samples/installed/retrieval.json), [finite shtukas](samples/installed/shtuka.json), [integrated tasks](samples/installed/integrated.json) and recorded provider identities on Windows. Some inherited formats include a field named p95 for short runs. Use only the median for those panels. This report reserves p95 for 20 or more measured values.

| Panel | Observation | Interpretation |
| --- | --- | --- |
| [Exact arithmetic](samples/installed/checked_batches.json) | 877.48 ms for one call, 6.95 ms per item at 128 | Batching amortized Python worker startup. |
| [Goal solve](samples/installed/goal_batches.json) | 863.97 ms for one, 920.13 ms for an eight-item maximum batch | One isolated call can carry eight independent goals. |
| [Repeated finite candidates](samples/installed/shtuka.json) | 6,549.13 ms separate, 861.14 ms batched, 832.18 ms selected | Eight requests used two distinct candidates. Selection returned 5,758 bytes. |
| [Solver holdout](samples/installed/holdout.json) | 45/72 adaptive, 36/72 direct, no regressions | Nine extra decisions required 12 more attempts and 9,308 more proof bytes. |
| [Recurrences](samples/installed/recurrence.json) | Direct and planned routes both solved 50/50 | The direct route is still useful at this budget. |
| [Recurrence batches](samples/installed/recurrence_batch.json) | 5.597 s direct, 5.731 s automatic batch, 5.706 s transfer-first batch | Medians include replay on the same 50 targets. |
| [Startup](samples/installed/stages.json) | 124 ms for Python, 1,080 ms for a cold service, 2,088 ms with SciPy optimize | Startup, imports and calculation are distinct costs. |

### Causal search

The [original direct sums](samples/causal/original.json), [projection stage](samples/causal/projection.json) and [full direct-sum replay](samples/semantic/direct-sum.json) have identical request hashes. Each arm has 120 cases. An obstruction is a checked negative result about the requested target. It does not assert an invertible contraction.

| Route and stage | Positive | Obstructed | Open |
| --- | ---: | ---: | ---: |
| Automatic, Alpha 12 | 6 | 18 | 96 |
| Supplied, Alpha 12 | 6 | 90 | 24 |
| Either, after one-way projection | 6 | 90 | 24 |
| Either, after nonseparation | 6 | 114 | 0 |

The final 24 in each arm have a class in every filtration step and a functional detecting a nonzero image. The test rejected 1,056 mutations. A divisibility test reduced automatic attempts from 744 to 600 and construction work from 11,019,688 to 6,492,760. Every proof hash agreed [before the optimization](samples/causal/before-optimization.json) and after it. The generic Lean lemma and these computational instance checks have different scopes.

## Other reruns

The [hosted experiment](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52734060553) covers the POSIX campaigns and archived engines. See the [host and method descriptions](README.md#supplementary-linux-runs) for which source each command uses. Historical and fresh results are separate.

| Workload | Outcome and evidence |
| --- | --- |
| [Rust baseline](samples/alpha12/math.json) · [Windows](samples/rust/math.json) · [Linux](samples/hosted/math/math.json) | 30 batches per system across ten mathematical cases. The result fields and caller workspaces agreed. The two new P24 runs also agreed on the exact outputs across five trials. |
| [Native APIs](samples/hosted/native/native.json) · [Windows](samples/rust/native.json) · [Prior](samples/alpha12/native.json) | 22 calls or policies, five trials each. Retained reduction experiments include 16 alternating pairs. |
| [Rank grid](samples/rust/rank.json) · [Linear](samples/rust/linear.json) · [Complex consumers](samples/rust/consumers.json) · [Lattices](samples/rust/lattice.txt) | Five rank, linear and consumer runs, plus the lattice sweep. The small timing files retain test outcomes and omit local build paths. |
| [Finite tower study](samples/hosted/native/shtuka.json) · [Affine support](samples/hosted/native/affine.json) · [Analysis](samples/hosted/native/analysis.json) | Separate construction, replay, work and memory measurements. The paired analytic build ratio was 1.00048 and all 36 altered cases were rejected. |
| [Research planner](samples/hosted/native/research.json) · [Windows routes](samples/research/routes.json) | Six workloads with 16 paired observations each. Four were comparable. The interior-filter and work-limit controls stay outside timing ratios. No planner change follows from this panel. |
| [Fresh models](samples/hosted/fresh/) | Four orders of the same 1,400 models, including 400 previously unseen laws. Screening alone verified 909/1,000 plus 140/200 and 122/200. Screening with fallback, the full-width method and Berlekamp–Massey each verified all 1,400 in every rotation. |
| [Archived recurrence](samples/hosted/historical/) · [Structure](samples/hosted/structure/) | The earlier recurrence engine and three alpha.2 manifests ran against their historical dependencies. These checks cover earlier claims and archives. They do not measure Alpha 13 throughput. |
| [Archived development](samples/archives/development.json) · [Holdout](samples/archives/holdout.json) | Each producer-free replay gave 72 proved, 24 refuted, 24 open and 384 rejected mutations. The two archives contained 192 unique proof identities. |
| [Zeta windows](samples/zeta/cases.jsonl) · [Resources](samples/zeta/usage.json) | 1,698 window samples and 126,705 signed pairs, with prefix moments through n = 7. |
| [Arb](samples/analytic/arb.json) · [Euler grid](samples/analytic/grid.json) · [Reduced cutoffs](samples/analytic/cutoffs.json) | 612 enclosures and 14 typed refusals. The repaired step retained 15,371 grid results and recovered one. It reported 3,833 terminal range refusals and 2,205 ramp controls. Exhaustive cutoff replay counted 1,195,020 fitting results and 301,085 explicit range refusals. |

## Concurrent clients

The [dispatch test](../../../companions/mcp/tests/benchmark_queue.py) used two working slots, with zero or two optional waiting slots. Every cell ran three copies of the same task set. This Windows series used `1127cd6f` during other local work, before the import optimization. It measures the scheduling policy and cannot predict dedicated-server capacity.

Across 50 cells, the service completed 3,120 ordinary requests and rejected all 16 altered bundles. There were 980 additional `BUSY` replies, no worker signals, no timeout and no lost requests. Every retry followed a busy response. The [row index](samples/queue/index.json) contains the original report digest and links each observation to a complete list of first attempts, retries, proof digests and sampled process peaks. [Verification](verify_results.py) reassembles the original report byte for byte.

Both numbers in a pair are **immediate admission / two waiting slots**. Elapsed time covers the full set. The per-request p95 includes retries, and peak RSS sums the server and its children at a 25 ms sampling interval. A sample can miss a shorter peak. The rightmost figures give the longest admission delay. Each row links to both sets of attempts.

| Input | Clients | Items / calls | Busy replies | Elapsed s | p95 s | Peak MiB | Max wait s | Attempts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| arithmetic | 1 | 72 / 72 | 0 / 0 | 49.91 / 51.13 | 0.76 / 0.81 | 83.59 / 84.02 | 0.00 / 0.00 | [off](samples/queue/00-arithmetic-separate-1-0.json) / [on](samples/queue/01-arithmetic-separate-1-2.json) |
| arithmetic | 2 | 72 / 72 | 0 / 0 | 28.33 / 26.55 | 0.84 / 0.78 | 116.91 / 117.66 | 0.00 / 0.00 | [off](samples/queue/02-arithmetic-separate-2-0.json) / [on](samples/queue/03-arithmetic-separate-2-2.json) |
| arithmetic | 4 | 72 / 72 | 36 / 0 | 26.73 / 28.63 | 1.56 / 1.70 | 118.07 / 118.45 | 0.00 / 0.87 | [off](samples/queue/04-arithmetic-separate-4-0.json) / [on](samples/queue/05-arithmetic-separate-4-2.json) |
| arithmetic | 8 | 72 / 72 | 108 / 36 | 27.22 / 27.53 | 3.34 / 3.16 | 119.11 / 117.67 | 0.00 / 0.89 | [off](samples/queue/06-arithmetic-separate-8-0.json) / [on](samples/queue/07-arithmetic-separate-8-2.json) |
| blocks · separate | 1 | 216 / 216 | 0 / 0 | 178.55 / 163.04 | 0.93 / 0.95 | 120.93 / 147.71 | 0.00 / 0.00 | [off](samples/queue/08-blocks-separate-1-0.json) / [on](samples/queue/09-blocks-separate-1-2.json) |
| blocks · separate | 2 | 216 / 216 | 0 / 0 | 84.11 / 90.71 | 0.84 / 0.96 | 188.83 / 190.94 | 0.00 / 0.00 | [off](samples/queue/10-blocks-separate-2-0.json) / [on](samples/queue/11-blocks-separate-2-2.json) |
| blocks · separate | 4 | 216 / 216 | 108 / 0 | 79.26 / 75.11 | 1.78 / 1.51 | 190.83 / 190.64 | 0.00 / 0.84 | [off](samples/queue/12-blocks-separate-4-0.json) / [on](samples/queue/13-blocks-separate-4-2.json) |
| blocks · separate | 8 | 216 / 216 | 324 / 108 | 76.67 / 78.41 | 3.00 / 3.07 | 194.00 / 192.86 | 0.00 / 1.04 | [off](samples/queue/14-blocks-separate-8-0.json) / [on](samples/queue/15-blocks-separate-8-2.json) |
| blocks · batch | 1 | 216 / 27 | 0 / 0 | 25.67 / 27.02 | 1.07 / 1.24 | 150.82 / 155.37 | 0.00 / 0.00 | [off](samples/queue/16-blocks-batch-1-0.json) / [on](samples/queue/17-blocks-batch-1-2.json) |
| blocks · batch | 2 | 216 / 27 | 0 / 0 | 15.35 / 14.90 | 1.24 / 1.11 | 195.89 / 197.61 | 0.00 / 0.00 | [off](samples/queue/18-blocks-batch-2-0.json) / [on](samples/queue/19-blocks-batch-2-2.json) |
| blocks · batch | 4 | 216 / 27 | 13 / 0 | 14.72 / 15.48 | 2.26 / 2.36 | 196.91 / 196.40 | 0.00 / 1.21 | [off](samples/queue/20-blocks-batch-4-0.json) / [on](samples/queue/21-blocks-batch-4-2.json) |
| blocks · batch | 8 | 216 / 27 | 37 / 12 | 15.35 / 15.44 | 4.65 / 4.45 | 196.46 / 197.96 | 0.00 / 1.16 | [off](samples/queue/22-blocks-batch-8-0.json) / [on](samples/queue/23-blocks-batch-8-2.json) |
| blocks · block window | 1 | 216 / 27 | 0 / 0 | 22.24 / 21.92 | 0.96 / 0.94 | 148.92 / 152.61 | 0.00 / 0.00 | [off](samples/queue/24-blocks-block_window-1-0.json) / [on](samples/queue/25-blocks-block_window-1-2.json) |
| blocks · block window | 2 | 216 / 27 | 0 / 0 | 12.83 / 12.63 | 0.99 / 0.95 | 195.34 / 197.14 | 0.00 / 0.00 | [off](samples/queue/26-blocks-block_window-2-0.json) / [on](samples/queue/27-blocks-block_window-2-2.json) |
| blocks · block window | 4 | 216 / 27 | 13 / 0 | 13.11 / 12.71 | 1.99 / 1.87 | 193.44 / 195.10 | 0.00 / 0.94 | [off](samples/queue/28-blocks-block_window-4-0.json) / [on](samples/queue/29-blocks-block_window-4-2.json) |
| blocks · block window | 8 | 216 / 27 | 37 / 12 | 13.04 / 14.17 | 3.86 / 4.20 | 193.88 / 196.39 | 0.00 / 1.14 | [off](samples/queue/30-blocks-block_window-8-0.json) / [on](samples/queue/31-blocks-block_window-8-2.json) |
| formal tower | 1 | 24 / 24 | 0 / 0 | 685.42 / 729.68 | 34.48 / 36.65 | 416.74 / 416.70 | 0.00 / 0.00 | [off](samples/queue/32-formal-compressed_tower-1-0.json) / [on](samples/queue/33-formal-compressed_tower-1-2.json) |
| formal tower | 2 | 24 / 24 | 0 / 0 | 432.83 / 377.62 | 43.39 / 37.69 | 723.30 / 725.05 | 0.00 / 0.00 | [off](samples/queue/34-formal-compressed_tower-2-0.json) / [on](samples/queue/35-formal-compressed_tower-2-2.json) |
| formal tower | 4 | 24 / 24 | 12 / 0 | 366.80 / 345.51 | 65.81 / 62.02 | 726.93 / 729.06 | 0.00 / 29.96 | [off](samples/queue/36-formal-compressed_tower-4-0.json) / [on](samples/queue/37-formal-compressed_tower-4-2.json) |
| formal tower | 8 | 24 / 24 | 36 / 12 | 369.68 / 441.30 | 155.24 / 160.75 | 722.34 / 723.34 | 0.00 / 42.27 | [off](samples/queue/38-formal-compressed_tower-8-0.json) / [on](samples/queue/39-formal-compressed_tower-8-2.json) |
| recurrence | 1 | 24 / 24 | 0 / 0 | 50.44 / 60.95 | 2.53 / 2.85 | 304.52 / 304.51 | 0.00 / 0.00 | [off](samples/queue/42-recurrence-direct-1-0.json) / [on](samples/queue/43-recurrence-direct-1-2.json) |
| recurrence | 2 | 24 / 24 | 0 / 0 | 35.64 / 32.93 | 3.15 / 2.98 | 492.89 / 492.54 | 0.00 / 0.00 | [off](samples/queue/44-recurrence-direct-2-0.json) / [on](samples/queue/45-recurrence-direct-2-2.json) |
| recurrence | 4 | 24 / 24 | 12 / 0 | 33.33 / 31.27 | 5.77 / 5.76 | 486.58 / 501.07 | 0.00 / 2.97 | [off](samples/queue/46-recurrence-direct-4-0.json) / [on](samples/queue/47-recurrence-direct-4-2.json) |
| recurrence | 8 | 24 / 24 | 36 / 12 | 25.87 / 26.63 | 9.01 / 9.83 | 500.26 / 496.54 | 0.00 / 2.69 | [off](samples/queue/48-recurrence-direct-8-0.json) / [on](samples/queue/49-recurrence-direct-8-2.json) |

At eight clients the two waiting slots cut formal busy replies from 36 to 12, while elapsed time rose from 369.68 to 441.30 seconds. On the same task set the optional queue can reduce client retries and still increase latency. Keep the default for callers with independent scheduling. For related block requests compare the shared window first. It returns the same 216 expanded items in 27 calls, avoiding 189 launches relative to individual dispatch.

The rejection controls used [immediate admission](samples/queue/40-mutation-compressed_tower-8-0.json) and [two waiting slots](samples/queue/41-mutation-compressed_tower-8-2.json). Each cell sent eight damaged proofs. None became a positive result on retry.

## Evidence boundaries

The [480-case journal](samples/semantic/semantic.json) includes 160 replay matches, 80 accurately unmet objectives, 80 rejected proofs, 80 resource limits, 52 unsupported inputs, 18 refusals of stronger claims, five missing-premise outcomes and five singular or unresolved cases. All matched the plan. These counts describe the behavior of the reviewer. They do not turn refusals or conditional conclusions into mathematical successes.

The [70-route end-to-end file](samples/compatibility/end-to-end.jsonl) contains 350 observations. Separate controls cover the [18 workflow sessions](samples/compatibility/sessions.json), [Lean selectors](samples/compatibility/lean.json), [journaled variant trials](samples/semantic/variants.jsonl) and [composition trials](samples/semantic/compositions.jsonl). Run the [reproduction commands](README.md) to check proof construction and independent replay. The [integrity check](verify_results.py) verifies the recorded data and recomputes comparisons without invoking the solvers.
