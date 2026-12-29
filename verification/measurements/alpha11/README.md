# Alpha.11 source qualification

The [source revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/9f087b2c1016b33d548adc44a5838f6f65032107) uses Rust 1.100.1, Python 3.12.16 and Lean 4.37.1 on x86-64 Linux. The solver runs use release builds. The client runs use MCP 0.9.0. The [manifest](manifest.json) identifies the mathematical replay source, seed commitment, scripts and exact evidence files. The [release checklist](../../../docs/ALPHA11_RELEASE_CHECKLIST.md) tracks production and downloads separately.

## Outcomes

| Test | Expected and observed | Evidence |
|---|---|---|
| Development | 72 proved, 24 refuted, 24 open. Rejected 384 alterations. | [Questions](development.jsonl) · [Proofs and stops](results/development.proofs.jsonl) · [Measurements](results/development.measurements.json) |
| Holdout | 72 proved, 24 refuted, 24 open. Rejected 384 alterations. | [Questions](holdout.jsonl) · [Proofs and stops](results/holdout.proofs.jsonl) · [Measurements](results/holdout.measurements.json) |
| Historical composition | Both archived and freshly produced proofs give 26 certifications and 22 obstructions. Ten fresh conclusions explicitly assert strong convergence. All 48 substitutions failed. | [Original proofs](../pr64/results/proofs.json) · [Separate replay totals](results/history.json) |
| Installed launch suite | Nine positive, one negative, two expected stops. A thirteenth request changes the IF2 rule and verifies a projected obstruction. | [Launch records](results/launch.jsonl) · [Driver](../../../companions/solver/tests/alpha11/stdio_gate.py) |
| Additional installed cases | 25 formal cases including changing ranks, second pivot, sparse resets and the limit target. A separate J05 case supplies a finite comparison and leaves three obligations. | [Requests, plans, proofs and restarts](results/installed.jsonl) · [Driver](../../../companions/solver/tests/alpha11/test_installed.py) |
| Finite arithmetic | 625 matrices. Counts for zero, one and two cancellations were 81, 440 and 104. There were 248 image members and 377 nonmembers. | [Independent two-by-two calculation](../../../companions/solver/tests/test_schur_composition.py) |
| Discovery | All 28 earlier development prompts and seven new workflow prompts ranked an accepted guide first. Of 71 earlier held-out prompts, 68 ranked first and all 71 appeared in the top three. All 14 abstention controls stopped. | [Rankings](../workflows/current.json) · [New prompts](../workflows/alpha11.json) |

The two new corpora contain **240 distinct questions**. In each, every stratum has six positive, two negative and two open objectives. The strata cover graded sources, hidden block pivots, products, sums, completions, lags, compatible sweeps, tensors, towers, conditions, classes and operads. Each request carries the exact rule, target and budget. The [generator](corpus.py) records the mathematical reason for each expected answer separately from solver code.

Of 240 requests, 192 have decisive formal receipts. The other 48 exercise an unsupported residual or a deliberately insufficient work or attempt budget. They are counted as stops. Replay checks the recorded reason for a stop. A fresh producer run is needed to reproduce search behavior. A negative decision concerns the requested predicate. In particular, proving that a condition is empty refutes the corresponding instance.

Each decisive proof was checked again without a native producer. The [negative controls](qualify.py) change arithmetic, an inference edge, target or assumption, and the formal declaration. The arithmetic controls rebuild dependent hashes. There were zero false accepts in 768 trials. These are structured tests of the selected families. They give no estimate of success on arbitrary research questions.

### Provenance

The [original commitment](seed-history.txt) became unusable when a workspace reset lost the unopened seed. The [replacement commitment](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/c836dc3291885523944cf45cc42102e169acbb46) preceded the [candidate freeze](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/f6d121c8769ecd058e6e67e621ebcbd16dd706b9). The generator, expectations and budgets were unchanged. The [revealed seed](holdout.seed) includes its final byte as stored. The first [development](results/first/development.json) and [holdout](results/first/holdout.json) summaries retain their original receipt hashes. Later runs after the source and checker changes are regression runs. The proof files above belong to the later replay source.

