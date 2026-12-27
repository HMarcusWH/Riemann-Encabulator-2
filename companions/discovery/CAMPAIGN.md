# Checked observable experiments

The primary comparison asks how many original observables a strategy can verify within a fixed construction budget. Some examples have two distinct exact solutions with the same observable. The generator deliberately constructs that property. Coordinate bit width has no interpretation as a security level.

The default observable strategy remains `qualified`. Use `--policy quotient-auto` for the experimental route, `--policy quotient-ordered` for canonical equation ordering or `--policy quotient-growth` for the additional pivot experiment. The [strategy guide](strategy/GUIDE.md) covers cache identity and explicit controls. The [separate boundary comparison](#additional-boundary-comparison) evaluates `quotient-span` without changing the original six lanes.

The [27 December rerun](../../verification/measurements/2026-12-27/proof/README.md) uses the same public partitions. Repeating the held-out split tests reproducibility. A new generalization claim would need fresh inputs. The [ablation study](ABLATION.md) isolates the direct arithmetic change on these partitions.

## Protocol

[The generator](campaign_cases.py) defines 32 blocks, ranks 2 and 3, dimension 6, two lifts, four word lengths (4, 12, 24 and 48), three coordinate widths (32, 128 and 512) and three equation orders. Each rank uses a rectangular basis with leading identity. The shift action generates every direction from the seed. Both lifted matrix families implement the same actions. The lower rows, observations, word prefixes and planted points come from domain-separated deterministic draws. Each order carries its own right-hand sides and its own goal digest.

For each goal an independent integer oracle applies full matrices in reverse order to two distinct feasible columns. Each must give exactly the same requested scalar. Changing an input or its order invalidates the original proof binding. The independent replay path regenerates the goal, checks the primary certificate against the original word, and checks any auxiliary certificate against a quotient goal reconstructed from the original operators and target.

| Partition | Blocks | Problems before reordering | Ordered goals | Attempts |
|---|---:|---:|---:|---:|
| Development | 0–7 | 384 | 1,152 | 13,824 |
| Held out | 8–31 | 1,152 | 3,456 | 41,472 |
| Total | 32 | 1,536 | 4,608 | 55,296 |

The six lanes are discovery direct, quotient and auto, then strategy qualified, quotient-auto and quotient-ordered. Each runs with 600 and 100,000 construction units and a 4,096-bit normalized width bound. The two engines have different charge schedules. A new independent checker gets up to 10,000,000 work units and 4,096 bits per proof. Within strategy, search, cumulative checks, fresh admission, physical work and auxiliary replay stay separate. Open attempts remain in the denominator. The 100,000-unit control must always complete.

The 12-group cross-host sentinel, archived v2 orders, challenge suite, negative controls and timing repeats are outside those totals. The separate challenge suite exercises ambiguity, inconsistency, rational signs, zero rows, cancellation, full dimension, 768-bit coordinates and a 128-step word. The old format rejects 1,024-bit components and overlong words. No parsing or search limits were raised.

## Run locally

Use Python 3.12 from a clean Git checkout. Run these commands from the repository root in order. Select a new output directory for each revision. Only one coordinator should write to a given output directory.

```bash
python3 -B check_build.py --tests
python3 -B companions/discovery/strategy_study.py --output target/order.json
for split in sentinel development heldout
do
  python3 -B companions/discovery/campaign_v3.py run "$split" --out target/campaign --workers 2 || exit
  python3 -B companions/discovery/campaign_v3.py replay "$split" --out target/campaign --workers 2 || exit
  python3 -B companions/discovery/study_report.py "$split" --out target/campaign || exit
done
```

The default job limit is 3,000 seconds and the maximum is 3,600. Stage allowances are 10 minutes for the sentinel, two hours for development and eight hours for the held-out split. They include completed construction and replay jobs. A 30-second deadline applies to a whole group of twelve attempts. Workers use a 1 GiB address-space cap on Linux and record whether it was enforced. High-water memory is unavailable on some systems, including Windows. Scheduling stops at 90% of a job's time or the 2 GiB checkpoint ceiling. The queue drains before returning exit code 3 for partial coverage. A timeout or transient filesystem error gets one retry. Unexpected mathematical outcomes stop the job and preserve the offending goal for inspection.

Use `--stop-after 144` on development to measure one block. Resume with the same run command without that flag. Groups are stable SHA-256 partitions. Atomic gzip checkpoints deduplicate envelopes by digest inside each group. They retain the originating run, attempt and host. Replay checks all expected IDs, admission costs and proof bindings. Interrupted writes and damaged groups are quarantined on resume. Unknown files, altered plans and conflicting complete sets stop processing. Separate timing records cannot change the deterministic receipt digest. Integrity checks detect drift. They do not authenticate an untrusted author or prove that a reported open attempt could never have been solved.

The held-out partition requires a complete development replay with no losses for quotient-auto and at least baseline coverage. Changing policy after seeing the test data requires a new protocol and new held-out blocks. The manual [workflow](../../.github/workflows/synthetic-campaign.yml) first compares Linux, Windows and macOS results. Choose development, then supply that run ID for heldout. Resume a partial job with the corresponding earlier run ID at the same commit. Preserve the final downloaded archive before its 14-day expiry. The workflow has read-only repository access. It cannot grant release approval.

## Interpret results

Review `study.md` together with `attempts.csv` and `study.json`. The latter includes stage charges, family-level losses and throughput on the identical subset of completions. The 95% interval uses 10,000 paired resamples of whole seed blocks. A positive gain requires the lower bound above zero. Investigate every prior loss and every family with more than 5% worse p95 wall time or peak memory. A speed-only promotion needs at least 10% more verified results per CPU hour. Worker RSS is cumulative. Timings are local observations.

For an offline archive made from an identical Git tree with different commit metadata, `study_report.py --mirrored-commit FULL_SHA` checks the measured tree and the coordinator bytes in that commit. It keeps the original measured identifiers and requires matching live verifier, generator, worker and engine digests. This option only applies to review. It cannot continue a run or unlock a new partition.

## Additional boundary comparison

Run the [paired study](study_span.py) from the repository root with a new output file.

```sh
python3 -B companions/discovery/study_span.py --out target/span.json
```

The two arms alternate on each input. Both must respect the same search and width caps. Every success undergoes independent replay against the original goal, including separate admission of any auxiliary quotient. Matched successes must have identical primary proofs. The report keeps search and aggregate work separate and lists any lost completions before failing the study.

| Inputs | Search cap | `quotient-auto` verified | `quotient-span` verified | Prior completions lost |
| --- | ---: | ---: | ---: | ---: |
| Sentinel, within development | 600 | 4/12 | 4/12 | 0 |
| Development | 600 | 519/1,152 | 591/1,152 | 0 |
| Held out | 600 | 1,554/3,456 | 1,770/3,456 | 0 |
| Development and held out | 100,000 | 4,608/4,608 | 4,608/4,608 | 0 |
| Additional generated inputs, seed 5824427 | 50–2,300 | 295/600 | 384/600 | 0 |
| Cancellation controls, dimensions 4–10 | 6–16 times dimension | 497/497 | 497/497 | 0 |

The [extra probe](strategy/GUIDE.md#try-a-quotient-at-the-word-length-boundary) closed [216 more held-out goals](../../verification/measurements/alpha9/samples/discovery.json) at 600 units. Search work fell from 1,748,715 to 1,740,969 units. Including admission, total work rose from 3,827,439 to 4,129,221 units. The generator and partitions are public. The coverage result measures these inputs and gives no general latency or completion guarantee.

## Paired timing and optional arithmetic

Run these separately on a quiet host. The timing command rotates lane order, discards two warmups and keeps ten measurements per stratum. Its separate reuse trial measures setup and prefixes of 1, 4, 16 and 64 independently checked queries over five repetitions. It starts fresh budgets for each query. Discovery's integer and native trials verify exact evidence equality. The experimental product graph checks every ordered interval and product. The ordinary original proof still has to pass full admission.

```bash
python3 -B companions/discovery/study_timing.py --out target/timing.json
python3 -B companions/discovery/study_products.py --out target/products.json
python3 -B companions/discovery/study_products.py --motifs --out target/motifs.json
python3 -B companions/discovery/compare_discovery.py --out target/dots.json
```

To include the optional Rust coordinate helper, build it as described in the [native guide](native/README.md) and supply its executable with `--native-helper` to the last command, choosing a new output file. Disable an experimental policy by omitting its switch. Drop its explicit knowledge entry to discard reused work.
