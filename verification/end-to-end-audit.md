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

## Results on 27 December 2026

The [measured implementation](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a000b2fadf3d67e80ff889ff664bd76259388062) closes the following failures. Rust package versions, the proof registry and the finite core API are unchanged.

### What can a reviewer conclude?

| Failure reproduced | Change and test |
| --- | --- |
| An unknown spelling of a geometric reading could produce a combinatorial result. Coordinates could be missing from the linear map. | [Case replay](../companions/discovery/CASES.md) rejects unknown readings, checks all named columns and preserves the five premises for geometric use. |
| A legacy edge could become invisible to a downstream objective. A hint could enter the mathematical inputs of an export. | Distinguish hints, schedules and inference. Propagate unclassified ancestors to the objective. Bind the parent and the inference separately in the expectation. |
| The B6 projection and B7 reconstruction both replayed, but the reconstruction could never meet its objective. | The new `signed_lift` rule binds the projected solution and target cycle. The [fixture](../qa/integration/research-capabilities/cases/expected/bs10-11.json) accepts the 557-term reconstruction. A valid 398-term direct witness cannot attest to that reconstruction. |
| A summary could match a goal in a malformed manifest. A report could be reused with changed expectations. | Check producers, roots, object roles, lengths and order before inventory. Replay still requires the objects. Bind new reports to both manifest and expectation. Bind continuation to the frozen plan and input bytes. |
| An exact optimum exceeded Python's default decimal conversion limit. A custom 24-variable linear ceiling was misclassified. | The [installed SDK check](check_python_proof_sdk.py) and separate [Fraction replay](check_proof_v1.py) handle a reduced 4,323-digit numerator and 4,577-digit denominator without changing the process setting. The linear policy reports a resource refusal on a 25-variable input. Coefficients retain the original input limits. |
| Adding a digest could push a recurrence handoff over 180 KiB. Simultaneous capability reads could stall other requests. | Size the entire serialized handoff. Coalesce concurrent live probes for each resource, isolate cancellation and probe afresh on the next read. |
| Gain replay was absent from MCP. One substitution proof failed with the MCP compiler. Rustdoc linked to two private helpers. | The same ten gain declarations pass the [archived toolchain](../companions/discovery/gain-lean/README.md) and [MCP compiler](../companions/mcp/FORMAL.md). Public Rustdoc now has a Linux CI check across all twelve packages. The selected source record follows the comment-only edit. |

### Which work can we avoid?

