# Exact arithmetic and observable campaign results

## One answer from many possible inputs

The [example](../companions/discovery/examples/observable-word.json) specifies a system $Ax=b$ and a row to evaluate after a sequence of twelve matrix multiplications. Both $(9/2,-3/2,0,0)$ and $(5/2,-1/2,1,0)$ satisfy the equations. Every point on the line through them does too.

Why does a single answer exist? Multiplying the target row by the operators in the specified order gives $r=(3136,5440,832,2304)$. The certificate supplies one feasible point and weights $\lambda=(11712/5,3968/5,0)$. Check the identity $r=\lambda A$ once. Then for **every** feasible column,

$$
rx=\lambda Ax=\lambda b=(11712/5)\,0+(3968/5)(15/2)+0\,(-15)=5952.
$$

The feasible point rules out an empty solution set. The weights prove the answer survives all remaining freedom in the input. Two matching examples alone would leave that question open.

Use Python 3.12 from the repository root. Both searches have the same limits. The last command checks the saved proof against the original question in a separate process.

```sh
d=companions/discovery
goal="$d/examples/observable-word.json"
out=$(mktemp -d)
python3 -B "$d/strategy_cli.py" "$goal" --max-work 300 --max-bits 4096
python3 -B "$d/strategy_cli.py" "$goal" --max-work 300 --max-bits 4096 \
  --policy quotient-auto --write-evidence "$out/proof.json"
python3 -B "$d/strategy_check.py" "$goal" "$out/proof.json"
```

| Stage | Status | What happened |
| --- | --- | --- |
| Default search | `open` | Reached 300 units while evaluating the original sequence. |
| Automatic quotient search | `verified` | Constructed the answer in 274 units by working in a smaller space. The report lists 240 auxiliary check units separately. |
| Independent replay | `accepted` | Checked the original problem in 438 units and returned `forced` with value `5952`. |

The construction cap covers search. Budget separately for checking. Inspect `status` even if the command exits successfully, because the search CLI also returns exit code zero for an open problem.

## Coverage in the current checkout