The installed driver uses a producer, a second installation with no native producer, and a fresh restart. Two cases resumed retained reductions. In 22 cases an atomic step stopped before spending an attempt and the new session retried it. One single-step case was repeated. All recovered proofs matched the originals. The launch driver also tests the J06 prefix and resume. These are scripted MCP trials. The discovery scores use deterministic retrieval. No live model score is claimed.

## Cost

The [full timing tables](TIMINGS.md) include all twelve representatives, individual samples, work counters, peak memory, payload sizes and p95. On the common 48 historical questions, alpha.10 and alpha.11 CLI solve medians were 2.205 and 2.266 ms. Check medians were 1.928 and 1.952 ms. The candidate was 2.8% slower for solve and 1.2% slower for check in this run. No subject-level matched median increased by 20%.

The [matched experiment](compare.py) alternates build order, launches each CLI from scratch 23 times per question and checks the same mathematical conclusion. It includes process startup and JSON. These historical questions request native arithmetic. Use [the phase experiment](latency.py) for the separate formal costs. It uses the first positive development instance in each stratum, three fresh processes and 20 further calls in the last process. Each native call launches a CLI. The review process may reuse previously audited imports and exact compiler results. The MCP session stays open for the warm calls. Initialization is separate. The cold p95 is the largest of only three observations. Other builds ran on the same host, so small differences should be remeasured before drawing a speed conclusion.

## Reproduce

From the repository root, set `LEAN` to the pinned executable. Independent replay needs Python and Lean. The structural check verifies hashes, regenerated questions, labels, archived receipts, timing statistics and restart records.

```sh
p=verification/measurements/alpha11
out=$(mktemp -d)
python -IBS "$p/evidence.py"
python -IBS "$p/report.py" --check
for name in development holdout; do
  python -IBS "$p/qualify.py" --corpus "$p/$name.jsonl" --lean "$LEAN" \
    --archive "$p/results/$name.proofs.jsonl" --out "$out/$name"
  cmp "$out/$name/measurements.json" "$p/results/$name.measurements.json"
done
```

For fresh solutions build the [native worker and CLI](../../../docs/ALPHA11.md). Set `cli`, `NATIVE` and `PRODUCER_PYTHON` to absolute paths. For the historical comparison, `PRIOR_CLI` is the same release build from [alpha.10](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee).

```sh
python -IBS "$p/history.py" "$cli"
for name in development holdout; do
  python -IBS "$p/qualify.py" --corpus "$p/$name.jsonl" --lean "$LEAN" \
    --solver "$cli" --out "$out/fresh-$name" --save "$out/$name.jsonl"
  cmp "$out/$name.jsonl" "$p/results/$name.proofs.jsonl"
done
python -IBS "$p/compare.py" --prior "$PRIOR_CLI" --current "$cli" --out "$out/compare.json"
python -IBS "$p/latency.py" --archive "$out/fresh-development" --solver "$cli" \
  --native "$NATIVE" --python "$PRODUCER_PYTHON" --lean "$LEAN" --out "$out/latency"
```

### Full installed replay

The optional [stdio runner](installed.py) sends both panels through installed MCP processes. Use separate virtual environments for the producer and reviewer, with the wheel installed in each. Leave the reviewer free of native tools. Each command writes one record per question with the original input digest. Append `--corpus development` or `--corpus holdout` to run one panel at a time.

```sh
python -IBS "$p/installed.py" --phase solve --python "$PRODUCER_PYTHON" --native "$NATIVE" --lean "$LEAN" > "$out/solve.jsonl"
for phase in check controls; do
  python -IBS "$p/installed.py" --phase "$phase" --python "$REVIEWER_PYTHON" --lean "$LEAN" > "$out/$phase.jsonl"
done
```

For the two panels together, expect 240 plans and 240 solve responses. The reviewer checks the 192 decisive proofs and records why the other 48 have no proof. The controls phase tests 768 alterations. A forbidden assumption must fail at input validation. The other changes must fail certificate review. Both failures must leave the mathematical status undetermined. These calls include compiler work and can take considerably longer than the in-process replay.

Follow [the client walkthrough](../../../docs/ALPHA11.md#reproduce-the-gates) for the installed drivers. Exact proof pins can change with the verifier. For historical byte replay, use the revision identified with that archive. Keep historical records separate when generating a new set.