- **Conflicting linear equations.** The residual of a dependent row is fixed by the independent equations, even for a signed basic solution. The [LP planner](../companions/proof-runtime/domains/linear-program.md#conflicting-dependent-equations) uses a factored basis and its transpose to propose an infeasibility certificate. Checking the original system remains mandatory. On the 24 contradictory totals with default column reduction, verified certificates rose from 0 to 24 with two solves and from 16 to 24 with 256 solves. One solve still leaves these inputs open. Setting each total back to its consistent value invalidates the certificate.
- **Joint choices.** With eleven binary cells, twenty forced cells and one more binary cell, the old search spent 20,000 visits and returned open. Folding forced rows left 8,191 visits. A separate checker enumerated all 4,096 original assignments and found no common choice. The [tests](test_tensor_transfer.py) also compare 120 signed rational instances with direct fraction arithmetic.
- **Late caps.** A cap available from scale $10^{12}$ requires one tail trial instead of 79 on the quadratic example. Both select the same first index, 500,000,000,000. The cap remains a premise.
- **Repeated work.** Load a checker once per case operation and reuse the fitting prefix within one planner arm. Every witness, target law and minimality claim still receives its own check. The [independent elimination control](../companions/mcp/tests/audit_recurrence.py) uses 240 seeded models of dimensions one through five. Both arms recovered all 240 laws at full budget and 75 at restricted budgets. Both stayed open on 165 restricted trials. Every checked law agreed with rational elimination.

### Paired measurements

The [raw samples](measurements/research-audit.json) record wall time in nanoseconds, Git trees and output digests. The [driver](measure_research_audit.py) ran one warm-up pair and eight measured pairs in alternating order on a shared Linux x86-64 host, AMD EPYC 9V74, CPython 3.12.16, pinned to one logical CPU. Each row was faster on the candidate in all eight pairs. The speedup is the median of the eight within-pair ratios. The two time columns are separate medians.

| Timed workload | Baseline ms | Candidate ms | Paired speedup | Range |
| --- | ---: | ---: | ---: | ---: |
| Pack 32 independent goals into one case | 175.623 | 36.093 | 4.74× | 3.87–5.22× |
| Recheck that case against independent expectations | 60.789 | 9.126 | 6.60× | 3.06–9.65× |
| Reject 4,096 assignments, two competing thresholds | 39.209 | 3.911 | 10.29× | 9.50–15.37× |
| Reject 4,096 assignments at the last of twelve scenarios | 302.606 | 10.545 | 28.64× | 23.04–34.43× |
| Fit and verify 50 archived models with both planner and direct arms | 1,887.458 | 979.109 | 1.91× | 1.58–2.30× |

Each case uses its own verified checker digest. All remaining manifest fields match across runs, including goal, evidence and policy hashes. The lift timings cover exhaustive replay alone. The recurrence timing starts after loading the archived inputs, uses one process per 50-model batch, and includes the native calls and independent model checks. All 50 paired reports matched across versions. Separate case replay, MCP transport and interpreter startup are outside this timing. It measures the change to the implementation. For a comparison of transfer against direct fitting, see the [planner study](../companions/mcp/PLANNER.md#paired-check-on-archived-targets).

### Reproduce the comparisons

Use a clean checkout with Git history and the [research runtime](../companions/mcp/README.md). Set `ENCABULATOR_NATIVE` to an absolute path to the native bridge. Both trees are executed as trusted code. Omit `--planner` for standard-library case and lift measurements.

```sh
base=$(mktemp -d)
git worktree add --detach "$base" 71b0f1bd70a7ddf59f9c5dd745534842e53508bb
python -IB verification/measure_research_audit.py --baseline "$base" --pairs 8 --planner
git worktree remove "$base"
python -IB companions/mcp/tests/audit_recurrence.py
python -IB verification/test_tensor_transfer.py
python -IB verification/test_case_continuity.py
node --test companions/proof-runtime/domains/linear-program.test.mjs
```

## Verification record

These are local Linux runs on the measured implementation. The counts overlap across suites. Each row describes its own coverage.

| Check | Observed result |
| --- | --- |
| [Rust distribution](../CONTRIBUTING.md) | Rust 1.100.1 passed 685 tests in debug and 685 in release across twelve locked manifests. Formatting passed on all twelve manifests, as did public Rustdoc with warnings denied. The core passed the hosted Clippy settings. The manifest and lock check passed at alpha.8. |
| [Finite core preview](run_production_preview.py) | The candidate and an external Cargo consumer agreed on 5,271 exact cases. All 65 staged cookbook recipes passed in both profiles. |
| [Research verification](README.md) | 738 tests passed with the full Beilinson–Soulé scan enabled, including interruption after 624 of 625 assignments. The build, analysis graph, out-of-tree mathematical consumer and thirteen installed domain guides passed. |
| [Proof runtime](../companions/proof-runtime/) and [Python SDK](../companions/python-sdk/) | Node 24.24 passed 297 tests. The installed SDK passed 21 tests with the integer conversion guard set to 640. Native replay included 201 batch requests compared with one-shot controls and recovery after a timeout. |
| [Finite Zeta-23 case](../docs/ZETA23_CASE_STUDY.md) | Each of Node, Python, optimized Python and native Rust accepted 88 independently supplied goals and rejected all 88 altered goals. This covers the finite rational programs in the fixture. |
| [Research integration](replay_integration.py) | The quick lane passed eleven groups and the finite lane passed 24, including the paired core and research comparisons. The spectral lane reproduced 1,113 compact and ten raw programs across 240 windows, preserving all 164 width passes and 76 width failures. |
| [Installed MCP](../companions/mcp/README.md) | 377 tests passed with all tools required and full study replay enabled. 57/57 examples passed with Python alone, 63/63 with Node available, and 151/151 with all backends. A separate base installation replayed the moved case. The changed initial state exposed a nonminimal candidate and direct recovery found the minimal law. |
| [Formal replay](../companions/mcp/FORMAL.md) | Lean 4.37.1 ran 31 fresh calls at trust zero covering eight groups and 69 declaration reports, including all 24 orbit indices. Of these, 26 had no axiom dependencies and 43 used only `propext`, `Classical.choice` and `Quot.sound`. All five gain theorems and five controls were axiom-free. They also passed the pinned 4.33.0-rc2 compilation and kernel replay. |

Use the [contributor commands](../CONTRIBUTING.md) for toolchain setup. Run the following in a full installation built from the same revision, with the native verifier, Lean and research backends configured.

```sh
python -B verification/run_production_preview.py
python -B check_build.py --tests
RE2_BS_FULL=1 python -B -m unittest discover -s verification -p 'test_*.py'
(cd companions/proof-runtime && node --test)
python -B verification/replay_zeta23.py --native "$ENCABULATOR_VERIFIER"
python -B verification/replay_discovery_lean.py audit
for shard in quick finite spectral; do python -B verification/replay_integration.py --shard "$shard"; done
python -IB -m encabulator_mcp --check-full
ENCABULATOR_STUDIES_ALL=1 MCP_REQUIRE_ALL_TOOLS=1 python -IB -m unittest discover -s companions/mcp/tests
```

## Remaining boundaries

- A valid inventory, replayed node or successful search can still leave the research objective open. Keep the requested scope and permitted assumptions with the reviewer. Earlier journals lack the frozen-plan digest. For older reports recheck the original cases under independent expectations before comparing them.
- Full scans and the 50-model archive are finite controls. For a new family, test transferred methods against an equally funded direct search and record open results. Measure transport and process startup separately before using the batch timings to predict interactive latency.
- The measurements cover a Linux host. Windows, macOS, WASI and embedded targets remain separate release checks. The combined delivery lane requires the WASI target, which was absent on this host. Preserve the Rustdoc source commit in history when integrating the [selected evidence record](profile_evidence/b04-integer-lattice.json).
