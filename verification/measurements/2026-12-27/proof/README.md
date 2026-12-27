# Proof construction, replay and discovery on 27 December 2026

These runs used [merged source `a598844`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a598844914bbc272e6ca3da66e9015ff86b64d77) on shared Linux x86-64 hardware with an AMD EPYC 9V74, CPython 3.12.16, Node 24.24.0 and Rust 1.100.1. Each job used one CPU except the two-worker campaign. Other jobs ran concurrently. Treat elapsed times as local observations. The public held-out partitions test reproducibility. The earlier [alpha.2](../../alpha2/campaign.json) and [alpha.4](../../alpha4/README.md) records retain their original source identities and timings.

## What changed in coverage?

- **[Construction](construction.json)** recorded all 24 expected outcomes across six fixtures and four routes. No wrong claim was accepted. On 24 inconsistent LPs at a two-solve cap, the [pre-audit source](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/71b0f1bd70a7ddf59f9c5dd745534842e53508bb) stopped on all 24. The merged planner found 24 independently checked infeasibility witnesses. At 256 solves with column reduction, coverage was 16 versus 24. Unequal completion counts make timing ratios misleading. Separate controls using 96 duplicate-rich LPs recovered 1, 26, 51 and 83 direct answers at caps 2, 8, 32 and 256, compared with 26, 90, 96 and 96 with column reduction.
- **[Strategies](strategies.json)** reproduced the completed-case lists for all four policies on 24 protected inputs, plus 306 v2 replays and 512 prefix controls. On six research cases with 16 alternating pairs, both routes verified four cases. Only automatic routing closed the interior filter. Both left the work-limit case open. The cold commuting case took 92.50 ms direct and 12.28 ms automatic at the median. `total_ns` includes preparation, retained setup where applicable, search, admission and independent recheck. `process_ns` also includes process startup and output.
- **[Observable campaign](observable.json)** independently replayed 55,440 attempts with zero failures or retries. At 600 work units the held-out split gave 1,233 of 3,456 ordered goals for `qualified` and 1,554 for `quotient-auto`, with 321 gains and no losses. The [ablation](../../../../companions/discovery/ABLATION.md) repeated five attempts on each of 4,608 goals. It attributed 51 of those gains to direct arithmetic and 270 to quotient routing. These counts match the earlier trials. The ordered CSV digest matched the earlier ablation. Across all held-out attempts, quotient routing raised p95 elapsed time from 23.35 to 32.89 ms and delivered 10.7% fewer verified results per CPU hour. On just the 1,233 matched completions the throughput ratio was 1.007. The default stays `qualified`.
- **[Sparse replay](linear.json)** accepted eight fixtures and rejected 26 controls in Python, Node, native Rust and the SDK in single-call and batch modes. The degree-five example occupied 70,730 proof bytes and used 4,597 work units. This host lacked the WASI target. The [GitHub job on the same merge](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52043772701/job/160918401037) ran the [full cross-runtime check](../../../../companions/proof-verifier/SPARSE.md) and reported agreement on all 34 cases including WASI. It also matched 88 native Zeta-23 receipts and rejected all 88 altered goals.

| Campaign partition | Attempts | Verified | Open | Run seconds | Separate replay seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sentinel | 144 | 94 | 50 | 2.824 | 0.972 |
| Development | 13,824 | 9,594 | 4,230 | 115.444 | 39.836 |
| Held out | 41,472 | 28,857 | 12,615 | 387.873 | 118.485 |

## What did the timings cover?

[Node samples](node.json) report milliseconds per call. The harness checked identical encoded proof bytes and replay against the same target. It then measured nine alternating pairs after two warm-ups. We took the median current/baseline ratio within each workload and then the median across workloads. The observed time changes were −15.31% against alpha.1 (10 common workloads), −0.67% against alpha.3 (12) and −2.04% against the pre-audit control (12). Alpha.1 lacks the complement rule. The small differences on the newer controls do not establish an improvement. The LP pairs in [construction.json](construction.json) use two warm-ups and seven pairs of 24-case batches, with baseline first in each array and JavaScript times rounded to a nanosecond.

[Filter and weighted stream samples](filters.json) compare three alternating pairs in fresh Python processes against the same earlier baseline as the [alpha.4 study](../../alpha4/research.json). Both arms produced the same cell data, 63 work charges, three search results and dense answer `[117973, 33861]`. SHA-256 digests in this rerun use the compact JSON encodings in [the driver](paired_filters.py). The archived work-charge hash matched. All three scaled LP probes changed from open to verified. Two separate panel builds agreed on 1,000 seeded controls, 39 optimum proofs, one equal-endpoint interval and 23 strict intervals.

| Task | Median CPU seconds on `187d206` | Median CPU seconds on `a598844` |
| --- | ---: | ---: |
| Generate 28,672 cells | 7.793 | 1.729 |
| Replay 63 packets after input loading | 3.844 | 2.756 |
| Search at height 4,096 for 7/6 | 2.911 | 2.307 |
| Search at height 4,096 for 33/32 | 2.673 | 1.853 |
| Search at height 4,096 for 9/8 | 0.566 | 0.381 |
| Read and solve 1,048,576 weighted words | 12.040 | 7.215 |

