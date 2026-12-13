# Recursive mathematical capability accumulation

13 December 2026 · [Report](Encabulator-Accumulation.pdf) · [Offline dashboard](Encabulator-Accumulation.html) · [Prior art](PRIOR-ART.md) · [Frozen protocol](PROTOCOL.md)

**One bounded chain survived intervention. General superiority did not.** At G10 the static, knowledge, method and conventional arms verified 29, 27, 34 and 47 of the same 50 unseen recurrences. Both a full native Hankel solve and ordinary rational Berlekamp–Massey verified all 50. The acquired methods arm peaked at 35 at G1 and tied that score later. Excluding a single control family leaves A and C tied at 29/45. No historical novelty, open mathematical problem solution or unrestricted self-improvement is claimed.

This research folder is self-contained apart from compilers, public package dependencies and optional report fonts. It adds a research profile alongside [PR 22](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22) and [PR 23](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/23). The base for this study is 3c53aa8b00fedb181f2c28019dc539657cef31a7. All source snapshots and evidence from those studies are preserved in their original locations in Git. No cryptography is part of this experiment.

## Replay in a clean directory

Commands below assume this folder as working directory and Linux x86-64. The observed environment used Python 3.12.16, SymPy 1.14.0, NumPy 2.3.5, SciPy 1.17.0, Rust and Cargo 1.85.1, a system linker and Lean 4.35.0. No Mathlib is needed. Use an isolated Python environment with those packages installed. SHA-256 checks come before any local regeneration. All research checks require Python assertions enabled.

~~~sh
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1
python3 -IB reproduce.py --quick
python3 -IB reproduce.py
python3 -IB lean/replay.py
~~~

The quick path audits the historical graph, frozen decisions, transferred methods and proofs. The full path additionally regenerates the bank from the disclosed seed, builds both locked Rust crates into a temporary directory, replays the original study, compares 26 deterministic output files, retrains the intervention histories and runs the regression and supplemental experiments. Pass --offline if Cargo already has the locked crates. The separate Lean script audits the permitted axioms. Generated temporary objects need not be committed. The bank is now public. A rerun measures reproducibility, never new blindness.

The [clean native replay](reproduction/native.log) reproduced the primary and supplemental results after the temporary execution environment reset. The log predates the addition of two extra runner calls for the chained CLI example and the error sweep. Those checks are also in [the supplementary log](reproduction/added.log). [Fresh Lean output](lean/checked.log) confirms eleven modules and thirteen audits. Early compilation and replay attempts included process kills on the shared host. Transient files from those attempts did not survive the reset. No primary arm exceeded its budget. The post-run host reported AMD EPYC 7763. Observed times are single-host measurements and include competition for resources. Use the original timing tables for the original results, never the replay clocks.

## Invoke a particular snapshot

~~~sh
sh build.sh
python3 -IB capability.py 7 C --held-out 4439d495135cd7110e23d0fb
python3 -IB capability.py 8 C --held-out 4439d495135cd7110e23d0fb
python3 -B regression.py
~~~

G7 misses. G8 issues support instruction 62d884a295c642a1 and proves the minimum recurrence. The command checks the entire fresh prediction against the original record. Pass --samples with a JSON array of exactly 32 integers to receive only a proposal. For a proof pass --model with a local JSON object containing id, A, c, x and train following the bank format. Paths are relative to the study root. The CLI is for these controlled research data only. No CLI command changes a registry or admits new records. Use the high-level independent verifier for every mathematical conclusion. Raw kernel outputs do not certify a law.

## Evidence index

