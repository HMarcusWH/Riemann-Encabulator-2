# Finite forecasts on the archived sequence panel

This opt-in experiment reuses the 46 sequence rows from the [theorem study](../../research/theorems/README.md). The model menu was chosen after the archive became public. These are engineering checks on known inputs. The frozen search, registry and theorem scores are unchanged. No finite match earns a theorem.

```sh
python3 -IB verification/research/sequence_followup.py
python3 -IB -m unittest discover -s verification -p test_sequence_followup.py -v
```

The [driver](../../verification/research/sequence_followup.py) checks the published input digests. It passes only 32 training integers to each search, fixes every prediction, then opens the held-out terms and original verdicts. Forecasts must match all 48 further terms exactly. Supplied claims are scored separately, outside search. The output preserves each first mismatch with its zero-based index and both values.

| Original native sequence verdict | Rows | Matched 48 | Mismatched | Abstained |
| --- | ---: | ---: | ---: | ---: |
| Proved | 31 | 31 | 0 | 0 |
| Supported | 1 | 1 | 0 | 0 |
| Unresolved | 8 | 7 | 0 | 1 |
| Falsified | 6 | 0 | 6 | 0 |
| Total | 46 | 39 | 6 | 1 |

## What the additional models cover

For the proposed model $a_n=b^n+\lfloor n/k\rfloor$, the search takes $b=a_1$ in the range 2–16. It takes the first departure from $b^n$ as a proposed $k\ge 2$ and checks every training term. An unbroken power gives no evidence of a step. The three fitted periods were 5, 9 and 19, with six, three and one visible jumps respectively. In the last case the assumption of periodicity rests on just one observed change.

Under that model, shifting by $k$ and subtracting the original staircase leaves 1. Thus $(E-b)(E-1)(E^k-1)$ annihilates the proposed model, where $E$ advances one index. The driver reports ascending taps. A separate computation multiplies powers iteratively, increments the step at each multiple of $k$ and checks all observed recurrence windows. The formula is conditional on the model. The observed sequence could deviate later.

| Template | Candidate construction | Independent finite check |
| --- | --- | --- |
| Set partitions | Bell binomial recurrence | Sum rows of Stirling numbers of the second kind |
| Integer partitions | Accumulate parts by size | Divisor sums and exact division by the index |
| Binary digit parity | Append the complement of each block | Population count modulo two |
| First 80 primes | Sieve below 512 | Trial division in increasing order |

Each named template matched its full 80-term fixture. For other prefixes the existing sample selector can fit a rational ratio or a constant recurrence through degree 12. It recovered the order-11 dense example. Independent residual checks validate the emitted forecasts before comparison.

## Controls

Three pairs of delayed controls share their training prefixes with unchanged baseline sequences. Both members of each pair received the same forecast as their baseline. Their first discrepancies appeared at 32, 48 and 71. The noise row received no prediction. Of nine independently supplied claims, two matched the finite data and seven failed at 1, 5, 9, 19, 32, 48 and 71. Tests also corrupt the final term, change staircase taps and exercise periods outside the archive. A new generalization claim would require a fresh panel.
