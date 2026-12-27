# RE2 research continuity implementation plan

**Acceptance question** — Can a second researcher start from the original question, check a result, tell exactly what it depends on, adapt the method to a changed problem and leave recoverable work?

The baseline is `3d689a7` on top of the published alpha.8 core. The work belongs in RE2's discovery, verification and distribution layers. Keep the Rust contracts, the external research projects, the published packages and the frozen accumulation study unchanged. Preserve existing replay decisions for legacy inputs. Keep the expected statement in the caller's custody.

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