[Discovery](discovery.json) retains five per-lane construction totals over 12 sentinel cases, with and without the native helper. Construction includes native startup and excludes independent replay. All checked outputs matched. The one-process rotations retain ten cycle totals per lane and cap after two warm-ups. Across five checked reuse trials the first tested prefix with positive median time saved after setup was 16 queries at rank two and four at rank three. The ordered products include eight midpoint cases and twelve motif comparisons, each reporting five-trial medians. For all four generated-word motif controls the graph cost more work than direct evaluation.

[Linear controls](linear.json) include three-run median sparse product and full checker times, seven-run median sign-classification times and single-run affine apartment measurements for ranks three through six. All three elliptic correction routes checked 28 subsets and rejected 156 omissions each. Their first supports differ. The pivot experiment ran twice, first in Python and then with 21,246 first-row comparisons against the public Rust library. Stress tests on 133 inputs found both rescues and losses under alternative pivot choices. Timing and allocation arrays follow that order.

## Repeat from a full checkout

Use Bash with the measured revision checked out cleanly. Point `D` at this directory in a separate documentation checkout. Set `BS` to a trusted local Beilinson–Soulé Git repository containing `70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc`. The external script validates three source blobs at that revision. The Python environment had NumPy 2.5.5, SciPy 1.18.1 and python-flint 0.9.0. Select trusted release binaries via `ENCABULATOR_VERIFIER` and `ENCABULATOR_LINEAR`. This run reused binaries from `71b0f1b` with unchanged verifier and linear sources. For the optional native helper and pivot probe we linked the merged release libraries directly with rustc. The [helper build](../../../../companions/discovery/native/README.md) and [probe build](../../../PIVOT_POLICIES.md) also give Cargo instructions. Set `HELPER` and `PROBE` to the corresponding executables.

```bash
set -euo pipefail
out=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for spec in alpha1:488b503371d1d573824d6c4b9493afd468dec7fa alpha3:c30854aaafbf9f6f29304fc752734cf9ab77c053 audit:71b0f1bd70a7ddf59f9c5dd745534842e53508bb filters:187d2065baf07a6898fdcc1854bb1a07a7386473
do
  mkdir "$out/${spec%:*}"
  paths=(companions/proof-runtime)
  if [[ "${spec%:*}" == filters ]]; then
    paths=(companions/discovery verification/check_proof_v1.py qa/integration/filter)
  fi
  git archive "${spec#*:}" "${paths[@]}" | tar -xf - -C "$out/${spec%:*}"
done
node verification/compare_node_proofs.mjs "$out/alpha1"
node verification/compare_node_proofs.mjs "$out/alpha3" --include-complement
node verification/compare_node_proofs.mjs "$out/audit" --include-complement
node verification/compare_proof_construction.mjs "$ENCABULATOR_VERIFIER"
node --test companions/proof-runtime/domains/linear-program*.test.mjs companions/proof-runtime/test/linear-program-proof.test.mjs
node "$D/paired_lp.mjs" "$out/audit"
python3 -B verification/compare_research_routes.py --output "$out/routes.json"
python3 -B verification/research/filter_panels.py --out-dir "$out/panels"
python3 -IB "$D/paired_filters.py" --baseline "$out/filters" --candidate "$PWD" --panels "$out/panels"
d=companions/discovery
python3 -B "$d/strategy_study.py" --output "$out/order.json" --timings "$out/order-times.json"
for split in sentinel development heldout
do
  python3 -B "$d/campaign_v3.py" run "$split" --out "$out/campaign" --workers 2
  python3 -B "$d/campaign_v3.py" replay "$split" --out "$out/campaign" --workers 2
  python3 -B "$d/study_report.py" "$split" --out "$out/campaign"
done
python3 -B "$d/study_ablation.py" --out "$out/ablation"
python3 -B "$d/study_timing.py" --out "$out/timing.json"
python3 -B "$d/study_products.py" --out "$out/products.json"
python3 -B "$d/study_products.py" --motifs --out "$out/motifs.json"
python3 -B "$d/compare_discovery.py" --out "$out/dots.json"
python3 -B "$d/compare_discovery.py" --native-helper "$HELPER" --out "$out/native-dots.json"
python3 -IB verification/test_sparse_linear.py
python3 -IB verification/test_sparse_linear.py --measure
python3 -IB "$D/native_sparse.py" "$ENCABULATOR_VERIFIER"
python3 -IB verification/test_zero_product.py --benchmark
python3 -IB verification/test_zero_product.py --end-to-end
python3 -IB verification/test_flag_descent.py --benchmark
python3 -B verification/compare_pivot_policies.py
python3 -B verification/compare_pivot_policies.py --rust-probe "$PROBE"
r=qa/integration/beilinson-soule/relations
python3 -IB "$r/affine_bench.py"
python3 -IB "$r/elliptic_compare.py" "$BS" --full
```
