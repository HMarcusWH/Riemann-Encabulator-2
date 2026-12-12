# Exact arithmetic and observable campaign results

The initial implementation of the additional audit items is in [401152a](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/401152ae31eaf90b55a8ef8c6d39d39846f7f203). The [reporting and workflow change](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d9728a2debb186ede6d4fa050083cab2147a425b) adds the optional studies and hardens checkpoint reconciliation. The measured solver, generator, worker and verifier are unchanged between those revisions. [Run and review the campaign](../companions/discovery/CAMPAIGN.md).

## Decision

Keep `qualified` as the observable default. Select `quotient-auto` to improve coverage under a tight construction allowance. In the 24 held-out seed blocks it verified 321 additional ordered goals at 600 units, retaining every earlier completion. This was a **9.29 percentage point gain** with a 95% paired block bootstrap interval of **8.07 to 10.68 points**.

Total verified throughput fell from 281,695 to 255,675 goals per CPU hour. The candidate spent additional time on closure and auxiliary proofs, including some searches that hit the cap. Across all attempts its p95 wall time rose from 9.82 to 15.22 ms. On the 1,233 matched completions the CPU throughput ratio was 1.02. The current time and memory measurements come from a shared Linux host running Python 3.12.16. They are workload-specific. Each worker's peak memory reflects all lanes it ran.

| Construction lane | Development verified at 600, of 1,152 | Held-out verified at 600, of 3,456 | Held-out verified at 100,000, of 3,456 |
| --- | ---: | ---: | ---: |
| Discovery direct | 411 | 1,239 | 3,456 |
| Discovery quotient | 372 | 1,122 | 3,456 |
| Discovery auto | 495 | 1,497 | 3,456 |
| Strategy qualified | 408 | 1,233 | 3,456 |
| Strategy quotient-auto | 519 | 1,554 | 3,456 |
| Strategy quotient-ordered | 477 | 1,476 | 3,456 |

The two engines count work differently. Within strategy the 321 gains came from 216 sparse rank-two goals of length 24, 39 sparse rank-two goals of length 48, 15 dense rank-two goals of length 24 and 51 sparse rank-three goals of length 12. This concentration matters when deciding whether to use the policy on another workload.

The ordered variant removed the archived order sensitivity under work and width caps. On the larger held-out run it gained 267 and lost 24 baseline completions. All losses were in sparse rank-three goals of length 12. Ordering therefore remains an explicit choice. Discovery auto gained 258 completions over its direct route with zero losses at 600. Forcing quotient discovery lost 591 and gained 474.

All **55,296 attempts** reconciled. The 38,451 verified outcomes passed independent replay. The remaining 16,845 exhausted their 600-unit limit without returning a certificate. All 27,648 high-budget attempts verified. Each attempt is a particular lane, budget and equation ordering. Repeated outcomes are correlated. The uncertainty calculation resamples whole seed blocks. These were synthetic linear problems with deliberately constructed feasible points.

| Identity | SHA-256 or Git object |
| --- | --- |
| Measured Git tree | `8c37801a46be625f4ac1d0835951ec52119334d6` |
| Local commit recorded in the archive | `1f60969aba172bf4cadfea93f2a7092dfa0d76c7` |
| Development deterministic receipt set | `f0e91edf611c96ed6822e8788bdefe17cfefe9e784e799b889f075783371523d` |
| Held-out deterministic receipt set | `038e21373a56efffbb3d6e85a3ca23e7349320cd59de79659d451f477372272d` |

The GitHub commit has different metadata and the identical measured Git tree. To recheck the archived results, use a checkout containing 401152a and the reporting tools. Substitute the extracted archive directory for OUTPUT.

```bash
python3 -B companions/discovery/study_report.py development --out OUTPUT --mirrored-commit 401152ae31eaf90b55a8ef8c6d39d39846f7f203
python3 -B companions/discovery/study_report.py heldout --out OUTPUT --mirrored-commit 401152ae31eaf90b55a8ef8c6d39d39846f7f203
```

## Additional trials

- The fixed control retained the archived CSV, evidence bytes and 306 replays. All three new strategy policies verified 18 of 24 archived cases at 600 units, up from 12. The six remaining dense medium cases were open. The [ordering study](../companions/discovery/strategy/GUIDE.md) also covers 252 equation orders and 512 word prefixes.
- For dense 512-bit coordinates and length 48, median setup took 4.62 ms at rank two and 6.72 ms at rank three. Among 1, 4, 16 and 64 queries, the first positive paired median savings including setup occurred at 16 and 64 respectively. Five repetitions do not establish a universal cutoff.
- The standalone integer dot trial reduced median construction time over 12 sentinel cases from 59.61 to 45.48 ms on direct and from 36.40 to 31.50 ms on quotient. The native quotient helper took 57.68 ms including process startup. All 360 outcomes matched their within-route evidence and charges.
- At the high allowance, independent checks occupied over half of discovery auto and quotient wall time. This motivated the isolated repeated-word product graph. For a length-128 word, building and checking the graph used 2,080 versus 4,096 operations at dimension four and 6,984 versus 9,216 at dimension six. The latter took 16.83 versus 14.11 ms. The prototype grants no proof authority.

## Implementation register

| Audit items | Implemented changes | Review entry point |
| --- | --- | --- |
| A01, A03, A05, A12 | Require the expected mathematical rejection, repair both qualification launch paths, fall back on derived capacity exhaustion and exercise every scheduling policy | [Independent graph checks](../verification/check_analysis_graph.py), [qualification](../companions/discovery/analysis/qualify.py) |
| A02, A06–A10 | Separate fresh and cumulative admission, limit derivative powers, price sparse and structured solves, screen polynomial support and check free columns | [Strategy](../companions/discovery/strategy/engine.py), [observable routes](../companions/discovery/strategy/observables.py) |
| A04, A13–A15, A22, A39 | Expand both path filters, run dormant controls, record raw benchmark samples, batch portable replays and select Lean groups before setup | [Coverage](../verification/test_workflow_paths.py), [benchmarks](PERFORMANCE.md), [Lean checks](LEAN_CHECKS.md) |
| A11, A31–A35 | Compare wide rationals without subtraction, bound sphere digits, skip sparse residues, specialize real operations, restrict preconditioner spans and choose dense or sparse lattice paths | [Analytical core](../companions/analytic-core/src/lib.rs), [package tests](../verification/profile_package_consumer.rs) |
| A16, A21, A23–A26 | Cache Hessian images, bind each machine goal once, exercise worker rollover, replace repeated determinants, share Gram products and skip zero elimination | [Python replay](../verification/check_proof_v1.py), [machine](../companions/proof-runtime/machine.mjs), [Rust rules](../companions/proof-verifier/src/rules.rs) |
| A17–A19, A36–A38 | Reuse the checked factorization, short-circuit zero tails and zero arithmetic, share residual products and avoid zero witness contractions | [Root solver](../src/solve.rs), [residual bounds](../src/residual_bounds.rs), [witnesses](../src/sylvester.rs) |
| A20, A27–A30, A40 | Cache parsed rank inputs and bounded cyclotomic products, tighten interval arithmetic, reuse immutable boxes and duplicate graph construction, repair documentation and derive rule counts | [Analysis](../companions/discovery/analysis/README.md), [integrated build](../INTEGRATED-BUILD.md) |
| A41 | Check the staged archive set, lock identities, dependency order and Git contents offline with publication disabled | [Rehearsal](../verification/rehearse_alpha2.py) |

The independent review status of the proposed production scope remains pending. The manual workflows generate review evidence. No package publication or mathematical claim follows from the benchmark.
