# Transfer a recurrence and keep a direct fallback

Use `native_plan_recurrence` in the `laws` or `full` MCP profile with the [native bridge](README.md) installed. It looks for the **minimal monic integer recurrence of one specified initial state**. The caller supplies the target matrix, output and initial state. The saved source contributes a search idea. All accepted answers are checked on the target model for every shift.

## Hand a method to another researcher

Start with the argument below. All numbers in matrices, vectors and taps are canonical integer strings. The source ID is a provenance label. Keep a stable ID such as a study revision and row identifier.

```json
{
  "target": {
    "matrix": [["2", "0"], ["0", "3"]],
    "initial": ["1", "1"],
    "output": ["1", "1"]
  },
  "degree_cap": 2,
  "count": 3,
  "fit_budget": 4,
  "compare": true,
  "source": {
    "id": "doubling",
    "model": {"matrix": [["2"]], "initial": ["1"], "output": ["1"]},
    "taps": ["-2", "1"],
    "transform": "filter"
  }
}
```

The three observations are 2, 5 and 13. Filtering with the source gives 1 and 3. The residual fit proposes tripling. Multiplying the factors gives ascending monic taps `["6","-5","1"]`. The independent model checks establish the law and its minimality. Direct fitting on three samples reaches degree one and remains open. Here `comparison.outcome` is `planner_only`.

1. Retain the original target question separately. Confirm `goal` matches it and send `{"nodes":[result.node]}` to `case_replay`, substituting the returned node object. Require `objectives.complete` and the expected initial-state scope. The node records the precise recurrence and asks for an independent minimality check. Anyone can replay the node with the base installation.
2. Save `handoff`. On the next call omit `source`, pass the saved object as `handoff` and supply the new target. For a direct control omit both. Setting `compare` runs the control separately with equal additional limits. Inspect `attempts`, `selection`, `work` and `comparison.direct` to see which search paid off.
3. For a failure example set `count` to 8, `fit_budget` to 5 and change only the target initial state to `["0","1"]`. The old product law remains valid but ceases to be minimal. The planner discards it and checks the direct answer `["-3","1"]`. Save the new handoff. Repeating this altered question now tries the direct route first. Returning to the original initial state permits a fresh transfer.
4. An `open` answer includes the exact goal, attempts and a suggested next step. There is no certified node. A rejected candidate or exhausted search leaves the existence question undecided.

The handoff binds the source, native snapshot, transform, applicability criterion, coefficient convention, checker, fallback and recent misses. The digest detects edits. It conveys no authorship guarantee. The planner rebuilds the snapshot and verifies source minimality on each call. Misses only reorder searches for the same model, degree cap and sample count. Neither a forged history nor a source law can establish a target claim. Keep the latest handoff on the client. It contains at most eight recent transfer misses with complete models, trimmed oldest first until the entire handoff, including its digest, fits 180 KiB. Each source and target model is limited to 64 KiB.

### Move the checked result

