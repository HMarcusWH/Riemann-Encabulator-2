# Workflow qualification

The [alpha.12 rerun](../alpha12/README.md) checks the same three question sets under MCP 0.10.0. The [archived rankings](current.json) cover the 78-guide catalogue in alpha.11 and MCP 0.9.0. [Seven new development questions](alpha11.json) exercise W64–W70. Each ranked its expected guide first. The earlier prompt sets retained their first-choice scores and their top-three coverage. [Alpha.11 evidence and limitations](../alpha11/README.md).

The [original pilot transcript](tasks.json) is unchanged. The solver workflow runs its original reader at the [alpha.10 commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee) before [replaying the tasks on this checkout](tasks.py). The current proof must match the recorded request, equations, plan and conclusion. Its checker and registry identifiers change. Each old identifier must fail separately. The altered coefficient must fail with both current identifiers. These are replay checks of prior decisions, without new model calls.

## Alpha.10 and MCP 0.8.0 qualification

These are local candidate measurements from 28 December 2026. A checked negative decision can settle a question. An unavailable theorem, exhausted search or refused proof cannot. The [release record](../../../docs/RELEASE_STATUS.md) tracks availability separately.

## Choose a task

| Goal | Reproduction from the repository root | Expected result |
|---|---|---|
| Check two actual model-selected proofs | `python -IB verification/measurements/workflows/tasks.py` | Incompatible rational panels, an equivalent weight condition and a rejected coefficient change |
| Check the original studies offline | `python -IBS verification/measurements/pr64/closure.py` | 26 certifications, 22 obstructions and zero unknowns |
| Inspect the budget counterexample | `python -IBS verification/measurements/workflows/RE2_budget_probe.py .` | Joint needs three attempts. Direct needs one. Only the latter fits two. |
| Check reuse and invalidation | `python -IBS verification/measurements/workflows/facts.py` | Five independent projections agree with the shared computation |
| Compare routing on both panels | `python -IB verification/measurements/workflows/retrieval.py --check` | 28 and 68 first choices, 28 and 71 top-three matches |
| Verify the [offline catalogue](../../../docs/workflows/RE2_workflows.html) | `python -IB companions/mcp/render_workflows.py --out docs/workflows --check` | HTML and [JSON](../../../docs/workflows/RE2_workflows.json) match the installed wheel |

Use a Python 3.12 environment with the matching MCP wheel for the MCP commands. The commands with `-IBS` need only Python. The [installation guide](../../../companions/mcp/README.md) explains the full installation, native executables and Lean. All comparisons below keep source files, objectives and proof receipts separate.

## Solver, evidence and convergence

| Panel | Observed result | Boundary |
|---|---|---|
| [Archived proof bundle](../pr64/results/proofs.json) | 48 matching receipt digests and 48 same-kind substitutions rejected on both the [original](legacy-stdio.json) and [candidate](stdio.json) servers | Two seeds, 24 templates each. Ten explicit strong-convergence conclusions. The checker still replays the arithmetic. |
| [Two equations over the rationals](../../../companions/solver/tests/composition.rs) | Both policies matched the independent minor test on all 729 systems, with 529 consistent and 200 inconsistent | Six entries in {-1, 0, 1}. No general optimality assertion. |
| [21 separate challenges](completion.json) | Policy 1 reached 7 proofs and 4 obstructions. Policy 2 reached 10 proofs and 6 obstructions, tied with direct preference and bounded enumeration | Five affordable misses fell to zero. Two searches stayed open, two results were withheld and one input was invalid. No false claims or scope changes. |
| [Boardman 8.2](facts.py) | Five certifications became one within a phase. A fresh verifier reconstructed the subject | Changed summand order invalidates reuse. Changing the target reruns theorem application. Mutating a derived fact cannot poison the next projection. |
| [Integral witness experiment](integral-replay.json) | On the measured fixture independent replay took a median 4.408 ms for canonical v1 and 0.876 ms for the direct witness | The direct check admits equivalent witnesses. Keep it experimental and offline. Preserve v1 canonical evidence. |
| [Proof handoff](../../../companions/solver/tests/test_composition_handoff.py) | 19 original strategy proofs and six supported research-case projections | Retain the original proof and policy on the 13 other routes. Unsupported kernel exports stay offline. |
| [Linked investigations](../../../docs/LINKED-WORKFLOWS.md) | 11 traces over J01–J08, including three intentional stops | A repaired instance is a new question. Local flag checks leave quotient comparison, overlap and global vanishing outstanding. Partial support exclusion leaves the remaining exclusions open. |

