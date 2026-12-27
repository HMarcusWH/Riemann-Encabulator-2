# RE2 end-to-end audit

The baseline is [71b0f1b](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/71b0f1bd70a7ddf59f9c5dd745534842e53508bb). Use a detached checkout for comparisons and keep the original question separate from the proposed proof. A successful test means the tested contract held on those inputs. An unavailable solver or exhausted budget leaves the claim open.

## Plan and acceptance criteria

| Stage | What to exercise | Acceptance criterion |
| --- | --- | --- |
| 1. Distribution | Enumerate the twelve Cargo manifests. Test debug and release builds, build public Rustdoc with warnings denied, check release records and replay packaged examples. | Every manifest is tested. A failed build stays visible even if other packages pass. |
| 2. Portable proofs | Send independently retained goals, valid witnesses and altered controls through the available Node, Python and Rust paths. Include exact large rational results. | Compare mathematical decisions at the same policy and bounds. A parser refusal or exception cannot count as a rejection control. |
| 3. Research cases | Check scope, allowed premises and parent relationships. Move an interrupted run and mutate an input. Challenge joint choices with exhaustive reference results. | A checked calculation cannot silently gain scope or lose a premise. Resuming must recheck changed evidence and preserve independent results. |
| 4. Discovery and reuse | Compare planned and direct recurrence search on the same models, prefix and budget. Include cancellation, short inputs and arithmetic limits. | Every accepted law must hold on the target model and satisfy the requested minimality. Report misses separately from negative theorems. |
| 5. Delivery and formal replay | Exercise an installed base and full wheel, examples, profile discovery, handoff, research studies and fresh Lean checks. | Both the caller and reviewer see their actual capabilities. Verify the theorem targets, compiler versions and axiom lists. |
| 6. Performance and regression | Profile repeated work, alternate baseline and candidate, compare outputs, then rerun the suites on the candidate. | Preserve existing answers and limits. Check newly resolved cases independently. Distinguish algorithm timings, transport, logical effort and remaining uncertainty. |

Use the [build guide](../INTEGRATED-BUILD.md) and [contributor checks](../CONTRIBUTING.md) to reproduce the broad suites. The [research continuity plan](../docs/research-continuity.md) defines the reviewer workflow. Keep changes to the current checkout separate from historical study records and published package versions.