Save the complete planner response and follow the [portable case instructions](../discovery/CASES.md#decide-what-the-calculation-must-establish). The [installed demonstration](tests/continuity_demo.py) creates an independent goal first, moves the archive, removes the original response, replays the law, retrieves the method and changes the initial state. The third attempt uses the recorded miss.

```bash
python -IB companions/mcp/tests/continuity_demo.py
```

With a second base-only installation, add `--reviewer /path/to/venv/bin/python`. Only the planning calls need the native executable.

## Plan a batch

Use `native_plan_recurrence_batch` when several targets share a method. Pass `targets` in the desired order. `degree_cap`, `count` and `fit_budget` apply **to each target**. This request reuses the filter above on two different initial states.

```json
{
  "targets": [
    {"matrix": [["2", "0"], ["0", "3"]], "initial": ["1", "1"], "output": ["1", "1"]},
    {"matrix": [["2", "0"], ["0", "3"]], "initial": ["0", "1"], "output": ["1", "1"]}
  ],
  "source": {
    "id": "doubling", "transform": "filter", "taps": ["-2", "1"],
    "model": {"matrix": [["2"]], "initial": ["1"], "output": ["1"]}
  },
  "degree_cap": 2, "count": 3, "fit_budget": 4, "compare": true
}
```

`target_count` and `verified_count` are both 2. In `results` the first law is `[6,-5,1]`, the second `[-3,1]`. Inspect `results[i].checked` and compare `results[i].goal` with the question you kept. Replay each successful node separately. The node ID `orbit` is local to one answer. A valid batch can contain both open and verified rows.

The batch verifies the source once and returns a single `handoff`. Each target uses the same input history. The planner collects new misses in request order after all searches. Each row has `work.source_checks=0`. The batch has `work.source_checks=1` with a source or handoff, otherwise 0. Other numerical counters sum across targets. `counts_exact` is true only when every row is exact. With `compare=true`, `comparison_work` totals the separate direct controls. Even duplicate targets get separate fits and replays. No cache of sources, attempts or answers survives the call.

Supply 1–64 targets with at most 16,384 matrix entries in total. Keep the worker request within 256 KiB and its complete response within 512 KiB. Invalid inputs, a rejected source or a failed independent replay fail the request. Split large batches if they exceed a bound. Every new request rechecks its source.

## Selection and cost

Single-target and batch requests default to `routing="auto"`. Use `routing="transfer_first"` to exercise the earlier transfer policy. Let d be the smaller of the target dimension and the degree cap. With at least 2d observations and d+1 candidate systems, automatic routing can scan all allowed degrees directly. It then defers a compatible transfer until a direct miss, provided the transfer also fits. On shorter prefixes it retains transfer first when affordable. Both modes respect exact-input miss history and protect the direct budget. An explicit `source` or `handoff` always incurs validation, even if the answer comes from the direct scan.

- `filter` tries a factor of the target minimal law. For triangular matrices, synthetic division by the diagonal factors rules out a source polynomial that cannot divide the characteristic polynomial. Passing this screen says nothing about whether those modes are active on the chosen orbit.
- `support` refits only the nonzero powers of a verified source law. The planner requires enough equations for a unique fit. It checks every candidate against the target, including minimality.
  For each source power j form the column of shifted observations starting at j. If all these columns are independent even on the observed prefix, no law with that support exists. If an earlier column depends on its predecessors over all n state-dimension shifts, the relation continues by Cayley–Hamilton. A lower-degree law exists and the proposed degree cannot be minimal. This second exclusion needs all n shifts. On a shorter prefix the planner can still attempt transfer. Both checks use bounded exact integer elimination. A limit leaves the test inconclusive.
- `hankel` scans degrees on the original samples. The planner reserves the direct arm's full affordable scan before trying transfer. An incompatible source, nonminimal law, failed candidate or open transfer cannot spend that reserve.
- A native arithmetic limit in direct search permits one separate bounded `rational` fit using [fit_recurrence and check_recurrence](src/encabulator_mcp/discovery.py) on the same prefix and model. This recovery requires dimension at most 24 and samples of at most 256 decimal digits. The result must be integral and within the original affordable degree range. The case checker replays the monic law and tests minimality independently.

`fit_budget` limits native candidate systems per arm to 1–130. This counts each attempted degree, including zero, or one system for a refit on prescribed powers. The direct reserve is the minimum of the budget and one plus the smallest of the degree cap, state dimension and half the sample count rounded down. `portable_fit_budget` is one per arm. `portable_fits` counts those recovery passes separately. `source_checks`, `target_checks` and `portable_checks` count model checks including the final independent check. `samples_requested` counts the requested prefix length for each attempted route. When a native overflow hides where execution stopped, `counts_exact=false` flags conservative upper bounds for systems and target checks. The separate `support_screens` and `screen_terms` counters record applicability checks and the lengths of their prefixes. The screen, direct fit and any wider recovery share one computed prefix per arm. The independent validity and minimality checks recompute observations from the model. Each worker loads the checker code once and retains no histories or verdicts across requests. Candidate systems have different sizes. These counters do not measure seconds or scalar operations.

## Retry an open goal

An open row may include `retry` with concrete `degree_cap`, `count` and `fit_budget` arguments for the **same goal**. These allow a complete direct scan through d, subject to arithmetic limits. After overflow the suggested prefix can be shorter to avoid unnecessary large terms. `retry_wider` raises the degree cap to the dimension. That changes the question. Use it only when the wider goal is acceptable and retain the new goal independently. No retry happens automatically. For a batch, retry only the open rows and group them by the desired limits.

The [seeded audit](tests/audit_recurrence.py) checks 240 small models against independent rational elimination. The [eight combinations of limits](../../verification/measurements/alpha9/samples/mcp.json) illustrate why one change can be insufficient. The restricted run solved 75. Raising the sample count alone solved 117 in total, raising the fit budget alone solved 95 and raising both solved 153. The suggested retries recovered the same 78 additional models at the original degree cap. The remaining 87 solved at the wider cap. These are finite controls on dimensions 1–5.

```sh
python -IB companions/mcp/tests/audit_recurrence.py --limits
```

## Paired check on archived targets

With the current MCP wheel installed and its native executable configured, run from the repository root.

```sh
python -IB companions/mcp/tests/recurrence_benchmark.py > paired.json
python -IB companions/mcp/tests/benchmark_recurrence_batch.py --repeats 4 > batches.json
python -IB -m unittest discover -s companions/mcp/tests -p test_recurrence_planner.py
```

The [benchmark](tests/recurrence_benchmark.py) fixes generation 08 source `9cdeeeb393ddcdd0a48b70b8` and tests its support on the 50 final models. The control removes the method. Each receives 32 terms, degree cap 16, 32 native systems and the same overflow recovery. The script alternates run order, checks every solved model against the reference after running both arms and independently replays each case. The JSON includes every attempt, costs, input archive digests, unresolved cases, wins and regressions. Timings include native subprocesses and verification. They exclude loading the archive and transport.

| Result on the archived panel | With support | Direct control |
| --- | ---: | ---: |
| Verified and minimal | 50 | 50 |
| Solved by support | 2 | 0 |
| Solved by direct Hankel fit | 28 | 30 |
| Solved by wide arithmetic recovery | 20 | 20 |
| Open | 0 | 0 |
| Source model checks | 50 | 0 |
| Sample terms requested by fitting attempts | 2,240 | 2,240 |
| Additional support screens | 24 | 0 |
| Candidate systems, including conservative upper bounds | 437 | 465 |

Both arms solved every target. The degree bound excluded 26 targets. On the other 24, the screen detected 16 independent supports and six lower-degree laws. Both remaining transfers succeeded. Before screening, the same planner attempted all 24 transfers and requested 2,944 terms across fitting attempts. Screening itself inspected 768 terms and the planner still paid for source checks. This known panel demonstrates recovery and makes the extra cost visible. It provides no evidence of a general speed advantage. The short-prefix control above isolates a case where reuse actually changes the answer available under the fitting rules.

The [pre-batching measurements](../../verification/measurements/2026-12-27/research/README.md) separate two questions. On this fixed panel, the planner took 2.20 s with support and 1.84 s without it, including independent case replay. The audit’s revision comparison times both routes together and stops before case replay. It measures the cost of the planner implementation across versions. It cannot tell you whether supplying a method helps.

The [batch comparison](tests/benchmark_recurrence_batch.py) runs the same panel in four rotating orders after a warmup. It requires the standalone and batched `transfer_first` reports to agree after moving source accounting and the handoff to the batch. All four arms verified and independently replayed 50/50 targets. The batch reduced source admissions from 50 to 1. Automatic routing ran zero support screens and used the same 30 direct fits and 20 recoveries as the control.

| Python 3.12.16, median of four 50-target runs | Search and checks | Including separate replay |
| --- | ---: | ---: |
| Standalone transfer | 1,760 ms | 2.998 s |
| Batched transfer | 1,359 ms | 2.650 s |
| Batched auto | 1,428 ms | 2.438 s |
| Standalone direct | 1,467 ms | 2.634 s |

The [four alpha.9 runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/mcp.json) exclude MCP transport. Batching saved about 401 ms of median transfer search and checks. Batched automatic routing had the lowest median including external replay on this host.

The [worker checks](../../verification/measurements/alpha9/samples/mcp.json) also fit all 50 targets and the direct comparison in one request per routing mode. The larger reply was 194,984 bytes. Check the size of your own models and proofs before choosing a batch size.

The [current replay by order and prefix](../../verification/measurements/trace-routing/README.md) includes all 1,400 published models and a separate 50-model short-prefix control. The [trace action case](../discovery/CASES.md#finite-shtuka-evidence-and-trace-recurrences) also supports an all-state quantifier.