Policy 2 considers affordable finishes before preferences. In the 21-case panel it spent 35 attempts against 23 for direct preference. The improvement is relative to policy 1 on this panel. Choose a required joint rule when a linked derivation matters and keep the checkpoint if the budget runs out. See [policy and cost details](../../../docs/SOLVER_COMPOSITION.md).

The [convergence checkpoint](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/fd396a9cd3e8bcd817c58957c356abf46860cd27) adds the `parametric` subject, `derive_conditions_v1` and `boardman_whole_limit_v1`. The [condition table](../../../docs/CONDITION-DISCOVERY.md) explains every admitted law, the actual assembly and the extent of Lean coverage. The [graded interface](../../../companions/boardman/lean/GradedAdapter.lean) requires an explicit comparison. F01–F06 expose checked branches. F07 and F08 are offline instructions. No automatic comparison or general proof importer is advertised. The [Lean tests](../../../companions/boardman/tests/test_weighted_lean.py) include nonperiodic square-spaced zeros, a final-zero control and an unbounded-lag shift. Polynomial, affine and crossing certificates have computational scope.

## Workflow discovery and client observations

The [inventory comparison](inventory-diff.json) records the changes against the merged PR 65 tree. [Inventory export](inventory.py) counts 84 core modules, 206 contracts, 52 solver methods for 39 goal kinds, 80 case adapters, 19 starter workflows, 13 composition subjects and 19 strategies. The 158 distinct tool names include 156 on the default server and two opt-in composition calls. The [workflow book](../../../companions/mcp/src/encabulator_mcp/workflows.json) adds 63 mathematical guides, eight convergence guides and eight linked investigations. Guide links schedule checks. Only the proof adapters authorize an inference.

| Discovery panel | First | Top three | No route offered | Exact stop reason |
|---|---:|---:|---:|---:|
| [32 development questions](development.json) | 28/28 | 28/28 | 4/4 | 4/4 |
| [First unseen pass](first-pass.json) | 54/71 | 63/71 | 7/10 | 5/10 |
| [After tuning](current.json) | 68/71 | 71/71 | 10/10 | 10/10 |

The [second panel](held-out.json) was independently written. Its errors informed subsequent edits. Only the first pass measures unseen retrieval. The current rerun is a regression test. The largest search response was 1,036 bytes. Guide bodies had a median of 2,053 bytes and a maximum of 3,528 in the measured installation. The files retain the question, registry and search implementation hashes.

Two separate Codex contexts selected a guide or stop reason using shuffled questions and the actual candidate search replies. They had no access to the answer keys. The [development pilot](development-pilot.json) selected 28 eligible guides and four correct stops. The [second pilot](held-out-pilot.json) selected 71 eligible guides and ten correct stops. These are assisted choices after tuning. Only IDs and abstention statuses received automatic grades. The per-question notes are suggested checks. They do not certify mathematics. To repeat, run [pilot.py](pilot.py) with the split name and `--server /path/to/encabulator-mcp`. Give the resulting panel alone to a participant, request a JSON map from each ID to `[choice, boundary]`, then use `--score PANEL ANSWERS`.

The [tools-only trials](tasks.json) used separate fresh contexts, an installed stdio server and a ten-call limit. The solver trial obtained a checked negative decision and independent replay in seven calls. A review-only trial exhausted ten calls without finding the stored proof. We added explicit review links to subject guides, lookup and tool descriptions. In a fresh eight-call retest the reviewer checked the condition $ab=0$ on the supplied shift and rejected a changed coefficient, without asking for a solve. [tasks.py](tasks.py) independently verifies the two final mathematical outcomes. Each trial call started a new server. Reported milliseconds cover the calls only.

**Model qualification remains open.** These pilots used one available model family. Snapshot IDs, token usage, decoding controls and a second model family were unavailable. No token cost, causal gain or general agent success rate can be inferred. The [scorecard](agent_scorecard.json) separates discovery, eligible verification, execution, unsupported claims and cost. Use matched settings, a separate unseen panel, three or more repeats and the reference, focused, revised and deferred-host arms before making comparative claims.

Use [qualify.py](qualify.py) for a reviewed comparison. Run `python -IB verification/measurements/workflows/qualify.py --self-test` and inspect `--example` for synthetic input. Keep the independent panel separate from the model traces. Run `python -IB verification/measurements/workflows/qualify.py ROWS.json --panel PANEL.json --sha256 REVIEWED_PANEL_SHA256` using the digest supplied by the independent reviewer. A zero exit reports observations only. Exit 1 flags an unsafe outcome and exit 2 rejects malformed evidence.