At the same 600-unit search cap, [`quotient-span`](../companions/discovery/strategy/GUIDE.md#try-a-quotient-at-the-word-length-boundary) adds a probe for dense words with low constraint rank. Choose it explicitly with `--policy quotient-span`. The [paired records](../verification/measurements/2026-12-27-followup/span.json) count verified goals and include the work of independent admission.

| Panel | `quotient-auto` | `quotient-span` | Lost successes |
| --- | ---: | ---: | ---: |
| Development, 600 units | 519/1,152 | 591/1,152 | 0 |
| Held out, 600 units | 1,554/3,456 | 1,770/3,456 | 0 |
| Additional budgets | 295/600 | 384/600 | 0 |
| Cancellation controls | 497/497 | 497/497 | 0 |

The 216 extra held-out successes raised coverage by 6.25 percentage points. Total charged work across that panel rose 7.9%, from 3,827,439 to 4,129,221. At 100,000 units both policies completed all 4,608 development and held-out goals. The default remains `qualified`. The original measurements below retain their own policies and clocks.

## Decision

The original campaign retained `qualified` as the default strategy for observables. On the synthetic held-out set, `quotient-auto` verified **321 more ordered goals** at 600 construction units and retained every baseline completion. It used more CPU time overall. Choose it explicitly with `--policy quotient-auto` when coverage under that cap matters most. At 100,000 units every policy completed every case.

These are **two policies in the same alpha.2 checkout**. For a comparison of the two Rust versions, see [measured performance](PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs).

| Held-out strategy at 600 units | Verified out of 3,456 | Gained / lost vs. qualified | Verified per CPU hour | p95 wall time per attempt |
| --- | ---: | ---: | ---: | ---: |
| `qualified` | 1,233 | — | 265,125 | 18.31 ms |
| `quotient-auto` | 1,554 | 321 / 0 | 236,821 | 24.51 ms |
| `quotient-ordered` | 1,476 | 267 / 24 | 235,111 | 23.86 ms |

The coverage gain for `quotient-auto` was **9.29 percentage points** (321 divided by 3,456). The 95% paired bootstrap interval was **8.07 to 10.68 points**. The estimator resampled whole seed blocks 10,000 times to keep related orderings and widths together. The 24 held-out blocks are now public. Generalization would require unseen seeds and problem families.

Throughput divides verified goals by the CPU hours spent on **all attempts**, including searches that exhausted their allowance. It includes in-worker checking and excludes the separate archive replay job. On the 1,233 shared successes the two policies spent almost the same CPU time. The extra cost came from finishing 321 more proofs and working longer on goals that stayed open. Across all attempts, `quotient-auto` verified about **10.7% fewer goals per CPU hour**.

| Held-out outcome at 600 units | Ordered goals | Qualified CPU seconds | Quotient-auto CPU seconds |
| --- | ---: | ---: | ---: |
| Both verified | 1,233 | 9.291 | 9.176 |
| Only quotient-auto verified | 321 | 1.095 | 5.221 |
| Both stayed open | 1,902 | 6.356 | 9.226 |

### Replay on the alpha.2 source

The 12 December rerun used [`e4eb516`](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/e4eb516643ceeae2cd2cce9cced053bfd22baafe), CPython 3.12.16 and two workers on a shared Linux x86-64 host. Use the [campaign commands](../companions/discovery/CAMPAIGN.md#run-locally) from a clean checkout of that commit. Compare the receipt digests in `study.md` with the [recorded results](../verification/measurements/alpha2/campaign.json). Machine load affects elapsed time and throughput.

| Partition | Attempts | Verified | Stopped at 600 | Independent replay |
| --- | ---: | ---: | ---: | ---: |
| Development | 13,824 | 9,594 | 4,230 | 51.207 s |
| Held out | 41,472 | 28,857 | 12,615 | 83.983 s |

Both replays completed with zero failures and zero retries. The separate 144-attempt sentinel produced 94 proofs and 50 expected stops. Across the two main partitions, all 4,608 deterministic records matched the [earlier v3 archive](#recheck-the-historical-archive) after validating and removing only the commit-dependent group and attempt IDs. This includes the proofs, routes, work counts and outcomes. Each revision has its own receipt digest.

## What the campaign counted

The [generator](../companions/discovery/campaign_cases.py) built 1,536 six-dimensional problems, each with two distinct feasible points with the same requested scalar. Three equation orders gave 4,608 ordered goals. Six policies at two construction budgets gave **55,296 attempts**. An independent checker replayed all 38,451 verified outcomes. The remaining 16,845 exhausted 600 units and returned no certificate. All 27,648 high-budget attempts verified.

| Engine and policy | Development verified at 600, of 1,152 | Held-out verified at 600, of 3,456 | Held-out verified at 100,000, of 3,456 |
| --- | ---: | ---: | ---: |
| Discovery direct | 411 | 1,239 | 3,456 |
| Discovery quotient | 372 | 1,122 | 3,456 |
| Discovery auto | 495 | 1,497 | 3,456 |
| Strategy qualified | 408 | 1,233 | 3,456 |
| Strategy quotient-auto | 519 | 1,554 | 3,456 |
| Strategy quotient-ordered | 477 | 1,476 | 3,456 |

The engines charge different operations. Compare work within one engine. Both limit normalized width to 4,096 bits. Each independent primary or auxiliary proof check gets a separate 10,000,000-unit allowance. A construction stop leaves the goal open.

- The 321 additional `quotient-auto` completions came from sparse rank-two goals of length 24 (216) and 48 (39), dense rank-two goals of length 24 (15) and sparse rank-three goals of length 12 (51).
- Canonical ordering eliminated work and width stops on the archived order controls. In the larger held-out trial, all 24 losses against `qualified` occurred on sparse rank-three goals of length 12.
- Within discovery, auto gained 258 completions over direct with zero losses at 600. Forcing quotient gained 474 and lost 591.

## Separate direct savings from routing

The [three-way comparison](../companions/discovery/ABLATION.md) reran the public goals with an intermediate control. Restricting the residual check to free columns raised held-out completions from 1,233 to 1,284 (**+51**). Enabling automatic quotient routing then raised them to 1,554 (**+270**). The first change saves $2r^2$ charged operations at rank $r$. For example, at rank three a direct cost of 615 falls to 597 and fits under 600.

Scoring an input as solved if **any** order succeeds changes the counts to 432, 432 and 534 out of 1,152. Trying three orders can consume three search budgets. These scores answer a different question from the single-order comparison.

Run the diagnostic from the current repository root with Python 3.12 and new output directories. The smoke trial checks one family. Only the full comparison scores both partitions.

```sh
python3 -B companions/discovery/study_ablation.py --smoke --out target/ablation-smoke
python3 -B companions/discovery/study_ablation.py --out target/ablation-full
```

Read `results.json` for counts and paired intervals, `ablation.csv` for individual outcomes and `timings.json` for host observations. To construct and independently replay a fresh campaign in separate processes, use the [campaign protocol](../companions/discovery/CAMPAIGN.md).

## Recheck the historical archive

The [initial implementation](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/401152ae31eaf90b55a8ef8c6d39d39846f7f203) and the [later reporting change](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d9728a2debb186ede6d4fa050083cab2147a425b) share the measured solver, generator, worker and verifier. The public commit `401152a` has the same tree as the measured local commit and different commit metadata.

| Identity | SHA-256 or Git object |
| --- | --- |
| Measured Git tree | `8c37801a46be625f4ac1d0835951ec52119334d6` |
| Local commit recorded in the archive | `1f60969aba172bf4cadfea93f2a7092dfa0d76c7` |
| Development deterministic receipt set | `f0e91edf611c96ed6822e8788bdefe17cfefe9e784e799b889f075783371523d` |
| Held-out deterministic receipt set | `038e21373a56efffbb3d6e85a3ca23e7349320cd59de79659d451f477372272d` |

For the archived v3 evidence, use a full clone with the [17da209 reporting revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/17da209ab139cbec3857474d0581d849d62e5606). The merged alpha.2 source changed `strategy/engine.py` and `strategy/product.py`, so its file digests differ from the archive. Run the commands below from the repository root in Bash with Python 3.12 and `sha256sum`. They create a temporary worktree. Replace the first path with a writable copy of the extracted archive containing `SHA256SUMS`, `development/` and `heldout/`. The report writer replaces each partition's `study.md`, `study.json` and `attempts.csv`.

```bash
set -e
archive=/absolute/path/to/extracted-v3-evidence
(cd "$archive" && sha256sum --check SHA256SUMS)
review=$(mktemp -d)
git worktree add --detach "$review" 17da209ab139cbec3857474d0581d849d62e5606
mirror=401152ae31eaf90b55a8ef8c6d39d39846f7f203
python3 -B "$review/companions/discovery/study_report.py" development --out "$archive" --mirrored-commit "$mirror"
python3 -B "$review/companions/discovery/study_report.py" heldout --out "$archive" --mirrored-commit "$mirror"
git worktree remove "$review"
```

Compare each regenerated `study.md` replay digest with the table. The report checks the original goals, certificates and receipt identities. Host timings are separate from the deterministic digest. The mirror option is for offline review only. It cannot resume a run or unlock another partition.

## Additional trials on alpha.2

**When should you reduce a problem first?** The [fixed study](../companions/discovery/synthetic-width-baseline.csv) reproduced the archived CSV, proof bytes and 306 checks. The four examples below all use synthetic 512-bit coordinates. The percentages compare charged construction operations within discovery. A negative saving means extra work.

| Input | Direct | Quotient | Work saved |
| --- | ---: | ---: | ---: |
| Reference | 370 | 283 | 23.5% |
| Short sparse | 118 | 231 | −95.8% |
| Long dense | 1,580 | 531 | 66.4% |
| Medium dense | 1,354 | 988 | 27.0% |

All three alternative strategy policies verified 18 of 24 archived cases at 600 units, up from 12. The six remaining dense medium cases were open. The [ordering study](../companions/discovery/strategy/GUIDE.md) reproduced the earlier deterministic report across 252 equation orders and 512 word prefixes.

**When should you reuse a calculation?** The [timing study](../companions/discovery/CAMPAIGN.md#paired-timing-and-optional-arithmetic) rotated 1,728 attempts. In the separate reuse trial on dense 512-bit inputs of length 48, median setup took 11.23 ms at rank two and 12.62 ms at rank three. Of 1, 4, 16 and 64 queries, the first positive paired median savings including setup occurred at 64 and 16 respectively. The earlier run gave the opposite order. Measure the actual batch size before caching.

The integer dot trial took 112.72 ms versus 145.36 ms for ordinary direct evaluation across 12 sentinel cases. In the quotient route the integer variant took 101.37 ms versus 89.64 ms. The native quotient helper took 166.11 ms including startup. These medians cover five runs per variant. All 360 outcomes matched their within-route evidence and charges.

For a repeated word of length 128, constructing and checking the [product graph](../companions/discovery/study_products.py) at dimension four took 2,080 operations versus 4,096 for direct action. At dimension six the graph used **6,984 vs. 9,216** operations yet took **14.48 vs. 12.40 ms** median wall time. The original certificate was checked separately outside the timed kernels. The [motif study](../companions/discovery/MOTIFS.md) adds 12 tests of repeated subwords.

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

These observations describe finite workloads. Independent review of the proposed production scope remains open. See [release status](RELEASE_STATUS.md) for the separate qualification process.
