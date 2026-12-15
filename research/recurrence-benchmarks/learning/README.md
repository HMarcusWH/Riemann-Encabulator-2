# Recurrence reuse after screening and native fallback


## Result on dc1c653

The updated policy verified 1,400 of 1,400 exact recurrences. The old policy verified 855 of 1,400. The checks reproduced all 11,650 earlier control outcomes and the exact set of 1,400 earlier source proofs. Two runs matched on all 15,850 attempts apart from clocks. All 3,151 altered or nonminimal proofs were rejected.

| Arm | Primary 1,000 | Follow-up 200 | Confirmation 200 | Primary wall seconds |
|---|---:|---:|---:|---:|
| A | 733 | 148 | 149 | 5.02 |
| C | 613 | 122 | 120 | 5.17 |
| no_lookup | 805 | 165 | 166 | 5.46 |
| history_screened | 812 | 169 | 171 | 4.97 |
| history_default | 1000 | 200 | 200 | 7.01 |
| retrained_screened | 909 | 189 | 188 | 4.89 |
| retrained_default | 1000 | 200 | 200 | 6.06 |
| wide | 1000 | 200 | 200 | 4.25 |
| BM | 1000 | 200 | 200 | 3.95 |

On the old histories, screening solved 1,152 tasks and fallback recovered 248. On the new histories, 1,286 were solved before fallback and 114 needed it, a 54.0% reduction in calls. Of those 1,286, 867 reused exact known laws. The other 419 tasks required a law absent from the applicable prior state. Retraining removed 136 fallback calls and introduced two others. Full Hankel alone also solved every case and took less time overall. The primary wall time column sums per-attempt search and proof costs and any state updates made by that arm. The screened-only diagnostics borrow frozen states from another arm.

## Design

- Reuse the exact input banks from revision 9cd5cb1. The primary panel contains 20 ordered batches of 50, with 10 domain labels and 19 generator families. The two additional 200-case panels are the previous follow-up and confirmation banks. All 1,400 visible prefixes differ from each other and the historical 130. These are matched regression panels. The earlier results were known before this integration.
- Each proposal receives a 32-term integer sequence, a prior state and a native worker. The search has no access to the matrix, the task identifier, its family or the reference polynomial through that interface. All predictions for a batch are frozen before scoring, and only the primary batches update state. Code and data share a process. This tests algorithmic separation.
- The model-specific judge constructs an exact certificate. Its independent verifier reconstructs the observations from the matrix and checks the recurrence residuals, degree bounds, monic form and nonsingular leading Hankel block. A proposal only scores after validation. Every successful route on a task must produce the identical proof. The digest of the complete set of 1,400 proofs must equal the earlier benchmark.
- Every run rechecks the old score for each historical control prediction, validates all 21 previous C states by reproducing the transitions, and compares the screening-only result with the prior experimental wrapper. Deliberate negative tests change the determinant and task ID of each proof. For the 351 models with room to increase degree, the harness also constructs a valid annihilator by multiplying by the shift variable. Residuals stay zero and the leading determinant vanishes. The verifier must reject this nonminimal law.
- Timings are single observed wall times per attempt on one CPU of a shared Linux host, with a persistent native worker and rotating arm order. Search, construction, independent replay and state maintenance are accounted for separately. The default may use a complete 16×17 native Hankel pass in addition to the bounded search. Any improvement from that extra pass is a coverage result under different search budgets. Native operation counts exclude Python work, including determinant tests. This is a separate engineering comparison and preserves the earlier locked study.

## Arms

| Name | Behavior |
|---|---|
| A, B, C, D | Original reset, stored facts, stored facts with methods, and conventional symbolic reuse |
| wide, BM | Complete native Hankel and rational Berlekamp–Massey controls |
| no_lookup, ablated | Original C states with whole-law lookup disabled, or learned programs removed |
| C0, C1, C5, C10, C15 | Selected old states on the same last 50 primary sequences |
| history_screened | Integrated screening without fallback on the original frozen C histories |
| history_default | Integrated screening with native fallback on those same histories |
| retrained_default | New policy retrained from an empty state using only its own verified outcomes |
| retrained_screened | Screening alone applied to the new policy’s previous states. It shares retrained_default’s history |

Stored facts must fit the observed terms and pass the leading determinant test. Invalid matches leave the search free to try other facts and the existing method search. A mathematical miss can invoke a separate native pass. New training uses the original C update mechanism on its own verified proposals. Both follow-up panels use the same fixed post-generation-20 snapshot without further updates.

## Reproduce

From this directory use Python 3.12.16 with SymPy 1.14.0, Rust 1.85.1, the source checkout containing screened.py and the locked Rust dependencies in the local Cargo cache. An optional CARGO_VENDOR_DIR can point to an existing vendor directory instead. Choose an available CPU in place of CPU 2 if necessary.

```bash
sha256sum --quiet -c INPUTS.sha256
bash build.sh "$CHECKOUT"
taskset -c 2 python3 -IB run.py "$CHECKOUT" fresh
python3 -IB audit.py "$CHECKOUT" fresh
```

If ACC_BIN is set, the script uses that worker. The measured run uses the previous worker binary on unchanged SHA-checked native sources. To audit the supplied records directly, run `python3 -IB audit.py "$CHECKOUT" results`. This reconstructs the scores and verifies the stored proofs and mutations without rerunning the native discovery loop. A full rerun checks the transition process.

The inputs folder carries the original banks, generation hashes, 21 frozen C states and compressed control outcomes. Results include summary.json, attempts.csv.gz, the frozen predictions, timeline, update measurements, transition records, retrained states and certificates. For reproducibility compare the substantive fields, excluding clocks. Each attempt timing is measured in nanoseconds.

## Replication

The full experiment ran twice with matching source hashes. The first run used the local implementation before the integration commit. The second used the committed implementation and supplies the raw results. The compact replication.json lists both revisions, the combined search, construction, verification and update times by policy and panel, SHA-256 values of the matching result archives, and the digest and count of identical attempts after dropping timing columns. Independent future runs can be compared using `python3 -IB compare.py results fresh`.

The primary score counts 1,000 tasks. Repetition across policies, control arms, later panels and the second run is separate. The 200 cases in each later panel measure regression on matched inputs. They are intentionally the same draws used before integration.

For a separate count of tasks with a previously known law, run `python3 -IB coverage.py results`. Each comparison checks the true minimal polynomial for membership in the state available before that batch. The classifier runs only after predictions and proofs are fixed. In development a law can recur within a batch. Both follow-up panels use the same frozen final state, so no task from these panels contributes to later predictions.
