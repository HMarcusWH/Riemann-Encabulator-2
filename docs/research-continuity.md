# RE2 research continuity implementation plan and results

**Acceptance question** — Can a second researcher start from the original question, check a result, tell exactly what it depends on, adapt the method to a changed problem and leave recoverable work?

The baseline is `3d689a7` on top of the published alpha.8 core. The work belongs in RE2's discovery, verification and distribution layers. Keep the Rust contracts, the external research projects, the published packages and the frozen accumulation study unchanged. Preserve existing replay decisions for legacy inputs. Keep the expected statement in the caller's custody.

The stages below are implemented in the source checkout. Start with the [handoff](#reproduce-the-handoff) to try them. The [subsequent audit](../verification/end-to-end-audit.md) added a checked reconstruction from a projected parent and tightened how goals, budgets and premises are compared. The [post-merge measurements](../verification/measurements/2026-12-27/README.md) separate replay cost from the cost of choosing a method.

## Sequence and acceptance criteria

| Stage | Implementation | Test required for closure |
| --- | --- | --- |
| 1. Repair the interfaces | Make the active catalogue, prompts and status agree. Validate checked and open responses. Give each direct proposal a matching offline route, including digest-checked recovery. | Sweep profiles and run real proposals. Move a result too large for inline replay through the offline checker. Reject changed evidence. |
| 2. State the question | Extend the independent expectation with a machine-readable scope, conclusion and premise allowance. Report objective decisions separately from successful replay. | A prefix fit cannot satisfy a universal law. A nonminimal law cannot satisfy a minimality request. A negative result can meet a refutation objective. |
| 3. Verify the argument | Distinguish hints, scheduling dependencies and checked inference. Pin the relationship separately. Check specialization and polynomial bounds on the same family with the same budget. Show source changes separately. Make conventions explicit at conversion. | Reject a different model, swapped order, missing rule, parent removal, changed charge or different scale. Retain the child's valid standalone finding. A finite lift never supplies an analytic cap. |
| 4. Preserve work | Keep complete case publication atomic. Save independently replayable progress outside the case. Recheck on resume, continue independent nodes and handle missing requests. Separate work limits, measured effort and unknown estimates. | Interrupt and resume, change the target, damage cached evidence, leave a middle result open, and compare the resumed output with a clean build. Compare small and large lift searches. |
| 5. Reuse and measure | Save a method, record applicability and failed transfers, budget a checked direct fallback. Measure on held-out targets with the method enabled and removed. | Check a compatible and an incompatible target, change the source, exhaust a budget, replay the returned law independently and compare both arms at the same limit. |
| 6. Qualify handoff | Package the new modules. Exercise both interfaces, move the case across directories and run adversarial controls in a fresh installation. | Run the regression suites, the installed handoff and the comparison. Record the scope of the results and any unavailable checks. |

Stages 1 and 5 can proceed independently while stages 2–4 share the case format. Stage 6 depends on all of them. A release must be able to distinguish a checked computation, justified inference, unmet objective and unavailable computation. A lack of evidence cannot become a negative theorem. Method selection is evaluated on correct answers and total effort including fallback and verification.

## Reproduce the handoff

The [planner example](../companions/mcp/PLANNER.md) and [independent expectation](../companions/discovery/CASES.md#decide-what-the-calculation-must-establish) fit together. A saved doubling filter and three observations find a degree-two law on an explicit model. Direct fitting on that short prefix stays open. Move the case to a reviewer and change the initial state. The product law is still valid, but the minimal law now has degree one. The next repeat uses the recorded failure to choose direct fitting first.

Install the [MCP runtime](../companions/mcp/README.md) from this revision. Run the following with the configured Python. The demonstration also accepts a second Python with only the base wheel via `--reviewer`.

```bash
python -IB companions/mcp/tests/continuity_demo.py
python -IB companions/mcp/tests/recurrence_benchmark.py > paired.json
python -IB verification/test_case_continuity.py
python -IB -m encabulator_mcp --check-full
```

On an installation without every backend, use `--check-available` to enumerate and exercise only the available examples. The [recovery tests](../verification/test_case_continuity.py) cover interruption, missing outputs, damaged proposal candidates and changed input. The [case tests](../companions/mcp/tests/test_case_handoff.py) exercise scope, false bridges and noncommuting operators. The [generation tests](../companions/mcp/tests/test_case_producers.py) reproduce oversized evidence and replay moved cases.

## Qualification record

For the [post-58 source](../verification/benchmark-closure.md#end-to-end-verification), the full installation exercised both stdio and HTTP. Use the [batch comparison](../companions/mcp/tests/benchmark_recurrence_batch.py) for the four-method timing below.

| Test | Result on Linux, Python 3.12 |
| --- | --- |
| Python and Node installation | 65 of 65 available examples passed. The Python-only profile lists 59 tools. |
| Full installation | 154 of 154 examples passed with the native executables, research checkout and Lean 4.37.1. |
| Changed initial state | The independent reviewer replayed the moved case. Reuse produced a nonminimal candidate. Direct recovery returned the minimal law, and the next attempt used the recorded miss. |
| Open proposal and interrupt | The complete case remained absent. A moved run retained the independent siblings. Resume discarded a corrupt candidate and produced the same manifest as a fresh build. |
| Mathematical controls | A prefix failed an all-state objective. Changed dynamics, an absent expected edge, an unknown inference and a changed gain budget did not establish the requested argument. A checked negative lift satisfied a refutation objective. |
| [Shared-source comparison](../verification/measurements/2026-12-27-followup/planner_pairs.json) | All four methods verified 50/50 laws. With replay, transfer first took 2.055 s in separate calls and 1.872 s in one batch. Direct fitting took 1.851 s. Two transfers succeeded. |

The archive is a known control. The added [fresh models](../companions/mcp/tests/test_recurrence_planner.py) vary eigenvalues and initial states, including cancellation and an insufficient prefix. These tests cover the supported operations. They make no claim of general acceleration or of solving an external theorem. A new inference still needs a mathematical argument and a registered checker. Work estimates are left unknown wherever the implementation has no defensible unit.