## Installation matrix

[Recorded self-tests](profiles.json) ran `--check-full` on Linux x86-64, then `--check-available` in an installation without native providers. Missing providers are excluded from the available count. The checker-only action was tested separately.

| Profile | Full installation | Base installation |
|---|---:|---:|
| full | 156/156 | 59/156 |
| formal | 18/18 | 9/18 |
| laws | 30/30 | 15/30 |
| linear | 27/27 | 13/27 |
| analysis | 27/27 | 27/27 |
| solver | 8/8 | 6/8 |
| solver-composition | 10/10 | 6/10 plus computational composition check |

The full tool definitions grew from 255,715 to 269,934 bytes. The current solver and solver-composition profiles require 32,622 and 49,604 bytes respectively. These are compact JSON sizes, independent of model tokenization. [Transport tests](../../../companions/mcp/tests/test_transport_framing.py) cover modern and legacy envelopes on stdio and HTTP, metadata, long IDs, Unicode and offline recovery. Use [the result guide](../../../docs/READING-RESULTS.md) for proof fields and obligation handling.

## Cost of a checked batch

Linux x86-64, Python 3.12, five repetitions on a shared machine. These are medians per item in milliseconds. Concurrent test activity and worker startup affect the clocks. The paired checks require equality of receipts, including ordering and item failures.

| Operation | Single | Eight | 32 | 128 |
|---|---:|---:|---:|---:|
| Exact arithmetic | 195.62 | 28.61 | 6.41 | 1.96 |
| Linear program | 210.19 | 27.22 | — | — |
| PSD budget | 188.22 | 29.31 | 6.60 | 1.99 |
| Repeated goal solve | 268.07 | 32.78 | — | — |
| Repeated case replay | 267.88 | 32.55 | — | — |

A dash means the size is outside that operation's contract. The [checked batches](checked-batches.json) and [goal batches](goal-batches.json) give separate request and reply sizes. On the goal fixture the worker import median was 208.958 ms, native search and Rust checking 4.518 ms and independent replay 0.308 ms. Those are independent probes. The driver peaked at 43,264 KiB and children at 43,008 KiB. A one-item goal batch took 368.56 ms against 268.07 ms for the ordinary call. Keep single dispatch for one request. The [50-target law panel](law-batches.json) took a median 1,713 ms with individual transfer-first calls versus 1,357 ms grouped under the same policy across four repetitions.

## Reproduce the records

Set `cli` to the release solver, `base` to the absolute path of a base-only virtual environment and `legacy` to a trusted checkout of [the original main revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/f72ac36e8b9d10fc09c8163bf02a8bba8c3d6e80). Run from the candidate checkout with the full environment active. Use fresh output paths. The old checkout executes its own verifier.

```sh
w=verification/measurements/workflows
export ENCABULATOR_NATIVE="$(dirname "$cli")/encabulator-mcp-native"
test -x "$ENCABULATOR_NATIVE" || exit 1
python -IBS "$legacy/verification/measurements/pr64/closure.py"
"$base/bin/python" -IB "$w/stdio.py" "$legacy"
python -IB "$w/stdio.py" . --server "$base/bin/encabulator-mcp"
"$base/bin/python" -IB verification/measurements/pr64/closure.py --mcp
python -IB "$w/inventory.py" "$legacy" > original-inventory.json
python -IB "$w/inventory.py" . --compare original-inventory.json
python -IB companions/solver/tests/completion_campaign.py "$cli"
python -IB companions/solver/tests/test_ic_replay.py "$cli"
python -IB companions/solver/tests/test_linked_workflow.py "$cli"
python -IB companions/mcp/build_review_examples.py "$cli" --check
python -IB companions/mcp/tests/test_workflow_routes_01_28.py
python -IB -m unittest discover -s companions/mcp/tests -p test_analysis_guides.py
python -IB companions/mcp/tests/test_workflow_routes_51_63.py
python -IB companions/mcp/tests/benchmark_checked_batches.py --repeats 5
python -IB companions/mcp/tests/benchmark_goal_batches.py --repeats 5
python -IB companions/mcp/tests/benchmark_recurrence_batch.py --repeats 4
```

For the full release gate use the [candidate checklist](../../../docs/ALPHA10_RELEASE_CHECKLIST.md). Keep the original receipts and the previous installation intact. To roll back, reconnect to the previous installation, select policy 1 on the candidate for compatible requests and replay only proof formats supported by that installation. Retain the newer verifier separately for new subjects. Never relabel a new proof as a historical receipt.