| Files | Interpretation |
|---|---|
| [Protocol](PROTOCOL.md), LOCK.sha256, SEARCH.sha256, [follow-up](FOLLOWUP.md) | Primary endpoint and checksums. Historical interventions are separate post-score diagnostics. |
| [bank](bank/README.md) | Independent generator, input seed, source models, references, admission checker and pre-admission correction. |
| [engine](engine/src/main.rs), native, rep/core | PR 23 engine with the new bounded machine and shift application. Pinned arbitrary-precision profile and PR 22 closure crate. |
| policy.py, learn.py, study.py | Solver API, induction, qualification, immutable generation snapshots and scoring controller. |
| verify.py, audit.py | Frozen mathematical verifier and separate post-run evidence audit. The latter does not change admission. |
| [Registry](analysis/registry.json), run/catalog.json.gz | Source-linked laws and executable methods, their proofs, status, costs, integration times and execution paths. Source-specific records can share a mathematical law across arms. |
| run/original/G00.json through G10.json | All four research states, including win/attempt counts. A generation g snapshot is installed after batch g. |
| run/original/*frozen.json.gz, scores.json, timeline.json | Pre-reveal solver predictions including failed trials, calls, dictionary reads, bit peaks and costs. The final file includes controls. |
| run/original/certificates.json.gz, integrations.json.gz | Exact proofs keyed by model ID, admission and regression probe hashes, duplicate skips and recorded provenance. |
| run/graph.json.gz, run/transfers.json.gz | Topologically ordered node-parent pairs for source dependence and decisions. Transfer fields are named in [the CSV](analysis/transfers.csv). Source edges explain discovery. Each target proof is mathematically independent of those edges. |
| run/counterexamples.json.gz, run/rejections.json.gz | Rejected nonminimal predictions with run, task, method, candidate, minimum. Includes repeats. Deliberate corruptions indexed by record ID and field. Empty proposals remain in the raw decisions. |
| [Growth](analysis/growth.csv), [training](analysis/development.csv), [controls](analysis/controls.csv), [per-case table](analysis/decisions.csv) | Stage costs, graph depth, work proxies, gains and losses. Raw clocks are in run/original/timing.json.gz and memory.json. |
| follow.py, run/interventions | Historical blocks, full retraining, guard and static parity diagnostics. The final-bank outcomes were known before this series. |
| [CA proofs](ca/THEOREMS.md), [sharp constants](ca/README.md), ca/claims.json, [formal notes](lean/README.md) | Separate mathematical chain. The CA registry records the original paper status. Subsequent Lean results are indexed separately. |
| [Bridge](bridge/PROTOCOL.md), bridge/sector.rs, bridge/check.py | New critical-ring test operator with independent local-potential verifier. Raw enumeration is a proposal. |
| [Representation](rep/README.md), [spectral](spectral/README.md), spectral/claims.json | Proofs, assumptions, failed assertions, certificates and limitations, including the open Zeta-23 condition. |

## How to read the results

The pipeline keeps verified facts and candidate methods separate. One arm can use its own findings only. Every proposed instruction has to match its source exactly and pass a synthetic impulse-orbit regression. Powers and coefficients are represented in ascending order. After any invocation the proposed law must pass a new model-specific certificate. Facts are deduplicated by polynomial within each arm. The 370 earned entries are therefore neither distinct mathematical theorems nor 370 discoveries of new mathematics. Failure records remain available to the auditor. B does not learn an executable rejection policy from them. C updates aggregate success counts only. The fixed proof strategies do not evolve.

The planner uses a small prewritten grammar and four optional slots. The same final test set was scored retrospectively only after freezing all snapshots. The 50 problems are reused across comparisons. There are ten families, one trajectory and no externally secured blind service. The controller stages complete JSON records. The solver receives only sample arrays. Mutation replay tests internal consistency, not historical timing. Pilot ranks can be low at a bad prime. Measured comparison budgets are equal ceilings, not equal consumed CPU cycles. The code checks elapsed time at batch boundaries and aborts a missed ceiling. No such event occurred, so the unexercised truncation rule in the protocol had no influence. Compiling binaries, drawing fixtures and exporting the public bundle are outside the arm clocks.

Each timing row has run, model ID or empty string, stage and elapsed nanoseconds. Wall totals are proposals + scoring + maintenance. Per-task search, construction and verification are components of the first two. Do not double count. Arithmetic counters only cover instrumented native operations. A zero for Python work means uninstrumented. The cross_domain column in growth.csv is populated only for verified C transfers with distinct laws in different domains in the final bank. Other arms were not given a corresponding transfer audit. Controls in development have gains/losses relative to the contemporaneous A. Run labels d01-C through d10-C refer to training with the previous snapshot. f00-C through f10-C denote retrospective final tests with the indicated snapshot.

For the chain, the G7 filter 9cdb3bb32856ebde was emitted using the degree-12 law on 9816f2782ce5ba026f3d4dcc. It produced a new degree-14 law on 9cdeeeb393ddcdd0a48b70b8. That support subsequently solved 4439d495135cd7110e23d0fb. Rebuilding without either the G7 filter or the G8 support removes that last success. Removing its earlier G5 route does not. A mathematical certificate of any of these three cases requires only that case's model and the proposed polynomial. A historical intervention measures the search path.

The dashboard is one HTML file with embedded data. Open it locally in a browser. To regenerate from raw data run python3 -B summarize.py then python3 -B dashboard.py. To rebuild the optional PDF run python3 -B report.py with ReportLab 4.4.9 and the named Inter, DM Mono and DejaVu Sans fonts installed at the paths in the renderer. The PDF, HTML and all raw data are included. No browser or PDF dependencies are needed to rerun the mathematics.
