# Separating direct arithmetic savings from quotient routing

This optional, offline diagnostic addresses E05 and E08. It runs the existing [synthetic observable generator](campaign_cases.py) and [strategy solver](strategy/engine.py) on the already public development and held-out partitions. It leaves the [v3 campaign](CAMPAIGN.md), its case commitments, its archives and the production search defaults unchanged.

## Run the comparison

Use Python 3.12 from the repository root. Choose a new directory for every run. The smoke command checks the three orders and three widths of one development family. Only the full command produces scores for the two partitions.

```sh
python3 -B companions/discovery/study_ablation.py --smoke --out target/ablation-smoke
python3 -B companions/discovery/study_ablation.py --out target/ablation-full
```

[The diagnostic](study_ablation.py) makes five calls for each of 4,608 ordered goals. Its two direct controls at 100,000 work units establish the work difference and a reference certificate. Three attempts then receive 600 work units each, in rotating order with fresh budgets. All five use a 4,096-bit limit.

| Column | Mode | Policy | What changes |
|---|---|---|---|
| base | auto | qualified | Original direct evaluation for this generator |
| free | direct | quotient-auto | Prepared propagation and residual checks restricted to free columns |
| auto | auto | quotient-auto | Also allows checked quotient routing |

For rank $r$ in dimension $n$, the reduced constraints have an identity matrix in the pivot columns. Those columns already determine the dual weights. On these generated problems the residual calculation charges $2rn$ operations in the original direct path and $2r(n-r)$ with the free-column check. The program verifies the saving of $2r^2$ and equality of all other charged direct stages on every case. At rank three, a direct cost of 615 falls to 597. That explains a new completion even when the algorithm never attempts a quotient.

Every successful certificate passes [fresh admission](campaign_archive.py) against the original goal and oracle, including separate checking of any auxiliary quotient. The primary evidence must equal the high-budget direct evidence. A resource stop contributes zero to coverage and must carry no evidence. The full run checks the original ordered goal and oracle commitments for both partitions. It also checks the source fingerprint before and after the sweep.

## Read the output

- `ablation.csv` records the canonical goal SHA-256, generator coordinates, capped outcomes, actual automatic route and direct control costs. Join it to an existing campaign by goal digest.
- `results.json` is written last. It binds the CSV digest, diagnostic and campaign source fingerprint, commitments, denominators, gains, losses and paired intervals. The intervals use the [campaign estimator](study_report.py) with 10,000 resamples of whole seed blocks. A single block has no interval.
- `timings.json` keeps host-specific samples separate from the deterministic results. It summarizes process CPU time, p95 wall time and completions per CPU hour for each arm and both controls. Measurements include the solve and fresh admission. They exclude generation, aggregation and file output. The single-process diagnostic does not sample RSS. Timing comparisons need a separate quiet-host study.

## Reference observations

A three-way replay of the v3 generator at [17da209](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/17da209ab139cbec3857474d0581d849d62e5606) supplies the following regression targets for the three-way comparison.

| Scoring rule | Counted units | Base | Free | Auto |
|---|---:|---:|---:|---:|
| Development, ordered goals | 1,152 | 408 | 426 | 519 |
| Held out, ordered goals | 3,456 | 1,233 | 1,284 | 1,554 |
| Held out, all orders succeed | 1,152 | 396 | 423 | 504 |
| Held out, any order succeeds | 1,152 | 432 | 432 | 534 |
| Held out, all widths and orders succeed | 384 | 132 | 141 | 168 |
| Held out, any width and order succeeds | 384 | 144 | 144 | 178 |

The held-out gain of 321 ordered completions separates into 51 from the direct improvement and 270 from adding automatic routing. These are sequential contrasts. Under the any-order rule the first change adds no new inputs and automatic routing adds 102. Grouping by block, rank, lift and length leaves 34 additional families. The width variants have different right-hand sides. Trying multiple orders costs multiple attempts, so an any-order score cannot be advertised as a single 600-unit solve.

These fixtures can show regressions and explain mechanism. Estimating generalization requires new unseen seeds and families. The diagnostic uses the same interpreter for proposals and replay. Retain the separate-process campaign for archive qualification.
